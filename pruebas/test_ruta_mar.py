"""Las rutas del piloto por el mar (ruta_mar.py): rectas si se puede, rodeando lo que haya y sin tirones."""
import math
import random
import time

import pytest

from juego import mundo as M, piloto_vehiculos as PV, ruta_mar, trucos_mundo


@pytest.fixture(scope="module")
def mapas():
    return M.crear_mapas(M.cargar_datos(con_mods=False))


def por_el_agua(mundo, desde, ruta):
    return all(PV._paso_libre(mundo, False, *a, *b, cada=3.0) for a, b in zip([desde] + ruta, ruta))


def test_sin_nada_delante_va_recto(mapas):
    assert ruta_mar.buscar(mapas["mar"], (200, 200), (1200, 250), 4) == [(1200, 250)]
    assert ruta_mar.buscar(mapas["alta_mar"], (4000, 3300), (7800, 200), 4) == [(7800, 200)]


def test_rodea_las_islas_y_el_mar_de_la_costa(mapas):
    mar, alta = mapas["mar"], mapas["alta_mar"]
    for mundo, a, b in ((mar, (1500, 200), (1500, 700)), (alta, (1300, 1600), (1300, 1200)), (alta, (2500, 4500), (5500, 4500))):
        r = ruta_mar.buscar(mundo, a, b, 4)
        assert len(r) > 1 and r[-1] == b and por_el_agua(mundo, a, r)
        largo = sum(math.dist(p, q) for p, q in zip([a] + r, r))
        assert largo < math.dist(a, b) * (3 if mundo is alta else 1.5)
    assert trucos_mundo._ruta_agua(mar, (1500, 200), (1500, 700), margen=4.0) == ruta_mar.buscar(mar, (1500, 200), (1500, 700), 4.0)


def test_a_tierra_adentro_no_y_a_la_orilla_si(mapas):
    mar = mapas["mar"]
    assert ruta_mar.buscar(mar, (1500, 200), (1500, 400)) == []
    assert ruta_mar.buscar(mar, (1500, 200), (1500, 272), 4)[-1] == (1500, 272)


def test_desde_cualquier_punto_hay_camino_y_se_calcula_sin_tirones(mapas):
    """Cualquier punto de agua con cualquier otro, sin pisar tierra, y en mucho menos de lo que dura un fotograma."""
    azar = random.Random(7)
    for ident in ("mar", "alta_mar"):
        mundo = mapas[ident]
        tiempo, hechas = 0.0, 0
        while hechas < 60:
            a, b = ((azar.uniform(5, mundo.ancho - 5), azar.uniform(5, mundo.alto - 5)) for _ in range(2))
            if not (mundo.transitable(*a) and mundo.transitable(*b)):
                continue
            t = time.perf_counter()
            r = ruta_mar.buscar(mundo, a, b, 4.0) or ruta_mar.buscar(mundo, a, b)
            tiempo += time.perf_counter() - t
            assert r and por_el_agua(mundo, a, r), (ident, a, b)
            hechas += 1
        assert tiempo / hechas < 0.012, (ident, tiempo / hechas)
