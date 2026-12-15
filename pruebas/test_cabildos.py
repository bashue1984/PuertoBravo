"""Peticiones voluntarias por localidad y época, sin mezclar decisiones ni alcaldías."""
import json

import pytest

from juego import cabildos as C, menus_movil, reloj_epocas as RE, portatil
from pruebas.test_agenda_municipal import elegir
from pruebas.test_historica import ir, pasado
from pruebas.test_reloj_epocas import base


def ciudad(robot):
    return base(robot, politica_municipal="efectos", periodico_manana=True)


def hacer(p, opcion):
    t = C.resolver(p, C.ficha(p), opcion)
    assert t, opcion
    return t


def test_movil_portatil_cronica_enter_y_callbacks(robot):
    p = ciudad(robot)
    menus_movil.movil(p)
    app = next(o for o in p.app.pila[-1].opciones if o.texto.startswith("Comunidades, creencias"))
    assert portatil.id_app(app) == "comunidades_y_politica"
    elegir(robot, "Comunidades, creencias")
    elegir(robot, "Asamblea y crónica")
    viejo = elegir(robot, "Abrir asamblea")
    elegir(robot, "Escuchar a Frente")
    elegir(robot, "Escuchar a Techo")
    elegir(robot, "Ayudar sin")
    mediar = elegir(robot, "Mediar y")
    d = C.consultar(p)
    assert d["paz"] == 1 and d["resultado"] == "paz" and len(d["cronica"]) == 5
    viejo()
    mediar()
    assert not C.resolver(p, C.ficha(p), "abrir")
    assert len(d["cronica"]) == 5 and len(p.pe_registro(p.dia, "asunto_municipal")) == 5
    assert p.poc()["noticias"][-1]["texto"] == d["cronica"][-1]
    robot.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    q = robot.app.partida
    C.actualizar(q)
    assert C.consultar(q) == d
    assert not C.resolver(q, C.ficha(p), "abrir")


def test_guerra_por_tiempo_activo_tregua_y_votacion(robot):
    p = ciudad(robot)
    hacer(p, "abrir")
    hacer(p, "a")
    previo = C.ficha(p)
    RE.avanzar(p, 1440)
    assert not C.resolver(p, previo, "voto_a")
    assert C.consultar(p)["guerras"] == 1
    assert not C.resolver(p, C.ficha(p), "voto_a")
    hacer(p, "ayuda")
    hacer(p, "tregua")
    RE.avanzar(p, 2880)
    assert "Gana" in hacer(p, "voto_a")
    assert C.consultar(p)["resultado"] == "a"
    assert not C.resolver(p, C.ficha(p), "voto_a")


def test_1929_tiene_peticiones_y_deja_una_red_sin_gastar_dias_del_presente(robot):
    p = ciudad(robot)
    hacer(p, "abrir")
    sello = C.ficha(p)
    pasado(p)
    assert not C.consultar(p) and not C.resolver(p, sello, "a")
    assert "sanatorio" in hacer(p, "abrir")
    for a in ("a", "b", "ayuda", "paz"):
        hacer(p, a)
    assert "juez" in C.consultar(p)["cronica"][-1]
    for tema in ("curandera", "Inquisición"):
        RE.avanzar(p, 1440)
        assert tema in hacer(p, "abrir")
        hacer(p, "salir")
    ir(p, "casa_abuela")
    assert C.consultar(p)["activa"] and not C.consultar(p)["guerra"]
    for a in ("a", "b", "paz"):
        hacer(p, a)
    assert not C.consultar(p)["ayuda"] and C.consultar(p)["paz"] == 1
    assert all("sanatorio" not in t for t in C.consultar(p)["cronica"])


@pytest.mark.parametrize("modo", ["no", "noticias", "transicion", "servidor"])
def test_no_resuelve_sin_permiso(robot, modo):
    p = ciudad(robot)
    hacer(p, "abrir")
    sello = C.ficha(p)
    if modo == "transicion":
        p.transicion = True
    elif modo == "servidor":
        p.en_servidor = True
    else:
        p.cfg["politica_municipal"] = modo
    try:
        assert not C.resolver(p, sello, "a")
        assert not C.consultar(p)["escuchados"]
    finally:
        p.transicion = None
        p.en_servidor = False


def test_vencimiento_unico_y_turnos_independientes(robot):
    p = ciudad(robot)
    hacer(p, "abrir")
    RE.avanzar(p, 4320)
    for _ in range(3):
        C.actualizar(p)
    d = C.consultar(p)
    assert len(d["cronica"]) == 2 and d["resultado"] == "aplazada"
    assert not C.resolver(p, C.ficha(p), "abrir")
    RE.avanzar(p, 1440)
    assert "procesión" in hacer(p, "abrir")
    hacer(p, "b")
    assert "feria" in hacer(p, "voto_b")
