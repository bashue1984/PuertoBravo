"""La notaría da la primera pista. El reloj y el menú pertenecen al protagonista."""
import json

import pygame
import pytest

from juego import anillo_tiempo as A, epocas, i18n, reparto
from pruebas.test_comunidades import elegir, fila
from pruebas.test_historica import partida
from pruebas.test_idiomas_familia_diario import _fragmento, _huecos


def abrir(robot):
    robot.tecla(pygame.K_m)
    elegir(robot, "Anillo rúnico del tiempo")
    p = robot.p
    assert p.hora_txt() in p.app.pila[-1].titulo


def test_herencia_nueva_elegir_guardar_y_cargar(robot):
    p = partida(robot)
    p.completadas = ["m01"]
    assert not A.opciones(p)
    p.completadas.append("nc00")
    p.eventos.emitir("mision_completada", ident="nc00")
    assert epocas.baul(p)["anillo_tiempo"] is False
    abrir(robot)
    robot.tecla(pygame.K_F1)
    assert robot.dicho()
    obsoleta = fila(p, "Recoger el anillo").accion
    elegir(robot, "Dejarlo en el baúl")
    obsoleta()
    assert not epocas.baul(p)["anillo_tiempo"]
    elegir(robot, "Anillo rúnico del tiempo")
    elegir(robot, "Recoger el anillo")
    assert epocas.baul(p)["anillo_tiempo"]
    p.eventos.emitir("mision_completada", ident="nc00")
    assert epocas.baul(p)["anillo_tiempo"]
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    q = robot.p
    q.app.pila[:] = [q]
    assert epocas.baul(q)["anillo_tiempo"]
    abrir(robot)
    elegir(robot, "Tomo del tiempo")
    assert q.app.pila[-1].titulo == "Tomo del tiempo"
    assert len(q.app.pila[-1].opciones) > 2


@pytest.mark.parametrize("en_casa", (False, True))
def test_guardado_anterior_sigue_al_baul_y_usa_el_diario_real(robot, en_casa):
    p = partida(robot)
    p.completadas = ["m01", "nc00"]
    assert "anillo_tiempo" not in p.j.baul_epoca
    if en_casa:
        p.j.baul_epoca["casa"] = "casa_abuela"
        p.cambiar_mapa("monteferro", 100, 100)
        assert p.mundo.id == "monteferro"
    l = p.lugares["casa_abuela" if en_casa else "pb_baul_new_calder"]
    abrir(robot)
    elegir(robot, "Teletransportarte al baúl")
    assert p.app.pila[-1] is p and p.mundo.id == l.mapa
    assert abs(p.j.x - l.x) + abs(p.j.y - l.y) < 4
    abrir(robot)
    elegir(robot, "Abrir el diario")
    robot.frames(2)
    assert p.mundo.id == "new_calder" and "1912" in p.app.pila[-1].titulo
    assert not A.opciones(p)
    elegir(robot, "Continuar en 1929")
    assert not A.opciones(p)


def test_no_se_salta_bloqueos_ni_actua_desde_otro_menu(robot):
    p = partida(robot, epoca_cronicas=False)
    p.completadas = ["m01", "nc00"]
    p.saltadas.append("nc00")
    assert not A.opciones(p)
    p.saltadas.remove("nc00")
    abrir(robot)
    menu = p.app.pila[-1]
    assert not any(o.texto == "Tomo del tiempo" for o in menu.opciones)
    origen = p.mundo, p.j.x, p.j.y
    ir = fila(p, "Abrir el diario").accion
    p.j.estrellas = 2
    ir()
    assert p.app.pila[-1] is menu and origen == (p.mundo, p.j.x, p.j.y)
    p.j.estrellas = 0
    p.completadas.remove("nc00")
    ir()
    assert p.app.pila[-1] is menu and origen == (p.mundo, p.j.x, p.j.y)
    p.completadas.append("nc00")
    robot.tecla(pygame.K_ESCAPE)
    ir()
    assert origen == (p.mundo, p.j.x, p.j.y)


def test_nunca_suena_la_grabacion_del_antiguo_pagare_en_el_presente(robot, monkeypatch):
    p = partida(robot)
    baul = p.lugares["pb_baul_new_calder"]
    baul.desc = "Texto de un componente anterior"
    A.actualizar_baul(p)
    assert "anillo" in baul.desc
    monkeypatch.setattr(p, "voces_activas", lambda: True)
    monkeypatch.setattr(reparto.voces, "de_dialogo", lambda *a, **kw: ["voz"] * 5)
    ms = {m["id"]: m for m in p.datos["misiones"]}
    for ident, k, i in [("nc00", 4, 2), ("nce1", 8, 1)] + [("nce1", n, 2) for n in range(1, 7)]:
        m = ms[ident]
        frases, voces = reparto.dialogo(p, m, k, m["pasos"][k])
        assert "anillo" in frases[i][1] and not any("pagaré" in texto for _, texto in frases)
        assert voces[i] is None and voces[0] == "voz"
    assert "pagaré" in str(ms["nc01"]["pasos"])


@pytest.mark.parametrize("idioma", ("en", "de", "pl", "pt", "ru", "vi", "zh"))
def test_anillo_traducido(monkeypatch, idioma):
    actual = i18n.actual()
    monkeypatch.delenv("PUERTOBRAVO_IDIOMA", raising=False)
    try:
        assert i18n.cargar(idioma) == idioma
        textos = _fragmento(idioma, "anillo_tiempo")
        assert set(textos) == set(_fragmento("en", "anillo_tiempo"))
        for origen, destino in textos.items():
            assert destino.strip() and i18n.tr(origen) == destino and _huecos(origen) == _huecos(destino)
    finally:
        i18n.cargar(actual)
