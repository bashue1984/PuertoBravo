"""El tomo registra la unión, la salida pacífica y las vidas en el alma de una sola partida."""
import json

import pygame

from juego import menus_espiritu
from pruebas.test_comunidades import elegir, fila
from pruebas.test_cronicas_mundo import tomo, completar
from pruebas.test_espiritu_core import entrar


def gobierno(robot, paz):
    p = tomo(robot)
    p.cfg["pacifismo"] = paz
    elegir(robot, "Victoria y la unión")
    elegir(robot, "Gobernar como Victoria" if paz else "Representar a la Corona")
    return p, p.j.comunidad.bienestar["corona"]


def test_tratados_separacion_pacifica_y_victoria_sin_represalias(robot):
    p, d = gobierno(robot, True)
    inicial = p.j.dinero, p.dia, p.reloj
    for n in ("India", "Francia", "Estados Unidos"):
        elegir(robot, n)
        assert not any(o.texto.startswith("Imponer") for o in p.app.pila[-1].opciones)
        elegir(robot, "Escuchar al consejo")
        elegir(robot, "Firmar la unión")
        robot.tecla(pygame.K_ESCAPE)
    assert d["union"] and not d.get("victoria")
    elegir(robot, "India")
    elegir(robot, "Firmar la independencia")
    elegir(robot, "Servicios compartidos")
    elegir(robot, "Ofrecer hogares en el mar")
    elegir(robot, "Libro público")
    robot.tecla(pygame.K_ESCAPE)
    india = d["paises"]["india"]
    assert india["estado"] == "independiente" and not india["servicios"] and india["refugio"] == "mar"
    robot.tecla(pygame.K_ESCAPE)
    vieja = fila(p, "Proteger sin represalias").accion
    elegir(robot, "Proteger sin represalias")
    vieja()
    assert d["paz"] == 1
    elegir(robot, "Proteger sin represalias")
    assert d["victoria"] and d["union"] and inicial == (p.j.dinero, p.dia, p.reloj)
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict(), allow_nan=False)))
    assert robot.p.j.comunidad.bienestar["corona"]["victoria"]


def test_no_pacifista_puede_imponer_mando_pero_no_con_una_orden_antigua(robot):
    p, d = gobierno(robot, False)
    elegir(robot, "Francia")
    vieja = fila(p, "Imponer").accion
    p.cfg["pacifismo"] = True
    vieja()
    assert d["paises"]["francia"]["estado"] == "libre"
    p.cfg["pacifismo"] = False
    elegir(robot, "Imponer")
    assert d["paises"]["francia"]["estado"] == "ocupado"
    elegir(robot, "Restituir")
    assert d["paises"]["francia"]["estado"] == "libre"


def test_superconciencia_primera_revelacion_y_regreso(robot):
    p = tomo(robot)
    elegir(robot, "Roma, año")
    completar(robot)
    elegir(robot, "Asumir el mando")
    elegir(robot, "Gobernar Roma")
    elegir(robot, "Compartir las reservas")
    robot.tecla(pygame.K_ESCAPE)
    for _ in range(4):
        robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1] is p
    menus_espiritu.abrir(p)
    assert not any(o.texto.startswith("Recuerdos de todas") for o in p.app.pila[-1].opciones)
    robot.tecla(pygame.K_ESCAPE)
    entrar(p)
    menus_espiritu.abrir(p)
    elegir(robot, "Recuerdos de todas")
    assert "acuerdo" in fila(p, "Roma, año").texto
    robot.tecla(pygame.K_ESCAPE)
    robot.tecla(pygame.K_ESCAPE)
    assert p.sis.espiritu.reencarnar()
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict(), allow_nan=False)))
    q = robot.p
    q.app.pila[:] = [q]
    menus_espiritu.abrir(q)
    elegir(robot, "Recuerdos de todas")
    assert "acuerdo" in fila(q, "Roma, año").texto
    assert fila(q, "Los barrios abren comedores")
