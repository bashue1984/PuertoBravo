"""Vehículo real, conductor real, un solo delito y policía sin arrestos de coches."""
import copy
import json

import pytest

from juego import vehiculos_delincuentes as V, vehiculos_delincuentes_policia as P
from juego import justicia_npc as J, realismo_npc as RN, realismo_vehiculos as RV
from juego.entidades import Persona
from pruebas.test_182_trucos import _partida


def escena(robot, monkeypatch):
    p = _partida(robot, atropellos_realistas=True, bomberos_acuden=False,
                 combustible=False, averias=False, vuelo_real=False, vuelo_combustible=False, sin_policia=False)
    p.personas, p.vehiculos = [], []
    p.j.x, p.j.y = 100., 100.
    monkeypatch.setattr(p.mundo, "superficie", lambda x, y: "calzada")
    v = p.crear_vehiculo("sedan", 110., 100., 0, "trafico")
    v.vel, v.ocupado = 8., False
    return p, v


def persona(p, tipo, x, y):
    q = Persona(tipo, x, y, "Persona real")
    q.hostil, q.estado, q.salud = False, "quieto", 1000.
    p.personas.append(q)
    return q


def test_atropello_conductor_y_vehiculo_un_delito_sin_truco_ni_culpa_jugador(robot, monkeypatch):
    p, v = escena(robot, monkeypatch)
    conductor = persona(p, "civil", v.x, v.y)
    v.pasajeros, v.ocupado = [conductor], True
    victima = persona(p, "policia", v.x, v.y)
    antes = victima.salud
    assert not V.activo(p)
    RN.impacto(p, victima, v)
    assert victima.salud < antes
    assert v.delitos_vehiculo["impactos"] == v.delitos_vehiculo["delitos"] == 1
    assert P.nivel(p, v) == J.nivel(p, conductor) == 1
    assert J._estado(conductor)["puntos"] == 1
    assert p.j.estrellas == p.j.puntos_busqueda == 0
    assert not v.delitos_vehiculo["sin_conductor"]
    assert not P.registrar(p, v, victima, conductor)
    assert J._estado(conductor)["puntos"] == 1


def test_sin_conductor_registra_coche_sin_inventar_persona_y_policia_lo_inmoviliza(robot, monkeypatch):
    p, v = escena(robot, monkeypatch)
    agente = persona(p, "policia", 112., 100.)
    agente.arma, agente.t_disparo = "pistola", 0.
    antes = set(p.personas)
    RN.impacto(p, agente, v)
    assert set(p.personas) == antes and v.delitos_vehiculo["sin_conductor"]
    assert v.delitos_vehiculo["conductor_id"] is None and J.nivel(p, agente) == 0
    monkeypatch.setattr(P.random, "random", lambda: 0.)
    salud = v.salud
    P.paso(p, .1)
    assert p.agente_auxilia(agente, .1) and v.salud < salud
    assert p.j.puntos_busqueda == 0
    v.vel = 0.
    assert p.agente_auxilia(agente, .1)
    assert v.delitos_vehiculo["neutralizado"] and v.ia == "aparcado" and v.vel_obj == 0
    assert v in p.vehiculos and set(p.personas) == antes
    assert not P.agente(p, agente, .1)


def test_crimen_vehiculo_no_visto_no_inventa_denuncia_y_red_no_lo_activa(robot, monkeypatch):
    p, v = escena(robot, monkeypatch)
    victima = persona(p, "civil", v.x, v.y)
    victima.muerto, victima.salud = True, 0.
    p.j.x, p.j.y = 1000., 1000.
    d = V.identidad(p, v)
    d["impactos"] = 1
    assert not P.registrar(p, v, victima) and P.nivel(p, v) == 0
    p.j.x, p.j.y = 100., 100.
    p.app.enlace = object()
    try:
        assert not P.registrar(p, v, victima) and not J.descripcion(p, v)
    finally:
        p.app.enlace = None


def test_ficha_identidad_carga_limpia_y_mapa_sin_resucitar_destruidos(robot, monkeypatch):
    p, v = escena(robot, monkeypatch)
    v.ia = "aparcado"
    d = V.identidad(p, v)
    d.update(impactos=1, delitos=1, puntos=4, denunciado=True, neutralizado=True)
    ficha = json.loads(json.dumps(p._ficha_garaje(v)))
    assert ficha["delitos_vehiculo"]["id"] == d["id"]
    otro = p.crear_vehiculo("sedan", 120., 100., 0, "aparcado")
    p.averias_de_dict(otro, ficha)
    assert P.nivel(p, otro) == 2 and otro.delitos_vehiculo["neutralizado"]
    p.averias_de_dict(otro, {})
    assert not hasattr(otro, "delitos_vehiculo")
    p.vehiculos.remove(otro)
    saved = RV.guardar(p, {})
    assert not RV.activo(p) and saved["realismo_vehiculos"][p.mundo.id]["vehiculos"]
    p.vehiculos = []
    RV.cargar(p, copy.deepcopy(saved))
    iguales = [a for a in p.vehiculos if getattr(a, "delitos_vehiculo", {}).get("id") == d["id"]]
    assert len(iguales) == 1 and iguales[0].ia == "aparcado"
    RV.entrando_mapa(p)
    assert p.vehiculos.count(iguales[0]) == 1
    iguales[0].muerto = True
    despues = RV.guardar(p, {})
    p.vehiculos = []
    RV.cargar(p, despues)
    assert not any(getattr(a, "delitos_vehiculo", {}).get("id") == d["id"] for a in p.vehiculos)


def test_policia_no_usa_alcance_del_jugador_ni_ataca_su_vehiculo_actual(robot, monkeypatch):
    from pruebas.test_182_trucos import _poner
    p, v = escena(robot, monkeypatch)
    _poner(p, "alcance_mapa")
    d = V.identidad(p, v)
    d.update(puntos=20, denunciado=True)
    agente = persona(p, "policia", 112., 100.)
    agente.arma, agente.t_disparo = "pistola", 0.
    v.alt = 100.
    P.paso(p, .1)
    assert not p.agente_auxilia(agente, .1)
    v.alt = 0.
    p._subir(v, False)
    P.paso(p, .1)
    assert not P.agente(p, agente, .1)


def test_conductor_no_es_testigo_de_si_mismo_y_denuncia_no_aparece_mas_tarde(robot, monkeypatch):
    from juego import equipo_especial as E
    p, v = escena(robot, monkeypatch)
    conductor = persona(p, "civil", v.x, v.y)
    v.pasajeros, v.ocupado = [conductor], True
    victima = persona(p, "civil", v.x, v.y)
    E.estado(victima)["aturdido"] = 20.
    p.j.x, p.j.y = 1000., 1000.
    antes = victima.salud
    RN.impacto(p, victima, v)
    assert victima.salud < antes and v.delitos_vehiculo["impactos"] == 1
    assert P.nivel(p, v) == J.nivel(p, conductor) == 0
    p.j.x, p.j.y = 110., 100.
    assert not P.registrar(p, v, victima, conductor)
    assert P.nivel(p, v) == 0


def test_patrulla_sin_persona_inventada_distingue_persecucion_de_atropello_inocente(robot, monkeypatch):
    p, _ = escena(robot, monkeypatch)
    patrulla = p.crear_vehiculo("patrulla", 110., 100., 0, "policia")
    patrulla.ocupado, patrulla.vel = True, 8.
    assert V.conductor(p, patrulla) is None
    p.poner_busqueda(2)
    p.actualizar_policia(0)
    p.j.salud = 100.
    assert V.impacto(p, patrulla, p.j, 101.)
    assert patrulla.delitos_vehiculo["impactos"] == 1 and P.nivel(p, patrulla) == 0
    victima = persona(p, "civil", 110., 100.)
    assert V.impacto(p, patrulla, victima, victima.salud+1)
    assert P.nivel(p, patrulla) == 1 and J.nivel(p, victima) == 0
    assert patrulla.delitos_vehiculo["conductor_id"] is None
