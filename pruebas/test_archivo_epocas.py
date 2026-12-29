"""La sala de lectura distingue voces, citas y fuentes sin tocar el curso de la partida."""
import pygame
import pytest

from juego import archivo_epocas, i18n
from juego.menus import Menu
from pruebas.ayudas import elegir, partida
from pruebas.test_idiomas_familia_diario import _fragmento, _huecos


def test_sala_tres_fuentes_y_relectura(robot):
    p = partida(robot)
    antes = p.dia, p.reloj, p.j.dinero, p.j.salud
    m = Menu(p.app, "Biblioteca", archivo_epocas.opciones(p))
    p.app.abrir(m)
    elegir(robot, "Sala de lectura histórica")
    sala = p.app.pila[-1]
    for anio, contexto, pasaje, fuente in (
            ("1521", "Tenochtitlan", "refugiarse", "Garibay"),
            ("1552", "conquista", "el oro", "Brevísima"),
            ("1925", "antisemitismo", "atención", "Mein Kampf")):
        elegir(robot, anio)
        assert contexto in robot.dicho()
        robot.tecla(pygame.K_DOWN)
        assert pasaje in robot.dicho()
        robot.tecla(pygame.K_RETURN)
        assert pasaje in robot.dicho()
        robot.tecla(pygame.K_F1)
        assert fuente in robot.dicho()
        robot.tecla(pygame.K_DOWN)
        assert "¿" in robot.dicho()
        robot.tecla(pygame.K_DOWN)
        assert fuente in robot.dicho()
        robot.tecla(pygame.K_ESCAPE)
        assert p.app.pila[-1] is sala
    caducada = sala.opciones[0].accion
    robot.tecla(pygame.K_ESCAPE)
    caducada()
    assert p.app.pila[-1] is m
    robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1] is p
    assert (p.dia, p.reloj, p.j.dinero, p.j.salud) == antes


@pytest.mark.parametrize("idioma", ("en", "de", "pl", "pt", "ru", "vi", "zh"))
def test_sala_traducida(monkeypatch, idioma):
    anterior = i18n.actual()
    monkeypatch.delenv("PUERTOBRAVO_IDIOMA", raising=False)
    try:
        assert i18n.cargar(idioma) == idioma
        textos = _fragmento(idioma, "archivo_epocas")
        assert set(textos) == set(_fragmento("en", "archivo_epocas"))
        for clave, traducido in textos.items():
            assert traducido.strip() and i18n.tr(clave) == traducido
            assert _huecos(clave) == _huecos(traducido)
        fichas = archivo_epocas.fichas()
        assert len(fichas) == 3
        for nombre, contexto, pasaje, pregunta, fuente in fichas:
            assert all(s in textos.values() for s in (nombre, contexto, pasaje, pregunta))
            assert fuente and "{cita}" not in fuente
        assert "zum Herzen" in fichas[-1][-1]
    finally:
        i18n.cargar(anterior)
