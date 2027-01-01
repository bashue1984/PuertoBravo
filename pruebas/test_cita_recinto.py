"""Citas desde el móvil al recorrer un edificio con o sin plano."""
import math

import pygame
import pytest

from juego import combate_interiores as CI, menus_juego, nucleo_estado as NE
from juego.menus import Menu
from pruebas.test_181_justicia_carcel import _elegir
from pruebas.test_cita_nucleo import _pasajera
from pruebas.test_nucleo_leal import partida


def _pedir(robot):
    robot.tecla(pygame.K_m)
    _elegir(robot, "Núcleo leal")
    _elegir(robot, "Vera")
    _elegir(robot, "Pedir una cita en persona")


@pytest.mark.parametrize("lugar, entrada", [
    ("casa_padres", "Combatir dentro del edificio"),
    ("tienda_paco", "Paseo libre dentro del edificio"),
])
def test_repetir_cita_desde_movil_y_hablar_con_la_misma_persona(robot, lugar, entrada):
    p = partida(robot)
    l = p.lugares[lugar]
    if p.mundo.id != l.mapa:
        p.cambiar_mapa(l.mapa, l.x, l.y)
    p.j.x, p.j.y = l.x, l.y
    p.reloj = 12 * 60
    m = _pasajera(p)
    calle = p.mundo, p.pos()
    menus_juego.lugar(p, l)
    _elegir(robot, entrada)
    s = p.app.pila[-1]
    assert isinstance(s, CI.Escena) and s.l is l
    primera = None
    for vuelta in range(2):
        _pedir(robot)
        assert p.app.pila[-1] is s, (robot.dicho()[-150:], [type(x).__name__ for x in p.app.pila],
                                    s._contexto is not None)
        robot.frames(60, dt=.05)
        with s.contexto():
            q, = [a for a in p.personas if NE.ficha(p, a) is m]
            assert q.ciclo_vida is m["vida"] and q.necesidades_id == m["necesidades_id"]
            assert math.dist(p.pos(), (q.x, q.y)) < 2 and p.persona_para_hablar() is q
        if vuelta:
            assert q is primera
        else:
            primera = q
        robot.tecla(pygame.K_j)
        assert isinstance(p.app.pila[-1], Menu) and "Vera" in p.app.pila[-1].titulo
        robot.tecla(pygame.K_ESCAPE)
        assert p.app.pila[-1] is s
    robot.tecla(pygame.K_RETURN if s.plano else pygame.K_ESCAPE)
    assert p._combate_interior is None and s not in p.app.pila
    assert (p.mundo, p.pos()) == calle
    assert [a for a in p.personas if NE.ficha(p, a) is m] == [primera]
    for _ in range(3):
        if p.app.pila[-1] is p:
            break
        robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1] is p
    _pedir(robot)
    assert p.app.pila[-1] is p and p.persona_para_hablar() is primera
    assert [a for a in p.personas if NE.ficha(p, a) is m] == [primera]
