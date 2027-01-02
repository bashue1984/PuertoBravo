"""La versión apagada de un sonido (audio.apagar) se hace con el juego en marcha: tiene que ser la del pasa bajos exacto, y
sin transformar el sonido entero, que paraba el juego con cada sonido nuevo."""
import numpy as np
import pytest

from juego import audio


def _exacto(x, corte):
    """El mismo filtro hecho con la transformada del sonido entero."""
    g = 1.0 / (1.0 + (np.fft.rfftfreq(len(x), 1.0 / audio.SR) / corte) ** 2)
    return np.fft.irfft(np.fft.rfft(x, axis=0) * (g[:, None] if x.ndim == 2 else g), len(x), axis=0)


@pytest.mark.unit
@pytest.mark.parametrize("forma", [(8,), (50,), (301, 2), (4411,), (22067, 2)])
def test_apagar_da_el_pasa_bajos_exacto_en_sonidos_cortos_y_largos(forma):
    x = np.random.default_rng(7).normal(0, 0.3, forma).astype(np.float32)
    y = audio.apagar(x)
    assert y.shape == x.shape and y.dtype == np.float32
    assert np.abs(y - _exacto(x, 900.0)).max() < 2e-5
    assert np.abs(y).std() < np.abs(x).std()                     # y se oye menos agudo, no igual


@pytest.mark.unit
def test_apagar_no_transforma_el_sonido_entero(monkeypatch):
    largos = []
    for nombre in ("rfft", "irfft"):
        de_verdad = getattr(np.fft, nombre)
        monkeypatch.setattr(np.fft, nombre, lambda a, *r, _f=de_verdad, **k: largos.append(len(a)) or _f(a, *r, **k))
    audio._filtro_apagar.cache_clear()
    audio.apagar(np.ones((200003, 2), np.float32))
    assert max(largos, default=0) <= 2048
