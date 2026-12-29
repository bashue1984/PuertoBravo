"""Relatos antiguos y gobierno de Roma, sin viajes físicos al presente."""
import json

import pygame
import pytest

from pruebas.test_comunidades import elegir, fila
from pruebas.test_diario_guerra import diario
from pruebas.test_historica import partida
from pruebas.test_refugios_epocas import andar


def tomo(robot):
    p = partida(robot)
    robot.tecla(pygame.K_m)
    elegir(robot, "Vida de otras épocas")
    elegir(robot, "Viajes por la historia")
    return p


def completar(robot):
    elegir(robot, "Explorar el mapa")
    for _ in range(3):
        andar(robot)
        robot.tecla(pygame.K_RETURN)
    robot.tecla(pygame.K_ESCAPE)


def test_seis_rutas_y_lotes_en_inventario(robot):
    p = tomo(robot)
    antes = p.dia, p.reloj, p.mundo, p.pos()
    for nombre, arma in (("Antes de la talla", None), ("Edad de Piedra", "hist_venablo"),
                         ("Edad del Bronce", "hist_bronce"), ("Roma, año", "hist_gladius"),
                         ("Inglaterra", "hist_maza"), ("Tlatelolco", "hist_ropera")):
        elegir(robot, nombre)
        if arma:
            assert fila(p, "Vestuario de época")
            elegir(robot, "Recoger equipo")
            assert arma in p.j.armas
            lotes = list(p.j.comunidad.nucleo["lotes_historicos"])
            elegir(robot, "Recoger equipo")
            assert lotes == p.j.comunidad.nucleo["lotes_historicos"]
        else:
            assert not any(o.texto.startswith(("Vestuario", "Recoger equipo")) for o in p.app.pila[-1].opciones)
        completar(robot)
        assert "3 de 3" in fila(p, "Explorar el mapa").texto
        robot.tecla(pygame.K_ESCAPE)
    assert antes == (p.dia, p.reloj, p.mundo, p.pos())


@pytest.mark.parametrize("pacto", [True, False])
def test_roma_por_acuerdo_o_conquista_y_reanudacion(robot, pacto):
    p = tomo(robot)
    p.cfg["pacifismo"] = pacto
    elegir(robot, "Roma, año")
    assert not any(o.texto.startswith("Asumir el mando") for o in p.app.pila[-1].opciones)
    completar(robot)
    if pacto:
        assert not any(o.texto.startswith(("Disputar", "Recoger equipo")) for o in p.app.pila[-1].opciones)
        elegir(robot, "Asumir el mando")
    else:
        elegir(robot, "Disputar el mando")
        elegir(robot, "Avanzar hacia")
        elegir(robot, "Reagruparte")
        for _ in range(2):
            elegir(robot, "Levantar el escudo")
            elegir(robot, "Avanzar hacia")
    elegir(robot, "Gobernar Roma")
    vieja = fila(p, "Conservar una reserva").accion
    elegir(robot, "Compartir las reservas")
    vieja()
    d = p.j.comunidad.bienestar["viajes"]["410"]
    assert d["gobierno"] == "repartir" and d["roma"] == ("acuerdo" if pacto else "conquista")
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict(), allow_nan=False)))
    assert robot.p.j.comunidad.bienestar["viajes"]["410"] == d


def test_armas_de_ambas_guerras_solo_una_vez(robot):
    p = diario(robot)
    for titulo, anio, ident in (("Primera", "1915", "hist_smle"), ("Segunda", "1945", "hist_mas36")):
        elegir(robot, titulo)
        elegir(robot, anio)
        elegir(robot, "Recoger equipo")
        assert ident in p.j.armas
        robot.tecla(pygame.K_ESCAPE)
        robot.tecla(pygame.K_ESCAPE)
