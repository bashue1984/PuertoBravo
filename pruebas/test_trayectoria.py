"""Los contratos del diario se juegan con L, Intro y F, sin adelantar el mundo de 1929."""
import json

import pygame

from juego import ciclo_vida as C, vidas_epocas as V
from pruebas.test_comunidades import elegir, fila
from pruebas.test_historica import partida
from pruebas.test_travesia_1912 import abrir


def carrera(robot):
    p = partida(robot)
    abrir(robot, p)
    elegir(robot, "Trabajar en cubierta")
    elegir(robot, "Vivir los años")
    return p


def tarea(robot, extra=False):
    p = robot.p
    s = p.app.pila[-1]
    robot.tecla(pygame.K_l)
    elegir(robot, "Servicio extra." if extra else "Encargo.")
    assert p.app.pila[-1] is s
    robot.tecla(pygame.K_RETURN)


def test_diecisiete_anios_de_diario_sin_repetir_pagos(robot):
    p = carrera(robot)
    t = V.actual(p)["titanic"]["trayectoria"]
    fecha = (p.dia, p.reloj)
    assert C.edad(p) == 19
    for anio in range(1913, 1929):
        assert t["anio"] == anio and str(anio) in p.app.pila[-1].titulo
        elegir(robot, "Trabajar en el vehículo")
        tarea(robot)
        tarea(robot)
        tarea(robot, extra=True)
        robot.tecla(pygame.K_f)
        obsoleta = fila(p, "Cobrar ").accion
        elegir(robot, "Cobrar ")
        dinero = p.j.dinero
        obsoleta()
        assert p.j.dinero == dinero and t["anio"] == anio + 1
        assert len(t["prensa"]) == anio - 1912
    assert t["fama"] == 100 and t["ingresos"] == 1680000
    assert p.j.dinero == 1680006 and C.edad(p) == 35
    elegir(robot, "Recortes de prensa")
    assert "1928" in p.app.pila[-1].opciones[0].texto
    robot.tecla(pygame.K_ESCAPE)
    elegir(robot, "Continuar en 1929")
    assert p.app.pila[-1] is p and p.mundo.id == "new_calder"
    assert (p.dia, p.reloj) == fecha and p.j.dinero == dinero and C.edad(p) == 35
    from juego import menus_historica
    menus_historica.abrir(p.sis.historica)
    assert "1680000" in fila(p, "Recortes de prensa").texto
    elegir(robot, "Recortes de prensa")
    assert len(p.app.pila[-1].opciones) == 17
    robot.tecla(pygame.K_ESCAPE)
    robot.tecla(pygame.K_ESCAPE)
    salir = p.lugares["pb_baul_new_calder"]
    p.cambiar_mapa("puerto_bravo", salir.x, salir.y)
    assert p.j.dinero == 50000
    abrir(robot, p)
    assert p.j.dinero == dinero and C.edad(p) == 35 and p.app.pila[-1] is p


def test_reanudar_a_mitad_de_encargo_y_saltar_solo_lo_pendiente(robot):
    p = carrera(robot)
    elegir(robot, "Trabajar en el vehículo")
    tarea(robot)
    robot.tecla(pygame.K_f)
    assert not any(o.texto.startswith("Cobrar ") for o in p.app.pila[-1].opciones)
    robot.tecla(pygame.K_ESCAPE)
    elegir(robot, "Repasar el año")
    elegir(robot, "Guardar partida")
    assert len(p.app.pila) >= 3
    robot.tecla(pygame.K_ESCAPE)
    datos = json.loads(json.dumps(p.a_dict(), allow_nan=False))
    p.app.empezar_partida(datos)
    q = robot.p
    q.app.pila[:] = [q]
    robot.frames(3)
    assert "1913" in q.app.pila[-1].titulo and C.edad(q) == 19
    elegir(robot, "Trabajar en el vehículo")
    tarea(robot)
    robot.tecla(pygame.K_f)
    elegir(robot, "Cobrar ")
    assert q.j.dinero == 10006 and C.edad(q) == 20
    elegir(robot, "Continuar en 1929")
    elegir(robot, "Ir a 1929")
    assert q.app.pila[-1] is q and C.edad(q) == 35 and q.j.dinero == 10006
    assert len(V.actual(q)["titanic"]["trayectoria"]["prensa"]) == 1


def test_inmortal_conserva_su_edad_y_el_periodico(robot):
    from pruebas.test_182_trucos import _poner
    p = partida(robot)
    p.cfg["permitir_trucos"] = True
    _poner(p, "inmortal")
    abrir(robot, p)
    elegir(robot, "Vivir los años")
    elegir(robot, "Trabajar en el vehículo")
    tarea(robot)
    tarea(robot)
    robot.tecla(pygame.K_f)
    elegir(robot, "Cobrar ")
    robot.tecla(pygame.K_ESCAPE)
    elegir(robot, "Ir a 1929")
    assert C.edad(p) == 18 and p.j.dinero == 10000
    assert V.actual(p)["titanic"]["trayectoria"]["fama"] > 0
