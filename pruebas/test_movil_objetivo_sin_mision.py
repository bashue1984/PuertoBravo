"""El objetivo del móvil se puede leer sin misión, también tras abandonarla."""
import pygame
import pytest

from juego import i18n
from juego.menus import Menu
from pruebas.ayudas.menus import elegir
from pruebas.test_182_trucos import _partida


def preparar(robot, mision=False):
    p = _partida(robot, trucos=False, vida_realista=False, invulnerable=True)
    if mision:
        m = next(m for m in p.datos["misiones"] if m["id"] == "eo1")
        p.iniciar_mision(m)
        robot.saltar_dialogos()
        assert p.mision and p.mision["def"] is m
    else:
        p.abandonar_mision()
        assert p.mision is None
    return p


def abrir(robot):
    robot.tecla(pygame.K_m)
    menu = robot.app.pila[-1]
    assert isinstance(menu, Menu)
    assert any(o.texto == i18n.tr("Objetivo actual") for o in menu.opciones)
    return menu


def leer(robot, menu):
    robot.app.voz.registro.clear()
    elegir(robot, i18n.tr("Objetivo actual"))
    dicho = robot.dicho()
    assert dicho
    assert robot.app.pila[-1] is menu
    robot.tecla(pygame.K_DOWN)
    robot.tecla(pygame.K_F1)
    assert robot.app.pila[-1] is menu
    robot.tecla(pygame.K_ESCAPE)
    assert robot.app.pila[-1] is robot.p
    return dicho


@pytest.mark.parametrize("situacion", ["sin_mision", "abandonada", "menu_abierto", "sin_disponibles"])
def test_objetivo_del_movil_sin_mision_no_cierra_el_juego(robot, situacion):
    p = preparar(robot, mision=situacion in ("abandonada", "menu_abierto"))
    if situacion == "sin_disponibles":
        p.completadas[:] = [m["id"] for m in p.datos["misiones"]]
        assert not p.misiones_disponibles()
    if situacion == "abandonada":
        abrir(robot)
        elegir(robot, i18n.tr("Abandonar la misión en curso"))
        assert p.mision is None and robot.app.pila[-1] is p
    menu = abrir(robot)
    if situacion == "menu_abierto":
        p.abandonar_mision()
        assert robot.app.pila[-1] is menu and p.mision is None
    dicho = leer(robot, menu)
    prefijo = i18n.tr("No tienes ninguna misión en curso. Disponible: {titulo}, en {nombre_lugar}. Abre el móvil con M para marcarla en el GPS.").split("{titulo}")[0]
    assert prefijo in dicho or i18n.tr("Has completado todas las misiones de la historia. La ciudad es tuya.") in dicho
    assert p.mision is None


def test_objetivo_del_movil_con_mision_conserva_la_descripcion(robot):
    p = preparar(robot, mision=True)
    ms = p.mision
    titulo = ms["def"]["titulo"]
    menu = abrir(robot)
    dicho = leer(robot, menu)
    assert titulo in dicho and p.mision is ms


def test_objetivo_abandonado_guardado_y_recargado_se_puede_leer(robot):
    p = preparar(robot, mision=True)
    p.abandonar_mision()
    datos = p.a_dict()
    robot.app.empezar_partida(datos)
    robot.saltar_dialogos()
    assert robot.p.mision is None
    menu = abrir(robot)
    leer(robot, menu)


def test_fila_en_curso_obsoleta_no_reanuda_una_mision_abandonada(robot):
    p = preparar(robot, mision=True)
    abrir(robot)
    elegir(robot, i18n.tr("Misiones disponibles"))
    menu = robot.app.pila[-1]
    prefijo = i18n.tr("En curso: {titulo}. {v}").split("{titulo}")[0]
    assert any(o.texto.startswith(prefijo) for o in menu.opciones)
    p.abandonar_mision()
    robot.app.voz.registro.clear()
    elegir(robot, prefijo)
    assert p.mision is None and robot.dicho()
    assert robot.app.pila[-1] is p or robot.app.pila[-1] is menu
    robot.tecla(pygame.K_m) if robot.app.pila[-1] is p else robot.tecla(pygame.K_ESCAPE)
    assert isinstance(robot.app.pila[-1], Menu)
