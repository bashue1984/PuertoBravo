"""Las sondas de controles ejecutan el mismo App que usará la copia compilada."""
import copy

import pygame
import pytest

from herramientas import candidato_smoke as S
from herramientas import candidato_smoke_carretera as R
from herramientas import candidato_smoke_controles as C


def test_sondas_q_y_f1_usan_app_nativo_y_conservan_recibos(robot):
    recibo = {"checks": [{"name": "anterior", "passed": True}]}
    previas = copy.deepcopy(recibo["checks"])
    C.ejecutar(robot.app, pygame, recibo, S.comprobar, S.elegir, {"_adulto": R._adulto})
    assert recibo["checks"][:len(previas)] == previas
    nuevas = recibo["checks"][len(previas):]
    assert tuple(c["name"] for c in nuevas) == C.COMPROBACIONES
    assert all(c["passed"] for c in nuevas)


@pytest.mark.parametrize("rotura,nombre", [
    ("q", "q_conversion_selected_vehicle"),
    ("f1", "english_options_native_f1"),
])
def test_sondas_detectan_venta_sin_q_y_f1_sin_ayuda(robot, monkeypatch, rotura, nombre):
    from juego import target_conversion as T
    from juego.menus import Menu

    if rotura == "q":
        monkeypatch.setattr(T, "solicitado", lambda p: None)
    else:
        tecla = Menu.tecla
        def sin_f1(self, evento):
            if evento.key != pygame.K_F1:
                return tecla(self, evento)
        monkeypatch.setattr(Menu, "tecla", sin_f1)
    recibo = {"checks": []}
    with pytest.raises(RuntimeError, match=nombre):
        C.ejecutar(robot.app, pygame, recibo, S.comprobar, S.elegir, {"_adulto": R._adulto})
    assert recibo["checks"][-1]["name"] == nombre
    assert recibo["checks"][-1]["passed"] is False
