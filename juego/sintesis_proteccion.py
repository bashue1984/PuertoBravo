"""Los sonidos de la protección (proteccion_piezas.py): ponérsela o quitársela, la prenda que se rompe y el golpe contra un casco.

Cada uno con su propio generador de azar (semillas 31201 a 31203), para no mover el ruido de los demás sonidos. Sin silbidos
y con los extremos suaves, para auriculares."""
import numpy as np

from .sintesis_base import SR, _bordes, _decae, _filtro, _norm, _poner, _t
from .sintesis_granja import _arco, _granulado
from .sintesis_monte import _golpe_sordo
from .sintesis_viaje_casa import _modos, _pasada, _uno


def _proteccion_poner():
    """El velcro que se despega y se vuelve a pegar, la tela gruesa y el clic de la hebilla."""
    r = np.random.default_rng(31201)
    v = np.zeros(int(SR * 1.2))
    despega = _uno(_granulado(r, 0.34, 900 * (0.4 + 0.6 * _t(0.34) / 0.34), 700, 4200, 2.0, 0.6)) * _arco(0.34, 0.03, 0.05)
    _poner(v, despega, 0.02, 0.6)
    _poner(v, _pasada(r, 0.4, 250, 1500), 0.36, 0.4)
    _poner(v, _golpe_sordo(r, 0.15, 120, 0.03), 0.72, 0.5)
    _poner(v, _uno(_granulado(r, 0.1, 700 * _decae(0.1, 0.04), 600, 3000, 2.0, 0.6)), 0.74, 0.35)
    for t0, g in ((0.95, 0.5), (0.985, 0.8)):
        _poner(v, _modos(r, 0.08, ((1450, 1.0, 0.008), (2300, 0.5, 0.005))), t0, g)
    return _norm(_bordes(_filtro(v, 80, 5000), 8), 0.5)


def _proteccion_rota():
    """La placa que se parte: un golpe seco, el crujido de la grieta y los trozos que caen dentro de la tela."""
    r = np.random.default_rng(31202)
    v = np.zeros(int(SR * 0.9))
    _poner(v, _golpe_sordo(r, 0.25, 95, 0.05), 0.01, 1.0)
    _poner(v, _uno(_granulado(r, 0.2, 520 * _decae(0.2, 0.06), 400, 3600, 5, 1.4)), 0.02, 0.9)
    _poner(v, _modos(r, 0.2, ((520, 1.0, 0.03), (910, 0.6, 0.02), (1640, 0.35, 0.01))), 0.02, 0.6)
    for t0, f, g in ((0.36, 640, 0.35), (0.47, 780, 0.25), (0.61, 560, 0.18)):
        _poner(v, _modos(r, 0.1, ((f, 1.0, 0.014), (f * 2.3, 0.4, 0.007))), t0, g)
    return _norm(_bordes(_filtro(v, 60, 5000), 8), 0.6)


def _casco_rebota():
    """El golpe contra un casco: un toque hueco y duro que resuena un instante."""
    r = np.random.default_rng(31203)
    v = np.zeros(int(SR * 0.45))
    _poner(v, _golpe_sordo(r, 0.12, 180, 0.02), 0.008, 0.6)
    _poner(v, _modos(r, 0.4, ((610, 1.0, 0.06), (1130, 0.7, 0.045), (1870, 0.4, 0.03), (2950, 0.15, 0.015))), 0.01, 1.0)
    return _norm(_bordes(_filtro(v, 90, 5000), 8), 0.55)


def _sonidos_proteccion():
    return {"proteccion_poner": _proteccion_poner(), "proteccion_rota": _proteccion_rota(), "casco_rebota": _casco_rebota()}
