"""Issues 154 y 155, en el servidor: el perfil en el saludo y su cambio en caliente, la consulta sin entrar, el dinero de lo
privado (justificar, liquidar, auditar, marcar, retener, liberar y revertir), el azar con semilla, las escenas privadas y
lo que pasa con un juego anterior. Un servidor de verdad (Banco) y clientes de protocolo (Cli), como test_servidor.py."""
import json
import socket
import time

import pytest

from juego import azar_comun, contenido, contenido_red
from servidor import contenido as SC
from test_servidor import Banco, Cli, mundo

TECHO = {"v": 1, "caps": list(contenido.CAPACIDADES), "techo": {c: "comun" for c in contenido.CAPACIDADES}}
ECO = {"economia": "si", "ganancia_hora": 0, "saldo_inicial": 1000}


def nuevo(banco, nombre, **mas):
    """Un cliente de la 1.8.6: dice que sabe de contenido y su techo."""
    return Cli(banco, nombre, sabe=["contenido", "social"], cn=dict(TECHO, **mas))


def jug(banco, c):
    return banco.srv.jugadores[c.id]


def reto(banco, c):
    return banco.hacer(lambda: banco.srv.jugadores[c.id].reto)


def liq(banco, c, ident, f=None, o=None, fin=0, mac=None):
    m = {"t": "liq", "id": ident, "h": [1, 9], "f": f or {}, "o": o or {}, "r": {}, "ins": None, "sh": "00000000", "fin": fin}
    m["mac"] = mac if mac is not None else contenido_red.firma_liq(reto(banco, c), m)
    c.enviar(m)
    return c.leer("cn", filtro=lambda x: x.get("que") in ("liq_ok", "liq_no") and x.get("id") == ident)


def saldo_tras(banco, c, di):
    """Manda su dinero y devuelve lo que el servidor le reconoce."""
    c.estado(di=di)
    time.sleep(0.25)
    return banco.hacer(lambda: jug(banco, c).saldo)


@pytest.fixture
def rol(tmp_path):
    b = Banco(tmp_path, perfil_contenido="rol_completo", **ECO)
    yield b
    b.parar()


# ------------------------------------------------------------------ el perfil
def test_el_perfil_va_en_el_saludo_solo_a_quien_lo_entiende_y_cambia_en_caliente(tmp_path):
    b = Banco(tmp_path)
    try:
        n, v = nuevo(b, "Nueva"), Cli(b, "Viejo")
        assert "contenido" in n.ok["funciones"]
        c = n.ok["servidor"]["contenido"]
        assert c["nivel"] == "basico" and c["sis"]["negocios"] == "no" and "techo_pct" in c["limites"]
        assert "contenido" not in v.ok["servidor"]                              # un juego anterior no recibe nada nuevo
        assert b.hacer(lambda: jug(b, v).cn) is None and b.hacer(lambda: jug(b, n).cn).techo["vida"] == "comun"
        assert "rol_completo" in b.hacer(b.srv.orden, "contenido preajuste rol_completo")
        p = n.leer("cn", filtro=lambda x: x.get("que") == "perfil")
        assert p["c"]["nivel"] == "ampliado" and p["c"]["sis"]["reglas"] == "comun"
        assert "ampliado" in v.leer("aviso", filtro=lambda x: "contenido" in x["texto"])["texto"]
        b.hacer(b.srv.aplicar_config, {"perfil_contenido": "basico"})            # volver a básico: todo se apaga, nada se borra
        assert n.leer("cn", filtro=lambda x: x.get("que") == "perfil")["c"]["nivel"] == "basico"
        assert "1 a 1" in b.hacer(b.srv.orden, "content wave 1")             # la orden en inglés vale igual
        m = b.hacer(b.srv.cn_matriz)
        assert m["vida"] == m["oficios"] == "privado" and m["negocios"] == "no"     # la oleada 1 sin la 2
        texto = b.hacer(b.srv.orden, "contenido")
        assert "perfil a_medida" in texto and "Liquidaciones" in texto
        assert b.hacer(b.srv.resumen)["contenido"]["perfil"] == "a_medida"
        assert "liquidaciones" in b.hacer(b.srv.orden, "ayuda")
    finally:
        b.parar()


def test_la_consulta_sin_entrar(tmp_path):
    b = Banco(tmp_path, perfil_contenido="pve_realista", nombre="Bahía de prueba")
    try:
        s = socket.create_connection(("127.0.0.1", b.puerto), timeout=5)
        s.sendall(b'{"t": "consulta"}\n')
        r = json.loads(s.makefile("rb").readline().decode("utf-8"))
        s.close()
        assert r["t"] == "consulta" and r["nombre"] == "Bahía de prueba" and r["contenido"]["sis"]["heridas"] == "privado"
        assert not b.hacer(b.srv.alm.hay_cuentas)                               # no ha entrado nadie
        r = contenido_red.consultar({"dir": "puertobravo://127.0.0.1:%d" % b.puerto})
        assert r is not None and r["contenido"]["nivel"] == "ampliado"
        assert contenido.resumen(r["contenido"]).startswith("Ampliado")
    finally:
        b.parar()


# ------------------------------------------------------------------ justificar el dinero de lo privado
def test_el_ingreso_se_justifica_al_momento_con_sus_topes(tmp_path):
    b = Banco(tmp_path, perfil_contenido="rol_completo", privado_euros_hora=5000, **ECO)
    try:
        c = nuevo(b, "Ana")
        assert saldo_tras(b, c, 1000) == 1000
        c.enviar({"t": "cn", "que": "ing", "f": "negocios", "n": 3000})
        assert saldo_tras(b, c, 4000) == 4000                                 # justificado: no se retira
        assert c.nada("saldo")
        c.enviar({"t": "cn", "que": "ing", "f": "clientela", "n": 9000})       # pasa del tope de todo lo privado (5000 por hora)
        assert saldo_tras(b, c, 13000) == 6000
        assert c.leer("saldo")["quita"] == 7000
        c.enviar({"t": "cn", "que": "ing", "f": "inventada", "n": 500})        # una fuente que no existe: nada
        assert saldo_tras(b, c, 6500) == 6000
        tel = b.hacer(b.srv.contenido_resumen)
        assert tel["ingresos"] == 2 and tel["recortado"] == 7000 and tel["ingresos_no"] == 1
    finally:
        b.parar()


def test_un_juego_anterior_en_un_servidor_ampliado_cobra_lo_mismo_que_en_uno_basico(tmp_path):
    saldos = []
    for perfil in ("basico", "rol_completo"):
        b = Banco(tmp_path / perfil, perfil_contenido=perfil, **ECO)
        try:
            v = Cli(b, "Viejo")                                                    # sin «sabe»: un juego de la 1.8.5
            saldo_tras(b, v, 1000)
            v.enviar({"t": "cn", "que": "ing", "f": "negocios", "n": 3000})
            v.enviar({"t": "liq", "id": "x:1", "f": {"negocios": [3000, 0, 1]}})
            saldos.append(saldo_tras(b, v, 4000))
            assert v.nada("cn")
        finally:
            b.parar()
    assert saldos == [1000, 1000]


def test_con_la_capacidad_apagada_en_el_juego_no_se_justifica(rol):
    c = nuevo(rol, "Ana", techo={x: "no" for x in contenido.CAPACIDADES})       # el jugador lo tiene todo en básico
    saldo_tras(rol, c, 1000)
    c.enviar({"t": "cn", "que": "ing", "f": "negocios", "n": 3000})
    assert saldo_tras(rol, c, 4000) == 1000


# ------------------------------------------------------------------ la liquidación de cada hora
def test_la_liquidacion_se_contrasta_se_apunta_y_no_se_cuenta_dos_veces(rol):
    c = nuevo(rol, "Ana")
    saldo_tras(rol, c, 1000)
    c.enviar({"t": "cn", "que": "ing", "f": "negocios", "n": 3000})
    r = liq(rol, c, "s1:1", {"negocios": [3000, 120, 1]})
    assert r["que"] == "liq_ok" and r["acep"] == {"negocios": 3000} and r["rec"] == {"negocios": 0} and r["marca"] == 0
    assert liq(rol, c, "s1:1", {"negocios": [3000, 120, 1]}) == r                # la misma otra vez: la misma respuesta
    assert liq(rol, c, "s1:2", {"negocios": [10, 0, 1]}, mac="0" * 16)["motivo"] == "firma"
    assert liq(rol, c, "s1:3", o={("o%03d" % k): 1 for k in range(400)})["motivo"] == "tamano"
    r = liq(rol, c, "s1:4", {"negocios": [500, 0, 1]}, fin=1)                   # declara lo que no ha justificado
    assert r["acep"] == {"negocios": 0} and r["rec"] == {"negocios": 500}
    filas = rol.hacer(rol.srv.alm.liquidaciones, rol.hacer(lambda: jug(rol, c).cuenta), 20)
    assert [(f["fuente"], f["bruto"], f["gastos"], f["aceptado"]) for f in filas][-1] == ("negocios", 3000, 120, 3000)
    assert sum(f["aceptado"] for f in filas) == 3000                         # la auditoría cuadra al céntimo
    tel = rol.hacer(rol.srv.contenido_resumen)
    assert tel["liquidaciones"] == 2 and tel["duplicadas"] == 1 and tel["rechazadas"] == 2
    assert rol.hacer(lambda: jug(rol, c).cn.fin) is True
    assert "declara 3000" in rol.hacer(rol.srv.orden, "liquidaciones Ana")
    # la auditoría se poda pasados sus días
    rol.reloj.t += 40 * 86400
    rol.hacer(rol.srv.liquidacion_podar)
    assert rol.hacer(rol.srv.alm.liquidaciones, None, 50) == []


def test_el_tramposo_se_recorta_se_marca_se_le_retiene_y_se_le_libera_o_revierte(rol):
    t = nuevo(rol, "Tramposo")
    saldo_tras(rol, t, 1000)
    techo = rol.hacer(rol.srv.cn_techo_hora, "negocios")
    marcas = []
    for k in range(8):                                                       # diez veces el techo, sin justificar nada
        r = liq(rol, t, "t:%d" % k, {"negocios": [techo * 10, 0, 3]})
        marcas.append(r["marca"])
        assert r["acep"] == {"negocios": 0}
    assert marcas[0] == 0 and marcas[-1] == 1
    libro = rol.hacer(rol.srv.alm.privado, rol.hacer(lambda: jug(rol, t).cuenta))
    assert libro["marca"] and libro["retener"]
    assert "Tramposo" in rol.hacer(rol.srv.orden, "liquidaciones")
    t.enviar({"t": "cn", "que": "ing", "f": "negocios", "n": 500})             # lo que reconozca ahora queda retenido
    assert saldo_tras(rol, t, 1500) == 1000
    assert "500" in rol.hacer(rol.srv.orden, "liberar Tramposo")
    assert t.leer("cn", filtro=lambda x: x.get("que") == "liberado")["n"] == 500
    assert saldo_tras(rol, t, 1500) == 1500                                  # lo liberado ya es suyo
    assert not rol.hacer(rol.srv.alm.privado, rol.hacer(lambda: jug(rol, t).cuenta)).get("marca")
    assert "100" in rol.hacer(rol.srv.orden, "revertir Tramposo 100")
    assert t.leer("cobro")["n"] == 100
    assert rol.hacer(rol.srv.alm.propiedades) == [] and rol.hacer(rol.srv.alm.bandas) == []      # nada común se ha tocado


# ------------------------------------------------------------------ el azar con semilla
def test_el_servidor_repite_cada_tirada_antes_de_dar_el_premio(rol):
    c = nuevo(rol, "Suertuda")
    saldo_tras(rol, c, 1000)
    c.enviar({"t": "cn", "que": "azar", "m": "clasica"})
    s = c.leer("cn", filtro=lambda x: x.get("que") == "azar")
    maq = mundo()["techos"]["tragaperras"]["maquinas"]["clasica"]
    apuesta = maq["apuestas"][0]
    ganadoras = [i for i in range(400) if azar_comun.tirada(s["semilla"], i, maq, apuesta)["paga"] > 0][:2]
    pagas = [azar_comun.tirada(s["semilla"], i, maq, apuesta)["paga"] for i in ganadoras]
    saldo_tras(rol, c, 1000 - 2 * apuesta)                                     # ha pagado sus tiradas
    dinero = 1000 - 2 * apuesta
    c.enviar({"t": "cn", "que": "ing", "f": "tragaperras", "n": pagas[0], "m": "clasica", "a": apuesta, "l": 1, "az": [s["sid"], ganadoras[0], None]})
    dinero += pagas[0]
    assert saldo_tras(rol, c, dinero) == dinero
    c.enviar({"t": "cn", "que": "ing", "f": "tragaperras", "n": pagas[1] * 10, "m": "clasica", "a": apuesta, "l": 1, "az": [s["sid"], ganadoras[1], None]})
    assert saldo_tras(rol, c, dinero + pagas[1] * 10) == dinero + pagas[1]     # solo lo que pagó de verdad esa tirada
    dinero += pagas[1]
    c.enviar({"t": "cn", "que": "ing", "f": "tragaperras", "n": pagas[1], "m": "clasica", "a": apuesta, "l": 1, "az": [s["sid"], ganadoras[1], None]})
    c.enviar({"t": "cn", "que": "ing", "f": "tragaperras", "n": 50, "m": "clasica", "a": apuesta, "l": 1})        # sin semilla, nada
    assert saldo_tras(rol, c, dinero + pagas[1] + 50) == dinero
    tel = rol.hacer(rol.srv.contenido_resumen)
    assert tel["azar_ok"] == 1 and tel["azar_mal"] >= 3


# ------------------------------------------------------------------ las escenas privadas
def _en_grupo(banco, a, b, x=300.0, y=300.0):
    a.enviar({"t": "grupo_invitar", "a": b.id})
    b.leer("grupo_invita")
    b.enviar({"t": "grupo_resp", "si": 1})
    a.leer("grupo")
    for c in (a, b):
        c.estado(x=x, y=y)
    time.sleep(0.3)


def test_una_escena_privada_en_grupo_protege_reparte_y_no_se_ve_fuera(tmp_path):
    b = Banco(tmp_path, perfil_contenido="rol_completo", pvp="si", instancias_max=1, **ECO)
    try:
        a, c, otro = nuevo(b, "Ana"), nuevo(b, "Carla"), nuevo(b, "Otro")
        for x in (a, c):
            saldo_tras(b, x, 1000)
        _en_grupo(b, a, c)
        a.enviar({"t": "cn", "que": "ins", "op": "crear", "tipo": "robo_casa", "lugar": "barrio", "con": [c.id]})
        ok_a = a.leer("cn", filtro=lambda m: m.get("que") == "ins_ok")
        ok_c = c.leer("cn", filtro=lambda m: m.get("que") == "ins_ok")
        assert ok_a["id"] == ok_c["id"] and sorted(ok_a["miembros"]) == ["Ana", "Carla"]
        assert otro.nada("cn")                                                  # los demás no ven nada
        ja, jc, jo = jug(b, a), jug(b, c), jug(b, otro)
        assert b.hacer(b.srv.instancia_de, ja) == b.hacer(b.srv.instancia_de, jc) == ok_a["id"]
        assert b.hacer(b.srv.a_salvo, ja) and b.hacer(b.srv.a_salvo, jc) and not b.hacer(b.srv.a_salvo, jo)      # nadie les hiere ni hieren
        otro.enviar({"t": "cn", "que": "ins", "op": "crear", "tipo": "turbio"})  # el tope de escenas a la vez
        assert otro.leer("cn", filtro=lambda m: m.get("que") == "ins_no")
        techo = ok_a["techo"]
        a.enviar({"t": "cn", "que": "ins", "op": "fin", "id": ok_a["id"], "valor": techo * 5, "delito": 99})
        fa = a.leer("cn", filtro=lambda m: m.get("que") == "ins_fin")
        fc = c.leer("cn", filtro=lambda m: m.get("que") == "ins_fin")
        assert fa["reparto"] == fc["reparto"] == techo                         # el botín, con su techo por persona, a partes iguales
        assert saldo_tras(b, a, 1000 + techo) == 1000 + techo and saldo_tras(b, c, 1000 + techo) == 1000 + techo
        assert b.hacer(b.srv.instancias_cuantas) == 0 and not b.hacer(b.srv.a_salvo, ja)
    finally:
        b.parar()


def test_una_escena_que_caduca_reconoce_su_ultimo_punto_y_una_abandonada_nada(tmp_path):
    b = Banco(tmp_path, perfil_contenido="rol_completo", instancia_minutos=5, **ECO)
    try:
        a = nuevo(b, "Ana")
        saldo_tras(b, a, 1000)
        a.enviar({"t": "cn", "que": "ins", "op": "crear", "tipo": "bajos_fondos"})
        ins = a.leer("cn", filtro=lambda m: m.get("que") == "ins_ok")
        a.enviar({"t": "cn", "que": "ins", "op": "punto", "id": ins["id"], "valor": 2000})
        time.sleep(0.2)
        b.reloj.t += 6 * 60
        b.hacer(b.srv.instancias_paso)
        assert a.leer("cn", filtro=lambda m: m.get("que") == "liberado")["n"] == 2000
        assert a.leer("cn", filtro=lambda m: m.get("que") == "ins_fin")["res"] == "caducada"
        assert saldo_tras(b, a, 3000) == 3000
        a.enviar({"t": "cn", "que": "ins", "op": "crear", "tipo": "turbio"})
        ins = a.leer("cn", filtro=lambda m: m.get("que") == "ins_ok")
        a.enviar({"t": "cn", "que": "ins", "op": "salir", "id": ins["id"]})
        assert a.leer("cn", filtro=lambda m: m.get("que") == "ins_fin")["res"] == "abandonada"
        assert "No hay ninguna" in b.hacer(b.srv.orden, "instancias")
    finally:
        b.parar()


def test_una_escena_se_recupera_tras_caerse_el_servidor(tmp_path):
    b = Banco(tmp_path, perfil_contenido="rol_completo", **ECO)
    a = nuevo(b, "Ana")
    a.enviar({"t": "cn", "que": "ins", "op": "crear", "tipo": "robo_casa"})
    ins = a.leer("cn", filtro=lambda m: m.get("que") == "ins_ok")
    a.cerrar()
    b.parar()
    b = Banco(tmp_path, perfil_contenido="rol_completo", **ECO)                 # el mismo disco: la escena sigue ahí
    try:
        assert "por recuperar" in b.hacer(b.srv.orden, "instancias")
        a = nuevo(b, "Ana")
        r = a.leer("cn", filtro=lambda m: m.get("que") == "recuperar")
        assert r["id"] == ins["id"] and r["tipo"] == "robo_casa"
        assert b.hacer(b.srv.instancia_de, jug(b, a)) == ins["id"]
    finally:
        b.parar()


def test_la_busqueda_de_lo_privado_tiene_su_tope_por_hora(rol):
    c = nuevo(rol, "Ana")
    j = rol.hacer(lambda: jug(rol, c))
    tope = 4.0 * 30
    primero = rol.hacer(rol.srv.cn_delito, j, "robo_casas", 100.0)
    segundo = rol.hacer(rol.srv.cn_delito, j, "robo_casas", 100.0)
    assert primero == 100.0 and segundo == pytest.approx(tope - 100.0)
    assert rol.hacer(rol.srv.cn_delito, j, None, 7.0) == 7.0                     # un delito de siempre, sin fuente: como siempre


def test_lo_privado_que_no_cuadra_en_el_personaje_se_queda_como_estaba(rol):
    from juego.estado_contenido import EstadoContenido
    c = nuevo(rol, "Ana")
    e = EstadoContenido()
    e.seq = 3
    bueno = {"jugador": dict(e.a_dict(), dinero=1000, banco=0)}
    c.enviar({"t": "guardar", "p": bueno, "ya": True})
    c.leer("guardado")
    malo = {"jugador": dict(e.a_dict(), dinero=1000, banco=0, cn_seq=999)}      # tocado a mano: la suma no cuadra
    c.enviar({"t": "guardar", "p": malo, "ya": True})
    c.leer("guardado")
    fila = rol.hacer(rol.srv.alm.cuenta, rol.hacer(lambda: jug(rol, c).cuenta))
    assert json.loads(fila["partida"])["jugador"]["cn_seq"] == 3
    assert rol.hacer(rol.srv.contenido_resumen)["estado_malo"] == 1
