"""Atracar al mando, probar ambas direcciones, volver a zarpar y desembarcar sin duplicar el barco."""
import json

import pygame
import pytest

from juego import agua_libre as agua, menus_lugares, movimiento_modos as MM
from juego.entidades import Persona
from pruebas.ayudas import elegir
from pruebas.test_182_trucos import _partida, _poner
from pruebas.test_agua_libre import _junto, _puerto, _vehiculo


def barco(robot, modelo="lancha", modo="brujula"):
    p = _partida(robot, movimiento_vehiculo=modo, piloto_gps=False, motor_al_subir=True, conduccion="libre")
    puerto = _puerto(p)
    _junto(p, puerto)
    menus_lugares._zarpar(p, puerto, modelo, nombre="Mi nave",
                          propio={"modelo": modelo, "nombre": "Mi nave", "carga": ["red", "cubo"]})
    v = p.j.veh
    muelle = p.lug(puerto.get("a_lugar"))
    _junto(p, muelle)
    return p, v, puerto, muelle


def quedarse(robot, p, muelle):
    menus_lugares.muelle(p, muelle)
    elegir(robot, "Atracar y seguir a bordo")
    assert p.app.pila[-1] is p


def test_sin_trucos_amarrado_con_pasajero_y_volver_a_zarpar(robot):
    p, v, puerto, muelle = barco(robot)
    q = Persona("civil", v.x, v.y)
    q.veh, v.pasajeros = v, [q]
    v.vel, v.vel_obj = 1, 4
    quedarse(robot, p, muelle)
    assert p.mundo.id == puerto.mapa and p.j.veh is v and p.vehiculos.count(v) == 1
    assert not v.vel and not v.vel_obj and not v.alt and not v.volando and v.fase == "tierra"
    assert not p.nadando and not p.buceando and MM.modo(p) == "tierra"
    assert v.pasajeros == [q] and q.veh is v and (q.x, q.y) == (v.x, v.y)
    assert not p.j.barcos and p.j.barco_actual["nombre"] == "Mi nave"
    robot.tecla(pygame.K_RETURN)
    elegir(robot, "Zarpar con Mi nave")
    assert agua.en_agua(p) and p.j.veh is v and v.pasajeros == [q]
    _junto(p, muelle)
    menus_lugares.muelle(p, muelle)
    elegir(robot, "Atracar y desembarcar")
    elegir(robot, "No")
    assert p.j.veh is None and p.j.barco_actual is None and v not in p.vehiculos
    assert len(p.j.barcos) == 1 and p.j.barcos[0]["carga"] == ["red", "cubo"]


@pytest.mark.parametrize("modo, modelo", [("brujula", "lancha"), ("giro", "lancha"), ("brujula", "fs_submarino")])
def test_conducir_en_tierra_y_recuperar_el_barco_al_apagar(robot, modo, modelo):
    p, v, puerto, muelle = barco(robot, modelo, modo)
    _poner(p, "barcos_en_tierra")
    quedarse(robot, p, muelle)
    assert p.j.veh is v and p.mundo.id == puerto.mapa
    v.x, v.y = p.mundo.punto_libre(40, .5)
    v.rumbo, v.dir = 90, 1
    pos = p.pos()
    robot.frames(6, mantener=(pygame.K_RIGHT if modo == "brujula" else pygame.K_UP,))
    assert v.vel > 0 and v.x > pos[0]
    robot.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    p = robot.p
    v = p.j.veh
    assert v.modelo["id"] == modelo and not p.j.barcos and p.j.barco_actual["carga"] == ["red", "cubo"]
    assert p.truco("barcos_en_tierra")
    p.truco_alternar("barcos_en_tierra")
    salud = v.salud
    v.vel = 7
    robot.frames(5, mantener=(pygame.K_RIGHT if modo == "brujula" else pygame.K_UP,))
    assert 0 < v.vel <= 3 and v.salud < salud
    v.salud = 1.01
    robot.frames(4, mantener=(pygame.K_RIGHT if modo == "brujula" else pygame.K_UP,))
    assert v.salud == 1 and v.vel == 0
    robot.tecla(pygame.K_f)
    elegir(robot, "No")
    assert p.j.veh is None and p.j.barco_actual is None and v not in p.vehiculos
    assert len(p.j.barcos) == 1 and p.j.barcos[0]["carga"] == ["red", "cubo"]


def test_vehiculo_terrestre_se_puede_dejar_en_el_puerto(robot):
    p = _partida(robot)
    _poner(p, "navegar_con_cualquiera")
    puerto = _puerto(p)
    v = _vehiculo(p, puerto)
    assert agua.zarpar(p, puerto, v)
    muelle = p.lug(puerto.get("a_lugar"))
    _junto(p, muelle)
    menus_lugares.muelle(p, muelle)
    elegir(robot, "Atracar y desembarcar")
    elegir(robot, "No")
    assert p.j.veh is None and p.vehiculos.count(v) == 1 and not v.muerto
    assert p.mundo.id == puerto.mapa and not p.nadando and not p.buceando


def test_orden_caducada_no_saca_otro_vehiculo(robot):
    p, v, puerto, muelle = barco(robot)
    menus_lugares.muelle(p, muelle)
    opcion = next(o for o in robot.app.pila[-1].opciones if o.texto.startswith("Atracar y seguir a bordo"))
    robot.tecla(pygame.K_ESCAPE)
    opcion.accion()
    assert p.j.veh is v and p.mundo.id == muelle.mapa and not p.j.barcos


@pytest.mark.parametrize("permiso,modelo,rapido,desgasta", [
    ("", "lancha", False, True),
    ("vehiculo_indestructible", "lancha", False, False),
    ("barcos_en_tierra", "lancha", True, False),
    ("", "fs_lvt_amtrac", True, False),
])
def test_casco_velocidad_y_terreno(robot, permiso, modelo, rapido, desgasta):
    p, v, puerto, muelle = barco(robot, modelo)
    if permiso:
        _poner(p, permiso)
    else:
        p.cfg["permitir_trucos"] = False
    quedarse(robot, p, muelle)
    salud = v.salud
    v.x, v.y = p.mundo.punto_libre(40, .5)
    pos = p.pos()
    v.rumbo, v.dir, v.vel = 90, 1, 8
    robot.frames(4, mantener=(pygame.K_RIGHT,))
    assert v.vel > 0 and (v.vel > 3) == rapido and v.x > pos[0]
    assert v.salud == pytest.approx(salud - (v.x - pos[0] if desgasta else 0))
    v.vel = 0
    robot.tecla(pygame.K_f)
    elegir(robot, "No")
    assert p.j.barco_actual is None and len(p.j.barcos) == 1


@pytest.mark.parametrize("anterior", [False, True])
def test_barco_de_alquiler_en_seco_no_duplica_ni_conserva_el_prestamo(robot, anterior):
    p = _partida(robot, conduccion="asistida", movimiento_vehiculo="giro")
    puerto = _puerto(p)
    _junto(p, puerto)
    menus_lugares._zarpar(p, puerto, "lancha", nombre="Lancha de alquiler")
    v = p.j.veh
    if anterior:
        del v.barco_de_puerto
        robot.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
        p = robot.p
        v = p.j.veh
    muelle = p.lug(puerto.get("a_lugar"))
    _junto(p, muelle)
    quedarse(robot, p, muelle)
    antes = (*p.pos(), v.salud)
    robot.frames(8)
    assert (*p.pos(), v.salud) == antes
    robot.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    p = robot.p
    v = p.j.veh
    robot.tecla(pygame.K_f)
    elegir(robot, "No")
    assert v not in p.vehiculos and p.j.veh is None and not p.j.barcos and not p.j.barco_actual
