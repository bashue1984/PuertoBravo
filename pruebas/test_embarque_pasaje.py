"""Subir y bajar conserva el mismo cuerpo, también al cerrar la cubierta durante el viaje."""
import json

import pygame
import pytest

from juego import charla, embarque_pasaje, nucleo_estado as NE, pantallas, vehiculos_inventario
from juego.menus_trabajos_mundo import Travesia
from pruebas.test_comunidades import elegir, fila
from pruebas.test_cubiertas import preparar
from pruebas.test_nucleo_leal import miembro, persona
from pruebas.test_paseo_cubierta import _autobus_fuga


def _subir(robot, nombre):
    robot.tecla(pygame.K_l)
    assert fila(robot.p, "Invitar a subir").ayuda
    elegir(robot, "Invitar a subir")
    elegir(robot, nombre)


def test_autobus_fuga_viaja_con_conocidos_y_desembarca_una_sola_vez(robot):
    p, viaje, s = _autobus_fuga(robot)
    amiga = miembro(p, nombre="Loreto")
    vecino = persona(p, nombre="Rui")
    guia = s.conductor
    with s.contexto():
        charla.ficha(guia).update(confianza=100, edad=37)
        assert p.sis.nucleo.agregar(guia)
    personas = [*s.gente, amiga, vecino]
    for q in (amiga, vecino):
        _subir(robot, q.nombre)
        assert q not in p.personas and s.gente.count(q) == 1
    robot.tecla(pygame.K_f)
    assert all(q in list(embarque_pasaje.a_bordo(p)) for q in personas)
    guardado = p.a_dict()["necesidades_npc"]["mapas"][p.mundo.id]
    ids = [fila["cuerpo"]["necesidades_id"] for fila in guardado]
    assert all(ids.count(q.necesidades_id) == 1 for q in personas)
    robot.tecla(pygame.K_f)
    otra = p.app.pila[-1]
    assert otra is not s and set(otra.gente) == set(personas) and otra.conductor is guia
    robot.tecla(pygame.K_f)
    robot.tecla(pygame.K_RETURN)
    assert viaje.hecho and p.jus()["autobus_fuga"] == "usado"
    viaje._fin()
    assert all(p.personas.count(q) == 1 and q.dist(*p.pos()) < 6 for q in personas)
    assert not set(personas).intersection(embarque_pasaje.a_bordo(p))
    assert NE.miembro(p, guia) and NE.miembro(p, amiga) and not NE.miembro(p, vecino)
    assert vecino.tr_bolsillo["dinero"] == 73 and guia.ficha["confianza"] == 100


@pytest.mark.parametrize("tipo", ["tren", "avion", "tranvia", "ferry"])
def test_bajar_en_otro_mapa_sin_copia_en_el_origen(robot, tipo):
    p, _ = preparar(robot, "sedan")
    p.cfg["interiores_transporte"] = True
    q = miembro(p, nombre="Rosa")
    origen = p.mundo.id
    def llegar(*args):
        p.cambiar_mapa("arena", 45, 45)

    if tipo == "tranvia":
        viaje = pantallas.LineaTranvia(p.app, [p.lugares["bar_gaviota"]], llegar)
    elif tipo == "ferry":
        viaje = Travesia(p, "Ferry", al_salir=llegar)
        viaje.paso(10, "Puerto", lambda: None)
    else:
        viaje = pantallas.Viaje(p.app, 10, llegar, medio=tipo)
    p.app.abrir(viaje)
    robot.tecla(pygame.K_f)
    _subir(robot, q.nombre)
    robot.tecla(pygame.K_f)
    robot.tecla(pygame.K_ESCAPE)
    if tipo == "tranvia":
        viaje.actualizar(viaje.tramo)
    assert p.mundo.id == "arena" and p.personas.count(q) == 1
    assert q.mapa == "arena" and q.dist(*p.pos()) < 6 and NE.miembro(p, q)
    assert all(r["cuerpo"]["necesidades_id"] != q.necesidades_id for r in p._necesidades_npc["mapas"][origen])


def test_coche_subir_bajar_repetir_y_guardar_en_inventario(robot):
    p, v = preparar(robot, "sedan")
    p.cfg["interiores_transporte"] = True
    q = miembro(p, nombre="Ana")
    p._subir(v, False)
    for accion in ("bajar", "salir", "inventario"):
        robot.tecla(pygame.K_m)
        elegir(robot, "Mis vehículos")
        elegir(robot, "Invitar a subir")
        elegir(robot, q.nombre)
        assert q.veh is v and v.pasajeros.count(q) == 1 and q not in p.personas
        if accion == "bajar":
            elegir(robot, "Pedir que baje")
            elegir(robot, q.nombre)
        robot.tecla(pygame.K_ESCAPE)
        robot.tecla(pygame.K_ESCAPE)
        if accion == "salir":
            p.salir_vehiculo()
            p._subir(v, False)
        if accion == "inventario":
            assert vehiculos_inventario._recoger(p, v)
        assert p.personas.count(q) == 1 and q.veh is None and q not in v.pasajeros
        assert NE.miembro(p, q)


def test_guardar_en_coche_recupera_el_asiento_del_mismo_cuerpo(robot):
    p, v = preparar(robot, "autobus")
    p.cfg["interiores_transporte"] = True
    q = miembro(p, nombre="Marisa")
    identidad = NE.identidad(p, q)
    p._subir(v, False)
    robot.tecla(pygame.K_m)
    elegir(robot, "Mis vehículos")
    elegir(robot, "Recorrer el interior")
    _subir(robot, q.nombre)
    robot.tecla(pygame.K_f)
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    p = robot.p
    v = p.j.veh
    assert [NE.identidad(p, a) for a in v.pasajeros] == [identidad]
    assert not any(NE.identidad(p, a) == identidad for a in p.personas)
    p.salir_vehiculo()
    assert sum(NE.identidad(p, a) == identidad for a in p.personas) == 1


def test_no_subir_desde_una_lista_caducada_ni_duplicar_un_pasajero(robot):
    p, v = preparar(robot, "autobus")
    p.cfg["interiores_transporte"] = True
    q = persona(p, nombre="Dalia")
    robot.tecla(pygame.K_f)
    elegir(robot, "Subir como pasajero")
    s = p.app.pila[-1]
    robot.tecla(pygame.K_l)
    elegir(robot, "Invitar a subir")
    vieja = fila(p, q.nombre).accion
    q.x += 80
    vieja()
    assert q in p.personas and q not in s.gente
    robot.tecla(pygame.K_ESCAPE)
    robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1] is s
    q.x -= 80
    _subir(robot, q.nombre)
    vieja()
    assert q not in p.personas and s.gente.count(q) == 1 and v.pasajeros.count(q) == 1
    guia = s.conductor
    robot.tecla(pygame.K_l)
    elegir(robot, "Pedir que baje")
    elegir(robot, guia.nombre)
    assert s.conductor is None and p.personas.count(guia) == 1
    robot.tecla(pygame.K_f)
    assert p.personas.count(q) == 1 and q.veh is None
    robot.tecla(pygame.K_f)
    elegir(robot, "Subir como pasajero")
    assert q not in p.app.pila[-1].gente and p.app.pila[-1].conductor is None
