"""Los asientos al jugar en línea (servidor/asientos.py, juego/asientos_amigos.py y juego/asientos.py): quien los reparte es el
servidor, o el juego de quien abre la partida, y dos personas no ocupan nunca el mismo. Con varios clientes a la vez, con
versiones anteriores a cada lado, y con dos juegos de verdad."""
import json
import os
import threading
import time

import pygame
import pytest

from juego import asientos, asientos_plan as AP, red
from juego.config import OPCIONES, POR_DEFECTO
from juego.menus import Menu
from servidor import nucleo
from servidor.asientos import Asientos
from test_enlinea import ambos, banco, dos, entrar, hasta, juntos      # noqa: F401
from test_servidor import Cli, lejos_de_todo

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SABE = {"sabe": ["asientos"]}


# ====================================================================== las cuentas
def test_las_cuentas_son_las_mismas_en_el_juego_y_en_el_servidor():
    with open(os.path.join(RAIZ, "juego", "asientos_plan.py"), "rb") as a, open(os.path.join(RAIZ, "servidor", "asientos_plan.py"), "rb") as b:
        assert a.read() == b.read()


def test_asientos_segun_la_amplitud():
    assert AP.asientos(5) == ["delante_der", "detras_izq", "detras_centro", "detras_der"]
    assert AP.asientos(2) == ["delante_der"] and AP.asientos(1) == [] and AP.asientos(2, 2, True) == ["moto"]
    assert AP.asientos(3, 3) == ["delante_centro", "delante_der"]
    assert AP.asientos(8)[-3:] == ["fila3_izq", "fila3_centro", "fila3_der"] and len(AP.asientos(19, 1)) == 18
    for n in range(1, AP.MAX_PLAZAS + 1):
        for delante in (1, 2, 3):
            lista = AP.asientos(n, delante)
            assert len(lista) == len(set(lista)) == n - min(n, delante) + min(n, delante) - 1
            assert all(AP.leer(a) == a and asientos.nombre_asiento(a) for a in lista)
            assert len({AP.sitio(a) for a in lista + [AP.CONDUCTOR]}) == n or delante == 1


def test_el_primero_libre_y_lo_que_llega_por_la_red():
    lista = AP.asientos(5)
    assert AP.primero_libre(lista, {}) == "delante_der" and AP.primero_libre(lista, {"delante_der": "Ana"}) == "detras_der"
    assert AP.primero_libre(lista, {}, "detras") == "detras_der" and AP.primero_libre(lista, lista) is None
    assert AP.primero_libre(lista, {a: 1 for a in lista[1:]}, "detras") == "delante_der"
    for malo in (None, 3, "", "techo", "fila_izq", "motox", "fila999_izq", ["moto"], "moto\n"):
        assert AP.leer(malo) is None
    for malo in (None, [], [5], [5, 2], ["a", 2, 0], [float("nan"), 2, 0], [float("inf"), 2, 0], "522"):
        assert AP.plazas_validas(malo) is None
    assert AP.plazas_validas([10 ** 9, 50, "x"]) == [AP.MAX_PLAZAS, 3, 1] and AP.plazas_validas([-4, 0, 0]) == [1, 1, 0]
    assert AP.gente([["detras_izq", "Lola\n"], ["conductor", "X"], ["techo", "Y"], [1, 2], "z", ["detras_der", ""]]) == {"detras_izq": "Lola"}


def test_cada_vehiculo_del_juego_dice_sus_plazas():
    with open(os.path.join(RAIZ, "data", "datos", "vehiculos.json"), encoding="utf-8") as f:
        vehiculos = {v["id"]: v for v in json.load(f)["vehiculos"]}
    assert all(1 <= v.get("plazas", 0) <= AP.MAX_PLAZAS for v in vehiculos.values())
    cuantos = {i: len(AP.asientos(*asientos.plazas_de(vehiculos[i]))) for i in ("sedan", "deportivo", "moto", "limusina", "carreras", "autobus", "bici")}
    assert cuantos == {"sedan": 4, "deportivo": 1, "moto": 1, "limusina": 7, "carreras": 0, "autobus": 18, "bici": 1}
    assert asientos.plazas_de(vehiculos["moto"])[2] and not asientos.plazas_de(vehiculos["sedan"])[2]
    # uno de un mod, que no las dice: las de su clase
    assert asientos.plazas_de({"motor": "motor_coche"}) == [5, 2, 0] and asientos.plazas_de({"motor": "motor_camion"})[:2] == [3, 3]


# ====================================================================== el servidor, con varios clientes
def _con_coche(banco, *nombres, modelo="sedan", **hola):
    """Quien conduce, su vehículo apuntado en el servidor, y los demás alrededor, a pie."""
    x, y = lejos_de_todo()
    a = Cli(banco, "Ana", **SABE)
    a.estado(x=x, y=y)
    a.enviar({"t": "veh_tomar", "modelo": modelo, "nombre": "El de Ana", "salud": 90, "ref": 1})
    vid = a.leer("veh_tuyo")["id"]
    a.estado(x=x, y=y, v=modelo, vi=vid, s=0)
    otros = [Cli(banco, n, **(hola or SABE)) for n in nombres]
    for k, c in enumerate(otros):
        c.estado(x=x + 2, y=y + k)
    j = banco.srv.jugadores
    fin = time.time() + 5
    while time.time() < fin and not (j[a.id].veh and all(j[c.id].mapa and abs(j[c.id].x - x - 2) < 0.1 for c in otros)):
        time.sleep(0.02)
    return a, vid, x, y, otros


def _pide(c, vid, s="", **mas):
    c.enviar(dict({"t": "asiento_subir", "vid": vid, "s": s, "pz": [5, 2, 0]}, **mas))
    return c.leer("asiento")


def test_dos_a_la_vez_no_se_sientan_en_el_mismo_sitio(banco):
    a, vid, x, y, otros = _con_coche(banco, "Blas", "Ciro", "Dora", "Elsa")
    salida = threading.Barrier(len(otros))
    respuestas = {}

    def pedir(c):
        salida.wait()
        respuestas[c.id] = _pide(c, vid, "detras_izq")
    hilos = [threading.Thread(target=pedir, args=(c,)) for c in otros]
    for h in hilos:
        h.start()
    for h in hilos:
        h.join(15)
    dentro = [i for i, m in respuestas.items() if m["ok"]]
    fuera = [m for m in respuestas.values() if not m["ok"]]
    assert len(respuestas) == 4 and len(dentro) == 1 and len(fuera) == 3
    quien = banco.srv.jugadores[dentro[0]]
    assert all(m["por"] == "ocupado" and m["de"] == quien.nombre for m in fuera) and quien.asiento == "detras_izq"
    # a quien conduce se le dice quién sube, en qué vehículo y en qué asiento
    d = a.leer("act", filtro=lambda m: m["d"].get("que") == "sube")["d"]
    assert d["a"] == a.id and d["as"] == "detras_izq" and d["vid"] == vid


def test_lleno_el_primero_libre_y_la_preferencia(banco):
    a, vid, x, y, (b, c, d, e, f) = _con_coche(banco, "Blas", "Ciro", "Dora", "Elsa", "Fidel")
    assert _pide(b, vid)["s"] == "delante_der"
    assert _pide(c, vid, pref="delante")["s"] == "detras_der"        # delante ya no queda
    assert _pide(d, vid)["s"] == "detras_izq" and _pide(e, vid)["s"] == "detras_centro"
    assert _pide(f, vid)["por"] == "lleno" and _pide(f, vid, "fila3_izq")["por"] == "no_hay"
    r = _pide(f, vid, "conductor")
    assert r["por"] == "ocupado" and r["de"] == "Ana"
    b.enviar({"t": "asiento_bajar"})
    assert a.leer("act", filtro=lambda m: m["d"].get("que") == "baja")["d"]["as"] == "delante_der"
    assert _pide(f, vid)["s"] == "delante_der"
    ocupa = {o.asiento for o in banco.srv.jugadores.values() if o.asiento}
    assert ocupa == {"delante_der", "detras_der", "detras_izq", "detras_centro"}


def test_en_una_moto_solo_cabe_uno_mas(banco):
    a, vid, x, y, (b, c) = _con_coche(banco, "Blas", "Ciro", modelo="moto")
    assert _pide(b, vid, pz=[40, 2, 0])["s"] == "moto"               # las plazas son las del servidor, no las que diga un cliente
    assert _pide(c, vid, pz=[40, 2, 0])["por"] == "lleno"


def test_cambiar_de_asiento_parado_y_no_en_marcha(banco):
    a, vid, x, y, (b, c) = _con_coche(banco, "Blas", "Ciro")
    assert _pide(b, vid, "delante_der")["cambio"] is False and _pide(c, vid, "detras_izq")["ok"]
    assert _pide(b, vid, "detras_izq")["de"] == "Ciro" and banco.srv.jugadores[b.id].asiento == "delante_der"
    r = _pide(b, vid, "detras_der")
    assert r["ok"] and r["cambio"] and banco.srv.jugadores[b.id].asiento == "detras_der"
    for quien in (a, c):                                             # lo saben los que van dentro
        assert quien.leer("act", filtro=lambda m: m["d"].get("que") == "asiento")["d"]["as"] == "detras_der"
    a.estado(x=x, y=y, v="sedan", vi=vid, s=12.0)
    time.sleep(0.3)
    assert _pide(b, vid, "delante_der")["por"] == "marcha" and banco.srv.jugadores[b.id].asiento == "detras_der"


def test_ni_desde_lejos_ni_con_basura(banco):
    a, vid, x, y, (b,) = _con_coche(banco, "Blas")
    b.estado(x=x + 80, y=y)
    time.sleep(0.3)
    assert _pide(b, vid)["por"] == "lejos"
    for m in ({"vid": "x"}, {"vid": None, "a": b.id}, {"vid": None, "a": True}, {"vid": 99999}, {"vid": [1], "a": {}}):
        b.enviar(dict({"t": "asiento_subir"}, **m))
        assert b.leer("asiento")["por"] == "no_esta"
    b.estado(x=x + 2, y=y)
    time.sleep(0.3)
    r = _pide(b, vid, {"raro": 1}, pref=[1], pz="nada")              # un asiento que no se entiende: el primero libre
    assert r["ok"] and r["s"] == "delante_der"
    b.enviar({"t": "asiento_gente", "l": [[1], "x", None]})
    b.enviar({"t": "act", "d": {"que": "asiento", "a": a.id, "as": "detras_izq"}})      # eso solo lo cuenta el servidor
    assert a.nada("act", 0.1) is False and a.nada("act", 0.4)


def test_los_acompanantes_de_quien_conduce_ocupan_sitio(banco):
    a, vid, x, y, (b,) = _con_coche(banco, "Blas")
    a.enviar({"t": "asiento_gente", "l": [["delante_der", "Lola"]]})
    time.sleep(0.3)
    r = _pide(b, vid, "delante_der")
    assert r["por"] == "ocupado" and r["de"] == "Lola"
    assert _pide(b, vid)["s"] == "detras_der"


def test_si_quien_conduce_se_baja_sigues_sentado_y_el_volante_queda_libre(banco):
    a, vid, x, y, (b, c) = _con_coche(banco, "Blas", "Ciro")
    assert _pide(b, vid, "delante_der")["ok"]
    a.enviar({"t": "veh_dejar", "id": vid, "x": x, "y": y, "r": 0, "salud": 90})
    a.estado(x=x + 3, y=y)
    b.leer("veh_libre")
    time.sleep(0.2)
    j = banco.srv.jugadores[b.id]
    assert j.asiento == "delante_der" and j.en_vid == vid and banco.srv.va_dentro(j) and banco.srv._va_con(j) is None
    assert _pide(c, vid, "delante_der")["de"] == "Blas"
    # su dueña, sentada detrás, le deja el volante: sigue siendo de ella
    assert _pide(a, vid, "detras_izq")["ok"]
    r = _pide(b, vid, "conductor")
    assert r["ok"] and r["prestado"] and b.leer("veh_ok")["robado"] is False
    v = banco.srv.vehiculos[vid]
    assert v["por"] == b.id and v["dueno"] == banco.srv.jugadores[a.id].cuenta and banco.srv._va_con(banco.srv.jugadores[a.id]) is not None or j.veh is None
    b.estado(x=x, y=y, v="sedan", vi=vid, s=0)
    time.sleep(0.3)
    assert banco.srv._va_con(banco.srv.jugadores[a.id]) is banco.srv.jugadores[b.id]
    b.enviar({"t": "veh_dejar", "id": vid, "x": x, "y": y, "r": 0, "salud": 90})
    assert a.leer("asiento", filtro=lambda m: "devuelto" in m)["devuelto"] == vid
    assert "prestado" not in v and v["por"] is None and v["dueno"] == banco.srv.jugadores[a.id].cuenta


def test_dos_piden_el_volante_a_la_vez_y_solo_uno_conduce(banco):
    a, vid, x, y, (b, c) = _con_coche(banco, "Blas", "Ciro")
    a.enviar({"t": "veh_dejar", "id": vid, "x": x, "y": y, "r": 0, "salud": 90})
    a.estado(x=x + 3, y=y)
    b.leer("veh_libre"), c.leer("veh_libre")
    assert _pide(a, vid, "detras_der")["ok"]
    for k in (b, c):
        k.enviar({"t": "asiento_subir", "vid": vid, "s": "conductor"})
    rb, rc = b.leer("asiento"), c.leer("asiento")
    assert sorted([rb["ok"], rc["ok"]]) == [False, True]
    assert next(r for r in (rb, rc) if not r["ok"])["por"] in ("ocupado", "no_esta")
    assert banco.srv.vehiculos[vid]["por"] == (b.id if rb["ok"] else c.id)


def test_quien_se_va_o_se_desconecta_deja_el_asiento_libre(banco):
    a, vid, x, y, (b, c) = _con_coche(banco, "Blas", "Ciro")
    assert _pide(b, vid, "detras_izq")["ok"]
    b.cerrar()
    fin = time.time() + 5
    while b.id in banco.srv.jugadores and banco.srv.jugadores[b.id].dentro and time.time() < fin:
        time.sleep(0.05)
    assert _pide(c, vid, "detras_izq")["ok"]
    a.cerrar()                                                       # y si se va quien conduce, el vehículo queda donde estaba
    c.leer("veh_libre")
    assert banco.srv.jugadores[c.id].asiento == "detras_izq" and banco.srv.va_dentro(banco.srv.jugadores[c.id])


def test_un_juego_anterior_en_un_servidor_nuevo(banco):
    """Uno de la 1.8.10 no dice que sabe de asientos: sube como siempre, y el servidor le da el primero libre."""
    a, vid, x, y, (b, c) = _con_coche(banco, "Blas", "Ciro")
    viejo = Cli(banco, "Vera")
    viejo.estado(x=x + 1, y=y)
    time.sleep(0.2)
    viejo.enviar({"t": "act", "d": {"que": "sube", "a": a.id}})
    d = a.leer("act", filtro=lambda m: m["d"].get("que") == "sube")["d"]
    assert d["a"] == a.id and d["as"] == "delante_der"
    viejo.estado(x=x, y=y, pj=a.id)
    time.sleep(0.2)
    r = _pide(b, vid, "delante_der")
    assert r["por"] == "ocupado" and r["de"] == "Vera"
    assert _pide(b, vid, "detras_izq")["ok"]
    assert viejo.leer("act", filtro=lambda m: m["d"].get("que") == "sube")["d"]["a"] == a.id      # y entiende que otros suben
    viejo.estado(x=x + 3, y=y, pj=None)
    time.sleep(0.3)
    assert _pide(c, vid, "delante_der")["ok"]
    assert viejo.nada("asiento", 0.2) and nucleo.PROTOCOLO_MIN == 2


# ====================================================================== con amigos, con varios clientes
@pytest.fixture
def partida_de_amigos():
    s = red.Servidor(0)
    s.iniciar()
    clientes = []

    def entra(nombre):
        c = red.Cliente()
        ok, r = c.conectar("127.0.0.1", s.puerto, nombre)
        assert ok, r
        clientes.append(c)
        return c, r
    yield s, entra
    for c in clientes:
        c.cerrar()
    s.detener()


def _llega(c, filtro, segundos=5.0):
    fin = time.time() + segundos
    while time.time() < fin:
        try:
            m = c.entrantes.get(timeout=0.1)
        except Exception:
            continue
        if filtro(m):
            return m
    return None


def _en(c, x, v=None, s=0):
    c.enviar({"t": "estado", "e": {"m": "puerto_bravo", "x": x, "y": 100.0, "r": 0, "v": v, "s": s}})


def test_con_amigos_tampoco_hay_dos_en_el_mismo_asiento(partida_de_amigos):
    s, entra = partida_de_amigos
    (a, ra), (b, _), (c, _), (d, _) = (entra(n) for n in ("Ana", "Blas", "Ciro", "Dora"))
    assert ra["sabe"] == ["asientos"] and "asientos" in a.sabe
    _en(a, 100.0, "sedan")
    for k in (b, c, d):
        _en(k, 102.0)
    time.sleep(0.4)
    for k in (b, c, d):
        k.enviar({"t": "asiento_subir", "a": a.id, "s": "detras_izq", "pz": [5, 2, 0]})
    r = [_llega(k, lambda m: m["t"] == "asiento") for k in (b, c, d)]
    assert sorted(m["ok"] for m in r) == [False, False, True] and all(m["por"] == "ocupado" for m in r if not m["ok"])
    assert _llega(a, lambda m: m["t"] == "act")["d"]["as"] == "detras_izq"
    libre = [k for k, m in zip((b, c, d), r) if not m["ok"]]
    libre[0].enviar({"t": "asiento_subir", "a": a.id, "s": "conductor", "pz": [5, 2, 0]})
    assert _llega(libre[0], lambda m: m["t"] == "asiento")["de"] == "Ana"
    # uno de una versión anterior sube como siempre, y ocupa su sitio
    libre[0].enviar({"t": "act", "d": {"que": "sube", "a": a.id}})
    assert _llega(a, lambda m: m["t"] == "act")["d"]["as"] == "delante_der"
    libre[1].enviar({"t": "asiento_subir", "a": a.id, "s": "delante_der", "pz": [5, 2, 0]})
    assert _llega(libre[1], lambda m: m["t"] == "asiento")["por"] == "ocupado"
    # quien entra después sabe quién va ya en cada asiento
    _, re = entra("Elsa")
    assert sorted(j.get("as", "") for j in re["jugadores"]) == ["", "", "delante_der", "detras_izq"]
    # Ana deja el vehículo: nadie va ya con ella
    _en(a, 100.0, None)
    time.sleep(0.3)
    assert not any(j.get("pas") for j in s.jugadores.values())
    libre[1].enviar({"t": "asiento_subir", "a": a.id, "s": "", "pz": [5, 2, 0]})
    assert _llega(libre[1], lambda m: m["t"] == "asiento")["por"] == "no_esta"


# ====================================================================== dos juegos de verdad en un servidor
def _ana_con_coche(dos, banco, modelo="sedan"):
    a, b = dos
    pa, pb = entrar(a, banco, "Ana"), entrar(b, banco, "Blas")
    rb, ra = juntos(pa, pb, a, b, d=5.0)
    v = pa.crear_vehiculo(modelo, *pa.pos(), 0, "aparcado")
    v.cerrado = False
    pa._subir(v, True)
    assert hasta(lambda: ra.veh == modelo and ra.dist(*pb.pos()) < 7 and getattr(ra, "vid", None), a, b)
    return a, b, pa, pb, ra, rb, v


def _textos(robot):
    return [o.texto() if callable(o.texto) else o.texto for o in robot.app.pila[-1].opciones]


def _elige(robot, trozo):
    m = robot.app.pila[-1]
    assert isinstance(m, Menu)
    m.i = next(k for k, t in enumerate(_textos(robot)) if trozo in t)
    robot.tecla(pygame.K_RETURN)


def test_elegir_asiento_con_el_teclado_cambiarse_y_oir_desde_el(dos, banco):
    a, b, pa, pb, ra, rb, v = _ana_con_coche(dos, banco)
    assert pb.cfg["asiento_en_linea"] == "preguntar"
    b.tecla(pygame.K_f)
    assert _textos(b)[:5] == ["Conductor: ocupado por Ana", "Copiloto: libre", "Detrás, a la izquierda: libre", "Detrás, en el centro: libre", "Detrás, a la derecha: libre"]
    assert b.app.pila[-1].i == 1 and "Asientos de" in b.dicho() and pb.pasajero is None
    _elige(b, "Conductor")
    assert "Ese asiento lo ocupa Ana." in b.dicho() and isinstance(b.app.pila[-1], Menu)
    _elige(b, "Detrás, a la izquierda")
    assert hasta(lambda: pb.pasajero == pa.red.id, a, b) and b.app.pila[-1] is pb
    assert "Subes de pasajero con Ana: detrás, a la izquierda." in b.dicho()
    assert hasta(lambda: "Blas sube a tu vehículo: detrás, a la izquierda." in a.dicho(), a, b)
    A = pb.sis.asientos
    # la posición: detrás y a la izquierda del centro del vehículo, que mira al norte
    assert hasta(lambda: abs(pb.j.x - ra.x + 0.9) < 0.1 and abs(pb.j.y - ra.y + 1.0) < 0.1, a, b)
    # lo que se dice: Ana, al volante, va justo delante de él, y él detrás de ella
    pa.red.enviar({"t": "chat", "texto": "vamos", "canal": "todos"})
    assert hasta(lambda: "Ana dice, delante de ti: vamos" in b.dicho(), a, b)
    pb.red.enviar({"t": "chat", "texto": "voy", "canal": "todos"})
    assert hasta(lambda: "Blas dice, detrás de ti: voy" in a.dicho(), a, b)
    # el motor y el aviso del mensaje salen de su sitio
    puestos, sonidos = [], []

    class Canal:
        def mover(self, x, y):
            puestos.append((round(x - ra.x, 1), round(y - ra.y, 1)))

        def volumen(self, n):
            puestos.append(round(n, 2))
    A.motor(ra, Canal())
    assert puestos == [(0.0, 2.0), 0.3]                              # delante, y más apagado desde detrás
    son, pb.son = pb.son, lambda *l, **k: sonidos.append((l, k))
    try:
        A.son_chat(pa.red.id)
        A.son_chat(None)
    finally:
        pb.son = son
    (x, y) = sonidos[0][1]["xy"]
    assert abs(x - pb.j.x) < 0.1 and abs(y - pb.j.y - 1.4) < 0.1 and "xy" not in sonidos[1][1]
    # Mayúsculas F: la misma lista, para cambiarse
    b.tecla(pygame.K_f, pygame.KMOD_SHIFT)
    assert "Detrás, a la izquierda: ocupado por ti" in _textos(b)
    _elige(b, "Copiloto")
    assert hasta(lambda: A.s == "delante_der", a, b) and "Te cambias de sitio: copiloto." in b.dicho()
    assert hasta(lambda: "Blas se cambia de sitio: copiloto." in a.dicho(), a, b)
    puestos.clear()
    A.motor(ra, Canal())
    assert puestos[1] == 0.45 and A.desde(pa.red.id) == ", a tu izquierda" and pa.sis.asientos.desde(pb.red.id) == ", a tu derecha"
    # en marcha, no: se dice quién va y por qué
    ra.vel = 12.0
    A.menu_cambiar()
    assert b.app.pila[-1] is pb and "Van: Ana, conductor; tú, copiloto." in b.dicho() and "tiene que estar parado" in b.dicho()
    # se baja con la F por su lado, y el sitio queda libre
    b.tecla(pygame.K_f)
    assert pb.pasajero is None and hasta(lambda: "Blas se baja de tu vehículo." in a.dicho() and banco.srv.jugadores[pb.red.id].asiento is None, a, b)


def test_las_otras_opciones_suben_sin_preguntar(dos, banco):
    a, b, pa, pb, ra, rb, v = _ana_con_coche(dos, banco)
    for modo, asiento in (("primero", "delante_der"), ("detras", "detras_der"), ("delante", "delante_der")):
        pb.cfg["asiento_en_linea"] = modo
        pb.j.x, pb.j.y = ra.x + 3, ra.y
        assert hasta(lambda: banco.srv.jugadores[pb.red.id].asiento is None and rb.dist(ra.x, ra.y) < 7, a, b)
        b.tecla(pygame.K_f)
        assert b.app.pila[-1] is pb and hasta(lambda: pb.pasajero == pa.red.id, a, b) and pb.sis.asientos.s == asiento, modo
        b.tecla(pygame.K_f)
        assert pb.pasajero is None


def test_dejar_el_volante_y_que_conduzca_otra_persona(dos, banco):
    a, b, pa, pb, ra, rb, v = _ana_con_coche(dos, banco)
    pb.cfg["asiento_en_linea"] = "primero"
    b.tecla(pygame.K_f)
    assert hasta(lambda: pb.pasajero == pa.red.id and rb.asiento == "delante_der", a, b)
    vid = v.id_red
    # Ana, al volante, se pasa atrás: el vehículo queda parado, con Blas sentado
    a.tecla(pygame.K_j, pygame.KMOD_SHIFT)
    _elige(a, "Asientos: quién va dentro")
    assert _textos(a)[:2] == ["Conductor: ocupado por ti", "Copiloto: ocupado por Blas"]
    _elige(a, "Detrás, a la izquierda")
    assert hasta(lambda: pa.sis.asientos.s == "detras_izq" and pa.j.veh is None and pa.pasajero == asientos.SIN_CONDUCTOR, a, b)
    assert hasta(lambda: pb.pasajero == asientos.SIN_CONDUCTOR, a, b) and "Ana deja el volante" in b.dicho() and "Sigues dentro: copiloto." in b.dicho()
    # Blas coge el volante: se lo presta, no se lo quita
    b.tecla(pygame.K_f, pygame.KMOD_SHIFT)
    _elige(b, "Conductor: libre")
    assert hasta(lambda: pb.j.veh is not None and pb.pasajero is None and pa.pasajero == pb.red.id, a, b)
    assert hasta(lambda: "Ahora conduce Blas." in a.dicho() and getattr(pb.j.veh, "alquilado", False), a, b) and "robo" not in b.dicho()
    sv = banco.srv.vehiculos[vid]
    assert sv["por"] == pb.red.id and sv["dueno"] == banco.srv.jugadores[pa.red.id].cuenta
    assert "veh" not in pb.sis.asientos.sin_prestado(pb.a_dict())
    # conduce, y Ana va con él
    pb.j.veh.x += 30
    assert hasta(lambda: abs(pa.j.x - pb.j.veh.x + 0.9) < 1.0, a, b)
    # se baja: el vehículo vuelve a ser de ella
    b.tecla(pygame.K_f)
    assert hasta(lambda: pb.j.veh is None and pa.pasajero == asientos.SIN_CONDUCTOR and vid in pa.sv["mios"] and vid not in pb.sv["mios"], a, b)
    a.tecla(pygame.K_f, pygame.KMOD_SHIFT)
    _elige(a, "Conductor: libre")
    assert hasta(lambda: pa.j.veh is not None and pa.j.veh.id_red == vid and not getattr(pa.j.veh, "alquilado", False), a, b)


def test_sentarse_en_uno_aparcado_de_otra_persona(dos, banco):
    a, b, pa, pb, ra, rb, v = _ana_con_coche(dos, banco)
    vid = v.id_red
    pa.salir_vehiculo(forzado=True)
    pa.j.x, pa.j.y = v.x - 60, v.y
    assert hasta(lambda: pb._sv_copia(vid) is not None and not ra.veh and ra.dist(v.x, v.y) > 30, a, b)
    pb.j.x, pb.j.y = v.x + 2.5, v.y
    assert hasta(lambda: abs(banco.srv.jugadores[pb.red.id].x - v.x) < 4, a, b)
    b.tecla(pygame.K_f)
    assert _textos(b)[:2] == ["Conductor: libre", "Copiloto: libre"]
    _elige(b, "Copiloto")
    assert hasta(lambda: pb.pasajero == asientos.SIN_CONDUCTOR, a, b) and "sin nadie al volante: copiloto." in b.dicho()
    b.tecla(pygame.K_f)
    assert pb.pasajero is None and hasta(lambda: banco.srv.jugadores[pb.red.id].asiento is None, a, b)


def test_un_juego_nuevo_en_un_servidor_anterior(dos, banco, monkeypatch):
    """Un servidor de la 1.8.10 no dice que sabe de asientos ni los entiende: se sube de pasajero como siempre."""
    monkeypatch.setattr(nucleo, "FUNCIONES", tuple(f for f in nucleo.FUNCIONES if f != "asientos"))
    for m in ("_m_asiento_subir", "_m_asiento_bajar", "_m_asiento_gente"):
        monkeypatch.delattr(Asientos, m)
    a, b, pa, pb, ra, rb, v = _ana_con_coche(dos, banco)
    assert not pb.sis.asientos.sabe() and pb.sis.asientos.opciones() == []
    b.tecla(pygame.K_f)
    assert pb.pasajero == pa.red.id and b.app.pila[-1] is pb and "Subes de pasajero con Ana." in b.dicho()
    assert hasta(lambda: "Blas sube a tu vehículo" in a.dicho(), a, b)
    b.tecla(pygame.K_f, pygame.KMOD_SHIFT)
    assert pb.pasajero == pa.red.id and "versión anterior" in b.dicho()
    b.tecla(pygame.K_f)
    assert pb.pasajero is None and hasta(lambda: "Blas se baja de tu vehículo." in a.dicho(), a, b)


def test_los_mios_ocupan_sitio_y_se_dicen(dos, banco):
    a, b, pa, pb, ra, rb, v = _ana_con_coche(dos, banco)
    pa.acompanante = {"nombre": "Lola", "id": "lola"}
    A = pa.sis.asientos
    assert A._gente_ahora(v) == {"delante_der": "Lola"}
    assert len(A._gente_ahora(pa.crear_vehiculo("moto", 0, 0, 0, "aparcado"))) == 0      # en una moto, el sitio es para el jugador
    pa.acompanante = None
    de_serie = A._gente_ahora
    A._gente_ahora = lambda v: {"delante_der": "Lola"}
    try:
        assert hasta(lambda: ra.gente == {"delante_der": "Lola"}, a, b)
        b.tecla(pygame.K_f)
        assert "Copiloto: ocupado por Lola" in _textos(b) and b.app.pila[-1].i == 2
    finally:
        A._gente_ahora = de_serie


# ====================================================================== la opción
def test_la_opcion_y_sus_valores():
    assert POR_DEFECTO["asiento_en_linea"] == "preguntar" and OPCIONES["asiento_en_linea"] == list(asientos.MODOS)
