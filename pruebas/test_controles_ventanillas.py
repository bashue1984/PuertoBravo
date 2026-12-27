"""Mayúsculas P sigue con las ventanillas y ambos controles pueden disparar."""
import pygame
import pytest

from juego import ventanillas
from pruebas.test_180_vehiculos import _coche
from pruebas.test_182_trucos import _partida, _poner


@pytest.mark.parametrize("tecla", [pygame.K_LCTRL, pygame.K_RCTRL])
@pytest.mark.parametrize("truco", [False, True])
def test_ventanilla_y_disparo(robot, tecla, truco):
    p = _partida(robot, ventanillas="realista", disparo_alterno=False)
    v = _coche(robot, p)
    if truco:
        _poner(p, "armas_desde_vehiculo")
    p.dar_arma("pistola", 50)
    p.j.arma = "pistola"
    cargador = p.j.armas["pistola"]
    antes = cargador["cargador"]
    assert not ventanillas.bajadas(v)
    robot.tecla(tecla)
    assert ventanillas.bajadas(v)
    assert cargador["cargador"] == antes - int(truco)
    if not truco:
        robot.tecla(tecla)
    assert cargador["cargador"] == antes - 1
    robot.tecla(pygame.K_p, pygame.KMOD_SHIFT)
    assert not ventanillas.bajadas(v)
    assert cargador["cargador"] == antes - 1
