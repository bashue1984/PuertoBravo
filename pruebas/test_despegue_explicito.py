"""Las flechas conducen por tierra o agua; D solicita el despegue real."""
import copy
import json

import pygame
import pytest

from juego import agua_libre
from pruebas.test_182_trucos import _poner
from pruebas.test_cheats_piloto import BARCOS
from pruebas.test_vuelo_libre import _hasta, _preparar


@pytest.mark.parametrize("real", [False, True])
@pytest.mark.parametrize("modelo", ("helicoptero", "avioneta", "sedan", "autobus", "camion", "moto", "bici") + BARCOS)
def test_arriba_acelera_en_tierra_sin_solicitar_despegue(robot, modelo, real):
    p, v = _preparar(robot, modelo, real=real, conduccion="libre")
    original = copy.deepcopy(p.modelos[modelo])
    xy = v.x, v.y
    robot.tecla(pygame.K_UP)
    robot.frames(20, mantener=(pygame.K_UP,), dt=.05)
    assert v.fase == "tierra" and v.alt == 0 and not p.en_el_aire()
    assert v.vel > 0 and (v.x, v.y) != xy
    assert p.j.veh is v and not v.muerto and p.modelos[modelo] == original
    robot.tecla(pygame.K_d)
    assert v.fase == "despegue" and v.alt == 0
    robot.frames(1)
    assert v.alt > 0 and p.j.veh is v


@pytest.mark.parametrize("profundidad", [0., 12.])
@pytest.mark.parametrize("modelo", ["lancha", "sedan", "autobus"])
def test_arriba_navega_sin_salir_del_agua_y_d_despega(robot, modelo, profundidad):
    p, v = _preparar(robot, modelo)
    _poner(p, "navegar_con_cualquiera", "sumergir_vehiculos", "aire_infinito")
    p.cambiar_mapa("mar", 900, 900)
    assert agua_libre.al_posarse(p, v)
    agua_libre._altura(v, profundidad)
    assert agua_libre.en_agua(p, v)
    xy = v.x, v.y
    robot.frames(20, mantener=(pygame.K_UP,), dt=.05)
    assert (v.x, v.y) != xy and v.vel > 0
    assert v.fase == "tierra" and v.alt == -profundidad and agua_libre.en_agua(p, v)
    robot.tecla(pygame.K_d)
    robot.frames(1)
    assert v.alt > 0 and not agua_libre.en_agua(p, v)


@pytest.mark.parametrize("modelo", ["helicoptero", "sedan"])
def test_posarse_devuelve_las_flechas_a_tierra_hasta_otro_d(robot, modelo):
    p, v = _preparar(robot, modelo, conduccion="libre")
    _poner(p, "vehiculo_indestructible")
    p.cfg["vuelo_descenso"] = "caida"
    robot.tecla(pygame.K_d)
    _hasta(robot, lambda: v.fase == "vuelo")
    robot.tecla(pygame.K_f)
    _hasta(robot, lambda: v.fase == "tierra")
    assert p.j.veh is v and not v.muerto
    xy = v.x, v.y
    robot.frames(12, mantener=(pygame.K_UP,))
    assert v.alt == 0 and v.fase == "tierra" and (v.x, v.y) != xy
    robot.tecla(pygame.K_d)
    robot.frames(1)
    assert v.alt > 0


def test_motor_apagado_y_teletransporte_no_crean_un_despegue(robot):
    p, v = _preparar(robot, "sedan", conduccion="libre")
    _poner(p, "teletransporte_u")
    v.motor_apagado = True
    xy = v.x, v.y
    robot.frames(10, mantener=(pygame.K_UP,))
    assert (v.x, v.y) == xy and v.fase == "tierra" and v.alt == 0
    destino = p.mundo.punto_libre(v.x + 50, v.y + 40)
    p.fijar_gps(*destino, "Destino", callar=True)
    assert p.truco_u()
    assert p.pos() == destino and p.j.veh is v and v.motor_apagado
    robot.tecla(pygame.K_d)
    robot.frames(1)
    assert v.alt == 0 and v.fase == "tierra"
    v.motor_apagado = False
    robot.tecla(pygame.K_d)
    robot.frames(1)
    assert v.alt > 0


@pytest.mark.parametrize("modelo", ["helicoptero", "sedan"])
def test_carga_en_tierra_conserva_su_fase_y_el_piloto_no_despega(robot, modelo):
    p, v = _preparar(robot, modelo, piloto_gps=True)
    _poner(p, "piloto_aviones")
    p.fijar_gps(v.x + 80, v.y + 40, "Destino", callar=True)
    robot.frames(10)
    assert v.fase == "tierra" and v.alt == 0
    guardado = json.loads(json.dumps(p.a_dict()))
    robot.app.empezar_partida(guardado)
    p, v = robot.p, robot.p.j.veh
    assert v is not None and getattr(v, "fase", "tierra") == "tierra" and getattr(v, "alt", 0.) == 0
    robot.frames(10, mantener=(pygame.K_UP,))
    assert v.fase == "tierra" and v.alt == 0
