"""La salida opcional a La Gaviota no modifica la fuga ni la condena pendiente."""
import copy

import pygame
import pytest

from juego import combate_interiores, pantallas
from juego.menus import Menu
from pruebas.test_181_justicia_carcel import _elegir
from pruebas.test_prision_prologo import entrar
from pruebas.test_plano_prision import _adulto


def _escapar(robot, prologo=True):
    p, _ = entrar(robot) if prologo else _adulto(robot)
    p.jus_fuga_hecha()
    combate_interiores.antes_transicion(p)
    robot.frames(2, dt=0)
    assert not p.jus_preso() and p.jus()["fugado"]
    menu = p.app.pila[-1]
    assert isinstance(menu, Menu) and "Autobús a La Gaviota" in menu.titulo
    assert all(o.ayuda for o in menu.opciones)
    return p


@pytest.mark.parametrize("prologo", (True, False))
def test_escapar_ofrece_viaje_sin_perder_busqueda_ni_cobrar(robot, prologo):
    p = _escapar(robot, prologo)
    p.cfg["viajes_trayecto"] = prologo
    p.j.estrellas, p.j.puntos_busqueda = 3, 15
    antes = p.dia, p.reloj, p.j.dinero, copy.deepcopy(p.jus()["fugado"])
    _elegir(robot, "Subir al autobús")
    if prologo:
        viaje = p.app.pila[-1]
        assert isinstance(viaje, pantallas.Viaje) and viaje.autobus
        robot.tecla(pygame.K_RETURN)
    bar = p.lugares["bar_gaviota"]
    assert p.mundo.id == bar.mapa and p.pos() == (bar.x - 25, bar.y)
    assert (p.dia, p.reloj, p.j.dinero, p.jus()["fugado"]) == antes
    assert (p.j.estrellas, p.j.puntos_busqueda) == (3, 15)
    assert p.app.pila[-1] is p and not p.jus_preso()
    robot.tecla(pygame.K_m)
    assert not any(o.texto == "Autobús a La Gaviota" for o in p.app.pila[-1].opciones)


def test_rechazar_guardar_y_llamar_tres_anos_despues(robot):
    p = _escapar(robot)
    origen = p.mundo.id, p.pos()
    robot.tecla(pygame.K_ESCAPE)
    robot.frames(3)
    assert p.app.pila[-1] is p and (p.mundo.id, p.pos()) == origen
    p.dia += 1096
    p.app.empezar_partida(copy.deepcopy(p.a_dict()))
    p = robot.p
    robot.frames(2, dt=0)
    assert p.app.pila[-1] is p
    p.cfg["viajes_trayecto"] = False
    robot.tecla(pygame.K_m)
    _elegir(robot, "Autobús a La Gaviota")
    _elegir(robot, "Subir al autobús")
    assert p.app.pila[-1] is p and p.mundo.id == p.lugares["bar_gaviota"].mapa
    assert p.jus()["fugado"] and not p.jus_preso()


def test_fuga_anterior_y_confirmacion_caducada(robot):
    p = robot.nueva_partida()
    p.jus()["fugado"] = {"dias": 1000, "dia": p.dia}
    robot.tecla(pygame.K_m)
    _elegir(robot, "Autobús a La Gaviota")
    menu = p.app.pila[-1]
    antes = p.mundo.id, p.pos()
    p.jus()["fugado"] = None
    _elegir(robot, "Subir al autobús")
    assert (p.mundo.id, p.pos()) == antes and p.app.pila[-1] is menu
    robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1] is not menu
