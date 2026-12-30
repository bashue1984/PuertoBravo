"""Punto y coma en juego real. Las invitaciones y las negativas nunca atrapan el teclado."""
from types import SimpleNamespace

import pygame
import pytest

from juego import aprender_teclas, ciclo_vida, seleccion_robo
from juego.entidades import Persona
from pruebas.test_combate_interiores import abrir, ocupante, preparar


def _escena(robot, confianza=75):
    p, _ = preparar(robot)
    p.cfg["cosquillas"] = True
    q = Persona("civil", *p.pos(), "Eva")
    q.ficha = {"confianza": confianza, "edad": 28}
    p.personas.append(q)
    return p, q


def _sonidos(p, monkeypatch):
    sonidos = []
    monkeypatch.setattr(p, "son", lambda nombre, **kw: sonidos.append(nombre))
    return sonidos


def test_tecla_calle_seleccion_ayuda_y_pausa(robot, monkeypatch):
    p, q = _escena(robot)
    p.cfg["cosquillas"] = False
    p.personas.insert(0, Persona("civil", *p.pos(), "Lola"))
    seleccion_robo.anotar(p, q, "q")
    sonidos = _sonidos(p, monkeypatch)
    robot.tecla(pygame.K_SEMICOLON)
    assert "Eva acepta" in robot.dicho() and sonidos == ["risa"]
    robot.tecla(pygame.K_SEMICOLON)
    assert "respiro" in robot.dicho() and sonidos == ["risa"]
    p._t_audio += 6
    robot.tecla(ord("ñ"))
    assert sonidos == ["risa", "risa"]
    assert (pygame.K_SEMICOLON, frozenset()) in aprender_teclas.combinaciones("Punto y coma o eñe")
    assert not p.sis.cosquillas.tecla(SimpleNamespace(key=pygame.K_COMMA, mod=pygame.KMOD_SHIFT, unicode=";"))
    assert not p.sis.cosquillas.tecla(SimpleNamespace(key=pygame.K_SEMICOLON, mod=pygame.KMOD_CTRL))
    p._t_audio += 6
    p.sis.cosquillas.tecla(SimpleNamespace(key=pygame.K_SEMICOLON, mod=0, nueva_pulsacion=False))
    assert len(sonidos) == 2


def test_aceptar_y_devolver_solo_una_vez(robot, monkeypatch):
    p, q = _escena(robot)
    p.cfg["cosquillas_amor"] = "amistad"
    s = p.sis.cosquillas
    s.espera = 0
    p.eventos.emitir("tiempo", minutos=.001, dt=.01)
    assert s.propuesta and q.ficha["confianza"] == 75 and p.app.pila[-1] is p
    sonidos = _sonidos(p, monkeypatch)
    robot.tecla(pygame.K_SEMICOLON)
    assert q.ficha["confianza"] == 85 and s.devolver and "Te toca" in robot.dicho()
    sonidos.clear()
    robot.tecla(pygame.K_SEMICOLON)
    robot.tecla(pygame.K_SEMICOLON)
    assert q.ficha["confianza"] == 85 and sonidos == ["risa"]
    assert not s.propuesta and not hasattr(q, "_turno_cosquillas")
    s.tiempo(dt=40)
    assert not s.propuesta


@pytest.mark.parametrize("cambio", ["tiempo", "salida", "distancia", "enojo", "edad", "opcion", "seleccion", "cuerpo"])
def test_invitacion_no_accede_a_otra_persona(robot, monkeypatch, cambio):
    p, q = _escena(robot)
    s = p.sis.cosquillas
    s.tiempo(dt=90)
    assert s.propuesta
    otra = Persona("civil", *p.pos(), "Olga")
    otra.ficha = dict(q.ficha)
    p.personas.append(otra)
    if cambio == "tiempo":
        p._t_audio += 13
    elif cambio == "salida":
        p.personas.remove(q)
    elif cambio == "distancia":
        q.x += 4
    elif cambio == "enojo":
        q.hostil = True
    elif cambio == "edad":
        q.ciclo_vida["edad_dias"] = 16 * ciclo_vida.ANIO
    elif cambio == "opcion":
        p.cfg["cosquillas"] = False
    elif cambio == "seleccion":
        seleccion_robo.anotar(p, otra, "tab")
    else:
        q.ciclo_vida = ciclo_vida.nuevo_cuerpo(p, 35)
    sonidos = _sonidos(p, monkeypatch)
    robot.tecla(pygame.K_SEMICOLON)
    assert not s.propuesta and not sonidos and "ya no está disponible" in robot.dicho()


def test_opcion_solo_iniciativa_ajena(robot):
    p, q = _escena(robot)
    s = p.sis.cosquillas
    p.cfg["cosquillas"] = False
    s.tiempo(dt=120)
    assert not s.propuesta
    p.cfg["cosquillas"] = True
    s.tiempo(dt=20)
    assert s.propuesta
    p._t_audio += 13
    s.tiempo(dt=.1)
    assert not s.propuesta and p.app.pila[-1] is p


@pytest.mark.parametrize("caso", ["menor", "incapaz", "lejos", "muerto", "desconocido", "enemigo", "pacifismo", "historia"])
def test_rechazo_no_hay_contacto_ni_dano(robot, monkeypatch, caso):
    p, q = _escena(robot, 0)
    seleccion_robo.anotar(p, q, "tab")
    if caso == "menor":
        q.ficha["edad"] = 17
    elif caso == "incapaz":
        q.t_gas = 5
    elif caso == "lejos":
        q.x += 4
    elif caso == "muerto":
        q.muerto = True
    elif caso in ("enemigo", "pacifismo", "historia"):
        q.hostil = True
        q.estado = "ataca"
        q.tag = "historia" if caso == "historia" else None
        p.cfg["pacifismo"] = caso == "pacifismo"
    antes = q.hostil, q.salud, p.j.estrellas
    sonidos = _sonidos(p, monkeypatch)
    robot.tecla(pygame.K_SEMICOLON)
    assert sonidos == (["grito"] if caso == "enemigo" else [])
    assert antes == (q.hostil, q.salud, p.j.estrellas)
    if caso == "desconocido":
        assert "Respetas" in robot.dicho()


def test_interior_tecla_llega_a_la_misma_persona(robot):
    p, l = preparar(robot)
    q = ocupante(p, l, "civil")
    q.ficha = {"confianza": 78}
    s = abrir(p, l)
    with s.contexto():
        q.x, q.y = p.pos()
    robot.tecla(pygame.K_SEMICOLON)
    assert "Cliente real acepta" in robot.dicho() and p.app.pila[-1] is s


@pytest.mark.parametrize("origen", ["prision", "movil", "social", "familia"])
def test_se_reconoce_confianza_y_se_respeta_una_agresion(robot, origen):
    p, q = _escena(robot, 0)
    s = p.sis.cosquillas
    if origen == "prision":
        q.prision_id = "eva"
        p.jus_sumar_confianza("eva", 80)
    elif origen == "movil":
        p.j.conocidos.append({"vida_id": ciclo_vida.cuerpo(p, q)["id"], "amistad": 90})
    elif origen == "familia":
        p._familia_actores = {q: {"afecto": 100}}
    else:
        q._vida_social_id = "eva"
        p.j.relaciones["eva"] = {"afinidad": 100}
    s.tiempo(dt=90)
    assert s.propuesta
    if origen == "social":
        p.j.agresion_social.miedo["eva"] = p.dia
    else:
        q.conocido = {"agredido": 0, "tipo": "amistad", "datos": {}}
    robot.tecla(pygame.K_SEMICOLON)
    assert "ya no está disponible" in robot.dicho()
    s.tiempo(dt=90)
    assert not s.propuesta


def test_no_proponer_si_otra_ventana_tiene_el_foco(robot, monkeypatch):
    p, q = _escena(robot)
    p.cfg["callar_sin_foco"] = False
    monkeypatch.setattr(p.app, "con_foco", False, raising=False)
    p.sis.cosquillas.tiempo(dt=120)
    assert not p.sis.cosquillas.propuesta
