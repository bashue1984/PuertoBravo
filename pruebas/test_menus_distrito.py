"""Una acera común conserva las tres entradas y las acciones propias de cada edificio."""
import math

import pygame
import pytest

from juego import distritos as D, entradas_justicia as EJ, estacionamiento as E
from pruebas.ayudas import elegir
from pruebas.test_182_trucos import _partida


def _calle(robot):
    p = _partida(robot, mundo_se_abre=False, horarios="apagado", vida_realista=False)
    p.cambiar_mapa("monteferro", 45, 367.5)
    p.personas = []
    p.objetos = []
    p.mision = p.trabajo = None
    p.gps = None
    return p


@pytest.mark.parametrize("entrada,destino", [(0, 1), (1, 2), (2, 0), (0, 2), (2, 1), (1, 0)])
def test_fila_compartida_y_escape(robot, entrada, destino):
    p = _calle(robot)
    a, b, c = EJ.puertas(p.mundo)
    puertas = [(a.x, a.y), (b.x, b.y), c]
    nombres = [a.nombre, b.nombre, "Depósito municipal de vehículos"]
    p.j.x, p.j.y = puertas[entrada]
    robot.tecla(pygame.K_RETURN)
    assert "Distrito" in p.app.pila[-1].titulo
    assert p.app.pila[-1].opciones[0].texto == "Entrar en " + nombres[entrada]
    robot.tecla(pygame.K_ESCAPE)
    assert p.pos() == puertas[entrada] and p.app.pila[-1] is p
    robot.tecla(pygame.K_RETURN)
    elegir(robot, "Ir a pie a " + nombres[destino])
    assert p.pos() == puertas[destino] and not p.jus_preso()
    assert p.app.pila[-1] is not p
    if destino == 2:
        assert E.en_deposito(p) and p.app.pila[-1].titulo == nombres[2]
    else:
        assert p.lugar_al_alcance().id == [a.id, b.id][destino]


def test_directorio_marca_deposito_sin_mover(robot):
    p = _calle(robot)
    p.j.x, p.j.y = 125, 100
    robot.tecla(pygame.K_l)
    elegir(robot, "Distritos")
    elegir(robot, "Distrito de Policía")
    elegir(robot, "Marcar Depósito municipal")
    assert p.pos() == (125, 100)
    assert p.app.pila[-1] is p and p.gps["dest"] == E.entrada(p)


def test_bajos_fondos_y_edificios_ordinarios(robot):
    p = _partida(robot)
    l = p.lugares["bar_gaviota"]
    p.j.x, p.j.y = l.x, l.y
    robot.tecla(pygame.K_RETURN, mod=pygame.KMOD_SHIFT)
    assert "Restaurantes y bares" in p.app.pila[-1].titulo
    robot.tecla(pygame.K_ESCAPE)
    robot.tecla(pygame.K_l)
    elegir(robot, "Distritos")
    elegir(robot, "Distrito de Bajos fondos")
    ops = [o.texto for o in p.app.pila[-1].opciones]
    assert any(l.tipo == "base_rival" and D.grupo(l) == "bajos_fondos" and any(l.nombre in o for o in ops)
               for l in p.mundo.lugares.values()), (ops, [l.nombre for l in p.mundo.lugares.values() if l.tipo == "base_rival"])
    assert any(l.tipo in {"exportacion", "contrabando", "taller_armas", "proveedor", "escondite"}
               and any(l.nombre in o for o in ops) for l in p.mundo.lugares.values())


def test_no_atraviesa_la_ciudad_ni_usa_menu_viejo(robot):
    p = _partida(robot)
    l = p.lugares["bar_gaviota"]
    p.j.x, p.j.y = l.x, l.y
    robot.tecla(pygame.K_RETURN, mod=pygame.KMOD_SHIFT)
    abrir = p.app.pila[-1].opciones[0].accion
    p.j.x += 150
    abrir()
    assert p.app.pila[-1].titulo.startswith("Distrito") and math.dist(p.pos(), (l.x, l.y)) == 150
    robot.tecla(pygame.K_ESCAPE)
    abrir()
    assert p.app.pila[-1] is p
