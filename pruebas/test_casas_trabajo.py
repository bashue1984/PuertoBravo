"""El trabajo y las compras de cada módulo respetan las condenas y cuentas existentes."""
import pygame

from juego import casas_trabajo as CT, deudas_civiles as DC, justicia as J
from juego.entidades import Jugador
from juego import menus_justicia as MJ, servicios_urbanos
from pruebas.test_181_justicia_carcel import _partida, _condenar, _hasta_elegir
from pruebas.test_comunidades import elegir, fila
from pruebas.test_historica import partida, pasado
from pruebas.test_orbita import telefono
from pruebas.test_prisiones_epocas import ir
from pruebas.test_regreso_monteferro import escapar, visitar


def test_ingreso_consentido_deudas_jornal_y_salida_sin_antecedentes(robot):
    p = _partida(robot)
    p.hon().update(deuda=2, impagos=1, embargo=1)
    p.uni()["deuda_infancia"] = 3
    assert DC.saldo(p) == 6
    servicios_urbanos.abrir(p)
    elegir(robot, "Casa de trabajo y prisión")
    elegir(robot, "Solicitar ingreso")
    elegir(robot, "No, seguir")
    assert not p.jus_preso()
    elegir(robot, "Solicitar ingreso")
    elegir(robot, "Sí, ingresar")
    _hasta_elegir(robot)
    robot.frames(2)
    assert p.jus_preso()["deudores"]
    assert "deudores" in p.app.pila[-1].titulo
    assert not p.jus()["ingresos"]
    caja = p.j.dinero
    elegir(robot, "Mercado, restaurante")
    elegir(robot, "Cocinar en el restaurante")
    _hasta_elegir(robot)
    assert not p.jus_preso() and DC.saldo(p) == 0 and p.hon()["impagos"] == 0
    assert p.j.dinero == caja + J.AJ.entero("taller_paga") - 6
    assert p.jus()["salida"] == -999


def test_no_entrar_con_orden_ni_con_juicio_apagado(robot):
    p = _partida(robot, justicia=False)
    p.hon()["deuda"] = 50
    CT.opcion(p).accion()
    m = p.app.pila[-1]
    elegir(robot, "Solicitar ingreso")
    assert p.app.pila[-1] is m
    p.cfg["justicia_carcel"] = True
    p.j.estrellas = 2
    elegir(robot, "Solicitar ingreso")
    assert p.app.pila[-1] is m and p.j.estrellas == 2 and not p.jus_preso()


def test_casa_una_plaza_y_una_deuda(robot):
    p = _partida(robot)
    p.hon()["deuda"] = 4
    antes = p.j.dinero
    CT.opcion(p).accion()
    elegir(robot, "Solicitar plaza")
    cama = fila(p, "Pedir cena").accion
    elegir(robot, "Preparar paquetes")
    assert p.j.dinero == antes + J.AJ.entero("taller_paga") - 4 and not DC.saldo(p)
    fila(p, "Ya usaste")
    p.j.sueno = 90.
    cama()
    assert p.j.sueno == 90.
    robot.tecla(pygame.K_ESCAPE)
    p.dia += 1
    elegir(robot, "Solicitar plaza")
    elegir(robot, "Pedir cena")
    assert p.j.sueno < 90. and not p.jus_preso()


def test_mercado_pagado_compras_ocio_y_sentencia_ordinaria(robot):
    p = _partida(robot)
    _condenar(robot, p, 9)
    p.reloj = 8 * 60
    preso = p.jus_preso()
    inicial = p.jus_salida_dia()
    dinero = p.j.dinero
    p.hon()["deuda"] = 1
    elegir(robot, "Mercado, restaurante")
    cocinar = fila(p, "Cocinar en el restaurante").accion
    elegir(robot, "Reponer el mercado")
    cocinar()
    assert preso["peculio"] == J.AJ.entero("taller_paga")
    elegir(robot, "Pagar deuda con el saldo")
    assert not DC.saldo(p) and p.jus_preso() is preso and p.jus_salida_dia() == inicial
    p.j.encima = []
    tienda, fruta = [o for o in p.app.pila[-1].opciones if o.texto.startswith("Puesto de")]
    assert "5 en venta" in fruta.texto
    assert "5 en venta" in tienda.texto
    tienda.accion()
    assert p._total(p.encima()) == 1 and p.j.dinero == dinero
    elegir(robot, "Restaurante.")
    assert "2 raciones" in fila(p, "Restaurante.").texto
    elegir(robot, "Sala de juegos")
    elegir(robot, "Teatro del patio")
    otro = Jugador()
    otro.de_dict(p.j.a_dict())
    datos = otro.justicia
    assert datos["cooperativa"]["dados"] == datos["cooperativa"]["teatro"] == p.dia
    saldo = preso["peculio"]
    robot.tecla(pygame.K_ESCAPE)
    tienda.accion()
    assert saldo == preso["peculio"] and p._total(p.encima()) == 1


def test_en_1929_el_guardia_separa_deudores_y_condena_local(robot):
    p = partida(robot)
    pasado(p)
    telefono(robot)
    principal = p.app.pila[-1]
    elegir(robot, "Prisión de época")
    prision = p.app.pila[-1]
    p.hon()["deuda"] = 2
    ir(robot, 1)
    fila(p, "Casa de trabajo")
    elegir(robot, "Mercado, restaurante")
    elegir(robot, "Ingresar voluntariamente")
    assert prision.d["deudores"] and not prision.d["turnos"]
    elegir(robot, "Cocinar en el restaurante")
    assert p.app.pila[-1] is principal and not prision.d.get("deudores") and not DC.saldo(p)


def test_tope_deuda_no_perdona_saldo_y_ningun_cobro_tras_salida(robot):
    p = _partida(robot)
    p.hon()["deuda"] = 2000
    CT.opcion(p).accion()
    elegir(robot, "Solicitar ingreso")
    elegir(robot, "Sí, ingresar")
    _hasta_elegir(robot)
    robot.frames(2)
    preso = p.jus_preso()
    assert p.jus_salida_dia() == p.dia + 7
    elegir(robot, "Mercado, restaurante")
    trabajo = fila(p, "Reponer el mercado").accion
    p.dia += 7
    p.reloj = 20 * 60
    assert p.jus_revisar()
    _hasta_elegir(robot)
    trabajo()
    assert not p.jus_preso() and not preso["peculio"] and DC.saldo(p) == 2000


def test_tras_fuga_comer_y_trabajar_sin_reingreso(robot):
    p, l = escapar(robot, False)
    sala = visitar(robot, p, l)
    sala.menu_estado(p)
    elegir(robot, "Mercado, restaurante")
    elegir(robot, "Cocinar en el restaurante")
    elegir(robot, "Restaurante.")
    assert sala.visita["peculio"] < J.AJ.entero("taller_paga")
    assert p.jus()["fugado"] and not p.jus_preso()


def test_pago_con_efectivo_y_cobro_exacto(robot):
    p = _partida(robot)
    p.hon()["deuda"] = 20
    p.j.dinero = 23
    CT.opcion(p).accion()
    elegir(robot, "Solicitar ingreso")
    elegir(robot, "Sí, ingresar")
    _hasta_elegir(robot)
    robot.frames(2)
    elegir(robot, "Mercado, restaurante")
    elegir(robot, "Pagar deuda con efectivo")
    _hasta_elegir(robot)
    assert not p.jus_preso() and DC.saldo(p) == 0 and p.j.dinero == 3


def test_taller_con_sobrante_solo_aplica_al_ingreso_civil(robot):
    p = _partida(robot)
    p.hon()["deuda"] = 2
    p.jus_ingresar(7, deudores=True)
    _hasta_elegir(robot)
    robot.frames(2)
    preso = p.jus_preso()
    assert MJ._trabajar(p, preso) == J.AJ.entero("taller_paga") - 2
    assert not DC.saldo(p) and preso["peculio"] == J.AJ.entero("taller_paga") - 2
    assert p.jus_revisar()
    _hasta_elegir(robot)
    assert not p.jus_preso()


def test_mercado_de_epoca_distingue_fechas_y_sin_deudas_no_hay_ingreso(robot):
    p = _partida(robot)
    assert not CT.opciones_epoca(p, {"id": "ac300000"}, {}, lambda: True, None)
    antiguas = CT.opciones_epoca(p, {"id": "410"}, {}, lambda: True, None)
    assert len(antiguas) == 1
    antiguas[0].accion()
    assert not any("cine" in o.texto or "deudores" in o.texto for o in p.app.pila[-1].opciones)
