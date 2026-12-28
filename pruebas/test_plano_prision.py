"""Puertas transitables, límites de Monteferro y vuelta al menú judicial."""
import copy
import math

import pygame
import pytest

from juego import i18n, justicia as J, menus_juego, prision_prologo as PP
from juego.menus import Menu
from pruebas.test_181_justicia_carcel import _elegir
from pruebas.test_prision_prologo import entrar


def test_se_puede_llegar_a_pie_a_cada_puerta_y_servicio(robot):
    p, s = entrar(robot)
    plano = s.mundo.plano
    assert len(plano.puntos) == 14 and plano.por_id["taquilla"]["accion"] == "taquilla"
    for z in plano.puntos:
        ruta = s.mundo.ruta(*s.xy, z["x"], z["y"])
        assert ruta[-1] == (z["x"], z["y"])
        assert all(s.mundo.transitable(*punto) for punto in ruta)
        assert all(math.dist(a, b) == 1 for a, b in zip(ruta, ruta[1:]))
    for y in (36, 56):
        assert s.mundo.transitable(50, y) and not s.mundo.transitable(40, y)
    for x, y in ((40, 31), (60, 31), (31, 60), (69, 60), (50, 69)):
        assert not s.mundo.transitable(x, y)
    p.cfg["movimiento"] = "brujula"
    s.xy = (40., 54.)
    robot.frames(60, mantener=(pygame.K_UP,))
    assert s.xy[1] < 55
    s.xy = (50., 54.)
    robot.frames(120, mantener=(pygame.K_UP,))
    assert s.xy[1] > 57 and p.app.pila[-1] is s


@pytest.mark.parametrize("guardia,meta", [(True, "oeste"), (False, "patio")])
def test_personas_cruzan_por_la_puerta_y_llegan_al_destino(robot, guardia, meta):
    p, s = entrar(robot)
    q = next(o for o in s.gente if o.prision_guardia == guardia)
    ruta = s.ruta_guardias if guardia else s.ruta
    q.prision_ruta = inicio = next(i for i, z in enumerate(ruta) if z["id"] == meta)
    s.posiciones[q] = (40., 50.)
    cruzo = False
    with s.contexto():
        for _ in range(1600):
            assert s.turno_prision(q, .05)
            assert s.mundo.transitable(q.x, q.y)
            if abs(q.y - (36 if guardia else 56)) < 1:
                assert 47 < q.x < 53
                cruzo = True
            if q.prision_ruta != inicio:
                break
        assert cruzo and q.prision_ruta != inicio
        assert q.dist(ruta[inicio]["x"], ruta[inicio]["y"]) < 1.


def test_guia_a_pie_cancelable_y_lista_de_lugares_no_atrapa(robot):
    p, s = entrar(robot)
    inicio = s.xy
    robot.tecla(pygame.K_g)
    _elegir(robot, "Cancela exterior este")
    assert p.app.pila[-1] is s and s.xy == inicio and s.destino["id"] == "este"
    robot.tecla(pygame.K_TAB)
    assert "Cancela exterior este" in robot.dicho()
    robot.tecla(pygame.K_g)
    _elegir(robot, "Dejar de seguir")
    assert s.destino is None and p.app.pila[-1] is s
    menus_juego.lista_lugares(p)
    _elegir(robot, "Todos los lugares")
    m = p.app.pila[-1]
    m.i = next(i for i, op in enumerate(m.opciones) if getattr(op, "lugar", None) is s.l)
    robot.tecla(pygame.K_RETURN)
    assert p.app.pila[-1] is s and s.xy == inicio and p.jus_preso() is s.ingreso
    robot.tecla(pygame.K_ESCAPE)
    _elegir(robot, "Volver a caminar")
    assert p.app.pila[-1] is s


def test_cancelas_vallas_y_puertas_no_abren_una_salida_anticipada(robot):
    p, s = entrar(robot)
    dia = p.jus_salida_dia()
    s.xy = (50., 36.)
    robot.tecla(pygame.K_RETURN)
    assert p.app.pila[-1].opciones[0].texto == "Forzar la cerradura"
    robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1] is s and not s.ingreso.get("puerta_forzada") and p.jus_salida_dia() == dia
    for nombre, texto in (("oeste", "Primero fuerza la puerta"), ("este", "Primero fuerza la puerta"),
                          ("entrada_patio", "entrar al patio"), ("valla_norte", "valla cierra")):
        z = s.mundo.plano.por_id[nombre]
        s.xy = (z["x"], z["y"])
        robot.tecla(pygame.K_RETURN)
        assert texto in robot.dicho()
        assert p.app.pila[-1] is s and p.jus_salida_dia() == dia and p.jus_preso() is s.ingreso


def test_circuito_comparte_el_ejercicio_diario_y_respeta_horario(robot):
    p, s = entrar(robot)
    s.xy = (50., 60.)
    p.reloj = 0
    robot.tecla(pygame.K_g)
    _elegir(robot, "Hacer el circuito")
    assert s.destino is None and "ejercicio" not in s.ingreso["hoy"]
    p.reloj = J.AJ.entero("patio_desde") * 60
    assert p.jus_abierto("patio") is None
    robot.tecla(pygame.K_g)
    _elegir(robot, "Hacer el circuito")
    for x in (32, 68, 50):
        assert s.destino["x"] == x
        s.xy = (x, 60.)
        s.orientar()
    assert s.ingreso["hoy"]["ejercicio"] == p.dia and s.destino is None
    robot.tecla(pygame.K_g)
    _elegir(robot, "Hacer el circuito")
    assert "ya has hecho ejercicio" in robot.dicho() and s.destino is None


def _adulto(robot, preventiva=False):
    p = robot.nueva_partida()
    p.cfg["justicia_carcel"] = True
    p.jus_ingresar(3, preventiva=preventiva)
    robot.tecla(pygame.K_ESCAPE)
    p.jus_actualizar(.05)
    assert isinstance(p._jus_menu, Menu) and p.app.pila[-1] is p._jus_menu
    _elegir(robot, "Recorrer la prisión a pie")
    s = p.app.pila[-1]
    assert isinstance(s, PP.Escena) and not s.prologo and p._jus_menu is None
    return p, s


@pytest.mark.parametrize("preventiva", [True, False])
def test_adulto_conserva_el_ingreso_al_volver_y_al_cargar(robot, preventiva):
    p, s = _adulto(robot, preventiva)
    assert any(q.prision_guardia for q in s.gente)
    assert any(not q.prision_guardia for q in s.gente)
    s.xy = (40., 32.)
    robot.tecla(pygame.K_RETURN)
    assert p.jus_preso() is s.ingreso
    robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1] is p._jus_menu and s.terminada
    _elegir(robot, "Recorrer la prisión a pie")
    otro = p.app.pila[-1]
    assert otro.ingreso is s.ingreso and otro.xy == s.xy
    datos = copy.deepcopy(p.a_dict())
    p.app.empezar_partida(datos)
    p = robot.p
    p.jus_actualizar(.05)
    _elegir(robot, "Recorrer la prisión a pie")
    nuevo = p.app.pila[-1]
    assert nuevo.xy == (40., 32.) and nuevo.ingreso["preventiva"] == preventiva
    assert nuevo.ingreso["dias"] == 3 and not PP.prision(p)


def test_salida_adulta_desde_la_cancela_paga_una_vez(robot):
    p, s = _adulto(robot)
    s.xy = (60., 32.)
    dinero = p.j.dinero
    s.ingreso["peculio"] = 120
    p.dia = p.jus_salida_dia()
    p.reloj = J.AJ.entero("salida_hora") * 60
    robot.tecla(pygame.K_RETURN)
    assert s.terminada and s not in p.app.pila
    robot.tecla(pygame.K_ESCAPE)
    assert p.jus_preso() is None and p.j.dinero == dinero + 120
    p.jus_actualizar(.05)
    assert p._jus_menu is None and p.j.dinero == dinero + 120


def test_puntos_del_plano_en_ingles(monkeypatch):
    monkeypatch.setenv("PUERTOBRAVO_IDIOMA", "en")
    try:
        i18n.cargar()
        assert i18n.tr("Recorrer la prisión a pie") == "Explore the prison on foot"
        assert i18n.tr("Cancela exterior oeste") == "West outer gate"
    finally:
        monkeypatch.setenv("PUERTOBRAVO_IDIOMA", "es")
        i18n.cargar()
