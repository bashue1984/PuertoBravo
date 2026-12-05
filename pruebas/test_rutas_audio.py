"""Rutas largas y propiedad de los archivos, sin abrir audio ni cargar el modelo de voz."""
import io
import os
from pathlib import Path

import numpy as np
import pytest
import soundfile as sf

from juego import rutas_audio as R, sintesis as S, vozgen as V


@pytest.fixture
def carpeta_larga(tmp_path):
    p = tmp_path / ('sonidos-' + 'a' * 85) / ('personajes-' + 'b' * 85)
    while len(str(p)) < 290:
        p /= 'subcarpeta-con-acento-Á'
    os.makedirs(R.sistema(p), exist_ok=True)
    return p


@pytest.mark.parametrize('extension', ['wav', 'flac'])
@pytest.mark.parametrize('tipo', [str, bytes, Path])
def test_escritura_lectura_y_duracion_en_ruta_larga(carpeta_larga, extension, tipo):
    p = carpeta_larga / ('grabación.' + extension)
    ruta = os.fsencode(p) if tipo is bytes else tipo(p)
    pcm = np.sin(np.arange(4410, dtype=np.float32) * .1) * .2
    S.escribir_wav(ruta, pcm)
    assert S.duracion_audio(ruta) == pytest.approx(.1)
    assert np.allclose(S.leer_audio(ruta), pcm, atol=1 / 32768)
    with R.abrir(ruta, 'rb') as f:
        assert sf.info(f).format == extension.upper()


def test_ogg_y_cache_conservan_nombre_y_marca(carpeta_larga, monkeypatch):
    pcm = np.sin(np.arange(8820, dtype=np.float32) * .1) * .2
    g = V.Generador()
    monkeypatch.setattr(g, 'sintetizar', lambda voz, texto: (pcm, 44100))
    frase = (str(carpeta_larga / 'frase.ogg'), 'encarna', 'Hola, Álex.', 'historia')
    g._guardar(frase)
    assert g._vale(frase)
    assert len(S.leer_audio(frase[0])) == len(pcm)
    assert not os.path.exists(R.sistema(frase[0] + '.tmp'))
    with open(R.sistema(frase[0] + '.txt'), encoding='ascii') as f:
        assert f.read() == g._marca(frase)
    assert not frase[0].startswith('\\\\?\\')


def test_lectura_parcial_no_cierra_el_flujo_del_llamador():
    archivo = io.BytesIO()
    sf.write(archivo, np.zeros(44100, np.float32), 44100, format='WAV')
    archivo.seek(0)
    assert len(S.leer_audio(archivo, maximo=.1, desde=.5)) == 4410
    assert not archivo.closed
    archivo.seek(0)
    assert S.duracion_audio(archivo) == pytest.approx(1.)
    assert not archivo.closed


def test_no_cierra_el_descriptor_del_llamador(tmp_path):
    ruta = tmp_path / 'prestado.wav'
    sf.write(ruta, np.zeros(4410, np.float32), 44100)
    descriptor = os.open(ruta, os.O_RDONLY | getattr(os, 'O_BINARY', 0))
    try:
        assert len(S.leer_audio(descriptor)) == 4410
        assert os.fstat(descriptor).st_size > 4410
    finally:
        os.close(descriptor)


@pytest.mark.parametrize('entrada,salida', [
    (r'C:\sonidos\voz.wav', '\\\\?\\C:\\sonidos\\voz.wav'),
    (r'\\servidor\carpeta\voz.wav', '\\\\?\\UNC\\servidor\\carpeta\\voz.wav'),
    ('\\\\?\\C:\\sonidos\\voz.wav', '\\\\?\\C:\\sonidos\\voz.wav'),
])
def test_conversion_windows_y_prefijos_existentes(monkeypatch, entrada, salida):
    monkeypatch.setattr(R, '_WINDOWS', True)
    assert R.sistema(entrada) == salida
    assert R.sistema(os.fsencode(entrada)) == os.fsencode(salida)


def test_otros_sistemas_y_flujos_no_se_modifican(monkeypatch):
    monkeypatch.setattr(R, '_WINDOWS', False)
    p = Path('sonidos/voz.wav')
    assert R.sistema(p) is p
    archivo = io.BytesIO(b'audio')
    with R.abrir(archivo, 'rb') as mismo:
        assert mismo is archivo
    assert not archivo.closed
