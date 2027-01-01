"""Atajos del reloj en minijuegos, viajes y primeros controles del móvil."""
import pygame
import pytest

from juego import duelos, pantallas, menus_trucos, modo_banda, trucos_tiempo
from pruebas.test_182_trucos import _partida, _poner, _elegir


def test_retroceso_congela_ventana_no_mandos(robot):
    p = _partida(robot)
    _poner(p, "velocidad_mundo")
    p.tru()["velocidad"] = 100
    d = duelos.PantallaDuelo(p, {"nombre": "Prueba"}, lambda *args: None)
    p.app.abrir(d)
    d.fase, d.lado, d.t = "defensa", "I", .25
    robot.tecla(pygame.K_BACKSPACE)
    assert isinstance(p.app.pila[-1], trucos_tiempo.VelocidadMundo)
    robot.tecla(pygame.K_HOME)
    robot.tecla(pygame.K_ESCAPE)
    robot.frames(20, dt=.05)
    assert p.app.pila[-1] is d and d.t == .25
    robot.tecla(pygame.K_LEFT)
    assert d.fase == "ataque"
    robot.tecla(pygame.K_BACKSPACE)
    robot.tecla(pygame.K_RIGHT)
    robot.tecla(pygame.K_ESCAPE)
    anterior = d.t
    robot.frames(10, dt=.05)
    assert d.t == pytest.approx(anterior - .025)
    robot.tecla(pygame.K_BACKSPACE)
    robot.tecla(pygame.K_SPACE)
    robot.frames(1, dt=.05)
    assert d.t == pytest.approx(anterior - .075)


def test_retroceso_no_reinicia_la_diana(robot):
    p = _partida(robot)
    _poner(p, "velocidad_mundo")
    d = pantallas.TiroAlBlanco(p.app, p)
    p.app.abrir(d)
    d.t = .21
    robot.tecla(pygame.K_BACKSPACE)
    robot.tecla(pygame.K_HOME)
    robot.tecla(pygame.K_ESCAPE)
    robot.frames(5)
    assert d.t == .21


def test_billete_y_cubierta_comparten_escala(robot):
    p = _partida(robot, interiores_transporte=True)
    _poner(p, "velocidad_mundo")
    llegadas = []
    viaje = pantallas.Viaje(p.app, 5, lambda: llegadas.append(1), autobus=True)
    p.app.abrir(viaje)
    p.tru()["velocidad"] = 5
    robot.frames(2, dt=.05)
    assert viaje.t == pytest.approx(.005)
    robot.tecla(pygame.K_f)
    cubierta = p.app.pila[-1]
    assert cubierta.viaje is viaje
    robot.frames(2, dt=.05)
    assert viaje.t == pytest.approx(.010)
    viaje.t = 4.99
    p.tru()["velocidad"] = 0
    robot.frames(8, dt=.05)
    assert viaje.t == 4.99 and not llegadas and p.app.pila[-1] is cubierta
    p.tru()["velocidad"] = 100
    robot.frames(2, dt=.05)
    assert llegadas == [1]


def test_modo_banda_desde_trucos(robot):
    p = _partida(robot)
    menus_trucos.menu_principal(p)
    _elegir(robot, "Quién dirige los barrios")
    _elegir(robot, "Núcleo leal")
    assert modo_banda.nucleo(p)
    _elegir(robot, "Quién dirige los barrios")
    _elegir(robot, "Banda normal")
    assert not modo_banda.nucleo(p)
