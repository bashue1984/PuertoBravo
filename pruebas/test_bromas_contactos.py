"""Llamadas, permisos y turnos a pie en conversaciones y recintos."""
from types import SimpleNamespace

import pygame
import pytest

from juego import aprender_teclas, bromas_contactos, charla, seleccion_robo
from pruebas.ayudas import elegir
from pruebas.test_181_justicia_carcel import _textos
from pruebas.test_combate_interiores import abrir, ocupante, preparar
from pruebas.test_cosquillas import _sonidos
from pruebas.test_reaccion_cosquillas import cerca


def escena(robot, genero="h"):
    p, q = cerca(robot, genero)
    p.cfg["adultos"] = True
    p.cfg["cosquillas_amor"] = "otro"
    q.ficha["interes"] = True
    seleccion_robo.anotar(p, q, "q")
    return p, q


def test_pedir_numero_llamar_y_aceptar_cosquillas(robot, monkeypatch):
    p, q = escena(robot)
    robot.tecla(pygame.K_j)
    menu = elegir(robot, "Pedirle el número y ser amigos")
    assert "Llamar a Eva" in _textos(robot) and "Pedirle el número y ser amigos" not in _textos(robot)
    assert p.j.conocidos[-1]["vida_id"] == q.ciclo_vida["id"]
    sonidos = _sonidos(p, monkeypatch)
    elegir(robot, "Llamar a Eva")
    llamada = p.app.pila[-1]
    assert isinstance(llamada, bromas_contactos.Broma) and sonidos == ["movil"]
    llamada.actualizar(1.)
    assert "¡Hola!" in robot.dicho()
    llamada.actualizar(2.)
    assert sonidos == ["movil", "risa"]
    llamada.actualizar(1.5)
    assert "cuelga" in llamada.titulo and "Aceptar una palmada de broma" in _textos(robot)
    elegir(robot, "Aceptar cosquillas")
    assert p.app.pila[-1] is menu and "te hace cosquillas" in robot.dicho()
    assert sonidos == ["movil", "risa", "risa"]


def test_sin_cobertura_o_con_numero_borrado_no_inicia_llamada(robot, monkeypatch):
    p, q = escena(robot)
    p.responder(q, "amistad")
    robot.tecla(pygame.K_j)
    menu = p.app.pila[-1]
    monkeypatch.setattr(p.sis.movil, "cobertura", lambda: False)
    elegir(robot, "Llamar a Eva")
    assert "no hay cobertura" in robot.dicho() and p.app.pila[-1] is menu
    p.j.conocidos.clear()
    monkeypatch.setattr(p.sis.movil, "cobertura", lambda: True)
    elegir(robot, "Llamar a Eva")
    assert "ya no está disponible" in robot.dicho() and p.app.pila[-1] is menu


def test_apostrofo_turnos_sin_cita_y_salida(robot, monkeypatch):
    p, q = escena(robot)
    assert (pygame.K_QUOTE, frozenset()) in aprender_teclas.combinaciones("Apóstrofo")
    s = p.sis.cosquillas
    assert not s.tecla(SimpleNamespace(key=pygame.K_QUOTE, mod=pygame.KMOD_CTRL))
    sonidos = _sonidos(p, monkeypatch)
    robot.tecla(pygame.K_QUOTE)
    menu = p.app.pila[-1]
    assert isinstance(menu, bromas_contactos.Broma) and not sonidos
    anterior = menu.opciones[0].accion
    elegir(robot, "Dar una palmada")
    anterior()
    assert sonidos == ["risa"] and "Proponer pasar un rato juntos aquí" not in _textos(robot)
    robot.tecla(pygame.K_QUOTE)
    assert sonidos == ["risa", "risa"] and "¡Te toca!" in menu.titulo
    robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1] is p


def test_j_palmada_invitacion_aparte_y_atraccion_revalidada(robot, monkeypatch):
    p, q = escena(robot, "m")
    llamadas = []
    monkeypatch.setattr(p, "proponer_aventura", lambda q, aqui: llamadas.append((q, aqui)))
    robot.tecla(pygame.K_j)
    elegir(robot, "Proponer una palmada de broma")
    elegir(robot, "Dar una palmada")
    assert not llamadas and "Proponer pasar un rato juntos aquí" in _textos(robot)
    q.ficha["interes"] = False
    elegir(robot, "Proponer pasar un rato juntos aquí")
    assert not llamadas


@pytest.mark.parametrize("caso", ["familia", "parentesco", "menor", "sin_confianza", "hostil", "sin_permiso"])
def test_sin_contacto_ni_agresion(robot, monkeypatch, caso):
    p, q = escena(robot)
    if caso == "familia":
        q._familia_id = "prima"
    elif caso == "parentesco":
        q.ficha["parentesco"] = "prima"
    elif caso == "menor":
        q.ficha["edad"] = 17
    elif caso == "sin_confianza":
        q.ficha["confianza"] = 0
        monkeypatch.setattr(bromas_contactos, "random", lambda: .9)
    elif caso == "hostil":
        q.hostil, q.estado = True, "ataca"
    else:
        p.cfg["cosquillas"] = False
    antes = q.hostil, q.estado, q.salud, p.j.estrellas
    sonidos = _sonidos(p, monkeypatch)
    robot.tecla(pygame.K_QUOTE)
    assert p.app.pila[-1] is p and "risa" not in sonidos
    assert (q.hostil, q.estado, q.salud, p.j.estrellas) == antes
    if caso == "hostil":
        assert "no me pillas" in robot.dicho()
    elif caso == "sin_confianza":
        assert "prefiere no jugar" in robot.dicho()


def test_conocida_nueva_puede_jugar_sin_contacto_y_sin_subir_confianza(robot, monkeypatch):
    p, q = escena(robot)
    q.ficha["confianza"] = 0
    monkeypatch.setattr(bromas_contactos, "random", lambda: .1)
    robot.tecla(pygame.K_QUOTE)
    assert "sin tocarse" in robot.dicho()
    assert p.app.pila[-1] is p and q.ficha["confianza"] == 0
    assert not p.j.conocidos


def test_nucleo_no_recibe_burlas_aunque_tenga_marca_hostil(robot):
    p, q = escena(robot)
    q.ficha["confianza"] = 100
    assert p.sis.nucleo.agregar(q)
    q.hostil, q.estado = True, "ataca"
    robot.tecla(pygame.K_QUOTE)
    assert "no me pillas" not in robot.dicho()
    assert p.app.pila[-1] is p


def test_palmada_recinto_revalida_distancia(robot, monkeypatch):
    p, l = preparar(robot)
    p.cfg["adultos"] = p.cfg["cosquillas"] = True
    q = ocupante(p, l, "civil")
    q.ficha = {"edad": 31, "confianza": 80}
    charla.ficha(q)
    s = abrir(p, l)
    with s.contexto():
        q.x, q.y = p.pos()
    sonidos = _sonidos(p, monkeypatch)
    robot.tecla(pygame.K_QUOTE)
    assert isinstance(p.app.pila[-1], bromas_contactos.Broma)
    with s.contexto():
        q.x += 12
    elegir(robot, "Dar una palmada")
    assert p.app.pila[-1] is s and "risa" not in sonidos
