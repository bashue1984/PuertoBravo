"""Carreras y oficios con un vehículo real sacado del inventario."""
import pygame
import pytest

from juego import escuelas, menus_lugar, menus_lugares
from pruebas.ayudas import elegir
from pruebas.test_182_trucos import _partida, _poner
from pruebas.test_vehiculos_inventario import _coche, _guardar, _montar


def _conducir(robot, modelo):
    p = _partida(robot, sin_policia=True, piloto_gps=False, vuelo_real=True)
    p.j.dinero = 1000
    _coche(p, modelo)
    _guardar(robot)
    v = _montar(robot)
    assert v.vehiculo_inventario == modelo and p.es_mio(v)
    assert not v.mio and not p.mis_vivos()
    return p, v


def _volver(robot, v):
    p = robot.p
    robot.tecla(pygame.K_f)
    assert not p.j.veh and v not in p.vehiculos
    assert list(p.j.flota_portatil.unidades) == [v.vehiculo_inventario]
    assert not p.mis_vivos() and not p.mis_lejos
    u = _montar(robot)
    assert u.vehiculo_inventario == v.vehiculo_inventario
    assert [o for o in p.vehiculos if getattr(o, "vehiculo_inventario", None)] == [u]
    return u


@pytest.mark.parametrize("modelo", ["deportivo", "helicoptero"])
def test_carrera_completa_y_palmares_al_volver_al_inventario(robot, modelo):
    p, v = _conducir(robot, modelo)
    saldo = p.j.dinero
    aire = v.modelo.get("vuela")
    if aire:
        l = p.lugares["helipuerto_pb"]
        c = escuelas.carreras_aire(p, l.mapa)[0]
        v.x, v.y = l.x, l.y
        escuelas.menu_carreras_aire(p, l)
    else:
        l = next(l for l in p.mundo.lugares.values() if l.tipo == "carrera")
        c = next(c for c in p.datos["carreras"] if c.get("mapa", "puerto_bravo") == p.mundo.id and c.get("tipo") != "aire")
        v.x, v.y = l.x, l.y
        menus_lugar._carrera(p, l)
    elegir(robot, c["nombre"])
    t = p.trabajo
    assert t["tipo"] == "carrera" and t["def"] is c and p.j.veh is v
    for i, punto in enumerate(t["puntos"][1:], 1):
        assert t["idx"] == i
        v.x, v.y = punto
        if aire:
            baja, alta = c["alturas"][i - 1]
            v.fase, v.alt = "vuelo", (baja + alta) / 2 if alta else baja + 20
        p.actualizar_trabajo(.1)
    assert not p.trabajo and p.j.veh is v and c["id"] in p.j.stats["carreras"]
    assert p.j.dinero == saldo + c["premio"] - (c.get("inscripcion", 0) if aire else 0)
    if aire:
        v.x, v.y = p.mundo.punto_libre(l.x, l.y)
        v.fase, v.alt = "tierra", 0.
    u = _volver(robot, v)
    assert u.palmares["legales"] == {c["id"]: 1}


def test_j_en_taxi_recoge_al_cliente_lo_entrega_y_cobra(robot):
    p, v = _conducir(robot, "taxi")
    saldo, carreras = p.j.dinero, p.j.stats["carreras_taxi"]
    robot.tecla(pygame.K_j)
    t = p.trabajo
    assert t["tipo"] == "taxi" and t["veh"] is v
    for fase in ("recoger", "llevar"):
        assert t["fase"] == fase
        v.x, v.y, v.vel = t["lugar"].x, t["lugar"].y, 0.
        robot.frames(1)
    assert t["hechas"] == 1 and p.j.stats["carreras_taxi"] == carreras + 1
    assert t["ganado"] > 0 and p.j.dinero == saldo + t["ganado"]
    robot.tecla(pygame.K_j)
    assert p.trabajo is None and p.j.veh is v
    _volver(robot, v)


@pytest.mark.parametrize("modelo", ["autobus", "autobus_electrico", "fl_noria", "deportivo"])
def test_la_estacion_conserva_el_autobus_y_recoge_el_vehiculo_incompatible(robot, modelo):
    p, v = _conducir(robot, modelo)
    _poner(p, "edificios_desde_vehiculo")
    l = next(l for l in p.mundo.lugares.values() if l.tipo == "estacion" and l.get("vehiculo") == "autobus")
    v.x, v.y = l.x, l.y
    menus_lugares.estacion(p, l)
    elegir(robot, "Coger " if modelo == "deportivo" else "Empezar a trabajar con Lucero")
    assert p.trabajo["tipo"] == "autobus" and p.trabajo["veh"] is p.j.veh
    assert list(p.j.flota_portatil.unidades) == [modelo] and not p.mis_vivos()
    if modelo != "deportivo":
        assert p.j.veh is v and not getattr(v, "de_trabajo", False)
        turno = p.trabajo
        assert p.coger_vehiculo_oficio(l, modelo if modelo == "autobus_electrico" else None)
        assert p.trabajo is turno
        robot.tecla(pygame.K_j)
        _volver(robot, v)
    else:
        assert v not in p.vehiculos and p.j.veh.de_trabajo
        assert not any(getattr(o, "vehiculo_inventario", None) for o in p.vehiculos)


def test_pique_con_rivales_conserva_el_coche_y_la_victoria(robot):
    p, v = _conducir(robot, "deportivo")
    l = next(l for l in p.mundo.lugares.values() if l.tipo == "taller")
    v.x, v.y = l.x, l.y
    saldo = p.j.dinero
    p.ci_proponer(l)
    elegir(robot, "Correr: apuestas")
    carrera = p.ci()["actual"]
    for i, (x, y, nombre) in enumerate(carrera["pts"]):
        assert carrera["idx"] == i
        v.x, v.y = x, y
        p._ci_correr(carrera, .1)
    assert not p.ci()["actual"] and p.j.veh is v
    assert p.j.dinero == saldo + carrera["apuesta"] * len(carrera["rivales"])
    assert _volver(robot, v).palmares["ilegales"] == {l.id: 1}
