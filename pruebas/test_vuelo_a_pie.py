"""Ascenso y descenso sin vehículo ni mochila, con las teclas físicas del juego."""
import pygame
import pytest

from juego import movilidad_personal as MP
from pruebas.test_182_trucos import _partida, _poner
from pruebas.test_movilidad_personal import _jetpack, _elevar


def test_vuelo_a_pie_pulsaciones_y_teclas_mantenidas(robot):
    p = _partida(robot)
    _poner(p, MP.CHEAT)
    assert not p.j.veh and not p.j.objetos.get("jetpack")
    robot.tecla(pygame.K_d, mod=pygame.KMOD_LSHIFT)
    assert MP.activo(p)
    robot.frames(48, dt=.05)
    assert MP.altura(p) == MP.CLEARANCE
    robot.tecla(pygame.K_d)
    assert MP.altura(p) == MP.CLEARANCE + 1
    robot.tecla(pygame.K_d, mod=pygame.KMOD_RSHIFT)
    assert MP.altura(p) == MP.CLEARANCE + 2
    robot.tecla(pygame.K_a)
    assert MP.altura(p) == MP.CLEARANCE + 1
    robot.tecla(pygame.K_a, mod=pygame.KMOD_LSHIFT)
    assert MP.altura(p) == MP.CLEARANCE
    robot.frames(10, mantener=(pygame.K_d,), dt=.05)
    assert MP.altura(p) > MP.CLEARANCE
    robot.frames(25, mantener=(pygame.K_a,), dt=.05)
    assert MP.altura(p) == MP.CLEARANCE
    robot.tecla(pygame.K_a)
    assert MP.guardar(p)["fase"] == "aterrizando"
    robot.frames(70, dt=.05)
    assert not MP.activo(p)


def test_w_sin_mochila_desde_tierra_y_en_vuelo(robot):
    p = _partida(robot)
    robot.tecla(pygame.K_w)
    assert not MP.activo(p)
    _poner(p, MP.CHEAT)
    robot.tecla(pygame.K_w)
    assert MP.altura(p) == 300
    robot.tecla(pygame.K_a)
    assert MP.altura(p) < 300
    robot.tecla(pygame.K_w)
    assert MP.altura(p) == 300


def test_altura_maxima_y_caida_sin_modificar_la_preferencia(robot):
    p = _partida(robot)
    _poner(p, MP.CHEAT)
    modo = p.cfg["vuelo_descenso"]
    p.j.paracaidas = 1
    robot.tecla(pygame.K_w, mod=pygame.KMOD_RSHIFT)
    assert MP.altura(p) == MP.MAX_ALT
    robot.tecla(pygame.K_a)
    assert MP.altura(p) < MP.MAX_ALT
    robot.tecla(pygame.K_w, mod=pygame.KMOD_LSHIFT)
    assert MP.altura(p) == MP.MAX_ALT
    robot.tecla(pygame.K_s, mod=pygame.KMOD_LSHIFT)
    robot.frames(5)
    assert MP.guardar(p)["fase"] == MP.FREEFALL and MP.altura(p) < MP.MAX_ALT
    robot.tecla(pygame.K_s, mod=pygame.KMOD_RSHIFT)
    assert p.j.paracaidas == 1 and p.cfg["vuelo_descenso"] == modo
    robot.tecla(pygame.K_s)
    assert p.j.paracaidas == 0 and p.caida and not MP.activo(p)


@pytest.mark.parametrize("motivo", ["sin_truco", "servidor", "interior", "vehiculo"])
def test_no_hay_despegue_sin_permiso(robot, motivo):
    p = _partida(robot)
    if motivo != "sin_truco":
        _poner(p, MP.CHEAT)
    if motivo == "servidor":
        p.en_servidor = True
    elif motivo == "interior":
        p.interior = True
    elif motivo == "vehiculo":
        p.j.veh = p.crear_vehiculo("sedan", *p.pos(), 0, "aparcado")
    for k in (pygame.K_w, pygame.K_d):
        evento = pygame.event.Event(pygame.KEYDOWN, key=k, mod=pygame.KMOD_LSHIFT, nueva_pulsacion=True)
        assert not MP.tecla(p, evento)
        assert not MP.activo(p)


def test_mirada_en_tierra_y_mochila_sin_cambio(robot, monkeypatch):
    p = _jetpack(robot)
    _poner(p, MP.CHEAT)
    miradas = []
    monkeypatch.setattr(p, "mirar", miradas.append)
    for k in (pygame.K_w, pygame.K_a, pygame.K_s, pygame.K_d):
        robot.tecla(k)
    assert len(miradas) == 4 and not MP.activo(p)
    _elevar(robot)
    robot.tecla(pygame.K_w, mod=pygame.KMOD_LSHIFT)
    assert MP.altura(p) == MP.CLEARANCE and MP.guardar(p)["modo"] == "jetpack"
