"""Los puestos de Monteferro no impiden a dos compañeros del núcleo conocerse."""
import json

import pygame
import pytest

from juego import bodas_nucleo as B, ciclo_vida as C, combate_interiores as CI
from juego import identidad_prision as IP, nucleo_estado as NE, romance_penal as RP
from pruebas.test_181_justicia_carcel import _elegir, _textos
from pruebas.test_boda_penal import _iris, PEDIR
from pruebas.test_guardias_nucleo import hablar, invitacion
from pruebas.test_poblacion_prision import guardias
from pruebas.test_regreso_monteferro import visitar


def _pareja(robot):
    p, s, iris, r = _iris(robot)
    raul = next(q for q in guardias(s) if q is not iris)
    for q in (iris, raul):
        p.jus_sumar_confianza(q.prision_id, 100)
        hablar(robot, s, q)
        _elegir(robot, invitacion(q))
        if q is iris:
            _elegir(robot, PEDIR)
            _elegir(robot, "Sí, acepto")
        robot.tecla(pygame.K_ESCAPE)
        assert "perfil_boda" not in NE.ficha(p, q)
    assert B.conyuge(p, IP.clave(iris.prision_id)) and r["compromiso"] == "casados"
    return p, s, iris, raul


def _recargar(p):
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    nuevo = p.app.partida
    return nuevo, nuevo.app.pila[-1]


def test_guardias_con_turnos_opuestos_eligen_en_el_menu_y_conservan_sus_puestos(robot):
    p, s, iris, raul = _pareja(robot)
    p, s = _recargar(p)
    for hora in (19, 12):
        p.reloj = hora * 60
        assert RP.en_servicio(p, iris.prision_id) != RP.en_servicio(p, raul.prision_id)
        B.menu(p)
        for q in (iris, raul):
            assert "Invitar a " + q.nombre + " a elegir pareja para casarse" in _textos(robot)
            assert "Proponer matrimonio a " + q.nombre not in _textos(robot)
            _elegir(robot, "Invitar a " + q.nombre + " a elegir")
            assert len(B._uniones(p)) == 1
        robot.tecla(pygame.K_ESCAPE)
    assert all(IP.disponible(p, q.prision_id) for q in guardias(s))
    p, s = _recargar(p)
    assert len(B._uniones(p)) == 1 and len(guardias(s)) == 2
    assert p.j.stats["bodas"] == 1 and B.conyuge(p, IP.clave(iris.prision_id))


def test_radio_en_distintos_puestos_y_boda_tras_tres_dias_sin_repetir(robot, monkeypatch):
    p, s, iris, raul = _pareja(robot)
    p.j.estrellas, p.cfg["charla_peatones"] = 0, "muchas"
    s.xy = (50., 42.)
    s.posiciones[iris], s.posiciones[raul] = (50., 54.), (50., 68.)
    voces = []
    monkeypatch.setattr(p, "decir", lambda texto, *a, **kw: voces.append(texto))
    with s.contexto():
        for _ in range(3):
            p.t += 40
            s.turno_prision(iris, .1)
            s.turno_prision(raul, .1)
    assert len([v for v in voces if iris.nombre in v and raul.nombre in v]) == 1
    assert IP.expediente(p, iris.prision_id)["ronda_social"]["con"] == raul.prision_id
    assert not B._uniones(p)
    p, s = _recargar(p)
    robot.frames(4)
    assert p.sis.nucleo.estado()["amistades_guardias"][0]["etapa"] == 1
    p.dia += 1
    p.t += 30
    robot.frames(4)
    B.menu(p)
    assert any("están saliendo" in t for t in _textos(robot))
    robot.tecla(pygame.K_ESCAPE)
    for _ in range(2):
        p.dia += 1
        p.t += 30
        robot.frames(4)
    assert len(B._uniones(p)) == 1 and B._uniones(p)[0]["dia"] == p.dia - 1
    assert B.conyuge(p, IP.clave(iris.prision_id)) and p.j.stats["bodas"] == 1


@pytest.mark.parametrize("campo,valor", [
    ("le_atraen", "m"), ("interes", False), ("acepta_otras_bodas", False),
    ("quiere_casarse", False), ("solo_amigos", True), ("parentesco", "familia"), ("edad_dias", 17 * C.ANIO),
])
def test_revalidan_ambos_antes_del_si_y_pueden_seguir_como_amigos(robot, campo, valor):
    p, s, iris, raul = _pareja(robot)
    a, b = NE.ficha(p, iris), NE.ficha(p, raul)
    for _ in range(2):
        assert B.trato_guardias(p, a, b)
        p.dia += 1
    B.menu(p)
    (iris.ciclo_vida if campo == "edad_dias" else iris.ficha)[campo] = valor
    _elegir(robot, "Invitar a " + raul.nombre + " a elegir")
    assert not B._uniones(p)
    robot.tecla(pygame.K_ESCAPE)
    assert "cómo les ha ido" in B.trato_guardias(p, b, a)
    assert not B._uniones(p)


def test_respeta_negativa_guardada_y_el_silencio_aun_con_radio(robot, monkeypatch):
    p, s, iris, raul = _pareja(robot)
    raul.ficha["quiere_casarse"] = False
    s.guardar_fuera_de_turno()
    p, s = _recargar(p)
    p.cfg["charla_peatones"] = "nada"
    p.j.estrellas = 0
    voces = []
    monkeypatch.setattr(p, "decir", lambda texto, *a, **kw: voces.append(texto))
    with s.contexto():
        for _ in range(4):
            p.dia += 1
            p.t += 30
            for q in guardias(s):
                s.turno_prision(q, .05)
    assert not voces and not B._uniones(p)
    assert p.sis.nucleo.estado()["amistades_guardias"][0]["dia"] == p.dia
    B.menu(p)
    assert not any(t.startswith("Invitar a " + raul.nombre) for t in _textos(robot))


@pytest.mark.parametrize("sale", [False, True])
def test_regreso_al_modulo_y_escolta_voluntaria(robot, sale):
    p, s, iris, raul = _pareja(robot)
    IP.expediente(p, iris.prision_id)["decision_guardia"] = "se_queda"
    IP.expediente(p, raul.prision_id)["decision_guardia"] = "sale" if sale else "se_queda"
    p.jus_fuga_hecha()
    CI.antes_transicion(p)
    p.sis.infancia.bloquear()
    if not sale:
        p.teletransportar(s.l.x, s.l.y)
        s = visitar(robot, p, s.l)
    else:
        robot.frames()
        assert "Autobús a La Gaviota" in p.app.pila[-1].titulo
        robot.tecla(pygame.K_ESCAPE)
        assert p.app.pila[-1] is p
    for _ in range(3):
        p.t += 30
        p.dia += 1
        robot.frames(4)
        assert p.sis.nucleo.estado().get("amistades_guardias")
        assert all(B._perfil(p, m) for m in NE.miembros(p).values() if B._guardia(p, m))
    assert len(B._uniones(p)) == 1
    assert IP.disponible(p, iris.prision_id) and IP.disponible(p, raul.prision_id) != sale
    assert not p.jus_preso() and B.conyuge(p, IP.clave(iris.prision_id))
