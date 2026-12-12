"""Foro 1057 y 1058 (1.8.6): comprar varios de una vez (Mayúsculas Intro) y escribir la cantidad en el banco y el cajero."""
import pygame

from juego.menus import EntradaTexto, Menu, Opcion


def _escribir(robot, texto):
    e = robot.app.pila[-1]
    assert isinstance(e, EntradaTexto)
    e.texto = texto
    e.tecla(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN, mod=0, unicode=""))


def test_mayusculas_intro_pide_cuantos(robot):
    p = robot.nueva_partida()
    hechos = []
    m = Menu(robot.app, "Tienda", [Opcion("Bidón", lambda: hechos.append(1), varios=lambda n: hechos.append(n))])
    robot.app.abrir(m)
    m.tecla(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN, mod=pygame.KMOD_SHIFT, unicode=""))
    _escribir(robot, "120")
    assert hechos == [120]


def test_comprar_varios_botiquines(robot):
    from juego import menus_lugar
    p = robot.nueva_partida()
    p.j.dinero = 100000
    antes = int(p.j.objetos.get("botiquin", 0))
    o = menus_lugar._comprar_objeto(p, "botiquin")
    o.varios(30)
    assert p.j.objetos["botiquin"] == antes + 30


def test_banco_otra_cantidad(robot):
    p = robot.nueva_partida()
    l = next(l for l in p.lugares.values() if l.tipo == "banco")
    p.j.dinero, p.j.banco = 5000, 0
    from juego import menus_lugares
    menus_lugares.banco(p, l)
    m = robot.app.pila[-1]
    next(o for o in m.opciones if o.texto == "Ingresar otra cantidad").accion()
    _escribir(robot, "1234")
    assert p.j.banco == 1234 and p.j.dinero == 5000 - 1234
