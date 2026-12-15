"""Lugares desde una habitación, una visita y la prisión en la que ya estás."""
import copy
import math
from types import SimpleNamespace

import pygame
import pytest

from ayudas import elegir
from juego import justicia as J, menus_juego as MJ, menus_trucos as MT, sistemas
from juego import trucos as T, trucos_justicia
from juego.menus import Menu
from pruebas.test_182_trucos import _partida, _poner
from pruebas.test_lugares_recintos import seleccionar
from pruebas.test_plano_prision import _adulto
from pruebas.test_prision_prologo import entrar


def _recorrer(robot, visita):
    p = _partida(robot)
    lugar = p.lugares[J.PRISION if visita else "casa_abuela"]
    if p.mundo.id != lugar.mapa:
        p.cambiar_mapa(lugar.mapa, lugar.x, lugar.y)
    p.j.x, p.j.y = lugar.x, lugar.y
    if visita:
        _poner(p, "explorar_recintos_justicia")
        assert trucos_justicia.abrir(p, lugar)
        elegir(robot, "Recorrer el recinto de justicia")
    else:
        MJ._casa(p, lugar)
        elegir(robot, "Recorrer la casa por dentro")
    interior = p.app.pila[-1]
    assert isinstance(interior, sistemas.Interior) and not p.jus_preso()
    robot.tecla(pygame.K_RIGHT)
    assert interior.i == 1
    return p, interior


def _comprobar_gps(robot, p, interior):
    antes = tuple(p.app.pila)
    objetivo = max(p.mundo.lugares.values(), key=lambda l: math.dist(p.pos(), (l.x, l.y)))
    p.cancelar_gps()
    seleccionar(robot, p, objetivo.id)
    assert tuple(p.app.pila) == antes and interior.i == 1, "CONSERVAR_HABITACION"
    assert p.gps and p.gps["dest"] == (objetivo.x, objetivo.y), "DESTINO_INTERIOR"
    robot.tecla(pygame.K_ESCAPE)
    assert tuple(p.app.pila) == antes[:-1] and not p.jus_preso()


@pytest.mark.parametrize("visita", [False, True])
def test_lugares_marca_el_gps_sin_salir_de_la_habitacion(robot, visita):
    p, interior = _recorrer(robot, visita)
    _comprobar_gps(robot, p, interior)


def test_control_detecta_un_destino_ignorado(robot, monkeypatch):
    p, interior = _recorrer(robot, False)
    monkeypatch.setattr(p, "gps_a_lugar", lambda *args, **kw: None)
    with pytest.raises(AssertionError, match="DESTINO_INTERIOR"):
        _comprobar_gps(robot, p, interior)


def test_si_al_cerrar_aparece_otra_pregunta_se_conservan_las_capas(robot):
    p, interior = _recorrer(robot, False)
    robot.tecla(pygame.K_m)
    elegir(robot, "Lugares y GPS")
    grupos = p.app.pila[-1]
    elegir(robot, "Todos los lugares")
    lista = p.app.pila[-1]
    nueva = Menu(p.app, "Otra decisión", [], escapable=False)
    lista.al_cerrar = lambda: p.app.abrir(nueva)
    lista.i = next(i for i, o in enumerate(lista.opciones) if getattr(o, "lugar", None) is not None)
    gps = copy.deepcopy(p.gps)
    robot.tecla(pygame.K_RETURN)
    assert p.app.pila[-2:] == [grupos, nueva] and interior in p.app.pila
    assert p.gps == gps


def _ir(robot, p, lugar):
    p.cfg["permitir_trucos"] = True
    p.tru()["avisado"] = True
    robot.tecla(pygame.K_m)
    elegir(robot, "Trucos")
    ficha = T.POR_ID["ir_a_lugar"]
    categoria = next(c for c in T.categorias_con_trucos() if c["id"] == ficha["categoria"])
    elegir(robot, categoria["nombre"])
    elegir(robot, ficha["nombre"])
    if lugar.mapa != p.mundo.id:
        elegir(robot, "Otras localidades")
        destino = p.mapas[lugar.mapa]
        nombre = destino.nombre
        # Comprobar también la época anunciada, sin confundir dos localidades del mismo nombre.
        if destino.epoca != p.mundo.epoca:
            nombre += ", en " + (str(destino.epoca) if destino.epoca else "el presente")
        elegir(robot, nombre + ".")
    elegir(robot, "Todos los lugares")
    m = p.app.pila[-1]
    m.i = next(i for i, o in enumerate(m.opciones) if getattr(o, "lugar", None) is lugar)
    robot.tecla(pygame.K_RETURN)


def _comprobar_prision(robot, p, s):
    antes = copy.deepcopy((p.jus_preso(), p.dia, p.reloj, p.gps, s.xy, p.j.dinero))
    gente = tuple(s.gente)
    _ir(robot, p, s.l)
    assert p.app.pila[-1] is s and p._combate_interior is s and not s.terminada, "MISMO_MODULO"
    assert p.jus_preso() is s.ingreso and tuple(s.gente) == gente
    assert (p.jus_preso(), p.dia, p.reloj, p.gps, s.xy, p.j.dinero) == antes
    assert "Estás en la Prisión de Monteferro" in robot.dicho()
    robot.tecla(pygame.K_ESCAPE)
    assert isinstance(p.app.pila[-1], Menu)


@pytest.mark.parametrize("caso", ["prologo", "preventiva", "condena"])
def test_ir_al_momento_a_la_prision_actual_conserva_el_modulo(robot, caso):
    p, s = entrar(robot) if caso == "prologo" else _adulto(robot, preventiva=caso == "preventiva")
    _comprobar_prision(robot, p, s)


def test_control_detecta_prision_reabierta(robot, monkeypatch):
    p, s = entrar(robot)
    monkeypatch.setattr(MT, "justicia", SimpleNamespace(PRISION="otro_lugar"))
    with pytest.raises(AssertionError, match="MISMO_MODULO"):
        _comprobar_prision(robot, p, s)


def test_sin_condena_el_truco_sigue_llevando_a_monteferro(robot):
    p = _partida(robot)
    lugar = p.lugares[J.PRISION]
    assert p.mundo.id != lugar.mapa
    _ir(robot, p, lugar)
    assert p.app.pila[-1] is p and not p.jus_preso()
    assert p.mundo.id == lugar.mapa and math.dist(p.pos(), (lugar.x, lugar.y)) < 15
