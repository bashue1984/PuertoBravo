"""El intento fallido queda registrado sin gastar el favor del día."""
import copy

import pygame
import pytest

from juego import justicia as J, menus_justicia as MJ, favores_prision as F, identidad_prision as IP, i18n
from juego import combate_interiores as CI
from pruebas.test_181_justicia_carcel import _elegir
from pruebas.test_favores_prision import preparar, abrir_favor, confirmar
from pruebas.test_poblacion_prision import entrar_modulo, guardias
from pruebas.test_regreso_monteferro import escapar, visitar


def reintentar(robot, p):
    MJ.hablar_preso(p, J.preso_def("rubio"))
    _elegir(robot, "Ofrecerte para un favor")
    m = p.app.pila[-1]
    assert m.opciones[0].texto.startswith("Reintentar el favor")
    assert "colchón" in m.opciones[0].texto
    assert m.opciones[0].ayuda
    robot.tecla(pygame.K_RETURN)
    confirmar(robot)


@pytest.mark.parametrize("antiguo", [False, True])
def test_reintentar_tras_guardar_solo_premia_el_exito(robot, monkeypatch, antiguo):
    p = preparar(robot)
    preso = p.jus_preso()
    monkeypatch.setattr(F.random, "random", lambda: 0.)
    repetir = abrir_favor(robot, p, "rubio")
    confirmar(robot)
    recibo, = F.registro(preso)["recibos"].values()
    assert recibo["pillado"] and not p.jus_confianza("rubio")
    if antiguo:
        recibo.pop("completado", None)
        preso.pop("favores_reintentar", None)
        preso["hoy"]["favor:rubio"] = p.dia
    else:
        assert not recibo["completado"] and "favor:rubio" not in preso["hoy"]
    p.app.empezar_partida(copy.deepcopy(p.a_dict()))
    p = robot.app.partida
    preso = p.jus_preso()
    conducta = preso["conducta"]
    monkeypatch.setattr(F.random, "random", lambda: 1.)
    reintentar(robot, p)
    repetir()
    assert preso["conducta"] == conducta
    assert p.jus_confianza("rubio") == J.AJ.entero("favor_confianza")
    assert preso["hoy"]["favor:rubio"] == p.dia
    recibos = F.registro(preso)["recibos"]
    assert len(recibos) == 2 and sum(bool(r.get("completado")) for r in recibos.values()) == 1
    _elegir(robot, "Ofrecerte para un favor")
    assert "Hoy ya" in robot.dicho() and len(recibos) == 2


def test_acatar_y_reintentar_en_el_modulo(robot, monkeypatch):
    p, s = entrar_modulo(robot)
    monkeypatch.setattr(F.random, "random", lambda: 0.)
    abrir_favor(robot, p, "rubio")
    confirmar(robot)
    assert s.parte
    _elegir(robot, "Acatar la orden")
    assert p.app.pila[-1] is s and not s.parte
    conducta = p.jus_preso()["conducta"]
    for g in guardias(s):
        g.ko = 30
    reintentar(robot, p)
    assert p.jus_preso()["conducta"] == conducta
    assert p.jus_confianza("rubio") == J.AJ.entero("favor_confianza")


def test_visita_tras_fuga_permite_reintentar_sin_reingreso(robot, monkeypatch):
    p, l = escapar(robot)
    s = visitar(robot, p, l)
    for g in guardias(s):
        s.posiciones[g] = s.xy
    monkeypatch.setattr(F.random, "random", lambda: 0.)
    abrir_favor(robot, p, "rubio")
    confirmar(robot)
    assert any(g.hostil for g in guardias(s)) and not p.jus_confianza("rubio")
    robot.tecla(pygame.K_ESCAPE)
    robot.tecla(pygame.K_h, pygame.KMOD_SHIFT)
    assert not any(g.hostil for g in guardias(s))
    monkeypatch.setattr(F.random, "random", lambda: 1.)
    reintentar(robot, p)
    assert not p.jus_preso() and p.jus()["fugado"]
    assert IP.actividad(p)["hoy"]["favor:rubio"] == p.dia
    assert p.jus_confianza("rubio") == J.AJ.entero("favor_confianza")


def test_rechazo_y_efectivo_insuficiente_no_gastan_la_donacion(robot):
    p = preparar(robot)
    p.j.dinero = 500
    repetir = abrir_favor(robot, p, "abuelo", donacion=1000)
    confirmar(robot)
    _elegir(robot, "No hacer el favor")
    assert "favor:abuelo" not in p.jus_preso()["hoy"]
    assert p.j.dinero == 500 and not p.jus().get("ayudas_familias")
    abrir_favor(robot, p, "abuelo", donacion=500)
    confirmar(robot)
    repetir()
    assert p.j.dinero == 0 and p.jus_preso()["redimidos"] == 3
    assert p.jus()["ayudas_familias"]["abuelo"]["total"] == 500
    assert len(p.jus()["ayudas_familias"]["abuelo"]["transferencias"]) == 1


def test_registros_incompletos_no_reabren_favores_pagados():
    recibos = {"a": None, "b": {}, "c": {"id": "c", "preso": "abuelo", "dia": 1, "pillado": True}}
    preso = {"favores_registro": {"recibos": recibos}, "hoy": {"favor:abuelo": 1}}
    F.registro(preso)
    assert preso["hoy"] == {"favor:abuelo": 1}
    assert not preso["favores_reintentar"]


def test_reintento_al_volver_de_visita_no_arrastra_el_credito(robot, monkeypatch):
    p, s = entrar_modulo(robot)
    monkeypatch.setattr(F.random, "random", lambda: 0.)
    abrir_favor(robot, p, "rubio")
    confirmar(robot)
    _elegir(robot, "Acatar la orden")
    F.registro(p.jus_preso())["credito"] = [2, 3]
    p.jus_fuga_hecha()
    CI.antes_transicion(p)
    p.sis.infancia.bloquear()
    l = p.lugares[J.PRISION]
    p.teletransportar(l.x, l.y)
    visitar(robot, p, l)
    monkeypatch.setattr(F.random, "random", lambda: 1.)
    reintentar(robot, p)
    d = F.registro(IP.actividad(p))
    assert len(d["recibos"]) == 1 and F.credito(d) == 0
    assert p.jus_confianza("rubio") == J.AJ.entero("favor_confianza")


def test_reintento_en_ingles_y_ayuda(robot, monkeypatch):
    p = preparar(robot)
    monkeypatch.setattr(F.random, "random", lambda: 0.)
    abrir_favor(robot, p, "rubio")
    confirmar(robot)
    anterior = i18n.actual()
    try:
        monkeypatch.delenv("PUERTOBRAVO_IDIOMA", raising=False)
        assert i18n.cargar("en") == "en"
        MJ.hablar_preso(p, J.preso_def("rubio"))
        _elegir(robot, "Offer to do a favor")
        m = p.app.pila[-1]
        assert m.opciones[0].texto.startswith("Retry the favour")
        robot.tecla(pygame.K_F1)
        assert "could catch you again" in p.app.voz.registro[-1]
    finally:
        i18n.cargar(anterior)
