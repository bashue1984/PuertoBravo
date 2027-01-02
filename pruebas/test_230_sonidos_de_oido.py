"""Los sonidos de los temblores, el tambor de la grada, los oficios de oído, el mar y los hijos (sintesis_oidos.py), de serie y en
los siete packs: que estén, que no salgan mudos ni saturen, que los bucles no tengan costura y que el tambor se pueda tocar a ritmo."""
import glob
import json
import os

import numpy as np
import pytest
import soundfile as sf

from juego import catalogo_sonidos as cat, packs, rutas, sintesis, sintesis_oidos

NOMBRES = sorted(sintesis_oidos._sonidos_oidos())
BUCLES = ("circuito_zumbido", "estadio_silencio", "temblor")
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXTRA = os.path.join(RAIZ, "componentes_extra")
CARPETAS = {p: os.path.join(rutas.PACKS, p) for p in ("por_defecto", "realista", "alternativo", "retro", "envolvente")}
CARPETAS |= {p: os.path.join(EXTRA, "sonidos_" + p, "pack") for p in ("genny", "modelado_fisico", "alquimia")}
PACKS = [pytest.param(c, id=p) for p, c in CARPETAS.items()]


def _leer(carpeta, nombre):
    d, sr = sf.read(os.path.join(carpeta, nombre + sintesis.FORMATO), always_2d=True)
    assert sr == sintesis.SR
    return d.mean(axis=1)


def _centro(d):
    x = np.abs(np.fft.rfft(d)) ** 2
    return float((x * np.fft.rfftfreq(len(d), 1 / sintesis.SR)).sum() / x.sum())


def _ataque(d):
    """En qué milisegundo llega por primera vez a la cuarta parte de su pico."""
    return float(np.argmax(np.abs(d) > 0.25 * np.abs(d).max())) / sintesis.SR * 1000


@pytest.mark.parametrize("carpeta", PACKS)
def test_estan_se_oyen_y_no_saturan(carpeta):
    for n in NOMBRES:
        d = _leer(carpeta, n)
        assert 0.1 < np.abs(d).max() < 0.999, f"{n}: pico {np.abs(d).max():.3f}"
        assert packs.nivel(d.astype(np.float32)) > 0.03, f"{n}: casi mudo"


@pytest.mark.parametrize("carpeta", PACKS)
def test_los_bucles_empalman(carpeta):
    for n in BUCLES:
        assert sintesis.es_bucle(n)
        d = _leer(carpeta, n)
        assert abs(d[0] - d[-1]) <= 1.5 * np.abs(np.diff(d)).max(), f"{n}: la vuelta hace clic"


@pytest.mark.parametrize("carpeta", PACKS)
def test_el_tambor_se_toca_a_ritmo(carpeta):
    """El golpe empieza en el primer milisegundo, y el tuyo, el de la grada y el aviso de turno no se confunden."""
    golpes = {n: _leer(carpeta, n) for n in ("tambor_grada", "tambor_guia", "tambor_turno", "tambor_ronda")}
    for n, d in golpes.items():
        assert _ataque(d) < 1.0, f"{n}: empieza tarde, a los {_ataque(d):.1f} ms"
    assert _centro(golpes["tambor_guia"]) > 4 * _centro(golpes["tambor_grada"])      # dos octavas por encima
    turno = golpes["tambor_turno"]
    corte = int(0.11 * sintesis.SR)
    graves = np.abs(np.fft.rfft(turno)) ** 2
    f = np.fft.rfftfreq(len(turno), 1 / sintesis.SR)
    assert graves[f < 400].sum() < 0.1 * graves.sum()                               # madera: nada del cuerpo de un tambor
    assert np.abs(turno[corte:]).max() > 0.3 * np.abs(turno).max()                  # son dos toques


def test_el_ritmo_de_la_ronda_cae_en_su_sitio():
    d = np.abs(_leer(CARPETAS["por_defecto"], "tambor_ronda"))
    for i, c in enumerate(sintesis_oidos.PATRON * 2):
        t = int(i * sintesis_oidos.PASO_RITMO * sintesis.SR)
        antes, despues = d[max(0, t - 900):max(1, t - 10)].max(), d[t:t + 400].max()
        assert (despues > 4 * antes) if c == "x" else (despues < 0.2), i


def test_el_catalogo_y_los_pedidos_dicen_lo_mismo():
    assert all(n in cat.FICHAS for n in NOMBRES) and len(NOMBRES) == 23
    pedidos = set()
    for ruta in glob.glob(os.path.join(RAIZ, "data", "datos", "*.json")):
        with open(ruta, encoding="utf-8") as fichero:
            texto = fichero.read()
        pedidos |= {n for n in NOMBRES if f'"{n}"' in texto}
    assert {"manualidades", "cabana_salon", "circuito_zumbido", "interruptor_cuadro", "latido_soplo", "animal_silbido"} <= pedidos
    with open(os.path.join(rutas.PACKS, "por_defecto", "_niveles.json"), encoding="utf-8") as fichero:
        assert set(NOMBRES) <= set(json.load(fichero)["niveles"])
