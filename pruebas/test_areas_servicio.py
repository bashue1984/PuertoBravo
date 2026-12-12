"""Caja única del área, combustible real y salarios de jornadas presenciales."""
import copy

import pygame
import pytest

from juego import areas_servicio as A, ciclo_vida as C, menus_lugar, oficios_jugados
from juego.menus import Menu, Opcion
from pruebas.ayudas import elegir, al_juego
from pruebas.test_comercio_carretera import _base
from pruebas.test_servicios_carretera import nueva, abrir, accion, SURTIDOR, DESCANSO


def cuentas(p):
    return copy.deepcopy((p.j.dinero, p.j.comercio_local.datos, p.j.comunidad.patrimonio,
                          p.j.oficios_jugados.a_dict(), p.j.stats, p.dia, p.reloj))


def preparar_trabajo(robot, ident="carretera_cocina", saldo=500):
    p, l = _base(robot, "sl_welcome_break")
    p.cfg["oficios_jugados"] = True
    p.cfg["tiempo_real"] = False
    p.cfg["ciclo_vida"] = False
    p.reloj = 600
    C.cuerpo(p)["edad_dias"] = 25 * C.ANIO
    p.j.comercio_local.datos["cajas"] = {l.id: dict(saldo=saldo, ventas=saldo, cobrado=0)}
    o = oficios_jugados.oficio(ident)
    assert o is not None
    menus_lugar.lugar(p, l)
    menu = p.app.pila[-1]
    opciones = [x for x in menu.opciones if x.texto.startswith("Trabajar de " + o["nombre"] + ":")]
    assert len(opciones) == 1
    return p, l, o, opciones[0].accion


def responder_bien(robot, o):
    for c in o["casos"]:
        r = next(r for r in c["opciones"] if r["nota"] == "bien")
        elegir(robot, r["t"])


def test_combustible_y_bidones_comparten_caja_y_confirmacion_unica(robot):
    p, l = nueva(robot, SURTIDOR)
    m = abrir(p, l)
    f = accion(m, "Echar diez litros")
    antes = p.j.dinero
    f()
    n = A.negocio(p, l)
    assert n.id == "sl_welcome_break"
    assert p.sis.comercio_local.caja(n)["saldo"] == antes - p.j.dinero > 0
    caja = copy.deepcopy(p.j.comercio_local.datos)
    f()
    assert p.j.comercio_local.datos == caja
    op = next(o for o in m.opciones if o.texto.startswith("Bidón"))
    assert callable(op.varios)
    anterior = p.j.dinero
    op.varios(3)
    assert p.j.objetos["bidon"] == 3
    total = antes - p.j.dinero
    assert p.j.dinero < anterior and p.sis.comercio_local.caja(n)["saldo"] == total
    op.varios(3)
    assert p.j.objetos["bidon"] == 3 and p.sis.comercio_local.caja(n)["saldo"] == total


def test_cobro_de_hotel_interrumpido_pertenece_a_su_area(robot, monkeypatch):
    p, l = nueva(robot, DESCANSO, vehiculo=False)
    m = abrir(p, l)
    original = p.pasar_horas
    def interrumpir(horas, dormir=False):
        original(1, dormir=True)
        p.j.x += 200
    monkeypatch.setattr(p, "pasar_horas", interrumpir)
    assert not accion(m, "Pasar la noche")()
    assert p.j.dinero == 9955
    assert p.sis.comercio_local.caja(p.lug("sl_welcome_break"))["saldo"] == 45


@pytest.mark.parametrize("ident", ["carretera_cocina", "carretera_tienda",
                                    "carretera_reparto", "carretera_mantenimiento"])
def test_cuatro_jornadas_nativas_pagan_de_la_caja_y_se_guardan(robot, ident):
    p, l, o, empezar = preparar_trabajo(robot, ident)
    inicial, momento = p.j.dinero, p.dia * 1440 + p.reloj
    empezar()
    primera = p.app.pila[-1]
    responder_bien(robot, o)
    reg = p.sis.oficios.registro(o)
    cobrado = p.j.dinero - inicial
    assert cobrado > 0 and p.sis.comercio_local.caja(l)["saldo"] == 500 - cobrado
    assert p.j.comunidad.patrimonio["areas"]["salarios"][l.id] == cobrado
    assert reg["jornadas"] == 1 and reg["bien"] == 1
    assert p.dia * 1440 + p.reloj == pytest.approx(momento + 120)
    despues = cuentas(p)
    primera.opciones[0].accion()
    empezar()
    assert cuentas(p) == despues
    guardado = p.a_dict()
    p.app.empezar_partida(guardado)
    q = p.app.partida
    assert q.sis.comercio_local.caja(q.lug(l.id))["saldo"] == 500 - cobrado
    assert q.j.comunidad.patrimonio["areas"]["salarios"][l.id] == cobrado
    assert q.sis.oficios.registro(o)["jornadas"] == 1


def test_abandonar_no_completa_el_turno_ni_cobra(robot):
    p, l, o, empezar = preparar_trabajo(robot)
    antes = cuentas(p)
    empezar()
    m = p.app.pila[-1]
    robot.tecla(pygame.K_ESCAPE)
    assert cuentas(p) == antes
    m.opciones[0].accion()
    assert cuentas(p) == antes


@pytest.mark.parametrize("cambio", ["cubierto", "otro_cuerpo", "lejos", "desactivado", "observador"])
def test_respuestas_guardadas_no_actuan_en_otro_contexto(robot, cambio):
    p, l, o, empezar = preparar_trabajo(robot)
    empezar()
    m = p.app.pila[-1]
    if cambio == "cubierto":
        p.app.abrir(Menu(p.app, "Otro menú", [Opcion("Volver")]))
    elif cambio == "otro_cuerpo":
        C.cuerpo(p)["id"] = "otra-persona"
    elif cambio == "lejos":
        p.j.x += 100
    elif cambio == "desactivado":
        p.cfg["oficios_jugados"] = False
    else:
        assert p.sis.espiritu.desbloquear_1929()
        assert p.sis.espiritu.entrar()
    antes = cuentas(p)
    m.opciones[0].accion()
    assert cuentas(p) == antes


def test_caja_sin_fondos_no_inicia_ni_completa_jornada(robot):
    p, l, o, empezar = preparar_trabajo(robot, saldo=0)
    padre = p.app.pila[-1]
    antes = cuentas(p)
    empezar()
    assert p.app.pila[-1] is padre and cuentas(p) == antes


def test_reloj_detenido_no_regala_salario(robot, monkeypatch):
    p, l, o, empezar = preparar_trabajo(robot)
    empezar()
    monkeypatch.setattr(p, "ritmo_reloj", lambda: 0)
    antes = cuentas(p)
    responder_bien(robot, o)
    assert cuentas(p) == antes


def test_interrupcion_real_del_turno_no_paga_ni_completa(robot):
    p, l, o, empezar = preparar_trabajo(robot)
    empezar()
    dinero = p.j.dinero
    def mover(minutos=0, dt=0):
        p.j.x = l.x + 100
    p.eventos.escuchar("tiempo", mover)
    try:
        responder_bien(robot, o)
    finally:
        p.eventos.dejar("tiempo", mover)
    assert p.j.dinero == dinero and p.sis.comercio_local.caja(l)["saldo"] == 500
    assert p.sis.oficios.registro(o)["jornadas"] == 0
