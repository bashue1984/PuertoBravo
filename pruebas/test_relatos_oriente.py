"""Dos respuestas por encuentro y una práctica opcional por lugar."""
import copy
import json
from pathlib import Path

import pygame
import pytest

from herramientas.i18n.fusionar import problema
from juego import mapas_ultratumba as M, menus_ultratumba as MU, relatos_oriente as R, ultratumba as U
from juego.menus import Menu
from pruebas.test_comunidades import elegir
from pruebas.test_espiritu_core import partida, entrar


CASOS = (("cielo", "hindu", "Kavita"), ("infierno", "hindu", "Arun"),
         ("cielo", "budista", "Mali"), ("infierno", "budista", "Tenzin"))


def test_traducciones_y_alternativas():
    archivo = Path(__file__).resolve().parents[1] / "data/idiomas/en/mods/relatos_oriente.json"
    textos = json.loads(archivo.read_bytes())["textos"]
    for clave, valor in textos.items():
        assert not problema(clave, valor), clave
    for reino, zona, guia in CASOS:
        bienvenida, respuestas, practica = R._encuentro(reino, zona)
        assert len(set(p.relato for p in respuestas)) == 2
        assert guia in bienvenida.relato and guia in practica.nombre
        for paso in (bienvenida, *respuestas, practica):
            assert textos[paso.relato] and textos[paso.nombre]


def _abrir(p, reino, zona, e, oidos):
    def aplicar(hacer):
        def atender():
            if p.app.pila[-1] is menu and (texto := hacer()):
                oidos.append(texto)
                menu.refrescar(False)
                p.decir(texto, True)
        return atender
    menu = Menu(p.app, "Prueba", lambda: R.opciones(p, reino, zona, e, aplicar), espiritu=True)
    p.app.abrir(menu)
    return menu


@pytest.mark.parametrize("eleccion", [0, 1])
def test_cuatro_visitas_independientes_con_guardado(robot, monkeypatch, eleccion):
    p = partida(robot)
    entrar(p)
    e = U.inicializar(p)
    assert not R.opciones(p, "cielo", "judia", e, lambda f: f)
    assert "oriente" not in e
    protegidos = copy.deepcopy(e)
    oidos, sonidos = [], []
    monkeypatch.setattr(p, "son", lambda clave, **kw: sonidos.append(clave))
    for reino, zona, _ in CASOS:
        saludo, respuestas, practica = R._encuentro(reino, zona)
        antes = copy.deepcopy(e)
        menu = _abrir(p, reino, zona, e, oidos)
        robot.tecla(pygame.K_F1)
        assert e == antes
        elegir(robot, saludo.nombre)
        assert oidos[-1] == saludo.relato and sonidos[-1] == saludo.sonido
        otra = menu.opciones[2 - eleccion].accion
        elegir(robot, respuestas[eleccion].nombre)
        assert oidos[-1] == respuestas[eleccion].relato
        datos = e["oriente"][reino + "_" + zona]
        assert "practica" not in datos
        otra()
        assert datos["eleccion"] == eleccion and oidos[-1] == respuestas[eleccion].relato
        robot.tecla(pygame.K_ESCAPE)
        _abrir(p, reino, zona, e, oidos)
        elegir(robot, "Recordar tu elección")
        assert oidos[-1] == respuestas[eleccion].relato
        elegir(robot, practica.nombre)
        assert oidos[-1] == practica.relato and sonidos[-1] == practica.sonido
        assert datos["practica"]
        final = copy.deepcopy(e)
        elegir(robot, "Repetir la práctica")
        assert e == final
        robot.tecla(pygame.K_ESCAPE)
    assert len(e["oriente"]) == 4 and {k: v for k, v in e.items() if k != "oriente"} == protegidos
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    assert U.consultar(robot.p)["oriente"] == e["oriente"]


def test_llegar_a_pie_y_conocer_a_cada_guia(robot):
    p = partida(robot)
    entrar(p)
    e = U.inicializar(p)
    for reino, zona, guia in CASOS:
        s = M.abrir(p, reino, lambda: U.puede(p), MU.visitar, MU.acciones)
        for tecla in s.camino(M.ZONAS.index(zona)):
            robot.tecla(tecla)
        robot.tecla(pygame.K_j)
        saludo, respuestas, practica = R._encuentro(reino, zona)
        elegir(robot, saludo.nombre)
        assert guia in robot.dicho()
        elegir(robot, respuestas[0].nombre)
        elegir(robot, practica.nombre)
        assert e["oriente"][reino + "_" + zona]["practica"]
        robot.tecla(pygame.K_ESCAPE)
        robot.tecla(pygame.K_ESCAPE)
        assert p.app.pila[-1] is p
