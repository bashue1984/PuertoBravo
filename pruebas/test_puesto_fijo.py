"""La plaza de la base no es equipaje ni sustituye al vehículo cercano."""
import pygame
import pytest

from juego import puesto_fijo as P
from juego.entidades import Persona
from pruebas.ayudas.menus import elegir
from pruebas.test_sedes_recuperadas import _base_militar


def crear(robot):
    p, menu = _base_militar(robot)
    robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1] is p
    p.personas = []
    sitio = P._ubicacion(p)
    assert sitio is not None
    return p, sitio[0], sitio[1]


@pytest.mark.parametrize("trucos", [True, False])
def test_f_respeta_el_asiento_sin_vehiculo_ni_objetos(robot, trucos):
    p, x, l = crear(robot)
    p.cfg["permitir_trucos"] = trucos
    pos, inventario = p.pos(), dict(p.j.objetos)
    gps = p.gps
    robot.tecla(pygame.K_f)
    assert P.sentado(p) and p.j.veh is None and p.gps is gps
    p.tecla(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_f, mod=0, nueva_pulsacion=False))
    assert P.sentado(p)
    robot.tecla(pygame.K_UP)
    p.app.teclas.add(pygame.K_UP)
    p.caminar(.25)
    p.app.teclas.discard(pygame.K_UP)
    assert p.pos() == pos and p.j.objetos == inventario
    robot.tecla(pygame.K_f)
    assert not P.sentado(p) and p.pos() == pos
    assert p.j.objetos == inventario and p.j.veh is None


@pytest.mark.parametrize("tipo", ["civil", "banda", "policia", "enemigo"])
def test_cualquiera_puede_tomar_el_asiento_y_se_libera(robot, tipo):
    p, x, l = crear(robot)
    q = Persona(tipo, l.x, l.y, nombre="Mar")
    p.personas = [q]
    robot.tecla(pygame.K_f)
    P.actualizar(p)
    assert P.sentado(p)
    robot.tecla(pygame.K_f)
    p.t += 2
    P.actualizar(p)
    assert P._ocupacion(p) is q
    robot.tecla(pygame.K_f)
    assert P._ocupacion(p) is q and "Mar" in robot.dicho()
    p.t += 9
    assert P._ocupacion(p) is None
    robot.tecla(pygame.K_f)
    assert P.sentado(p)
    p.j.x += 20
    assert not P.sentado(p)


def test_el_vehiculo_tiene_prioridad_y_el_menu_permite_sentarse(robot):
    p, x, l = crear(robot)
    v = p.crear_vehiculo("sedan", *p.pos(), 0)
    v.propio, v.cerrado = True, False
    robot.tecla(pygame.K_f)
    assert p.j.veh is v and not P.sentado(p)
    p.salir_vehiculo(forzado=True)
    p.j.x, p.j.y = l.x, l.y
    p.sis.sedes.menu_lugar(p, l)
    elegir(robot, "Tomar asiento")
    assert P.sentado(p)
    x.pop("militar")
    assert not P.sentado(p)
    p.en_servidor = True
    assert not P.entrar(p)
