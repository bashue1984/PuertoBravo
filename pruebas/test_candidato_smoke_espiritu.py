"""Ensayo de las mismas transiciones que se ejecutan contra la biblioteca compilada."""
import copy
import json

import pygame
import pytest

from herramientas import candidato_smoke as S, candidato_smoke_carretera as R
from herramientas import candidato_smoke_espiritu as E


def test_sonda_nativa_de_espiritu_epocas_y_recursos(robot):
    recibo = {"checks": [{"name": "anterior", "passed": True}]}
    previo = copy.deepcopy(recibo["checks"])
    try:
        E.ejecutar(robot.app, pygame, recibo, S.comprobar, S.elegir,
                   {"_adulto": R._adulto, "_al_juego": R._al_juego})
    except RuntimeError:
        pytest.fail(json.dumps(recibo["checks"][-1], ensure_ascii=False))
    assert recibo["checks"][:len(previo)] == previo
    assert tuple(c["name"] for c in recibo["checks"][len(previo):]) == E.COMPROBACIONES
    assert all(c["passed"] for c in recibo["checks"])


@pytest.mark.parametrize("rotura,nombre", [
    ("identidad", "historical_native_distinct_bodies"),
    ("progreso", "spirit_native_reincarnation_body_health_and_world"),
    ("carga", "electric_native_payment_and_charge"),
])
def test_sonda_rechaza_defectos_reales(robot, monkeypatch, rotura, nombre):
    from juego import vidas_epocas as V, doble_recompensa as D, energia_vehiculos as B
    if rotura == "identidad":
        original = V.nuevo_pasado
        def misma_persona(p):
            datos = original(p)
            datos["ciclo_vida"]["jugador"]["id"] = V.C.cuerpo(p)["id"]
            return datos
        monkeypatch.setattr(V, "nuevo_pasado", misma_persona)
    elif rotura == "progreso":
        monkeypatch.setattr(D, "aplicar", lambda p, datos: {})
    else:
        monkeypatch.setattr(B, "cargar", lambda p, v, l: True)
    recibo = {"checks": []}
    with pytest.raises(RuntimeError, match=nombre):
        E.ejecutar(robot.app, pygame, recibo, S.comprobar, S.elegir,
                   {"_adulto": R._adulto, "_al_juego": R._al_juego})
    assert recibo["checks"][-1]["name"] == nombre and not recibo["checks"][-1]["passed"]
