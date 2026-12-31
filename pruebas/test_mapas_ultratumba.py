"""Mapas conectados de ultratumba, con las mismas teclas para cada tradición."""
import copy
import json
from pathlib import Path

import pygame
import pytest

from herramientas.i18n.fusionar import problema
from juego import comunidades_datos as CD, espiritu_estado as E, mapas_ultratumba as U
from juego.menus import Menu, Opcion
from pruebas.test_comunidades import elegir, fila
from pruebas.test_espiritu_core import partida, entrar


def test_dos_planos_y_cinco_comunidades_en_cada_uno():
    assert set(U.PLANOS) == {"cielo", "infierno"}
    assert len(set(U.PLANOS.values())) == 2
    assert set(U.ZONAS[1:6]) == CD.CULTOS
    assert U.ZONAS[0] == "portal" and U.ZONAS[6:] == ("servicio", "testamento", "cuspide", "creacion", "aurora")
    cat = json.loads((Path(__file__).resolve().parents[1] / "data/idiomas/en/mods/mapas_ultratumba.json").read_bytes())["textos"]
    for reino, filas in U.PLANOS.items():
        assert len(set(map(len, filas))) == 1
        assert len(U.nombres(reino)) == len(U.ZONAS)
        for n, nombre in enumerate(U.nombres(reino)):
            assert cat[nombre]
            assert "".join(filas).count("A" if n == 10 else str(n)) == 1
    for es, en in cat.items():
        assert not problema(es, en), (es, en)


def _abrir(p, reino, eventos, permiso=lambda: True, salto=False):
    def interactuar(escena, zona):
        eventos.append((escena.reino, zona))

    def menu(escena):
        opciones = [Opcion("Cambiar de mapa", lambda: escena.cambiar("infierno" if escena.reino == "cielo" else "cielo")),
                    Opcion("Dejar el mapa", escena.salir)]
        p.app.abrir(Menu(p.app, "Opciones de prueba", opciones, espiritu=True))
    return U.abrir(p, reino, permiso, interactuar, menu, teletransporte=salto)


@pytest.mark.parametrize("reino", ["cielo", "infierno"])
def test_recorrido_completo_a_pie_sin_mover_el_cuerpo(robot, reino):
    p = partida(robot)
    entrar(p)
    p.gps_a_lugar(p.lugares["hospital"], elegido=True)
    gps = copy.deepcopy(p.gps)
    antes = p.mundo, p.pos(), p.j.dinero, p.j.salud, p.reloj, p.dia
    eventos = []
    padre = Menu(p.app, "Prueba del espíritu", [], espiritu=True)
    p.app.abrir(padre)
    s = _abrir(p, reino, eventos)
    assert s.vigente() and E.observador(p) and s.pos == s.puntos[0]
    robot.tecla(pygame.K_F1)
    assert "Flechas para caminar" in robot.dicho()
    for n, zona in enumerate(U.ZONAS):
        robot.tecla(pygame.K_l)
        elegir(robot, s.nombre(n))
        origen = s.pos
        robot.tecla(pygame.K_BACKQUOTE)
        assert s.pos == origen
        for k in s.camino(n):
            robot.tecla(k)
        assert s.pos == s.puntos[n] and s.destino == n
        robot.tecla(pygame.K_j if n % 2 else pygame.K_RETURN)
        assert eventos[-1] == (reino, zona)
    assert len(eventos) == len(U.ZONAS)
    robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1] is padre and p.gps == gps and not s.vigente()
    assert (p.mundo, p.pos(), p.j.dinero, p.j.salud, p.reloj, p.dia) == antes


@pytest.mark.parametrize("reino,sonido", [("cielo", "pajaro"), ("infierno", "trueno")])
def test_trono_o_luz_y_cuspide_con_sonidos_propios(robot, monkeypatch, reino, sonido):
    p = partida(robot)
    eventos, sonidos = [], []
    s = _abrir(p, reino, eventos, salto=True)
    monkeypatch.setattr(p.app, "son", lambda nombre, **kw: sonidos.append(nombre))
    for n, ambiente in ((7, sonido), (8, "viento_playa")):
        robot.tecla(pygame.K_l)
        elegir(robot, s.nombre(n))
        sonidos.clear()
        robot.tecla(pygame.K_BACKQUOTE)
        assert s.pos == s.puntos[n] and sonidos.count(ambiente) == 1
        robot.tecla(pygame.K_RETURN)
        assert eventos[-1] == (reino, U.ZONAS[n])
    otro = "cielo" if reino == "infierno" else "infierno"
    robot.tecla(pygame.K_m)
    assert not s.cambiar(otro, 99) and p.app.pila[-1] is not s
    assert s.cambiar(otro, 8)
    assert p.app.pila[-1] is s and s.pos == s.puntos[8] and s.destino == 8
    robot.tecla(pygame.K_j)
    assert eventos[-1] == (otro, "cuspide")


def test_controles_de_pantalla_y_cambio_de_reino(robot):
    p = partida(robot)
    eventos = []
    s = _abrir(p, "infierno", eventos, salto=True)
    assert s and not E.en_espiritu(p)
    antigua = fila(p, "Caminar hacia el sur").accion
    robot.tecla(pygame.K_LEFT)
    assert s.pos == s.puntos[0]
    elegir(robot, "Caminar hacia el sur")
    assert s.pos == s.puntos[5]
    elegir(robot, "Explorar este lugar")
    assert eventos == [("infierno", "budista")]
    elegir(robot, "Elegir destino")
    elegir(robot, s.nombre(2))
    elegir(robot, "Teletransportarte")
    assert s.pos == s.puntos[2]
    robot.tecla(pygame.K_m)
    assert s.vigente()
    elegir(robot, "Cambiar de mapa")
    assert p.app.pila[-1] is s and s.reino == "cielo" and s.pos == s.puntos[0]
    robot.tecla(pygame.K_g)
    assert not s.guia
    robot.tecla(pygame.K_TAB)
    assert s.destino == 1
    robot.tecla(pygame.K_u)
    assert s.pos != s.puntos[0] and s.guia
    robot.tecla(pygame.K_BACKQUOTE)
    assert s.pos == s.puntos[1]
    elegir(robot, "Opciones del espíritu")
    elegir(robot, "Cambiar de mapa")
    antigua()
    assert s.pos == s.puntos[2] and s.visitados == {5}
    robot.tecla(pygame.K_m)
    elegir(robot, "Dejar el mapa")
    assert p.app.pila[-1] is p and not s.cambiar("cielo")


def test_ruta_antigua_no_teletransporta_ni_puede_abrir_la_puerta(robot):
    p = partida(robot)
    entrar(p)
    eventos = []
    permitir = False
    assert not _abrir(p, "cielo", eventos, permiso=lambda: permitir)
    permitir = True
    s = _abrir(p, "cielo", eventos, permiso=lambda: permitir)
    robot.tecla(pygame.K_l)
    accion = fila(p, s.nombre(3)).accion
    robot.tecla(pygame.K_ESCAPE)
    accion()
    assert s.destino == 6
    permitir = False
    robot.tecla(pygame.K_RETURN)
    assert not s.vigente() and p.app.pila[-1] is p and not eventos
    p.en_servidor = True
    assert not _abrir(p, "infierno", eventos)


def test_reencarnar_invalida_direcciones_pendientes(robot):
    p = partida(robot)
    entrar(p)
    eventos = []
    s = _abrir(p, "infierno", eventos)
    assert p.sis.espiritu.reencarnar()
    robot.tecla(pygame.K_RETURN)
    assert p.app.pila[-1] is p and not s.vigente() and not eventos
