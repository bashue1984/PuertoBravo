"""El mismo transporte de rutas largas debe servir para escribir WAV y FLAC."""
import os
from pathlib import Path

import numpy as np
import pytest
import soundfile as sf

from juego import rutas_audio as R, sintesis as S


@pytest.mark.parametrize('extension', ['wav', 'flac'])
@pytest.mark.parametrize('tipo', [str, bytes, Path])
def test_escritura_lectura_y_duracion_en_ruta_larga(tmp_path, extension, tipo):
    carpeta = tmp_path / ('sonidos-' + 'a' * 85) / ('escenas-' + 'b' * 85)
    while len(str(carpeta)) < 290:
        carpeta /= 'subcarpeta-con-acento-Á'
    os.makedirs(R.sistema(carpeta), exist_ok=True)
    p = carpeta / ('grabación.' + extension)
    ruta = os.fsencode(p) if tipo is bytes else tipo(p)
    pcm = np.sin(np.arange(4410, dtype=np.float32) * .1) * .2
    S.escribir_wav(ruta, pcm)
    assert S.duracion_audio(ruta) == pytest.approx(.1)
    assert np.allclose(S.leer_audio(ruta), pcm, atol=1 / 32768)
    with R.abrir(ruta, 'rb') as f:
        assert sf.info(f).format == extension.upper()
