"""La caja de la huelga con varios patrones de tráfico, sin ampliar el límite ni silenciar los cruces."""
import random

import pytest

from pruebas.test_184_piloto_ruta import _jugar_ruta


@pytest.mark.parametrize("semilla", [1234, 1929, 2026])
def test_nk2_con_trafico_reproducible(robot, semilla):
    random.seed(semilla)
    p, paso, vistos, pausas = _jugar_ruta(robot, "nk2")
    assert p.mision and p.mision["paso"] == 1
    assert pausas == 0 and len(vistos) == len(paso["puntos"])
    p.abandonar_mision()
