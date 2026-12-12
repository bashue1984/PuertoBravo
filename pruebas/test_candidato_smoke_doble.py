"""La aceptación del doble usa relevos, daños y ranuras de la App real."""
import pygame
import pytest

from herramientas import candidato_smoke as S, candidato_smoke_carretera as R
from herramientas import candidato_smoke_doble as D


def test_sonda_nativa_del_doble(robot):
    recibo = {"checks": [{"name": "anterior", "passed": True}]}
    D.ejecutar(robot.app, pygame, recibo, S.comprobar, S.elegir, {"_adulto": R._adulto})
    assert tuple(c["name"] for c in recibo["checks"][1:]) == D.COMPROBACIONES
    assert all(c["passed"] for c in recibo["checks"])


@pytest.mark.parametrize("rotura,nombre", [
    ("relevo", "mortal_double_native_handoff_save"),
    ("premio", "mortal_double_native_reward_once"),
    ("repeticion", "mortal_double_native_reward_once"),
    ("contacto", "mortal_double_native_reward_once"),
])
def test_sonda_detecta_doble_roto(robot, monkeypatch, rotura, nombre):
    from juego import doble_jugador as DJ, doble_recompensa as DR
    if rotura == "relevo":
        monkeypatch.setattr(DJ.DobleJugador, "cambiar", lambda self, cambio: None)
    elif rotura == "premio":
        monkeypatch.setattr(DR, "aplicar", lambda p, snapshot: {"hab": {"punteria": 0}})
    elif rotura == "contacto":
        monkeypatch.setattr(DJ.DobleJugador, "contacto_vivo", lambda self, contacto: True)
    else:
        original = DJ.DobleJugador.baja
        def repetir(self, q):
            if self.registro().get("estado") == "cobrado":
                self.registro()["estado"] = "vivo"
            return original(self, q)
        monkeypatch.setattr(DJ.DobleJugador, "baja", repetir)
    recibo = {"checks": []}
    with pytest.raises(RuntimeError, match=nombre):
        D.ejecutar(robot.app, pygame, recibo, S.comprobar, S.elegir, {"_adulto": R._adulto})
    assert recibo["checks"][-1]["name"] == nombre and not recibo["checks"][-1]["passed"]


def test_sonda_detecta_ficha_incompleta_al_hablar(robot, monkeypatch):
    from juego import doble_jugador as DJ
    def incompleta(q):
        q.ficha = {"nombre": q.nombre, "genero": q.genero, "edad": 25}
        return q.ficha
    monkeypatch.setattr(DJ, "ficha", incompleta)
    recibo = {"checks": []}
    with pytest.raises(KeyError):
        D.ejecutar(robot.app, pygame, recibo, S.comprobar, S.elegir, {"_adulto": R._adulto})
    assert not any(c["name"] == D.COMPROBACIONES[0] and c["passed"] for c in recibo["checks"])
