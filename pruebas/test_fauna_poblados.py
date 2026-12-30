"""Incursiones sin imputar delitos, protección de la calle y decisiones de la aldea."""
import json

from ayudas import elegir
from juego import ecologia_local as E, fauna_poblados as F, equipo_especial, estado_redes as ER
from juego.entidades import Persona, Jugador
from pruebas.test_182_trucos import _partida, _poner


def _caso(robot):
    p = _partida(robot)
    p.j.dinero = 100
    p.teletransportar(*ER.punto(p, "poblado"))
    return p, E.Paraje(p)


def _vecino(p, tipo="civil", dinero=0):
    q = Persona(tipo, *p.pos())
    q.dinero = dinero
    p.personas.append(q)
    return q


def test_sin_alarma_no_crea_registro_deshabilitado_y_reservas(robot):
    p, e = _caso(robot)
    assert not F.desplazamiento(e, "tala")
    assert not e.d.get("fauna")
    p.cfg["fauna_poblados"] = False
    assert not F.desplazamiento(e, "sequía")
    p.cfg["fauna_poblados"] = True
    e.d["bosque"] = 50
    n = e.actual("tigre")
    e.d["reservas"] = {"selva": True}
    assert not F.desplazamiento(e, "tala")
    e.d["reservas"].clear()
    assert F.desplazamiento(e, "tala")
    assert not F.desplazamiento(e, "tala")
    assert e.actual("tigre") == n - 1
    assert "Pánico" in F.aviso(e)
    assert not p.j.estrellas


def test_alarma_acude_la_gente_y_no_cobra_al_jugador(robot):
    p, e = _caso(robot)
    q = _vecino(p, dinero=20)
    assert F.desplazamiento(e, "sequia")
    alertado = F._incidente(e)
    assert q.estado == "huye" and alertado
    F.tiempo(p, 13, E.Paraje)
    assert not F._incidente(e) and F.proteger(e, "inundacion")
    assert p.j.dinero == 100 and q.dinero == 20 - e.reglas["fauna_alimento"]
    assert p.j.estrellas == 0
    assert not F.atender(e, alertado, "racion")


def test_dos_intervenciones_y_evacuacion_sin_culpa(robot):
    p, e = _caso(robot)
    q = _vecino(p, dinero=0)
    assert F.desplazamiento(e, "sequia")
    salud = p.j.salud
    F.tiempo(p, 13, E.Paraje)
    assert q.salud < 50 and p.j.salud == salud and not p.j.estrellas
    primera = q.salud
    assert "policía" in F.aviso(e)
    F.tiempo(p, 13, E.Paraje)
    assert q.salud == primera and p.j.salud < salud
    assert "militares" in F.aviso(e)
    salud = p.j.salud
    for _ in range(3):
        F.tiempo(p, 13, E.Paraje)
    assert not F._incidente(e) and p.j.salud == salud and q.salud == primera
    assert p.j.estrellas == 0


def test_alimentar_y_defender_la_plaza(robot):
    p, e = _caso(robot)
    assert F.desplazamiento(e, "incendio")
    e.bienes["pescado"] = 1
    E.abrir(p)
    elegir(robot, "Poblado y mercado")
    elegir(robot, "Alimentar con pescado")
    assert not e.bienes["pescado"] and p.j.dinero == 100
    assert not F._incidente(e) and F.proteger(e, "erupcion")
    copia = Jugador()
    copia.de_dict(json.loads(json.dumps(p.j.a_dict())))
    assert copia.redes.datos == p.j.redes.datos
    p.app.cerrar()
    p.app.cerrar()
    q = _vecino(p, tipo="banda")
    q.hostil = True
    F.tiempo(p, 13, E.Paraje)
    assert equipo_especial.incapacitado(p, q) and q.salud == 50
    p.dia += 1
    assert F.desplazamiento(e, "sequia") and not F._incidente(e)
    assert not p.j.estrellas


def test_pagado_una_vez_y_un_traslado_sin_saldo(robot):
    p, e = _caso(robot)
    p.j.dinero = 0
    F.desplazamiento(e, "sequia")
    x = F._incidente(e)
    assert not F.atender(e, x, "racion") and F._incidente(e) is x
    assert F.atender(e, x, "rescate") and not F.proteger(e, "inundacion")
    assert not F.desplazamiento(e, "sequia")
    p.dia += 1
    F.desplazamiento(e, "sequia")
    p.j.dinero = 100
    x = F._incidente(e)
    assert F.atender(e, x, "racion")
    assert not F.atender(e, x, "racion")
    assert p.j.dinero == 100 - e.reglas["fauna_alimento"]


def test_los_lejanos_no_reciben_dano_ni_el_jugador_invencible(robot):
    p, e = _caso(robot)
    F.desplazamiento(e, "tormenta")
    salud = p.j.salud
    p.teletransportar(*ER.punto(p, "selva"))
    x = F._incidente(e)
    F.tiempo(p, 90, E.Paraje)
    assert p.j.salud == salud and x["fase"] == 0
    p.dia += 1
    F.dia(e)
    F.dia(e)
    assert p.j.salud == salud and x["fase"] == 1
    p.teletransportar(*ER.punto(p, "poblado"))
    _poner(p, "invencible")
    F.tiempo(p, 13, E.Paraje)
    assert p.j.salud == salud and x["fase"] == 2


def test_sin_personas_antes_de_los_poblados_y_sin_dano_en_modo_pacifista(robot):
    p, e = _caso(robot)
    antiguo = E.Paraje(p, -400000)
    assert not F.desplazamiento(antiguo, "inundacion") and not F.aviso(antiguo)
    p.cfg["pacifismo"] = True
    salud = p.j.salud
    q = _vecino(p)
    F.desplazamiento(e, "sequia")
    for _ in range(6):
        F.tiempo(p, 13, E.Paraje)
    assert q.salud == 50 and p.j.salud == salud and not F._incidente(e)


def test_tala_activa_el_rescate_y_alimentar_cancela_la_intervencion(robot):
    p, e = _caso(robot)
    p.teletransportar(*ER.punto(p, "selva"))
    e.d["bosque"] = 84
    assert "Pánico" in e.talar(False)
    x = F._incidente(e)
    assert x and x["causa"] == "tala"
    assert not F.atender(e, x, "racion")
    p.teletransportar(*ER.punto(p, "montana"))
    _vecino(p)
    F.tiempo(p, 13, E.Paraje)
    assert "policía" in F.aviso(e)
    assert F.atender(e, x, "racion")
    antes = p.j.salud
    F.tiempo(p, 13, E.Paraje)
    assert p.j.salud == antes and not F._incidente(e)
    assert "guardianes" in F.aviso(e)
