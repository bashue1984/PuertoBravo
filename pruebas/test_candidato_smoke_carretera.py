"""Ensayo nativo de las ocho sondas exigidas al juego compilado."""
import copy

import pygame
import pytest

from herramientas import candidato_smoke as S
from herramientas import candidato_smoke_historico as H
from herramientas import candidato_smoke_carretera as R


def test_sondas_carretera_conservan_recibos_previos_y_usan_servicios_nativos(robot):
    recibo = {"checks": []}
    S.infancia(robot.app, pygame, recibo)
    S.infancia_publica(robot.app, pygame, recibo)
    S.adulto(robot.app, pygame, recibo)
    S.vida_publica(robot.app, pygame, recibo)
    H.ejecutar(robot.app, pygame, recibo, S.comprobar, S.elegir)
    anterior = robot.app.partida
    assert anterior.j.veh is not None and anterior.j.veh.alt > 0
    previas = copy.deepcopy(recibo["checks"])
    try:
        R.ejecutar(robot.app, pygame, recibo, S.comprobar, S.elegir)
    finally:
        print(recibo)
    assert robot.app.partida is not anterior
    assert recibo["checks"][:len(previas)] == previas
    nuevas = recibo["checks"][len(previas):]
    assert tuple(c["name"] for c in nuevas) == R.COMPROBACIONES
    assert len(nuevas) == 8 and all(c["passed"] for c in recibo["checks"])


@pytest.mark.parametrize("rotura,nombre", [
    ("surtidor", "roadside_pump_engine_off"),
    ("descanso", "roadside_rest_native_effects"),
])
def test_sondas_detectan_surtidor_sin_combustible_y_descanso_sin_tiempo(
        robot, monkeypatch, rotura, nombre):
    from juego.partida import Partida

    recibo = {"checks": []}
    if rotura == "surtidor":
        monkeypatch.setattr(Partida, "repostar", lambda *args, **kwargs: 10)
    else:
        pasar = Partida.pasar_horas
        def sin_noche(self, horas, *args, **kwargs):
            if horas == 8 and kwargs.get("dormir"):
                return None
            return pasar(self, horas, *args, **kwargs)
        monkeypatch.setattr(Partida, "pasar_horas", sin_noche)
    with pytest.raises(RuntimeError, match=nombre):
        R.ejecutar(robot.app, pygame, recibo, S.comprobar, S.elegir)
    assert recibo["checks"][-1]["name"] == nombre
    assert recibo["checks"][-1]["passed"] is False
