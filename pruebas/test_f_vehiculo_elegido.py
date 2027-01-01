"""F respeta la elección manual y no confunde un vehículo de inventario con otro de la calle."""
from types import SimpleNamespace

import pygame
import pytest

from juego import inventario, seleccion_robo as S, vehiculos_inventario as VI
from pruebas.ayudas import elegir
from pruebas.test_182_trucos import _partida, _poner
from pruebas.test_robo_seleccion import elegir as marcar
from pruebas.test_vehiculos_inventario import _coche, _guardar


def preparar(robot, remoto=True):
    p = _partida(robot, vida_realista=True, interiores_transporte=True,
                 menu_bajar_vehiculo=True, convertir_duplicados=False)
    _poner(p, "categorias_objetivo")
    if remoto:
        _poner(p, "entrar_en_cualquiera")
    p.j.estrellas = 5
    return p


@pytest.mark.parametrize("via", ["q", "tab", "b", "gps"])
@pytest.mark.parametrize("remoto", [True, False])
def test_f_respeta_la_ultima_eleccion_tras_guardar_otro(robot, via, remoto):
    p = preparar(robot, remoto)
    viejo = _coche(p, "patrulla", "Primero")
    _guardar(robot)
    assert viejo not in p.vehiculos and "patrulla" in VI.registros(p)
    x, y = p.pos()
    a = p.crear_vehiculo("utilitario", x, y, 1, None, "Anterior")
    a.propio = True
    b = p.crear_vehiculo("utilitario", x + (19 if remoto else 2), y, 1, None, "Segundo")
    b.cerrado = False
    marcar(robot, a, "tab" if via == "q" else "q")
    if via == "gps":
        p.fijar_gps(b.x, b.y, b.nombre, desvio=True, cosa=b)
    elif via == "b":
        marcar(robot, b, "tab")
        marcar(robot, a, "q")
        robot.tecla(pygame.K_b)
    else:
        marcar(robot, b, via)
    robot.tecla(pygame.K_f)
    assert robot.app.pila[-1].titulo == b.nombre
    elegir(robot, "Conducir")
    assert p.j.veh is b and not a.muerto
    robot.tecla(pygame.K_f)
    assert b.nombre in robot.app.pila[-1].titulo
    elegir(robot, "Sí")
    assert p.j.veh is None and a in p.vehiculos
    assert {m:f["nombre"] for m,f in VI.registros(p).items()} == {"patrulla": "Primero", "utilitario": "Segundo"}


def test_f_en_lista_de_inventario_y_bajar_no_recupera_el_gps_anterior(robot):
    p = preparar(robot)
    for modelo, nombre in (("patrulla", "Alfa"), ("utilitario", "Brisa")):
        _coche(p, modelo, nombre)
        _guardar(robot)
    calle = p.crear_vehiculo("sedan", p.j.x + 18, p.j.y, 1, None, "Faro")
    marcar(robot, calle, "q")
    inventario.abrir(p)
    elegir(robot, "Vehículos")
    menu = p.app.pila[-1]
    menu.i = next(i for i, o in enumerate(menu.opciones) if o.texto == "Brisa")
    robot.tecla(pygame.K_f, unicode="f")
    assert p.j.veh and p.j.veh.nombre == "Brisa" and p.j.veh.vehiculo_inventario == "utilitario"
    p.tecla(SimpleNamespace(key=pygame.K_f, mod=0, unicode="f", nueva_pulsacion=False, repeat=True))
    assert p.j.veh and p.j.veh.nombre == "Brisa"
    robot.tecla(pygame.K_f)
    assert p.j.veh is None and len(VI.registros(p)) == 2 and calle in p.vehiculos


def test_sin_entrada_remota_no_sube_a_un_vecino_si_el_elegido_esta_lejos(robot):
    p = preparar(robot, False)
    x, y = p.pos()
    a = p.crear_vehiculo("utilitario", x, y, 1, None, "Anterior")
    b = p.crear_vehiculo("sedan", x + 22, y, 1, None, "Elegido")
    marcar(robot, b, "tab")
    robot.tecla(pygame.K_f)
    assert p.j.veh is None and p.app.pila[-1] is p and a in p.vehiculos
    assert S.obtener_seleccion(p) is b


def test_vehiculo_eliminado_no_abre_un_menu_de_otro_a_distancia(robot):
    p = preparar(robot)
    x, y = p.pos()
    a = p.crear_vehiculo("utilitario", x + 1, y, 1, None, "Anterior")
    b = p.crear_vehiculo("sedan", x + 22, y, 1, None, "Elegido")
    marcar(robot, a, "q")
    marcar(robot, b, "tab")
    p.quitar_vehiculo(b)
    robot.tecla(pygame.K_f)
    assert p.j.veh is None and p.app.pila[-1] is p
    marcar(robot, a, "tab")
    robot.tecla(pygame.K_f)
    assert p.app.pila[-1].titulo == a.nombre
