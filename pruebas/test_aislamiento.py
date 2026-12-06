"""Lo que cada prueba deja como lo encontró (pruebas/ayudas/aislar.py, usado por pruebas/conftest.py en todas): el
generador global de random, sys.path y los Ajustes del juego (issue 125, C6a)."""
import random
import sys

import pytest

from ayudas import aislar
from juego import ajustes, epocas


def test_el_azar_vuelve_a_como_estaba():
    random.seed(99)
    esperado = [random.random() for _ in range(3)]
    random.seed(99)
    with aislar.azar():
        random.seed(1)
        random.random()
    assert [random.random() for _ in range(3)] == esperado


def test_sys_path_vuelve_a_como_estaba():
    antes = list(sys.path)
    with aislar.sys_path():
        sys.path.insert(0, "una/carpeta/de/prueba")
        sys.path.remove(antes[-1])
    assert sys.path == antes


def test_los_ajustes_vuelven_a_como_estaban_aunque_la_prueba_falle():
    AJ = epocas.AJ
    n, l, n0 = AJ.n, AJ.l, AJ._n
    valor, frases = AJ.n["robo_baul_pct"], {k: list(v) for k, v in AJ.l.items()}
    with pytest.raises(RuntimeError):
        with aislar.ajustes():
            AJ.n["robo_baul_pct"] = 100
            AJ._n["robo_baul_pct"] = 7
            for v in AJ.l.values():
                v.append("una frase de prueba")
            AJ.l = {}                                     # y aunque ponga otro diccionario entero
            raise RuntimeError("la prueba falla")
    assert AJ.n is n and AJ.l is l and AJ._n is n0
    assert AJ.n["robo_baul_pct"] == valor and AJ._n["robo_baul_pct"] != 7 and AJ.l == frases


def test_cuentan_todos_los_ajustes_del_juego():
    from juego import partida  # noqa: F401  (con la partida, todos los módulos que tienen los suyos)
    assert len(ajustes._TODOS) > 50 and epocas.AJ in ajustes._TODOS
