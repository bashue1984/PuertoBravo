"""Cesión de un vehículo real sin robar al conductor ni clonar su propiedad."""
import json

import pygame
import pytest

from juego import nucleo_estado as NE, vehiculo_nucleo as VN, vehiculos_inventario as VI
from pruebas.test_comunidades import elegir
from pruebas.test_cubiertas import preparar
from pruebas.test_nucleo_leal import miembro
from pruebas.test_rutinas_vehiculos import preparar as rutina


@pytest.fixture(autouse=True)
def transporte(app):
    app.cfg["interiores_transporte"] = True


@pytest.mark.parametrize("conservar", [False, True])
def test_conductor_conocido_a_bordo_puede_ceder_la_unidad(robot, conservar):
    from juego import charla
    p, v = preparar(robot, "autobus")
    robot.tecla(pygame.K_f)
    elegir(robot, "Subir como pasajero")
    s = p.app.pila[-1]
    q = s.conductor
    with s.contexto():
        charla.ficha(q).update(edad=34, confianza=100)
        assert p.sis.nucleo.agregar(q)
        NE.ficha(p, q)["conservar_vehiculos"] = {v.nombre: conservar}
    robot.tecla(pygame.K_f)
    assert VN.conductor(p, v) is q
    robot.tecla(pygame.K_f)
    elegir(robot, "Conducir")
    elegir(robot, "Sí, solo" if conservar else "Sí, aceptar")
    assert p.j.veh is v and p.es_mio(v) != conservar
    assert q not in s.estado["equipo"].values()
    if conservar:
        robot.tecla(pygame.K_f)
        assert v.conductor is q
    else:
        assert q in p.personas


def _conductor(p, v, conservar):
    q = miembro(p, nombre="Manuel")
    p.personas.remove(q)
    q.veh, v.conductor, v.pasajeros = v, q, [q]
    v.ia, v.ocupado, v.cerrado = "trafico", True, True
    NE.ficha(p, q)["conservar_vehiculos"] = {v.nombre: conservar}
    return q


@pytest.mark.parametrize("modelo", ["autobus", "sedan", "yate", "fl_nacar", "bicicleta"])
@pytest.mark.parametrize("conservar", [True, False])
def test_ceder_volante_sin_perder_el_vehiculo(robot, modelo, conservar):
    p, v = preparar(robot, modelo)
    q = _conductor(p, v, conservar)
    antes = p.j.estrellas, p.j.stats["vehiculos_robados"], p.j.dinero
    robot.tecla(pygame.K_f)
    elegir(robot, "Conducir")
    assert "Manuel" in p.app.pila[-1].titulo and p.j.veh is None and v.conductor is q
    elegir(robot, "Sí, solo" if conservar else "Sí, aceptar")
    assert p.j.veh is v and not q.hostil and p.es_mio(v) != conservar
    assert v.conductor is None and VI._puede(p, v) != conservar
    if conservar:
        assert p.sis.rutinas_vehiculos.protegido(v) and not p.hacer_mio(v)
        robot.tecla(pygame.K_f)
        assert p.app.pila[-1] is p and p.j.veh is None
        assert v.conductor is q and v.pasajeros == [q] and q.veh is v and q not in p.personas
    else:
        assert q.veh is None and p.personas.count(q) == 1
    assert antes == (p.j.estrellas, p.j.stats["vehiculos_robados"], p.j.dinero)


def test_escapar_o_cambiar_conductor_no_transfiere_nada(robot):
    p, v = preparar(robot, "autobus")
    q = _conductor(p, v, False)
    robot.tecla(pygame.K_f)
    elegir(robot, "Conducir")
    robot.tecla(pygame.K_ESCAPE)
    assert p.j.veh is None and v.conductor is q and not p.es_mio(v)
    robot.tecla(pygame.K_f)
    elegir(robot, "Conducir")
    v.conductor = None
    elegir(robot, "Sí, aceptar")
    assert p.j.veh is None and not p.es_mio(v)


@pytest.mark.parametrize("conservar", [True, False])
def test_titulo_real_del_vecino_persiste_sin_duplicar_al_recargar(robot, conservar):
    p, _, s, r, q, v = rutina(robot)
    q.ficha = {"confianza": 100}
    assert p.sis.nucleo.agregar(q)
    NE.ficha(p, q)["conservar_vehiculos"] = {v.nombre: conservar}
    q.x, q.y = p.j.x, p.j.y = v.x, v.y
    assert s._subir(r, q, v)
    robot.tecla(pygame.K_f)
    elegir(robot, "Conducir")
    elegir(robot, "Sí, solo" if conservar else "Sí, aceptar")
    assert p.j.veh is v and s.protegido(v) == conservar
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    p = p.app.partida
    p.sis.rutinas_vehiculos.restaurar()
    v = p.j.veh
    assert v and p.es_mio(v) != conservar and VI._puede(p, v) != conservar
    p.salir_vehiculo()
    assert p.sis.rutinas_vehiculos.protegido(v) == conservar
    if conservar:
        assert NE.miembro(p, v.conductor) and v.pasajeros == [v.conductor]
    assert len([a for a in p.vehiculos if getattr(a, "_rv_id", None) == r["vehiculo"]]) == int(conservar)


def test_el_prestamo_de_linea_vuelve_al_servicio(robot):
    p, v = preparar(robot, "autobus")
    m = NE.ficha(p, miembro(p))
    assert VN.prestar(p, v, m)
    p._subir(v, False)
    assert p.j.veh is v and not p.es_mio(v) and not VI._puede(p, v)
    p.salir_vehiculo()
    assert v not in p.vehiculos and p.ultimo_veh is not v and not VI.registros(p)


def test_guardar_un_prestamo_de_trafico_conserva_al_conductor(robot):
    p, v = preparar(robot, "autobus")
    q = _conductor(p, v, True)
    cuerpo = NE.identidad(p, q)
    robot.tecla(pygame.K_f)
    elegir(robot, "Conducir")
    elegir(robot, "Sí, solo")
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    p = p.app.partida
    v = p.j.veh
    assert not VI._puede(p, v)
    assert len(v.pasajeros) == 1 and NE.identidad(p, v.pasajeros[0]) == cuerpo
    p.salir_vehiculo()
    assert v.conductor is v.pasajeros[0] and v.conductor not in p.personas
