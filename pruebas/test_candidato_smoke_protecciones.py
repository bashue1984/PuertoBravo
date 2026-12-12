"""La sonda de protecciones usa App y daños reales y detecta retirar cada guardia."""
import pygame
import pytest

from herramientas import candidato_smoke as S, candidato_smoke_carretera as R
from herramientas import candidato_smoke_protecciones as P


def test_sonda_nativa_de_protecciones(robot):
    recibo = {"checks": [{"name": "anterior", "passed": True}]}
    P.ejecutar(robot.app, pygame, recibo, S.comprobar, S.elegir, {"_adulto": R._adulto})
    assert tuple(c["name"] for c in recibo["checks"][1:]) == P.COMPROBACIONES
    assert all(c["passed"] for c in recibo["checks"])


@pytest.mark.parametrize("rotura,nombre", [
    ("progreso", "protected_progress_native_lifecycle"),
    ("identidad", "protected_progress_native_lifecycle"),
    ("muerte", "immortal_native_damage_and_vehicle"),
])
def test_sonda_rechaza_protecciones_retiradas(robot, monkeypatch, rotura, nombre):
    from juego import progreso_protegido as PP, proteccion_jugador as PJ
    if rotura == "progreso":
        monkeypatch.setattr(PP.Progreso, "ajustar", lambda self, j, grupo, clave, valor: valor)
    elif rotura == "identidad":
        original = PP.Progreso.cuerpo
        monkeypatch.setattr(PP.Progreso, "cuerpo", lambda self, j, crear=False: original(self, j))
    else:
        monkeypatch.setattr(PJ, "vigente", lambda p: False)
    recibo = {"checks": []}
    with pytest.raises(RuntimeError, match=nombre):
        P.ejecutar(robot.app, pygame, recibo, S.comprobar, S.elegir, {"_adulto": R._adulto})
    assert recibo["checks"][-1]["name"] == nombre and not recibo["checks"][-1]["passed"]
