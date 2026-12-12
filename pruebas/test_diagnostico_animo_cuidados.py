"""Diagnóstico temporal de las variaciones reales de ánimo durante los cuidados."""
import random
import traceback

import pytest

from juego.partida import Partida
from pruebas.test_cuidados_mayores import test_el_jugador_mayor_entra_recibe_cuidados_reales_y_sale_libremente as comprobar_cuidados


@pytest.mark.parametrize("semilla", range(20))
def test_trazar_animo_cuidados(robot, monkeypatch, semilla):
    cambios = []
    original = Partida.cambiar_animo

    def cambiar(p, n, *args, **kw):
        antes = p.j.animo
        valor = original(p, n, *args, **kw)
        cambios.append((n, antes, p.j.animo, p.dia, p.reloj,
                        [(x.name, x.lineno, x.line) for x in traceback.extract_stack(limit=7)[:-1]]))
        return valor

    random.seed(semilla)
    monkeypatch.setattr(Partida, "cambiar_animo", cambiar)
    try:
        comprobar_cuidados(robot)
    except AssertionError as error:
        pytest.fail(f"semilla={semilla}, cambios={cambios!r}; {error}", pytrace=False)
