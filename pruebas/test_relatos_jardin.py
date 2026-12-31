"""Decisiones, sonido y reanudación de los dos relatos de la parada musulmana."""
import json
from types import SimpleNamespace

import pygame
import pytest

from juego import mapas_ultratumba as mapas, menus_ultratumba as menus
from juego import relatos_jardin as jardin, ultratumba as U
from pruebas.test_comunidades import elegir, fila
from pruebas.test_espiritu_core import entrar, partida


def test_abrir_opciones_no_inicia_el_relato():
    e = {}
    for reino, zona in [("cielo", "musulmana"), ("infierno", "musulmana"),
                        ("cielo", "budista"), ("tierra", "musulmana")]:
        ops = jardin.opciones(None, reino, zona, e, lambda f: f)
        assert bool(ops) == (zona == "musulmana" and reino != "tierra")
        assert e == {}


@pytest.mark.parametrize("reino,medio,recuerdo,fin", [
    ("cielo", 0, "tres tazas", "paz"),
    ("cielo", 1, "dátiles blandos", "gratitud"),
    ("infierno", 0, "hable primero", "verdad"),
    ("infierno", 1, "terminar la súplica", "disculpa"),
])
def test_recuerda_eleccion_y_rechaza_respuestas_caducadas(reino, medio, recuerdo, fin):
    sonidos = []
    p = SimpleNamespace(son=lambda s, **kw: sonidos.append((s, kw["cat"])))
    e = {}

    def opciones():
        return jardin.opciones(p, reino, "musulmana", e, lambda f: f)

    inicio = opciones()[0]
    assert inicio.accion()
    assert not inicio.accion()
    fila1, fila2 = opciones()
    assert (fila1, fila2)[medio].accion()
    assert not (fila2, fila1)[medio].accion()
    e = json.loads(json.dumps(e))
    assert recuerdo in opciones()[medio].accion()
    assert e == {"jardin": {reino: {"paso": fin}}}
    assert len(sonidos) == 3 and all(cat == "ambiente" for _, cat in sonidos)
    assert opciones()[0].accion()
    assert len(opciones()) == 2


def test_relatos_desde_los_mapas(robot):
    p = partida(robot)
    entrar(p)
    e = U.inicializar(p)
    for reino, a, b, c in [
        ("cielo", "Seguir a Salma", "Llenar la jarra", "Recibir a Nura"),
        ("infierno", "Acercarse al brocal", "Ofrecer a Idris", "Acompañar a Idris mientras"),
    ]:
        s = mapas.abrir(p, reino, lambda: True, menus.visitar, menus.acciones, teletransporte=True)
        robot.tecla(pygame.K_l)
        elegir(robot, s.nombre(mapas.ZONAS.index("musulmana")))
        robot.tecla(pygame.K_BACKQUOTE)
        robot.tecla(pygame.K_RETURN)
        elegir(robot, a)
        elegir(robot, b)
        robot.tecla(pygame.K_ESCAPE)
        robot.tecla(pygame.K_RETURN)
        elegir(robot, c)
        assert fila(p, "Volver a navegar" if reino == "cielo" else "Volver a escuchar")
        robot.tecla(pygame.K_ESCAPE)
        robot.tecla(pygame.K_ESCAPE)
    assert e["jardin"] == {"cielo": {"paso": "paz"}, "infierno": {"paso": "disculpa"}}
