"""Paradas de servicio desde el vehículo que conservan el mapa, el turno y la carga."""
import pygame
import pytest

from juego import agente as AG, menus_reparto_leche as ML
from juego.entidades import Persona
from pruebas.ayudas import elegir, al_juego
from pruebas.test_182_trucos import _poner
from pruebas.test_185_acciones_x import _partida as partida_x, _en_ambulancia
from pruebas.test_190_policia_refuerzos_traslado import _turno, datos_de_serie
from pruebas.test_cheats_trabajos import _en_vehiculo
from pruebas.test_reparto_leche import _base, _libro, _cuentas, HOGARES


def parar(p, v, l, distancia=38.):
    assert p.mundo.id == l.mapa
    v.x = l.x + (distancia if l.x + distancia < p.mundo.ancho else -distancia)
    v.y, v.vel = l.y, 0.
    assert p._dist(l) == pytest.approx(distancia)


def test_taxi_recoge_y_entrega_solo_al_parar_en_el_mapa_correcto(robot):
    p, v = _en_vehiculo(robot)
    _poner(p, "edificios_desde_vehiculo")
    robot.tecla(pygame.K_j)
    t = p.trabajo
    antes = p.j.stats.get("carreras_taxi", 0)
    for fase in ("recoger", "llevar"):
        assert t["fase"] == fase
        l = t["lugar"]
        parar(p, v, l)
        v.vel = 4.
        p.actualizar_trabajo(.05)
        assert t["fase"] == fase and p.j.stats.get("carreras_taxi", 0) == antes
        v.vel = 0.
        p.actualizar_trabajo(.05)
        assert p.j.veh is v
    assert p.j.stats["carreras_taxi"] == antes + 1 and t["hechas"] == 1
    otro = next(l for l in p.lugares.values() if l.mapa != p.mundo.id)
    v.x, v.y = otro.x, otro.y
    assert not p._parado_en(otro)


def test_pizza_conserva_el_limite_a_pie_y_el_reparto_desde_el_coche(robot):
    p, v = _en_vehiculo(robot)
    _poner(p, "edificios_desde_vehiculo")
    p.empezar_pizzas()
    t = p.trabajo
    antes = p.j.stats["pizzas"]
    parar(p, v, t["lugar"])
    p.actualizar_trabajo(.05)
    assert p.j.stats["pizzas"] == antes + 1 and t["quedan"] == 3
    l = t["lugar"]
    p.salir_vehiculo(forzado=True)
    assert p.j.veh is None and p.trabajo is t
    p.j.x, p.j.y = l.x + 8., l.y
    p.actualizar_trabajo(.05)
    assert t["quedan"] == 3
    p.j.x = l.x + 6.
    p.actualizar_trabajo(.05)
    assert t["quedan"] == 2


def test_camilla_x_desde_la_parada_sin_eliminar_el_paso_de_recoger(robot):
    p = partida_x(robot, margen_x="estricto", permitir_trucos=True, ambulancia_camilla=True)
    v = _en_ambulancia(p)
    t = p.trabajo
    parar(p, v, t["lugar"])
    p.vc_tecla_x()
    assert not t.get("camilla")
    _poner(p, "edificios_desde_vehiculo")
    p.vc_tecla_x()
    assert t["fase"] == "recoger" and t["camilla"] == "fuera" and p.j.veh is v


def test_traslado_en_la_patrulla_paga_una_vez_al_parar(robot, datos_de_serie):
    p = _turno(robot, policia_traslado="tu", permitir_trucos=True)
    _poner(p, "edificios_desde_vehiculo")
    v = p.trabajo["patrulla"]
    p._subir(v, False, callar=True)
    parar(p, v, p.lugares["comisaria"])
    s = p.sis.policia_servicio
    s.custodiar(Persona("enemigo", v.x, v.y, "Ángel"))
    antes = p.j.dinero
    v.vel = 3.
    s._actualizar_custodia(.05)
    assert s.custodia()[0]["bordo"] and p.j.dinero == antes
    v.vel = 0.
    s._actualizar_custodia(.05)
    s._actualizar_custodia(.05)
    assert not s.custodia() and p.j.policia["traslados"] == 1
    assert p.j.dinero == antes + AG.AJ.entero("traslado_extra") and p.j.veh is v


def reparto(robot):
    p, l = _base(robot)
    p.cfg["permitir_trucos"] = True
    v = p.crear_vehiculo("furgoneta", l.x, l.y, 0, None)
    p._subir(v, False, callar=True)
    parar(p, v, l)
    assert not ML.menu(p, l)
    _poner(p, "edificios_desde_vehiculo")
    assert ML.menu(p, l)
    return p, l, v


def test_ronda_con_cuatro_hogares_y_salario_sin_bajarse(robot):
    p, deposito, v = reparto(robot)
    testigo = v._testigo = object()
    antes = p.j.dinero
    elegir(robot, "Aceptar cuatro")
    b = _libro(p)
    salario = b["contrato"]["reserva"]
    for h in HOGARES:
        al_juego(robot)
        l = p.lugares[h]
        parar(p, v, l)
        assert ML.menu(p, l)
        elegir(robot, "Entregar la leche")
        assert h in b["contrato"]["entregados"] and p.j.veh is v
    al_juego(robot)
    parar(p, v, deposito)
    assert ML.menu(p, deposito)
    elegir(robot, "Cobrar salario")
    assert p.j.dinero == antes + salario and p.j.stats["serv_leche"] == 1
    assert b["contrato"]["estado"] == "cobrado" and not p.j.encima
    assert p.j.veh is v and v in p.vehiculos and v._testigo is testigo


@pytest.mark.parametrize("cambio", ["vehiculo", "marcha", "truco"])
def test_pedido_antiguo_no_cobra_ni_atrapa_en_el_menu(robot, cambio):
    p, l, v = reparto(robot)
    m = p.app.pila[-1]
    solicitud = p.sis.reparto_leche.solicitud(l, lambda: True)
    assert solicitud is not None
    if cambio == "vehiculo":
        p.j.veh = p.crear_vehiculo("furgoneta", v.x, v.y, 0, None)
    elif cambio == "marcha":
        v.vel = 4.
    else:
        p.truco_alternar("edificios_desde_vehiculo")
    antes = _cuentas(p)
    assert not p.sis.reparto_leche.aceptar(l, solicitud)["ok"]
    elegir(robot, "Aceptar cuatro")
    assert _cuentas(p) == antes and p.app.pila[-1] is m
    elegir(robot, "Volver")
    assert m not in p.app.pila
