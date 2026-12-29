"""El primer ingreso usa personas del recinto y conserva el reloj y la condena."""
import copy
import math

import pygame
import pytest

from juego import ciclo_vida as C, favores_prision as F, justicia as J, prision_prologo as PP
from juego.entidades import Persona
from juego.menus import Menu
from pruebas.test_181_justicia_carcel import _elegir
from pruebas.test_favores_prision import abrir_favor, confirmar
from pruebas.test_prision_prologo import entrar, preparar


def entrar_modulo(robot, genero="h"):
    p = preparar(robot)
    p.j.genero = genero
    assert PP.ingresar(p.sis.infancia)
    robot.tecla(pygame.K_ESCAPE)
    p.sis.infancia.bloquear()
    s = p.app.pila[-1]
    assert isinstance(s, PP.Escena)
    return p, s


def guardias(s):
    return [q for q in s.gente if q.prision_guardia]


@pytest.mark.parametrize("genero", ["h", "m"])
def test_rondas_locales_y_conversaciones_desde_la_lista(robot, genero):
    p, s = entrar_modulo(robot, genero)
    presos = [q for q in s.gente if not q.prision_guardia]
    assert presos and {q.genero for q in presos} == {genero}
    assert len(guardias(s)) == 2
    personas = p.personas
    assert not set(personas).intersection(s.gente)
    anterior = s.posiciones.copy()
    robot.frames(6)
    assert any(s.posiciones[q] != anterior[q] for q in presos)
    assert all(s.posiciones[q] != anterior[q] for q in guardias(s))
    assert p.personas is personas
    with s.contexto():
        assert all(isinstance(q, Persona) and q in p.personas for q in s.gente)
        assert all(s.mundo.transitable(q.x, q.y) for q in s.gente)
    robot.tecla(pygame.K_l)
    m = p.app.pila[-1]
    assert m.titulo == "Personas del módulo, por distancia"
    for q in s.gente:
        assert sum(q.nombre in o.texto for o in m.opciones) == 1
    m.i = next(i for i, o in enumerate(m.opciones) if guardias(s)[0].nombre in o.texto)
    robot.tecla(pygame.K_RETURN)
    guardia = guardias(s)[0]
    assert p.app.pila[-1].titulo == guardia.nombre
    opciones = [o.texto for o in p.app.pila[-1].opciones]
    assert opciones.count("Comer con " + guardia.nombre) == 1
    assert opciones.count("Pasar tiempo con " + guardia.nombre) == 1
    assert "Consultar tu condena y conducta" in opciones
    robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1] is s
    robot.tecla(pygame.K_l)
    m = p.app.pila[-1]
    m.i = next(i for i, o in enumerate(m.opciones) if presos[0].nombre in o.texto)
    robot.tecla(pygame.K_RETURN)
    assert presos[0].nombre in p.app.pila[-1].titulo


def test_ronda_opcional_no_desactiva_la_vigilancia_y_respeta_incapacidad(robot):
    p, s = entrar(robot)
    robot.tecla(pygame.K_ESCAPE)
    _elegir(robot, "Desactivar las rondas")
    posiciones = {q: s.posiciones[q] for q in s.gente}
    robot.frames(5)
    # La ronda controla a presos y guardias. Los visitantes pueden seguir entrando y saliendo.
    assert not s.ronda and {q: s.posiciones[q] for q in s.gente} == posiciones
    assert set(s.posiciones) - set(s.gente) == set(s.visitantes)
    primero, otro = guardias(s)
    assert s.testigo_prision() is primero
    primero.ko = 30
    assert s.testigo_prision() is otro
    otro.muerto = True
    assert s.testigo_prision() is None


def test_favor_sin_testigo_no_acusa_ni_castiga(robot, monkeypatch):
    p, s = entrar_modulo(robot)
    for q in guardias(s):
        q.ko = 30
    preso = p.jus_preso()
    antes = preso["conducta"]
    monkeypatch.setattr(F.random, "random", lambda: 0.)
    abrir_favor(robot, p, "rubio")
    confirmar(robot)
    assert not s.parte and preso["incidente"] == -1 and preso["conducta"] == antes
    assert p.jus_confianza("rubio") > 0


def pillado(robot, monkeypatch):
    p, s = entrar_modulo(robot)
    preso = p.jus_preso()
    antes = preso["conducta"]
    monkeypatch.setattr(F.random, "random", lambda: 0.)
    repetir = abrir_favor(robot, p, "rubio")
    confirmar(robot)
    m = p.app.pila[-1]
    assert isinstance(m, Menu) and "te ha visto" in m.titulo
    q = next(q for q in guardias(s) if q.nombre in m.titulo)
    assert s.parte["guardia"] == q.prision_id
    assert preso["conducta"] == max(0, antes - J.AJ("favor_conducta"))
    assert preso["incidente"] == p.dia
    assert all(o.ayuda for o in m.opciones)
    repetir()
    assert p.app.pila[-1] is m and len(F.registro(preso)["recibos"]) == 1
    return p, s, q


@pytest.mark.parametrize("escape", [True, False])
def test_acatar_una_sola_vez_sin_reiniciar_la_condena(robot, monkeypatch, escape):
    p, s, q = pillado(robot, monkeypatch)
    antes = p.dia, p.reloj, C.edad(p), copy.deepcopy(p.jus_preso())
    tardia = p.app.pila[-1].opciones[1].accion
    if escape:
        robot.tecla(pygame.K_ESCAPE)
    else:
        _elegir(robot, "Acatar la orden")
    tardia()
    assert p.app.pila[-1] is s and not s.parte and not q.hostil
    assert (p.dia, p.reloj, C.edad(p), p.jus_preso()) == antes


def test_plantar_cara_con_persona_real_y_teclas_normales(robot, monkeypatch):
    p, s, q = pillado(robot, monkeypatch)
    preso = p.jus_preso()
    conducta = preso["conducta"]
    _elegir(robot, "Plantar cara en el recinto")
    assert p.app.pila[-1] is s and s.objetivo is q and q.hostil
    antes = math.dist(s.posiciones[q], s.xy)
    robot.frames(3)
    assert math.dist(s.posiciones[q], s.xy) < antes
    s.posiciones[q] = (s.xy[0], s.xy[1] + 1.)
    salud = q.salud
    p.j.t_ataque = 0.
    robot.tecla(pygame.K_SPACE)
    assert q.salud < salud and not s.parte
    assert p.jus_preso() is preso and preso["conducta"] == conducta
    assert p.personas is not s.gente and q not in p.personas


def test_guardar_pelea_y_rendirse_despues_de_cargar(robot, monkeypatch):
    p, s, q = pillado(robot, monkeypatch)
    _elegir(robot, "Plantar cara en el recinto")
    pos, conducta, salida = s.posiciones[q], p.jus_preso()["conducta"], p.jus_salida_dia()
    p.app.empezar_partida(copy.deepcopy(p.a_dict()))
    nuevo = p.app.partida
    sala = nuevo.app.pila[-1]
    otro = next(g for g in guardias(sala) if g.prision_id == q.prision_id)
    assert otro.hostil and sala.posiciones[otro] == pos
    assert otro.ciclo_vida is PP.registro(nuevo, otro.ficha)["cuerpo"]
    sala.objetivo = otro
    robot.tecla(pygame.K_j)
    assert all(g.hostil for g in guardias(sala))
    robot.tecla(pygame.K_h, pygame.KMOD_SHIFT)
    assert not any(g.hostil for g in guardias(sala)) and nuevo.app.pila[-1] is sala
    assert nuevo.jus_preso()["conducta"] == conducta and nuevo.jus_salida_dia() == salida


def test_agresion_visible_avisa_una_vez_y_un_npc_no_incrimina_al_jugador(robot):
    p, s = entrar(robot)
    q = s.gente[0]
    with s.contexto():
        p._cm_autor_npc = s.gente[1]
        try:
            p.danar_persona(q, 1.)
        finally:
            p._cm_autor_npc = None
        assert not s.parte
        p.danar_persona(q, 1.)
        assert s.parte
        conducta = p.jus_preso()["conducta"]
        p.danar_persona(q, 1.)
        assert p.jus_preso()["conducta"] == conducta
    robot.frames(1)
    assert "te ha visto" in p.app.pila[-1].titulo
    _elegir(robot, "Acatar la orden")
    assert p.app.pila[-1] is s and not s.parte
