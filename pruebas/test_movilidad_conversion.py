"""Flight conversion must not surface a real submerged vehicle or its saved copy."""
import copy
import json

import pygame
import pytest

from juego import agua_libre as A
from pruebas.test_182_trucos import _partida, _poner
from pruebas.test_agua_libre import _puerto, _vehiculo


def _sumergido(robot, modelo, real):
    p = _partida(robot, vuelo_real=real, piloto_gps=False, sin_policia=True)
    robot.app.vuelo_en_pruebas = True
    _poner(p, "navegar_con_cualquiera", "sumergir_vehiculos")
    l = _puerto(p)
    v = _vehiculo(p, l, modelo)
    assert A.zarpar(p, l, v)
    robot.tecla(pygame.K_x)
    assert A.en_agua(p, v) and A.profundidad(v) == 5 and v.alt == -5
    v._rv_id = "submerged-flight-conversion"
    return p, v


@pytest.mark.parametrize("real", [True, False])
@pytest.mark.parametrize("modelo", ["sedan", "lancha"])
def test_activar_y_quitar_vuelo_sumergido_no_cambia_profundidad_ni_objeto(robot, real, modelo):
    p, v = _sumergido(robot, modelo, real)
    original = v.modelo
    original_datos = copy.deepcopy(original)
    punto = p.pos()
    _poner(p, "volar_con_cualquiera")
    robot.frames(1)  # el interruptor se sincroniza al avanzar la partida nativa
    assert p.j.veh is v and p.tr_volador is v and v.modelo is not original
    assert v.alt == -5 and A.profundidad(v) == 5 and p.vuelo_alt() == -5
    assert A.en_agua(p, v) and not p.en_el_aire() and p.pos() == punto
    robot.frames(2)
    assert v.alt == -5 and A.profundidad(v) == 5 and p.pos() == punto
    p.truco_alternar("volar_con_cualquiera")
    assert p.tr_volador is None and p.j.veh is v and v.modelo is original
    assert v.alt == -5 and A.profundidad(v) == 5 and p.vuelo_alt() == -5
    assert p.pos() == punto and original == original_datos
    robot.frames(2)
    assert v.alt == -5 and A.profundidad(v) == 5 and not p.en_el_aire()


@pytest.mark.parametrize("real", [True, False])
@pytest.mark.parametrize("modelo", ["sedan", "lancha"])
def test_recarga_sumergido_con_vuelo_y_navegacion_activos_hasta_despegar_con_d(robot, real, modelo):
    p, v = _sumergido(robot, modelo, real)
    _poner(p, "volar_con_cualquiera")
    p.aire, p.aguante = 61., 73.
    punto = p.pos()
    datos = json.loads(json.dumps(p.a_dict()))
    assert datos["veh"]["agua_libre"]["profundidad"] == 5
    robot.app.empezar_partida(datos)
    p, nuevo = robot.p, robot.p.j.veh
    assert nuevo is not None and nuevo is not v and nuevo._rv_id == "submerged-flight-conversion"
    assert p.aire == 61 and p.aguante == 73
    assert p.truco("navegar_con_cualquiera") and p.truco("volar_con_cualquiera")
    assert nuevo.alt == -5 and A.profundidad(nuevo) == 5 and p.pos() == punto
    robot.frames(2)  # recreates the flight-capable copy from the saved original model
    assert p.tr_volador is nuevo and nuevo.modelo.get("vuela")
    assert nuevo.alt == -5 and A.profundidad(nuevo) == 5 and p.vuelo_alt() == -5
    assert not p.en_el_aire() and p.pos() == punto and 0 < p.aire < 61
    assert not p.modelos[modelo].get("vuela")
    robot.tecla(pygame.K_d)
    robot.frames(1)
    assert A.profundidad(nuevo) == 0 and nuevo.alt > 0 and not A.en_agua(p, nuevo)
