"""La gente de las rondas callejeras recuerda sus decisiones entre visitas."""
import json

import pygame
import pytest

from juego import ciclo_vida, discernimiento, predicacion
from pruebas.test_cabildos import ciudad, hacer
from pruebas.test_predicacion import _grupos, _paso


def _puesto(p, tipo="inquisicion", n=0):
    return _paso(p).equipos[tipo][n]


def test_patrullas_recuerdan_vidas_entre_localidades_y_al_cargar(robot):
    p = ciudad(robot)
    q = _puesto(p)
    c = ciclo_vida.cuerpo(p, q)
    assert c["faccion_ronda"] == q.ronda_cabildo and c["postura_doctrina"] == q.postura_ronda
    c["moralidad"] = 78
    q.postura_ronda = "moderada" if q.postura_ronda != "moderada" else "defensa"
    p.cambiar_mapa("monteferro", 100, 100)
    assert c["postura_doctrina"] == q.postura_ronda
    otra = _puesto(p)
    assert ciclo_vida.cuerpo(p, otra)["id"] != c["id"]
    p.cambiar_mapa("puerto_bravo", 100, 100)
    assert ciclo_vida.cuerpo(p, _puesto(p)) is c
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    p = robot.app.partida
    r = _paso(p)
    agentes = _grupos(p, r)
    assert len({q.ciclo_vida["id"] for q in agentes}) == 4
    agente = r.equipos["inquisicion"][0]
    guardada = p.j.comunidad.nucleo["vidas_ronda"]["presente/puerto_bravo/inquisicion/0"]
    assert guardada is agente.ciclo_vida and guardada["id"] == c["id"] and guardada["moralidad"] == 78
    assert agente.postura_ronda == c["postura_doctrina"]


def test_recarga_sobre_la_misma_partida_renueva_la_ronda_sin_perder_vidas(robot):
    p = ciudad(robot)
    q = _puesto(p)
    identificador = q.ciclo_vida["id"]
    p.cargar_dict(json.loads(json.dumps(p.a_dict())))
    _paso(p, .1)
    reemplazo = _puesto(p)
    assert reemplazo is not q and q not in p.personas
    assert reemplazo.ciclo_vida["id"] == identificador
    assert reemplazo.ciclo_vida is p.j.comunidad.nucleo["vidas_ronda"][reemplazo.plaza_ronda]


def test_quien_eligio_la_estrella_no_vuelve_a_reclutar_al_saludar(robot, monkeypatch):
    p = ciudad(robot)
    r = _paso(p)
    q = r.equipos["psiquiatria"][0]
    c = ciclo_vida.cuerpo(p, q)
    assert discernimiento.alinear(p, q)
    r.salir()
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    p = robot.app.partida
    r = _paso(p)
    q = _puesto(p, "psiquiatria")
    assert q.ciclo_vida["id"] == c["id"] and q.ciclo_vida["camino_estrella"]
    assert q.postura_ronda == "pacifista" and not predicacion.afiliacion(p, q)
    p.j.x, p.j.y = q.x, q.y
    for otro in _grupos(p, r) - {q}:
        otro.x, otro.y = p.mundo.punto_libre(q.x + 45, q.y)
    invitaciones = []
    monkeypatch.setattr(predicacion, "invitacion", lambda grupo, tipo: invitaciones.append(tipo) or grupo)
    r.avisos.clear()
    _paso(p, .1)
    assert not invitaciones
    assert p.persona_para_hablar() is q
    robot.tecla(pygame.K_j)
    assert p.app.pila[-1] is not p and p.app.pila[-1].opciones


@pytest.mark.parametrize("cambio", ("muerto", "recluta", "nucleo", "rehen"))
def test_relevo_sin_resucitar_ni_duplicar_agentes(robot, cambio):
    p = ciudad(robot)
    r = _paso(p)
    q = r.equipos["inquisicion"][0]
    c = ciclo_vida.cuerpo(p, q)
    if cambio == "muerto":
        q.muerto = True
        q.salud = 0
    elif cambio == "recluta":
        q.tag, q.tipo = None, "aliado"
    elif cambio == "nucleo":
        assert p.sis.nucleo._registrar(c, q.nombre)
    else:
        q.rehen = True
    r.salir()
    relevo = _puesto(p)
    assert relevo is not q and ciclo_vida.cuerpo(p, relevo)["id"] != c["id"]
    assert not any(v["id"] == c["id"] for v in p.j.comunidad.nucleo["vidas_ronda"].values())
    assert q.ciclo_vida is c and (cambio != "muerto" or q.muerto)
    assert all(a is q or (getattr(a, "ciclo_vida", None) or {}).get("id") != c["id"] for a in p.personas)


def test_no_confunde_una_investigacion_con_el_turno_de_calle(robot):
    p = ciudad(robot)
    c = ciclo_vida.cuerpo(p, _puesto(p))
    hacer(p, "abrir")
    agente = _puesto(p)
    assert ciclo_vida.cuerpo(p, agente)["id"] != c["id"]
    assert not hasattr(agente, "postura_ronda")
    assert p.j.comunidad.nucleo["vidas_ronda"]["presente/puerto_bravo/inquisicion/0"] is c
