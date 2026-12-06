"""El juego jugado en inglés: las tres rondas de en_ronda.py (menús, opciones y móvil; todos los lugares; la partida
larga), cada una en un proceso con PUERTOBRAVO_IDIOMA=en.

Todo lo que dice tiene que estar en inglés: las frases que parecen españolas quedan en data/logs/fugas_en_<ronda>.txt.
Cada ronda tarda lo que su versión en español (test_ronda.py), menos de un minuto: van con las demás pruebas, no a mano.
"""
import os
import subprocess
import sys

import pytest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


@pytest.mark.parametrize("ronda", [
    "menus",
    pytest.param("lugares", marks=pytest.mark.xfail(strict=True, reason=(
        "en inglés quedan textos en español: «Se abre al completar la misión «{titulo}», que se coge en {lugar}.» "
        "(juego/menus_lugar.py:22, sin traducir en data/idiomas/en) y la lista de piezas de caza «conejo, perdiz, jabalí, ciervo»"))),
    "partida_larga",
])
def test_la_ronda_en_ingles_no_dice_nada_en_espanol(ronda):
    env = dict(os.environ, PUERTOBRAVO_IDIOMA="en", PYTHONIOENCODING="utf-8")
    r = subprocess.run([sys.executable, "-m", "pytest", os.path.join("pruebas", "en_ronda.py"), "-q", "-p", "no:cacheprovider", "-k", ronda],
                       cwd=RAIZ, env=env, capture_output=True, text=True, encoding="utf-8", timeout=1800)
    assert r.returncode == 0, r.stdout[-4000:]
    assert "1 passed" in r.stdout, r.stdout[-4000:]                  # la ronda se ha jugado, no se ha quedado sin recoger
