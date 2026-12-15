"""Un sueño puede salir antes de medianoche, pero la misma fecha no concede un segundo."""
import random

import pytest

from pruebas.test_182_trucos import _partida, _poner


@pytest.mark.parametrize("recordado", [False, True])
def test_dormir_mismo_dia_y_volver_a_avanzar(robot, recordado):
    p = _partida(robot)
    p.cfg["suenos_noche"] = "cada_noche"
    p.cfg["suenos_diario"] = True
    _poner(p, "dia_marmota")
    s = p.sis.suenos_noche
    dia = p.dia
    rng = random.Random(42)
    assert s.activo() and s.probabilidad(1) == 100
    primero = s.tirar(1, rng)
    assert primero is not None
    s.apuntar(primero, "fin", recordado=recordado)
    assert p.j.suenos_noche.ultima == dia
    p._avanzar_dia()
    assert p.dia == dia and s.tirar(8, rng) is None
    p.truco_alternar("dia_marmota")
    assert not p.truco("dia_marmota")
    p._avanzar_dia()
    assert p.dia == dia + 1
    segundo = s.tirar(8, rng)
    assert segundo is not None and segundo["id"] != primero["id"]
