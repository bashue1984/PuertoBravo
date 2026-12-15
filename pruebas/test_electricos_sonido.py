"""Comprueba los cinco efectos locales de la edición comunitaria y sus copias."""
from pathlib import Path

import numpy as np
import pytest
import soundfile as sf

from juego import rutas


@pytest.mark.parametrize("efecto", ["motor_coche_electrico", "motor_autobus_electrico", "puerta_autobus_abrir",
                                    "puerta_autobus_cerrar", "carga_electrica"])
def test_sonido_electrico_en_cada_pack(efecto):
    nombre = efecto + ".flac"
    serie = Path(rutas.PACKS, rutas.POR_DEFECTO, nombre)
    onda, sr = sf.read(serie)
    assert sr == 44100 and onda.ndim == 1 and len(onda) > .8 * sr
    assert .08 < np.abs(onda).max() < .98
    assert np.isfinite(onda).all() and np.sqrt(np.mean(onda ** 2)) > .01
    for pack in ("realista", "alternativo", "retro", "envolvente"):
        assert Path(rutas.PACKS, pack, nombre).read_bytes() == serie.read_bytes()
