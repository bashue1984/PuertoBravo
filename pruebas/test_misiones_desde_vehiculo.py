"""Llegar a pie, junto al bordillo o con el acceso a edificios desde un vehículo."""
from types import SimpleNamespace

import pygame
import pytest

from juego import misiones_captura as C
from pruebas.test_182_trucos import _poner
from pruebas.test_cheats_misiones_captura import _inicio, _f, _puerta


@pytest.mark.parametrize("distancia", [30, 40, 45])
def test_entrega_desde_coche_parado_sin_bajarse_antes(robot, monkeypatch, distancia):
    p, ms, v, _ = _inicio(robot)
    _f(robot, p, v)
    l = _puerta(p, v)
    monkeypatch.setattr(p, "_punto_ruta", lambda sitio: (sitio.x, sitio.y))
    v.x += distancia
    assert not C.interactuar(p)
    _poner(p, "edificios_desde_vehiculo")
    v.vel = 7.
    assert not C.interactuar(p)
    v.vel = 0.
    assert p.j.veh is v and C.estado(p)["fase"] == "devolver"
    robot.tecla(pygame.K_RETURN)
    assert v._captura_entregado == l.id and p.j.veh is None
    assert not C.interactuar(p)


def test_distancia_no_suma_el_margen_a_la_calzada_ni_cruza_mapas(robot, monkeypatch):
    p, ms, v, _ = _inicio(robot)
    _f(robot, p, v)
    l = _puerta(p, v)
    _poner(p, "edificios_desde_vehiculo")
    monkeypatch.setattr(p, "_punto_ruta", lambda sitio: (sitio.x + 80, sitio.y))
    assert p._cerca_lugar(l, l.x + 81, l.y, 12)
    assert not p._cerca_lugar(l, l.x + 46, l.y, 12)
    otro = SimpleNamespace(x=l.x, y=l.y, mapa="otro_mapa")
    assert not p._cerca_lugar(otro, l.x, l.y, 12)
    p.salir_vehiculo(forzado=True)
    assert not p._cerca_lugar(l, l.x + 40, l.y, 12)
