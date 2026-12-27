"""Recorridos hablados y acotados. Ninguna salida sustituye al mundo exterior."""
import copy
import json
from pathlib import Path

import pygame
import pytest

from herramientas.i18n.fusionar import problema
from juego import ciclo_vida as C, menus_civicos, peregrinaciones as P
from pruebas.test_184_epocas import _a_new_calder
from pruebas.test_agenda_municipal import elegir
from pruebas.test_comunidades import partida, fila


def abrir(robot, p, nombre):
    menus_civicos.abrir(p)
    elegir(robot, "Mapas de peregrinación")
    elegir(robot, nombre)
    s = p.app.pila[-1]
    assert isinstance(s, P.Camino)
    return s


def visitar(robot, s, n):
    for k in s.camino(n):
        robot.tecla(k)
    assert s.pos == s.puntos[n]
    robot.tecla(pygame.K_RETURN)
    assert n in s.visitados


def test_planos_distintos_y_traducidos():
    cat = json.loads((Path(__file__).resolve().parents[1] / "data/idiomas/en/mods/peregrinaciones.json").read_text(encoding="utf-8"))["textos"]
    assert len({r[3] for r in P.rutas()}) == len(P.rutas()) == 5
    for _, nombre, ayuda, filas, puntos in P.rutas():
        assert cat[nombre] and cat[ayuda]
        assert all("".join(filas).count(str(i)) == 1 for i in range(len(puntos) + 1))
        for nombre, descripcion in puntos:
            assert cat[nombre] and cat[descripcion]
    for es, en in cat.items():
        assert not problema(es, en), (es, en)


@pytest.mark.parametrize("nombre", [r[1] for r in P.rutas()])
def test_visitar_las_tres_paradas_sin_alterar_la_calle(robot, nombre):
    p = partida(robot)
    p.gps_a_lugar(p.lugares["hospital"], elegido=True)
    gps = copy.deepcopy(p.gps)
    antes = p.mundo, p.pos(), p.reloj, p.dia, p.j.dinero, p.j.salud, p.j.veh
    p.mv()["estres"] = 80
    s = abrir(robot, p, nombre)
    robot.tecla(pygame.K_l)
    assert len(p.app.pila[-1].opciones) == 4
    elegir(robot, s.nombre(3))
    assert s.destino == 3 and s.guia
    robot.tecla(pygame.K_g)
    assert not s.guia
    robot.tecla(pygame.K_PERIOD)
    robot.tecla(pygame.K_F1)
    robot.tecla(pygame.K_g)
    assert s.guia
    visitar(robot, s, 3)
    visitar(robot, s, 1)
    assert p.mv()["estres"] == 80
    visitar(robot, s, 2)
    assert p.mv()["estres"] < 80
    assert s.visitados == {1, 2, 3}
    robot.tecla(pygame.K_BACKSPACE)
    assert fila(p, nombre).ayuda
    elegir(robot, nombre)
    repetida = p.app.pila[-1]
    p.mv()["estres"] = 80
    for n in (1, 2, 3):
        visitar(robot, repetida, n)
    assert p.mv()["estres"] == 80
    for _ in range(3):
        robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1] is p and p.gps == gps
    assert (p.mundo, p.pos(), p.reloj, p.dia, p.j.dinero, p.j.salud, p.j.veh) == antes


def test_sin_paso_y_salida_anticipada_en_1929(robot):
    p = partida(robot)
    _a_new_calder(p)
    s = abrir(robot, p, "La Meca")
    robot.tecla(pygame.K_LEFT)
    assert s.pos == s.puntos[0]
    robot.tecla(pygame.K_l)
    viejo = fila(p, "Miná").accion
    robot.tecla(pygame.K_BACKSPACE)
    robot.tecla(pygame.K_ESCAPE)
    previo = p.app.pila[-1]
    viejo()
    assert p.app.pila[-1] is previo and not C.cuerpo(p).get("peregrinaciones")
    elegir(robot, "La Meca")
    actual = p.app.pila[-1]
    for n in (1, 2, 3):
        visitar(robot, actual, n)
    assert C.cuerpo(p)["peregrinaciones"]["1929"]["meca"] == p.dia
    assert p.mundo.id == "new_calder"


def test_sin_mapa_con_visitas_desactivadas_o_en_red(robot):
    p = partida(robot)
    p.cfg["vida_comunidades"] = False
    m = menus_civicos.abrir(p)
    assert not any(o.texto == "Mapas de peregrinación" for o in m.opciones)
    robot.tecla(pygame.K_ESCAPE)
    p.cfg["vida_comunidades"] = True
    s = abrir(robot, p, "Lourdes")
    p.en_servidor = True
    robot.tecla(pygame.K_RIGHT)
    assert s not in p.app.pila and not s.visitados
