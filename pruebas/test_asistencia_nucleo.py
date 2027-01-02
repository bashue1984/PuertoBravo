"""Invitaciones sin cambiar al protagonista de mapa ni salir del vehículo o del trabajo."""
import json

import pygame
import pytest

from juego import bodas_nucleo as B, invitados_nucleo as I, menus_iglesia, nucleo_estado as NE
from pruebas.test_181_justicia_carcel import _elegir, _textos
from pruebas.test_183_foro_c import _veh
from pruebas.test_bodas_nucleo import _alta
from pruebas.test_iniciativas_nucleo import _dos


def _opcion(robot, p, opcion):
    p.sis.nucleo.menu()
    _elegir(robot, "Asistencia a las bodas del núcleo")
    _elegir(robot, opcion)
    assert any(o.startswith("Asistencia a las bodas del núcleo: " + opcion) for o in _textos(robot))
    robot.tecla(pygame.K_ESCAPE)


def _enlace(p):
    return B._registrar(p, NE.contacto(p, "Clara"), NE.contacto(p, "Teresa"))


@pytest.mark.parametrize("opcion,modo,entrada,salida", [
    ("Que me traigan y me devuelvan", "presencia", "junto a la pareja", "al lugar donde estabas"),
    ("Asistir en espíritu", "espiritu", "Tu cuerpo queda a salvo", "Vuelves a tu cuerpo"),
    ("Seguir la boda por teléfono", "telefono", "por teléfono", "llamada de la boda ha terminado")])
def test_vuelta_a_la_tarea_y_al_vehiculo(robot, opcion, modo, entrada, salida):
    p = _dos(robot)
    assert I._modo(p) == "presencia"
    _opcion(robot, p, opcion)
    robot.app.cfg["voces_seguidas"] = False
    v = _veh(p, "sedan")
    p._subir(v, False, callar=True)
    p.empezar_pizzas()
    tarea = p.trabajo
    assert tarea and p.j.veh is v
    _enlace(p)
    robot.frames(1)
    escena = p.app.pila[-1]
    assert isinstance(escena, menus_iglesia.Ceremonia) and "Clara y Teresa" in escena.titulo
    antes = p.mundo, p.pos(), v.x, v.y, p.reloj, p.j.dinero, p.j.salud, p.j.pareja
    robot.frames(4)
    robot.tecla(pygame.K_RETURN)
    assert entrada in robot.dicho()
    for _ in range(5):
        robot.tecla(pygame.K_RETURN)
    assert salida in robot.dicho() and p.app.pila[-1] is p
    boda, = B._uniones(p)
    assert boda["testigo"] and boda["asistencia"] == modo
    assert antes == (p.mundo, p.pos(), v.x, v.y, p.reloj, p.j.dinero, p.j.salud, p.j.pareja)
    assert p.j.veh is v and p.trabajo is tarea
    robot.frames(1)
    assert p.app.pila[-1] is p


def test_invitacion_aplazada_y_escape_sin_repetir_ni_cancelar_boda(robot):
    p = _dos(robot)
    p.sis.nucleo.menu()
    _enlace(p)
    menu = robot.app.pila[-1]
    robot.frames(2)
    assert robot.app.pila[-1] is menu
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    p = robot.p
    p.app.pila[:] = [p]
    robot.frames(1)
    assert isinstance(p.app.pila[-1], menus_iglesia.Ceremonia)
    robot.tecla(pygame.K_ESCAPE)
    robot.frames(3)
    assert p.app.pila == [p] and len(B._uniones(p)) == 1
    assert not B._uniones(p)[0].get("invitacion")


@pytest.mark.parametrize("privada", [True, False])
def test_rechazar_con_relato_y_testigos_persistentes(robot, privada):
    p = _dos(robot)
    _alta(p, "Roberto", "h", "h")
    _opcion(robot, p, "No asistir")
    p.sis.nucleo.estado()["invitar_bodas"] = not privada
    assert "Te han enviado un relato" in _enlace(p)
    robot.frames(3)
    assert p.app.pila == [p]
    p.sis.nucleo.estado()["ultima_boda"] = []
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    p = robot.p
    p.app.pila[:] = [p]
    assert I._modo(p) == "no"
    p.sis.nucleo.menu()
    _elegir(robot, "Relatos de bodas del núcleo")
    _elegir(robot, "Día ")
    texto = " ".join(_textos(robot))
    assert "Clara:" in texto and "Teresa:" in texto and "los anillos" in texto and "Brindamos" in texto
    assert ("en privado" in texto) == privada and ("Roberto" in texto) != privada
