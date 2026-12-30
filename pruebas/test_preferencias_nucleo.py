"""Tus opciones mandan en tus propuestas, sin decidir por las parejas de otras personas."""
import json

import pygame
import pytest

from juego import charla, identidad_hablada as IH, nucleo_estado as NE, romance_penal
from pruebas.test_183_foro856_banda import _partida, _banda, Azar
from pruebas.test_nucleo_lealtad_banda import incorporar
from pruebas.test_nucleo_leal import persona
from pruebas.test_romance_penal import _inicio


def _preferencia(p):
    p.cfg["mi_genero"] = "h"
    p.cfg["atraccion"] = "mujeres"


def test_no_aceptar_una_propuesta_antigua_ni_crear_otra(robot, monkeypatch):
    p = _partida(robot, adultos=True)
    f, = _banda(p, 1)
    f["g"] = "h"
    q = incorporar(p, f)
    romance = p.sis.banda_romance
    banda = p.sis.banda_viva
    monkeypatch.setattr(romance, "le_gustas", lambda _: True)
    p.cfg["atraccion"] = "todos"
    aviso = banda._nuevo_aviso("romance", f)
    assert aviso
    _preferencia(p)
    assert not romance.opciones_aviso(aviso)
    assert not romance.opciones_ficha(f, lambda _: None)
    banda.resolver(aviso, "si")
    assert aviso not in p.j.banda_viva.avisos
    romance._empieza({f["id"]: f}, Azar(0.))
    assert not p.j.banda_viva.avisos
    romance.coquetear(f)
    assert romance.contacto(f) is None and not p.j.banda_viva.romance
    assert romance.pid(f) not in p.j.relaciones
    assert f["lealtad"] == 100 and NE.miembro(p, q)


def test_preferencia_mutua_y_parejas_ajenas(robot):
    p = _partida(robot, adultos=True)
    _preferencia(p)
    a, b = _banda(p, 2)
    for f in (a, b):
        f["g"] = "h"
        incorporar(p, f)
    banda = p.sis.banda_viva
    banda.cambiar_relacion(a, b, 100)
    banda._deriva(Azar(0.))
    assert banda.pareja_de(a) is b
    c, = _banda(p, 1)
    c.update(g="m", le_atraen="m")
    assert p.sis.banda_romance.contacto(c) is None
    c["le_atraen"] = "h"
    assert p.sis.banda_romance.contacto(c)


@pytest.mark.parametrize("genero", ["h", "m"])
def test_j_y_nucleo_usan_la_misma_identidad_tras_recargar(robot, genero):
    p = _partida(robot, adultos=True)
    _preferencia(p)
    q = persona(p, nombre="Andrea")
    q.ficha.update(nombre="Andrea", genero=genero, edad=29, disponible=True,
                   le_atraen="hm", interes=True, presentado=True)
    charla.ficha(q)
    assert p.sis.nucleo.agregar(q)
    assert p.puede_proponer(q) == (genero == "m")
    robot.tecla(pygame.K_j)
    menu = p.app.pila[-1]
    assert "Andrea" in menu.titulo and IH.presentacion(q) in robot.dicho()
    assert any("pasar un rato juntos" in o.texto for o in menu.opciones) == (genero == "m")
    assert any("Pasar tiempo con" in o.texto for o in menu.opciones)
    robot.tecla(pygame.K_ESCAPE)
    p.cfg["atraccion"] = "hombres" if genero == "m" else "mujeres"
    antes = q.ficha["confianza"], p.j.dinero, p.reloj
    assert not p.proponer_aventura(q, en_hotel=True)
    assert antes == (q.ficha["confianza"], p.j.dinero, p.reloj)
    robot.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    p = robot.p
    p.sis.nucleo.menu()
    assert any(o.texto.startswith(IH.describir("Andrea", genero)) for o in p.app.pila[-1].opciones)


def test_no_se_ofrece_privado_en_prision_con_preferencia_incompatible(robot):
    p, s, q = _inicio(robot)
    _preferencia(p)
    q.genero = "h"
    assert not romance_penal.opciones(p, q.prision_id, lambda: True, solo_privado=True)
    q.genero = "m"
    assert romance_penal.opciones(p, q.prision_id, lambda: True, solo_privado=True)
