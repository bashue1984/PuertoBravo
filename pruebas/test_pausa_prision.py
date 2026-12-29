"""Pausa y actividades de Monteferro comparten el mismo ingreso y el mismo reloj."""
import pygame
import pytest

from juego import i18n, justicia, menus_juego, menus_justicia, prision_prologo
from pruebas.test_181_justicia_carcel import _elegir, _textos
from pruebas.test_plano_prision import _adulto
from pruebas.test_prision_prologo import entrar


def actividades(robot, p):
    assert _textos(robot).count("Menú de prisión") == 1
    _elegir(robot, "Menú de prisión")
    m = robot.app.pila[-1]
    assert m is p._jus_menu and isinstance(m, menus_justicia.MenuPrision)
    assert m.ingreso is p.jus_preso()
    for titulo in ("Salir al patio", "Ir al comedor", "Trabajar en el taller", "Tus compañeros", "Recorrer la prisión"):
        assert any(t.startswith(titulo) for t in _textos(robot))


@pytest.mark.parametrize("desde_pausa", [False, True])
def test_primer_ingreso_vuelve_al_mismo_recinto_sin_adelantar_el_reloj(robot, desde_pausa):
    p, sala = entrar(robot)
    sala.xy = (40., 50.)
    p.reloj = 13 * 60
    original = list(robot.app.pila)
    antes = p.dia, p.reloj, sala.xy, sala.ingreso["dias"]
    robot.tecla(pygame.K_ESCAPE)
    if desde_pausa:
        _elegir(robot, "Salir al menú de pausa")
        assert robot.app.pila[-1].titulo == "Pausa"
    m = robot.app.pila[-1]
    m.i = _textos(robot).index("Menú de prisión")
    robot.tecla(pygame.K_F1)
    assert "el comedor" in p.app.voz.registro[-1]
    actividades(robot, p)
    assert robot.app.pila[:-1] == original
    assert (p.dia, p.reloj, sala.xy, sala.ingreso["dias"]) == antes
    robot.tecla(pygame.K_ESCAPE)
    assert robot.app.pila[-1].titulo == "Pausa"
    actividades(robot, p)
    _elegir(robot, "Recorrer la prisión")
    assert robot.app.pila == original and not sala.terminada and p._jus_menu is None
    assert (p.dia, p.reloj, sala.xy, sala.ingreso["dias"]) == antes
    assert not prision_prologo.datos(p)["prision_rapida"]


def test_primer_ingreso_usa_el_comedor_y_el_telefono_del_menu(robot, monkeypatch):
    p, sala = entrar(robot)
    p.reloj = 13 * 60
    p.cfg["vida_realista"] = True
    p.j.hambre = p.j.sed = 80
    monkeypatch.setattr(menus_justicia.random, "random", lambda: 1.)
    robot.tecla(pygame.K_ESCAPE)
    actividades(robot, p)
    _elegir(robot, "Teléfono (M)")
    assert robot.app.pila[-1] is not p._jus_menu
    robot.tecla(pygame.K_ESCAPE)
    assert robot.app.pila[-1] is p._jus_menu
    _elegir(robot, "Ir al comedor")
    assert p.j.hambre < 80 and p.j.sed < 80
    assert sala.ingreso["hoy"]["comedor:13"] == p.dia


@pytest.mark.parametrize("preventiva", [False, True])
def test_pausa_de_reingreso_y_preventiva_devuelve_actividades_sin_apilar(robot, preventiva):
    p, sala = _adulto(robot, preventiva)
    sala.xy = (47., 41.)
    robot.tecla(pygame.K_ESCAPE)
    assert robot.app.pila[-1] is p._jus_menu
    original = robot.app.pila[:-1]
    for _ in range(2):
        robot.tecla(pygame.K_ESCAPE)
        assert robot.app.pila[-1].titulo == "Pausa"
        actividades(robot, p)
        assert robot.app.pila[:-1] == original
    _elegir(robot, "Recorrer la prisión")
    actual = robot.app.pila[-1]
    assert actual.ingreso is sala.ingreso and actual.xy == sala.xy
    assert actual.ingreso["preventiva"] is preventiva


def test_salida_tiene_prioridad_y_no_se_abre_el_menu_en_libertad(robot):
    p, sala = entrar(robot)
    robot.tecla(pygame.K_ESCAPE)
    _elegir(robot, "Salir al menú de pausa")
    accion = robot.app.pila[-1].opciones[_textos(robot).index("Menú de prisión")].accion
    p.dia = p.jus_salida_dia()
    p.reloj = justicia.AJ.entero("salida_hora") * 60
    accion()
    assert sala.terminada and p._jus_menu is None and isinstance(robot.app.pila[-1], menus_justicia.Escena)
    robot.tecla(pygame.K_ESCAPE)
    assert p.jus_preso() is None
    menus_juego.pausa(p)
    assert "Menú de prisión" not in _textos(robot)
    original = list(robot.app.pila)
    accion()
    assert robot.app.pila == original and p._jus_menu is None


def test_atajo_oculto_no_cierra_otra_pantalla_ni_cambia_de_ingreso(robot):
    p, sala = entrar(robot)
    robot.tecla(pygame.K_ESCAPE)
    m = robot.app.pila[-1]
    accion = m.opciones[_textos(robot).index("Menú de prisión")].accion
    _elegir(robot, "Opciones")
    original = list(robot.app.pila)
    accion()
    assert robot.app.pila == original
    robot.tecla(pygame.K_ESCAPE)
    assert robot.app.pila[-1] is m
    p.jus()["preso"] = dict(sala.ingreso)
    accion()
    assert robot.app.pila[-1] is m and p._jus_menu is None


def test_traducciones_de_menu_y_ayuda(monkeypatch):
    monkeypatch.delenv("PUERTOBRAVO_IDIOMA", raising=False)
    anterior = i18n.actual()
    try:
        for idioma in ("en", "de", "pt", "ru", "pl", "vi", "zh"):
            assert i18n.cargar(idioma) == idioma
            for texto in ("Menú de prisión", "Abre el patio, el comedor, el taller y las demás actividades de la prisión. Puedes volver a caminar sin perder tu posición."):
                assert i18n.tr(texto) != texto
            if idioma == "en":
                assert i18n.tr("Menú de prisión") == "Prison menu"
    finally:
        i18n.cargar(anterior)
