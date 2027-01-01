"""Mis vehículos distingue el inventario portátil sin mover ni vender la unidad."""
from copy import deepcopy

import pygame
import pytest

from juego import misvehiculos as MV
from pruebas.ayudas import elegir
from pruebas.test_182_trucos import _partida
from pruebas.test_vehiculos_inventario import _coche, _guardar, _montar


def _filas(p):
    return [o.texto for o in p.app.pila[-1].opciones]


@pytest.mark.parametrize("modelo", ["sedan", "helicoptero", "lancha"])
def test_en_inventario_y_al_conducir_aparece_una_vez(robot, modelo):
    p = _partida(robot, trucos=False)
    _coche(p, modelo)
    _guardar(robot)
    antes = deepcopy(p.j.flota_portatil.unidades)
    MV.menu_mis_vehiculos(p)
    menu = p.app.pila[-1]
    assert "Vehículos del inventario, 1" in menu.titulo
    fila, = [s for s in _filas(p) if s.startswith("Lucero")]
    assert "Guardado en el inventario" in fila
    elegir(robot, "Lucero")
    assert "Pulsa I" in robot.dicho() and "Vehículos" in robot.dicho()
    assert p.app.pila[-1] is menu and not p.j.veh and p.j.flota_portatil.unidades == antes
    robot.tecla(pygame.K_ESCAPE)
    v = _montar(robot)
    MV.menu_mis_vehiculos(p)
    fila, = [s for s in _filas(p) if s.startswith("Lucero")]
    assert "Lo estás conduciendo" in fila and "a tu nombre" not in fila
    elegir(robot, "Lucero")
    assert all("garaje" not in s and "hangar" not in s and "a tu nombre" not in s for s in _filas(p))
    assert p.j.veh is v and v.vehiculo_inventario == modelo


def test_prestamo_y_otro_del_mismo_modelo_se_distinguen(robot):
    p = _partida(robot, trucos=False)
    _coche(p)
    _guardar(robot)
    p.j.flota_portatil.unidades["sedan"]["prestamo"] = dict(pid="iris", nombre="Iris Costa", vuelve=p.dia + 2)
    antes = deepcopy(p.j.flota_portatil.unidades)
    otro = _coche(p, nombre="Gemelo")
    assert p.hacer_mio(otro)
    MV.menu_mis_vehiculos(p)
    fila, = [s for s in _filas(p) if s.startswith("Lucero")]
    assert "prestado a Iris Costa" in fila
    assert any(s.startswith("Gemelo") and "Vas en él" in s for s in _filas(p))
    elegir(robot, "Lucero")
    assert p.j.veh is otro and p.j.flota_portatil.unidades == antes
    assert all(f["nombre"] != "Lucero" for f in MV.lista_mis_vehiculos(p))
