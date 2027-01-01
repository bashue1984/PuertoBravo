"""Propiedad portátil, mejoras de taller y ajustes numéricos en la misma unidad."""
import json

import pygame
import pytest

from juego import ajustes_vehiculo as A, astillero, sistemas, tuneo
from pruebas.test_182_trucos import _partida
from pruebas.test_vehiculos_inventario import _coche, _guardar, _montar

MAXIMOS = {k: lim[2] for k, lim in A.CAMPOS.items()}


def _recargar(robot, p):
    robot.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    return robot.p


def _portatil(robot, modelo="utilitario"):
    p = _partida(robot)
    _coche(p, modelo)
    _guardar(robot)
    return p, _montar(robot)


def test_propiedad_sin_duplicar_registro_ni_contar_para_el_tope(robot):
    p, v = _portatil(robot)
    assert p.es_mio(v) and v.propio and not v.mio and not v.robado
    assert "ya es tuyo" in p.truco_hacer("hacer_mio")
    assert not p.mis_en_calle() and not p.hacer_mio(v)
    d = p.a_dict()
    assert not d.get("mis_vehiculos") and "mio" not in d["veh"]
    assert d["veh"]["vehiculo_inventario"] == "utilitario"
    q = _recargar(robot, p)
    assert q.es_mio(q.j.veh) and not q.mis_en_calle()
    otro = q.crear_vehiculo("utilitario", *q.pos(), 0, None)
    assert not q.es_mio(otro)


def test_unidad_ya_mejorada_en_partida_anterior_acepta_ajustes_y_no_los_reimpone(robot):
    p, v = _portatil(robot)
    sistemas.poner(v, tuneo.al_maximo(p, v.modelo, {}))
    q = _recargar(robot, p)
    v = q.j.veh
    base = dict(q.modelos["utilitario"])
    q.truco_hacer("mejoras_al_maximo")
    assert {k: A.valor(v, k) for k in MAXIMOS} == MAXIMOS
    assert q.modelos["utilitario"] == base
    assert v.salud == v.salud_max == MAXIMOS["salud"] * sistemas.factor_blindaje(v)
    assert "ya lleva todas" in q.truco_hacer("mejoras_al_maximo")
    assert q.j.flota_portatil.unidades["utilitario"]["datos"]["ajuste"] == MAXIMOS
    robot.tecla(pygame.K_f)
    q = _recargar(robot, q)
    v = _montar(robot)
    assert {k: A.valor(v, k) for k in MAXIMOS} == MAXIMOS
    A.poner(v, "acel", 13.25)
    q.truco_hacer("reparar_vehiculo")
    assert A.valor(v, "acel") == 13.25
    robot.tecla(pygame.K_f)
    assert A.valor(_montar(robot), "acel") == 13.25


@pytest.mark.parametrize("a_bordo", [False, True])
def test_flota_una_vez_por_unidad_incluso_si_prestada(robot, a_bordo):
    p = _partida(robot)
    for modelo in ["utilitario", "patrulla", "furgoneta"]:
        _coche(p, modelo, modelo)
        _guardar(robot)
    calle = p.crear_vehiculo("utilitario", *p.pos(), 0, None)
    if a_bordo:
        _montar(robot, "utilitario")
    fichas = p.j.flota_portatil.unidades
    f = fichas["furgoneta"]
    f["prestamo"] = {"nombre": "Ana"}
    f["datos"]["salud"] = f["salud"] = f["salud_max"] - 7
    assert "3 vehículos tuyos" in p.truco_hacer("mejoras_al_maximo_todos")
    assert "ya todas" in p.truco_hacer("mejoras_al_maximo_todos")
    assert not getattr(calle, "mejoras", None) and not getattr(calle, "ajuste_truco", None)
    for ficha in fichas.values():
        d = ficha["datos"]
        assert d["ajuste"] == d["ajustes_truco"] == MAXIMOS
        assert d["mejoras"]["motor"] == sistemas.niveles("motor")
        assert d["salud"] == ficha["salud"]
    assert f["prestamo"] == {"nombre": "Ana"} and f["salud_max"] - f["salud"] == 7
    if a_bordo:
        assert A.valor(p.j.veh, "acel") == MAXIMOS["acel"]
        robot.tecla(pygame.K_f)
    assert _montar(robot, "patrulla").salud_max == fichas["patrulla"]["salud_max"]


@pytest.mark.parametrize("a_bordo", [False, True])
def test_barco_portatil_recibe_su_astillero_sin_duplicar_amarre(robot, a_bordo):
    p, v = _portatil(robot, "lancha")
    if not a_bordo:
        robot.tecla(pygame.K_f)
    p.truco_hacer("mejoras_al_maximo" if a_bordo else "mejoras_al_maximo_todos")
    if a_bordo:
        robot.tecla(pygame.K_f)
    v = _montar(robot)
    assert v.mejoras_barco == astillero.al_maximo({})
    assert v.salud_max == v.modelo["salud"] * sistemas.factor_blindaje(v)
    assert not getattr(v, "mejoras", None) and not p.j.barcos and not p.j.barco_actual
    assert "ya todas" in p.truco_hacer("mejoras_al_maximo_todos")
