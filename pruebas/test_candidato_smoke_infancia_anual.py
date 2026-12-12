"""Las sondas que usará el ejecutable conservan las reglas infantiles actuales."""
import pygame
import pytest

from herramientas import candidato_smoke as S


@pytest.mark.parametrize("sonda", [S.infancia, S.infancia_publica])
def test_sondas_infantiles_nativas_actuales(robot, sonda):
    recibo = {"checks": []}
    try:
        sonda(robot.app, pygame, recibo)
    finally:
        print(recibo)
    assert recibo["checks"] and all(c["passed"] for c in recibo["checks"])
