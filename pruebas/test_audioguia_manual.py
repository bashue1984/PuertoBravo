"""La audioguía deja escuchar una pieza completa antes de confirmar su lectura."""
import pygame
import pytest

from juego import museos as MU
from juego.menus import Menu
from pruebas.test_181_museos_cementerio import _partida, _ir, _entrar, _elegir, _hasta_elegir


def _visitar(robot, continuas=True, sitio="museo"):
    p = _partida(robot, voces_seguidas=continuas)
    p.j.dinero = 100
    _entrar(robot, p, _ir(robot, p, sitio))
    _elegir(robot, "Visitar con la audioguía")
    visita = robot.app.pila[-1]
    salas = _hasta_elegir(robot)
    assert isinstance(salas, Menu) and robot.app.pila[-2] is visita
    return p, visita, salas


@pytest.mark.parametrize("continuas", (True, False))
@pytest.mark.parametrize("tecla", (pygame.K_RETURN, pygame.K_PAGEDOWN))
def test_espera_relectura_y_una_sola_confirmacion(robot, continuas, tecla):
    p, c, sala = _visitar(robot, continuas)
    x = MU.pieza("canto_ballena")
    sala.i = next(i for i, o in enumerate(sala.opciones) if o.texto == x["nombre"])
    robot.tecla(tecla)
    assert robot.app.pila[-1] is c and x["texto"] in robot.dicho()
    c.actualizar(600.)
    assert robot.app.pila[-1] is c and x["id"] not in p.mus()["oidas"]
    robot.tecla(pygame.K_F1)
    assert "Av Pág" in robot.dicho()
    for k in (pygame.K_PAGEDOWN, pygame.K_n):
        n = robot.dicho().count(x["texto"])
        robot.tecla(k)
        assert robot.dicho().count(x["texto"]) == n + 1
        assert x["id"] not in p.mus()["oidas"]
    robot.tecla(pygame.K_KP_ENTER)
    assert p.mus()["oidas"] == [x["id"]] and p.j.stats["piezas_oidas"] == 1
    siguiente = _hasta_elegir(robot)
    assert isinstance(siguiente, Menu) and siguiente.titulo == sala.titulo
    assert x["nombre"] not in [o.texto for o in siguiente.opciones]


def test_escape_sin_leer_en_la_ciencia(robot):
    p, c, sala = _visitar(robot, sitio="sl_museo")
    x = p.mus_piezas("cie_pendulo")[0]
    _elegir(robot, x["nombre"])
    assert x["texto"] in robot.dicho()
    robot.tecla(pygame.K_ESCAPE)
    assert c.acabado and c not in robot.app.pila
    assert not p.mus()["oidas"] and not p.j.stats.get("visitas_museo")


def test_una_pista_no_se_entrega_por_repetir_ni_por_cancelar(robot):
    p, c, sala = _visitar(robot)
    for _ in range(2):
        _elegir(robot, "Pasar a la sala siguiente")
        _hasta_elegir(robot)
    x = MU.pieza("bitacora_tuerto")
    _elegir(robot, x["nombre"])
    robot.tecla(pygame.K_PAGEDOWN)
    assert not p.mus()["pistas"] and not p.mus()["oidas"]
    robot.tecla(pygame.K_RETURN)
    assert p.mus()["pistas"] == [x["id"]] == p.mus()["oidas"]
    assert "puede ser una pista del tesoro del Tuerto" in robot.dicho()
    c.actualizar(1.)
    assert robot.app.pila[-1] is c
    _hasta_elegir(robot)
    _elegir(robot, MU.pieza("carta_tuerto")["nombre"])
    robot.tecla(pygame.K_ESCAPE)
    assert p.mus()["pistas"] == [x["id"]] == p.mus()["oidas"]
