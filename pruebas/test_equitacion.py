"""Monturas y carruajes de uso local. Teclado, cuidados y recuperación de la partida."""
import json

import pygame
import pytest

from juego import combustible, equitacion as EQ, menus_lugar
from pruebas.test_comunidades import elegir, fila
from pruebas.test_historica import partida


def cuadra(robot):
    p = partida(robot)
    p.cfg["epoca_caballos"] = True
    p.cfg["interiores_transporte"] = True
    p.cfg["motor_al_subir"] = False
    p.cfg["pacifismo"] = True
    l = p.lugares["hipodromo"]
    p.j.x, p.j.y = l.x, l.y
    return p, l


def abrir(p):
    entrada, = EQ.opciones(p)
    entrada.accion()
    return p.app.pila[-1]


def llamar(robot, p, nombre):
    abrir(p)
    elegir(robot, "Llamar. " + nombre)
    assert p.app.pila[-1] is p and not p.j.veh
    robot.tecla(pygame.K_f)


@pytest.mark.parametrize("tipo,nombre", [("caballo", "Caballo"), ("camello", "Camello"),
                                         ("carruaje", "Carruaje"), ("diligencia", "Diligencia")])
def test_montar_con_f_avanzar_y_bajar_sin_combustible(robot, tipo, nombre):
    p, l = cuadra(robot)
    llamar(robot, p, nombre)
    if tipo in ("carruaje", "diligencia"):
        elegir(robot, "Conducir")
    v = p.j.veh
    assert EQ.tipo(v) == tipo and not p.gasta(v) and combustible.deposito(v.modelo) == 0
    assert not p._con_averias(v) and not p.j.stats["vehiculos_robados"]
    assert not v.motor_apagado and not v.cerrado and not v.robado
    xy = p.pos()
    robot.frames(10, mantener=[pygame.K_UP])
    assert p.pos() != xy and v.vel > 0
    robot.p.cfg["menu_bajar_vehiculo"] = False  # salida directa, sin la pregunta del inventario
    robot.tecla(pygame.K_f)
    assert not p.j.veh and not v.muerto


def test_caballo_propio_come_y_bebe_en_el_hipodromo_y_vuelve_en_la_partida(robot):
    p, l = cuadra(robot)
    for _ in range(3):
        p.sis.deportes.clase_caballo()
    p.sis.deportes.comprar_caballo("Lucero")
    menus_lugar.lugar(p, l)
    elegir(robot, "Caballos, camellos y carruajes")
    elegir(robot, "Llamar. Caballo")
    robot.tecla(pygame.K_f)
    v = p.j.veh
    assert v.nombre == "Lucero"
    maxima = p.velocidad_maxima(v)
    EQ.recorrer(p, v, 20000)
    assert 0 < p.velocidad_maxima(v) < maxima
    abrir(p)
    viejo = fila(p, "Dar pienso").accion
    elegir(robot, "Dar pienso")
    elegir(robot, "Dar agua")
    robot.tecla(pygame.K_ESCAPE)
    assert p.velocidad_maxima(v) == maxima and p.j.deportes.caballo["carino"] > 50
    EQ.recorrer(p, v, 350)
    resumen = EQ.resumen(p, v)
    viejo()
    assert EQ.resumen(p, v) == resumen
    robot.app.empezar_partida(json.loads(json.dumps(p.a_dict(), allow_nan=False)))
    q = robot.p
    assert EQ.tipo(q.j.veh) == "caballo" and EQ.resumen(q, q.j.veh) == resumen
    assert q.j.veh.nombre == "Lucero"
    q.app.pila[:] = [q]
    q.cfg["menu_bajar_vehiculo"] = True
    robot.tecla(pygame.K_f)
    assert "inventario" in q.app.pila[-1].titulo.lower()
    elegir(robot, "No")
    assert not q.j.veh
    llamar(robot, q, "Caballo")
    assert EQ.tipo(q.j.veh) == "caballo" and len([u for u in q.vehiculos if EQ.tipo(u)]) == 1


def test_cuidar_al_animal_no_alimenta_al_jinete(robot):
    p, _ = cuadra(robot)
    p.cfg["vida_realista"] = True
    llamar(robot, p, "Camello")
    v = p.j.veh
    EQ.recorrer(p, v, 13000)
    p.j.hambre, p.j.sed = 80., 75.
    EQ.cuidar(p, v, "pienso")
    EQ.cuidar(p, v, "agua")
    assert p.j.deportes.cuadra["eq_camello"] == {"agua": 100., "pienso": 100.}
    assert (p.j.hambre, p.j.sed) == (80., 75.)


def test_abrevaderos_gps_y_cuadra_local(robot):
    p, l = cuadra(robot)
    abrir(p)
    elegir(robot, "Abrevaderos")
    elegir(robot, l.nombre)
    assert p.gps and p.gps.get("nombre") == l.nombre
    p.cfg["epoca_caballos"] = False
    assert not EQ.opciones(p)
    p.cfg["epoca_caballos"] = True
    p.en_servidor = True
    try:
        assert not EQ.opciones(p)
    finally:
        p.en_servidor = False
