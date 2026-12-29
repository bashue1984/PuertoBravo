"""Simulación local del escudo. Los cierres del libro no mueven el reloj de la partida."""
import json

import pygame

from juego import fondo_corona as F
from pruebas.test_comunidades import elegir, fila
from pruebas.test_historica import partida


def pais(fondos=0, ingresos=0):
    return dict(nombre="España", fondos=fondos, ingresos=ingresos, servicios=False, escudo={})


def abrir(p, estado, activo=lambda: True):
    entrada, = F.opciones(p, estado, activo)
    assert entrada.texto == "Libro público del escudo"
    entrada.accion()
    m = p.app.pila[-1]
    entrada.accion()
    assert p.app.pila[-1] is m
    return estado["escudo"]


def test_escudo_desde_el_primer_dia_sin_recargos_y_tope_por_pais(robot):
    p = partida(robot)
    a, b = pais(19), pais(95_000_000, 5_000_000)
    dia = p.dia
    e = abrir(p, a)
    assert e["saldo"] == 50_000_000 and e["mes"] == e["dia"] == 1
    assert fila(p, "España. Escudo activo")
    viejo = fila(p, "Cerrar el mes").accion
    elegir(robot, "Cerrar el mes")
    viejo()
    assert e["mes"] == 2 and a["fondos"] == 19 and e["saldo"] == 50_000_000
    robot.tecla(pygame.K_ESCAPE)
    otro = abrir(p, b)
    elegir(robot, "Cerrar el mes")
    assert otro["saldo"] == 47_500_000 and b["fondos"] == 97_500_000
    assert p.dia == dia and p.j.dinero == 50000
    assert e["saldo"] == 50_000_000 and e["mes"] == 2


def test_ayuda_unica_y_beneficio_neto_al_cierre_del_dia_incluso_tras_guardar(robot):
    p = partida(robot)
    estado = pais(1_000, 200)
    e = abrir(p, estado)
    vieja = fila(p, "Ayuda local en alimentos").accion
    elegir(robot, "Ayuda local en alimentos")
    vieja()
    assert e["especie"] == 100_000
    elegir(robot, "Organizar una función")
    assert e["funciones"] == 0 and e["pendiente"] == 15_000
    robot.tecla(pygame.K_ESCAPE)
    estado = json.loads(json.dumps(estado))
    e = abrir(p, estado)
    viejo = fila(p, "Cerrar el día").accion
    elegir(robot, "Cerrar el día")
    viejo()
    assert e["dia"] == 2 and e["funciones"] == 15_000 and not e["pendiente"]
    assert e["saldo"] == 49_885_000 and p.j.dinero == 50_000
    elegir(robot, "Organizar una función")
    elegir(robot, "Cerrar el mes")
    assert e["mes"] == 2 and e["dia"] == 1 and estado["fondos"] == 1_140
    assert e["cuotas"] == 60 and e["saldo"] == 49_869_940
    assert fila(p, "Ayuda local en alimentos")
    e["dia"] = 30
    p.app.pila[-1].refrescar(False)
    elegir(robot, "Cerrar el día")
    assert (e["mes"], e["dia"]) == (3, 1) and estado["fondos"] == 1_273


def test_saldo_final_y_servicios_solo_cuando_corresponden(robot):
    p = partida(robot)
    estado = pais(50_000_000)
    estado["escudo"].update(saldo=42, cuotas=49_999_958)
    e = abrir(p, estado)
    elegir(robot, "Cerrar el mes")
    assert e["saldo"] == 0 and e["cuotas"] == 50_000_000 and estado["fondos"] == 49_999_958
    elegir(robot, "Cerrar el mes")
    assert estado["fondos"] == 49_999_958
    estado["servicios"] = True
    elegir(robot, "Cerrar el mes")
    aportado = 49_999_958 // 20
    assert estado["fondos"] == 49_999_958 - aportado
    assert e["vivienda"] + e["suministros"] + e["sanidad"] == aportado
    assert min(e["vivienda"], e["suministros"], e["sanidad"]) > 0


def test_patrocinio_confirmado_y_solo_con_efectivo_vigente(robot):
    p = partida(robot)
    vigente = [True]
    estado = pais(1_000)
    e = abrir(p, estado, lambda: vigente[0])
    p.j.banco = 100_000_000
    fila(p, "Pagar de mi bolsillo").accion()
    assert e["saldo"] == 50_000_000 and p.j.dinero == 50_000
    p.j.dinero = 51_000_000
    elegir(robot, "Pagar de mi bolsillo")
    robot.tecla(pygame.K_ESCAPE)
    assert e["saldo"] == 50_000_000 and p.j.dinero == 51_000_000
    elegir(robot, "Pagar de mi bolsillo")
    vieja = fila(p, "Sí, pagar").accion
    vigente[0] = False
    vieja()
    assert e["saldo"] == 50_000_000 and p.j.dinero == 51_000_000
    vigente[0] = True
    p.j.dinero = 1
    vieja()
    assert e["saldo"] == 50_000_000 and p.j.dinero == 1
    assert fila(p, "Pagar de mi bolsillo")
    p.j.dinero = 51_000_000
    elegir(robot, "Pagar de mi bolsillo")
    antigua = fila(p, "Sí, pagar").accion
    elegir(robot, "Sí, pagar")
    antigua()
    assert e["saldo"] == 0 and e["patrocinio"] == 50_000_000 and p.j.dinero == 1_000_000
    assert estado["fondos"] == 1000 and p.j.banco == 100_000_000
