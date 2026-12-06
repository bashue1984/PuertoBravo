"""La seguridad del servidor en línea: lo que un juego trucado puede intentar y el servidor no debe creerse.

Cada prueba reproduce el problema por el protocolo de verdad (el banco de test_servidor.py: un servidor arrancado y
clientes de mentira que le hablan por la red) y falla sin el arreglo. Issues 116, 117, 118, 119, 120, 123 y 124.
"""
import ast
import binascii
import hashlib
import os
import subprocess
import sys
import time

from juego import ed25519
from servidor import nucleo
from test_servidor import Banco, Cli, lejos_de_todo, mundo
from test_servidor_versiones import EDITOR, mundo_de, servidor_de_pruebas

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def hasta(banco, cond, segundos=4.0):
    fin = time.time() + segundos
    while time.time() < fin:
        if banco.hacer(cond):
            return True
        time.sleep(0.03)
    return False


def _j(banco, c):
    return banco.srv.jugadores[c.id]


# ================================================================ issue 116
def test_a1_el_mundo_se_adopta_por_su_version_y_no_por_lo_que_dice_el_juego(tmp_path):
    """Un juego que se dice de la 99 y trae el mundo firmado de una versión antigua no lo cuela en el servidor."""
    banco = servidor_de_pruebas(tmp_path)
    try:
        antes = banco.srv.mundo["version"]
        texto, huella, firma_m = mundo_de("0.5.0")                     # firmado de verdad, pero antiguo
        banco.mundo_cliente = (texto, firma_m)
        c = Cli(banco, "Tramposa", huella=huella, juego="99.0.0", firmado=True)
        assert c.ok                                                  # entra: es un mundo firmado, se juega en lo común
        assert banco.srv.mundo["version"] == antes and banco.srv.mundo["huella"] == mundo()["huella"]
        # y uno firmado y de verdad más nuevo, sí
        texto, huella, firma_m = mundo_de("99.0.0")
        banco.mundo_cliente = (texto, firma_m)
        assert Cli(banco, "Nueva", huella=huella, juego="99.0.0", firmado=True).ok
        assert banco.srv.mundo["version"] == "99.0.0"
    finally:
        banco.parar()


def test_a2_el_servidor_no_usa_assert_con_lo_que_viene_de_fuera():
    """Python se salta los assert al compilar optimizado, como va el servidor publicado: ninguno dentro de una función."""
    malos = []
    carpeta = os.path.join(RAIZ, "servidor")
    for nombre in sorted(os.listdir(carpeta)):
        if not nombre.endswith(".py"):
            continue
        arbol = ast.parse(open(os.path.join(carpeta, nombre), encoding="utf-8").read())
        for f in ast.walk(arbol):
            if isinstance(f, (ast.FunctionDef, ast.AsyncFunctionDef)):
                malos += ["%s:%d" % (nombre, n.lineno) for n in ast.walk(f) if isinstance(n, ast.Assert)]
    assert not malos, malos


def test_a2_con_python_optimizado_un_mundo_con_otra_huella_se_rechaza():
    """Lo mismo que hace el servidor compilado (optimize 1): el mundo cuya huella no es la que dijo el juego, fuera."""
    codigo = ("import json, sys; sys.path.insert(0, %r)\n"
              "from servidor.nucleo import Servidor\n"
              "m = {'huella': 'otra', 'mapas': {'a': {'lugares': [], 'barrios': []}}, 'armas': {}, 'modelos': {}, 'misiones': {}}\n"
              "assert False, 'los assert siguen vivos: esto no es -O'\n" % RAIZ)
    codigo = codigo.replace("assert False, 'los assert siguen vivos: esto no es -O'\n", "") + (
        "print(Servidor._mundo_de_texto(json.dumps(m), 'anunciada') is None,"
        " Servidor._mundo_de_texto(json.dumps(dict(m, huella='anunciada')), 'anunciada') is not None,"
        " Servidor._mundo_de_texto('[1, 2]', 'anunciada') is None)\n")
    r = subprocess.run([sys.executable, "-O", "-c", codigo], capture_output=True, text=True, timeout=120)
    assert r.stdout.split() == ["True", "True", "True"], r.stderr


def test_a2_la_hora_de_un_suceso_fuera_de_rango_no_vale(tmp_path):
    banco = Banco(tmp_path)
    try:
        ident = next(iter(banco.srv.so_def()["sucesos"]))
        for mala in ("25:00", "12:75", "-1:10"):
            assert "21:30" in banco.hacer(banco.srv.social_programar, ident, mala)
        assert not banco.srv.so_st["temporada"]["programados"]
    finally:
        banco.parar()


def test_a5_un_nombre_de_la_lista_no_hace_administrador_a_quien_se_registra_despues(tmp_path):
    banco = Banco(tmp_path, primer_admin="no")
    try:
        viejo = Cli(banco, "Veterano")
        assert viejo.ok and not viejo.ok["admin"]
        banco.hacer(banco.srv.aplicar_config, {"admins": "Veterano, Jefa"})
        assert hasta(banco, lambda: _j(banco, viejo).admin)            # la cuenta que ya existía, sí administra
        # «Jefa» no tenía cuenta: quien se la cree ahora no se lleva la consola
        colada = Cli(banco, "Jefa")
        assert colada.ok and colada.ok["nombre"] == "Jefa" and not colada.ok["admin"]
        colada.enviar({"t": "chat", "texto": "/apagar"})
        time.sleep(0.4)
        assert banco.srv.activo and not banco.srv.parando
    finally:
        banco.parar()
    # tras un reinicio, con la lista en la configuración, igual: la fecha en la que se puso cada nombre queda guardada
    banco = Banco(tmp_path, primer_admin="no", admins="Veterano, Jefa")
    try:
        assert not Cli(banco, "Jefa", semilla=colada.semilla).ok["admin"]
        assert Cli(banco, "Veterano", semilla=viejo.semilla).ok["admin"]
        # quien administra puede dárselo con la orden de siempre
        assert "administrador" in banco.hacer(banco.srv.orden, "admin Jefa")
        assert Cli(banco, "Jefa", semilla=colada.semilla).ok["admin"]
    finally:
        banco.parar()


def test_a5_una_cuenta_antigua_sin_nombre_no_coge_el_de_un_administrador(tmp_path):
    banco = Banco(tmp_path, primer_admin="no")
    try:
        antigua = Cli(banco, "Jugador 7")                            # un juego anterior a la 1.7.3, que entraba sin nombre
        if antigua.rechazo:                                          # los de ahora no la crean: se pone a mano
            semilla = hashlib.sha256(b"antigua").digest()
            pub = binascii.hexlify(ed25519.publica(semilla)).decode()
            banco.hacer(banco.srv.alm.crear_cuenta, pub, "Jugador 7")
            antigua = Cli(banco, "Jugador 7", semilla=semilla, entrar=False)
            antigua.cerrar()
        else:
            semilla = antigua.semilla
            antigua.cerrar()
        banco.hacer(banco.srv.aplicar_config, {"admins": "Jefa"})
        time.sleep(0.2)
        otra = Cli(banco, "Jefa", semilla=semilla)
        assert otra.ok and otra.ok["nombre"] != "Jefa" and not otra.ok["admin"]
    finally:
        banco.parar()


# ================================================================ issue 124, C4
HOSTILES = ([], {}, "x", 10 ** 30, -1.5e308, True, None, {"a": [1]}, [[1, 2]], "")
CLAVES = ("a", "id", "lugar", "n", "arma", "x", "y", "r", "nivel", "cuenta", "rango", "banda", "si", "d", "e", "texto", "canal", "modelo",
          "salud", "mejoras", "nombre", "k", "sel", "por", "precio", "trabajo", "modo", "f", "max", "ref", "romper", "mision", "p", "ya",
          "empleo", "puesto", "buena", "mala", "encargo", "fin", "ataque", "dano", "cae", "hora", "minutos", "art", "aviso", "vid", "avisos",
          "lonja", "voto", "frase", "c", "cantidad", "producto")


def _manejadores(prefijo):
    return sorted(n[len(prefijo):] for n in dir(nucleo.Servidor) if n.startswith(prefijo) and callable(getattr(nucleo.Servidor, n)))


def test_c4_ningun_manejador_se_cae_con_lo_que_mande_un_juego_trucado(tmp_path):
    """A cada mensaje que atiende el servidor, cada clave con un valor de otro tipo: nada se cae (ninguna línea de «se deja
    pasar» en el registro) y no cambia el dinero de nadie ni de quién es cada cosa."""
    banco = Banco(tmp_path, economia="si", policia="si", trafico="si", peatones="si")
    try:
        x, y = lejos_de_todo()
        dueno = Cli(banco, "Dueña", sabe=["social", "talleres", "ciudad", "encargos", "topes"])
        dueno.estado(x=x, y=y, di=1000)
        lugar = next(l for l in mundo()["mapas"]["puerto_bravo"]["lugares"] if l["tipo"] == "negocio" and l.get("precio", 0) > 0)
        banco.hacer(lambda: banco.srv.alm.poner_propiedad(lugar["id"], dueno.ok["cuenta"], pagada=True))
        dueno.enviar({"t": "veh_tomar", "modelo": "utilitario", "ref": 1})
        vid = dueno.leer("veh_tuyo")["id"]
        dueno.enviar({"t": "veh_dejar", "id": vid})
        time.sleep(0.3)
        tipos = _manejadores("_m_")
        sociales, taller = _manejadores("_so_m_"), _manejadores("_tl_")
        assert len(tipos) >= 70 and "lonja_crear" in sociales and "pedir" in taller
        antes = len(banco.lineas)
        for k, h in enumerate(HOSTILES):
            c = Cli(banco, "Trucado %d" % k, sabe=["social", "talleres", "ciudad", "encargos", "topes", "rol"])
            c.estado(x=x + 3, y=y, di=1000)
            time.sleep(0.15)
            mensajes = ([dict({clave: h for clave in CLAVES}, t=t) for t in tipos] +
                        [dict({clave: h for clave in CLAVES}, t="social", que=que) for que in sociales] +
                        [dict({clave: h for clave in CLAVES}, t="taller", que=que) for que in taller])
            for i in range(0, len(mensajes), 12):
                for msj in mensajes[i:i + 12]:
                    c.enviar(msj)
                c.enviar({"t": "ping"})
                c.leer("pong", espera=10)
                # el servidor apunta en el registro veinte rarezas por jugador como mucho, y echa a quien manda demasiado
                # deprisa: aquí, que no se calle ninguna y que dé tiempo a mandarlas todas
                banco.hacer(lambda: (banco.srv.jugadores[c.id].raros.clear(), setattr(banco.srv.jugadores[c.id], "fichas", 160.0)))
            assert banco.hacer(lambda: c.id in banco.srv.jugadores and banco.srv.jugadores[c.id].dentro), h
            c.enviar({"t": "adios"})
            c.cerrar()
        malas = [l for l in banco.lineas[antes:] if "se deja pasar" in l or l.startswith("Error")]
        assert not malas, "\n".join(malas)
        # nadie ha cambiado de manos nada ni ha creado dinero
        assert banco.hacer(lambda: banco.srv.alm.propiedad(lugar["id"])["cuenta"]) == dueno.ok["cuenta"]
        assert banco.hacer(lambda: banco.srv.vehiculos.get(vid, {}).get("dueno")) == dueno.ok["cuenta"]
        assert banco.hacer(lambda: banco.srv.jugadores[dueno.id].saldo) == 1000
    finally:
        banco.parar()
