"""La sonda compilable usa el mismo App nativo y rechaza mandos rotos."""
import pygame
import pytest

from herramientas import candidato_smoke as S
from herramientas import candidato_smoke_carretera as R
from herramientas import candidato_smoke_movimiento_vehiculo as V


def test_sondas_movimiento_vehiculo_nativas(robot):
    # La sonda de carretera anterior dejó una pulsación de otra partida en este mismo App.
    R._adulto(robot.app, pygame)
    robot.app.inyectar(pygame.K_UP)
    robot.app.inyectar(pygame.K_LEFT)
    recibo = {"checks": [{"name": "anterior", "passed": True}]}
    V.ejecutar(robot.app, pygame, recibo, S.comprobar, S.elegir, {"_adulto": R._adulto})
    assert recibo["checks"][0] == {"name": "anterior", "passed": True}
    assert tuple(c["name"] for c in recibo["checks"][1:]) == V.COMPROBACIONES
    assert all(c["passed"] for c in recibo["checks"])


@pytest.mark.parametrize("rotura,nombre", [
    ("despegue", "vehicle_explicit_takeoff"), ("cardinal", "vehicle_cardinal_native_controls")])
def test_sondas_movimiento_rechazan_las_roturas(robot, monkeypatch, rotura, nombre):
    from juego import conduccion_cardinal, vuelo_libre
    if rotura == "despegue":
        monkeypatch.setattr(vuelo_libre, "despegar", lambda p, v: False)
    else:
        monkeypatch.setattr(conduccion_cardinal, "aplicar", lambda p, v, t: t)
    recibo = {"checks": []}
    with pytest.raises(RuntimeError, match=nombre):
        V.ejecutar(robot.app, pygame, recibo, S.comprobar, S.elegir, {"_adulto": R._adulto})
    assert recibo["checks"][-1]["name"] == nombre and not recibo["checks"][-1]["passed"]
