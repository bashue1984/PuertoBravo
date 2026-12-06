"""Entrar en un servidor: la contraseña de entrada, el límite de conexiones y la identidad del jugador.

- La contraseña de entrada no viaja nunca sin cifrar, se comprueba con un reto (no vale lo que se grabó otra vez) y
  tiene un tope de intentos fallidos por dirección; un juego de la 1.8.4 sigue entrando (issue 118, A7a).
- De serie hay un límite de conexiones a la vez desde una misma dirección (issue 118, A7b).
- Una identidad dañada no se cambia por otra nueva sin decir nada (issue 119, B1).
"""
import binascii
import hashlib
import json
import os
import socket
import threading
import time

from juego import ed25519, enlinea, identidad_red, red
from servidor import nucleo, opciones, seguridad
from test_servidor import Banco, Cli, mundo

SEMILLA = hashlib.sha256(b"jugadora de las pruebas de entrada").digest()


def _espiar(banco):
    """Lo que lee el servidor en la entrada de cada conexión, para ver qué ha mandado el juego."""
    vistos = []
    original = banco.srv._leer

    async def espia(*a, **k):
        m = await original(*a, **k)
        if isinstance(m, dict):
            vistos.append(m)
        return m
    banco.hacer(lambda: setattr(banco.srv, "_leer", espia))
    return vistos


def _entrar_juego(banco, clave="", semilla=SEMILLA, nombre="Marina"):
    cli = enlinea.ClienteServidor()
    bien, r = cli.conectar_servidor("127.0.0.1", banco.puerto, nombre, semilla, mundo()["huella"], clave=clave, timeout=10)
    if bien:
        cli.cerrar()
    return bien, r, cli


# ================================================================ A7a
def test_a7a_sin_cifrado_el_juego_no_manda_la_contrasena(tmp_path):
    banco = Banco(tmp_path, entrada="clave", clave="sésamo")
    try:
        vistos = _espiar(banco)
        bien, motivo, cli = _entrar_juego(banco, clave="sésamo")
        assert not bien and not cli.cifrado
        assert getattr(motivo, "codigo", "") == "clave" and "cifrado" in motivo
        assert "contraseña" not in motivo                       # (el menú no vuelve a pedirla: no serviría de nada)
        assert vistos and all(not m.get("clave") and not m.get("cr") for m in vistos)
        assert "sésamo" not in json.dumps(vistos, ensure_ascii=False) and red.huella("sésamo") not in json.dumps(vistos)
    finally:
        banco.parar()


def test_a7a_con_cifrado_entra_respondiendo_al_reto(tmp_path):
    from servidor import certificado                             # se hace antes: crearlo tarda, y el banco solo espera diez segundos
    certificado.escribir(str(tmp_path / "certificado.pem"), str(tmp_path / "llave.pem"))
    banco = Banco(tmp_path, entrada="clave", clave="sésamo", cifrado="si")
    try:
        assert banco.srv.cifrado
        vistos = _espiar(banco)
        bien, ok, cli = _entrar_juego(banco, clave="sésamo")
        assert bien and cli.cifrado and ok["nombre"] == "Marina"
        firma = next(m for m in vistos if m.get("t") == "firma")
        assert firma.get("cr")                                  # la respuesta al reto (y la huella, para un servidor anterior)
        bien, motivo, _ = _entrar_juego(banco, clave="otra", semilla=hashlib.sha256(b"otra persona").digest(), nombre="Otra")
        assert not bien and "contraseña" in motivo
    finally:
        banco.parar()


def test_a7a_el_reto_de_la_contrasena_no_vale_grabado_y_la_1_8_4_sigue_entrando(tmp_path):
    banco = Banco(tmp_path, entrada="clave", clave="sésamo")
    try:
        def con_reto(nombre, cr_de):
            semilla = hashlib.sha256(nombre.encode()).digest()
            c = Cli(banco, nombre, semilla=semilla, entrar=False)
            r = c.leer("reto")
            assert r["clave"] is True and r["cifrado"] is False   # lo que el juego de ahora mira
            f = ed25519.firmar(semilla, ("puertobravo-entrada|" + r["n"]).encode("ascii"))
            c.enviar({"t": "firma", "f": binascii.hexlify(f).decode(), "cr": cr_de(r["n"], c.pub)})
            return c.leer(("ok", "rechazo"))
        assert con_reto("Buena", lambda n, pub: red.respuesta_clave("sésamo", n, pub))["t"] == "ok"
        grabada = red.respuesta_clave("sésamo", "un reto de otra vez", "0" * 64)
        assert "contraseña" in con_reto("Grabada", lambda n, pub: grabada)["motivo"]
        # el juego y el servidor calculan lo mismo
        assert red.respuesta_clave("ñ", "abc", "d" * 64) == seguridad.respuesta_clave("ñ", "abc", "d" * 64)
        # un juego de la 1.8.4 manda la huella en el saludo, como siempre: entra
        assert Cli(banco, "Antigua", clave=hashlib.sha256("puerto-bravo|sésamo".encode()).hexdigest()).ok
    finally:
        banco.parar()


def test_a7a_no_se_prueban_contrasenas_sin_fin(tmp_path):
    banco = Banco(tmp_path, entrada="clave", clave="sésamo")
    try:
        vieja = Cli(banco, "Veterana", clave=red.huella("sésamo"))
        assert vieja.ok
        vieja.cerrar()
        for k in range(seguridad.INTENTOS_MAX):
            # (si la red local se traga una respuesta, el cliente de pruebas reintenta, y ese intento también cuenta)
            r = Cli(banco, "Prueba %d" % k, clave=red.huella("intento %d" % k)).rechazo
            assert "contraseña" in r or "Demasiados intentos" in r
        # agotados: ni con la buena, durante un rato
        assert "Demasiados intentos" in Cli(banco, "Lista", clave=red.huella("sésamo")).rechazo
        assert any("Demasiados intentos fallidos" in l for l in banco.lineas)
        # quien ya tiene cuenta no necesita la contraseña: entra igual
        time.sleep(0.3)
        assert Cli(banco, "Veterana", semilla=vieja.semilla).ok
        # pasado el rato, se puede volver a probar
        banco.hacer(lambda: banco.srv.intentos.clear())
        assert Cli(banco, "Lista", clave=red.huella("sésamo")).ok
    finally:
        banco.parar()


# ================================================================ A7b
def test_a7b_de_serie_hay_un_limite_de_conexiones_por_direccion(tmp_path):
    assert opciones.valores_de_serie()["conexiones_por_ip"] == 4
    ayuda = opciones.POR_CLAVE["conexiones_por_ip"].ayuda
    assert "De serie, 4" in ayuda and "Con 0 no hay límite" in ayuda
    banco = Banco(tmp_path, conexiones_por_ip=opciones.valores_de_serie()["conexiones_por_ip"])      # el banco de pruebas lo quita
    try:
        dentro = [Cli(banco, "Casa %d" % k) for k in range(4)]
        assert all(c.ok for c in dentro)
        assert "demasiadas conexiones" in Cli(banco, "Quinta").rechazo.lower()
    finally:
        banco.parar()


# ================================================================ B1
def test_b1_una_identidad_danada_no_se_cambia_por_otra(tmp_path, monkeypatch):
    ruta = str(tmp_path / "identidad.json")
    monkeypatch.setattr(identidad_red, "_archivo_identidad", lambda: ruta)
    monkeypatch.setattr(identidad_red, "_estado", {"danada": None})
    # sin archivo, se crea; y se lee la misma después
    s = enlinea.identidad()
    assert len(s) == 32 and enlinea.identidad() == s
    copia = enlinea.exportar_identidad()
    # dañada (un guardado cortado, un disco que falla): no se crea otra encima
    with open(ruta, "wb") as f:
        f.write(b'{"semilla": "12')
    assert enlinea.identidad() is None and enlinea.identidad(crear=True) is None
    with open(ruta, "rb") as f:
        assert f.read() == b'{"semilla": "12'                    # el archivo sigue como estaba
    assert enlinea.exportar_identidad() == ""

    class App:
        cfg = {"red_nombre": "Marina"}
        pruebas = False
        _huella_datos = mundo()["huella"]
    enlace, motivo = enlinea.conectar(App(), {"dir": "127.0.0.1:1"})
    assert enlace is None and "dañada" in motivo and "Recuperar una identidad guardada" in motivo and ruta in motivo
    # se recupera la copia guardada: vuelve a ser quien era, y la dañada queda al lado
    assert enlinea.importar_identidad(copia)
    assert enlinea.identidad() == s and os.path.exists(ruta + ".danada")
    # y si el jugador borra el archivo dañado, empieza con una nueva
    os.remove(ruta)
    assert len(enlinea.identidad()) == 32 and enlinea.identidad() != s
