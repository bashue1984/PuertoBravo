"""Purchased hyperdrive ownership, native menus, save options and local boundaries."""
import copy
from types import SimpleNamespace

import pygame
import pytest

from juego import hiperimpulso as H, menus_juego
from pruebas.test_182_trucos import _partida
from pruebas.test_cheats_inventario import _elegir
from pruebas.test_movilidad_integracion import _junto, _cerrar


def test_menu_de_opciones_ofrece_tres_modos_sin_regalar_equipo(robot):
    from pruebas.test_183_opciones_dependientes import _opciones, _seccion, _ir
    p = _partida(robot, trucos=False)
    p.cfg["vuelo_descenso"] = "seguro"
    _opciones(robot)
    menu = _seccion(robot, "Movimiento y conducción")
    _ir(menu, "Descent with F")
    robot.tecla(pygame.K_RIGHT)
    assert p.cfg["vuelo_descenso"] == "caida"
    robot.tecla(pygame.K_RIGHT)
    assert p.cfg["vuelo_descenso"] == "hiperimpulso" and not H.tiene(p)
    robot.tecla(pygame.K_RIGHT)
    assert p.cfg["vuelo_descenso"] == "seguro" and not H.tiene(p)


def test_compra_nativa_inventario_unico_y_guardado_de_equipo_y_modo(robot):
    p = _partida(robot, trucos=False)
    p.reloj = 12 * 60
    tienda = next(l for l in p.lugares.values() if l.tipo == "nautica" and not l.get("requiere"))
    _junto(p, tienda)
    p.j.dinero = H.PRICE + 91
    menus_juego.lugar(p, tienda)
    _elegir(robot, "Buy portable hyperdrive")
    assert p.j.dinero == 91 and p.j.objetos[H.OBJETO] == 1 and H.disponible(p)
    assert not p.cfg["permitir_trucos"]
    assert not H.comprar(p) and p.j.dinero == 91 and p.j.objetos[H.OBJETO] == 1
    _cerrar(robot)
    robot.tecla(pygame.K_i)
    _elegir(robot, "Herramientas y equipo")
    assert sum(o.texto == "Portable hyperdrive" for o in p.app.pila[-1].opciones) == 1
    _cerrar(robot)
    p.cfg["vuelo_descenso"] = "hiperimpulso"
    assert menus_juego.escribir_ranura(p, "7")
    datos = menus_juego.leer_ranura("7")
    assert datos["opciones_juego"]["vuelo_descenso"] == "hiperimpulso"
    p.cfg["vuelo_descenso"] = "seguro"
    p.cfg["opciones_partida"] = "recuperar"
    assert menus_juego.cargar(p.app, "7")
    assert robot.p.j.objetos[H.OBJETO] == 1 and H.disponible(robot.p)
    assert robot.p.cfg["vuelo_descenso"] == "hiperimpulso" and robot.p.j.dinero == 91


def test_sin_dinero_no_crea_equipo_ni_activa_trucos(robot):
    p = _partida(robot, trucos=False)
    p.j.dinero = H.PRICE - 1
    assert not H.comprar(p)
    assert p.j.dinero == H.PRICE - 1 and not H.tiene(p) and not H.disponible(p)
    assert not p.cfg["permitir_trucos"]


@pytest.mark.parametrize("cambio", ["actor", "posicion", "partida"])
def test_compra_antigua_no_cobra_a_otro_contexto(robot, cambio):
    p = _partida(robot, trucos=False)
    p.j.dinero = H.PRICE + 5
    accion = H.opciones_tienda(p)[0].accion
    if cambio == "actor":
        p.j = copy.deepcopy(p.j)
    elif cambio == "posicion":
        p.j.x += 100
    else:
        p.app.volver_al_menu()
        robot.nueva_partida()
    saldo = p.j.dinero
    assert accion() is False and p.j.dinero == saldo and not H.tiene(p)


def test_unidad_sigue_al_jugador_y_no_funciona_en_red(robot):
    p = _partida(robot, trucos=False)
    p.j.dinero = H.PRICE
    assert H.comprar(p)
    v = p.crear_vehiculo("sedan", *p.pos(), 0, None)
    p._subir(v, False, callar=True)
    assert H.disponible(p)
    p.salir_vehiculo()
    assert H.disponible(p) and p.j.objetos[H.OBJETO] == 1
    p.j.objetos.pop(H.OBJETO)
    p._subir(v, False, callar=True)
    assert not H.disponible(p)
    p.j.objetos[H.OBJETO] = 1
    for modo in ("servidor", "amigos", "pendiente"):
        p.en_servidor = modo == "servidor"
        p.red = SimpleNamespace(conectado=True) if modo == "amigos" else None
        p.app.enlace = object() if modo == "pendiente" else None
        try:
            assert not H.disponible(p) and H.tiene(p)
            assert not H.comprar(p) and H.opciones_tienda(p) == []
        finally:
            p.en_servidor, p.red, p.app.enlace = False, None, None
    assert H.disponible(p)
