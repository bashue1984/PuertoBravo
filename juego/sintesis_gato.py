"""Los sonidos del gato en casa (gato_casa.py): ronronea al acariciarle, bufa y suelta el zarpazo si está muy descuidado, y
juega con algo que lleva un cascabel.

Pensados para auriculares: casi todo cae por debajo de los 5500 Hz y con los extremos suaves. Cada uno con su propio
generador de azar (semillas 21981 a 21983), para no mover el ruido de los demás sonidos."""
import numpy as np

from .sintesis_base import PI2, SR, _bordes, _filtro, _norm, _poner, _t


def _uno(x):
    return x / (np.max(np.abs(x)) or 1.0)


def _ronronea():
    """El ronroneo: unos 25 golpes graves por segundo, más fuertes al soltar el aire que al tomarlo."""
    r = np.random.default_rng(21981)
    d = 2.2
    v = np.zeros(int(SR * d))
    t0 = 0.0
    while t0 < d - 0.06:
        fuera = np.sin(PI2 * t0 / 1.1) > -0.15                   # soltar el aire dura algo más que tomarlo
        dd = 0.045
        t = _t(dd)
        golpe = np.sin(PI2 * (95 if fuera else 120) * t) + 0.55 * np.sin(PI2 * (190 if fuera else 235) * t + 0.4) + 0.25 * np.sin(PI2 * 410 * t)
        _poner(v, golpe * np.exp(-t / 0.012) * np.minimum(1.0, t / 0.002), t0, (1.0 if fuera else 0.55) * r.uniform(0.85, 1.1))
        t0 += (0.039 if fuera else 0.034) * r.uniform(0.95, 1.05)
    aire = _uno(_filtro(r.standard_normal(len(v)), 300, 1500)) * (0.6 + 0.4 * np.sin(PI2 * _t(d)[:len(v)] / 1.1))
    return _norm(_bordes(_filtro(_uno(v) + 0.07 * aire, 60, 3500), 120), 0.45)


def _bufa():
    """Un bufido, aire entre dientes que entra de golpe, y el zarpazo: un roce rápido de uñas."""
    r = np.random.default_rng(21982)
    d = 0.9
    t = _t(d)
    ruido = r.standard_normal(len(t))
    bufido = (_uno(_filtro(ruido, 900, 2600)) + 0.7 * _uno(_filtro(ruido, 2600, 5000))) * np.minimum(1.0, t / 0.03) * np.exp(-np.maximum(0.0, t - 0.32) / 0.09)
    grunido = sum(np.sin(PI2 * f * t + 1.5 * np.sin(PI2 * 38 * t)) / k for k, f in enumerate((210, 420, 640), 1)) * np.minimum(1.0, t / 0.05) * np.exp(-np.maximum(0.0, t - 0.25) / 0.08)
    v = _uno(bufido) * 0.8 + _uno(grunido) * 0.35
    dd = 0.13
    _poner(v, _uno(_filtro(r.standard_normal(int(SR * dd)), 700, 4200)) * np.sin(np.pi * _t(dd) / dd) ** 0.6, 0.6, 0.8)
    for k in range(4):                                           # las uñas, una detrás de otra
        _poner(v, _uno(_filtro(r.standard_normal(int(SR * 0.012)), 1200, 4800)) * np.hanning(int(SR * 0.012)), 0.62 + 0.022 * k, 0.6)
    return _norm(_bordes(_filtro(v, 150, 5200), 25), 0.5)


def _juega():
    """Patitas que corren por el suelo, un salto y el cascabel del juguete que rueda."""
    r = np.random.default_rng(21983)
    d = 1.6
    v = np.zeros(int(SR * d))

    def pata(t0, g):
        dd = 0.05
        t = _t(dd)
        _poner(v, (np.sin(PI2 * 170 * t) + 0.5 * _uno(_filtro(r.standard_normal(len(t)), 300, 1400))) * np.exp(-t / 0.011) * np.minimum(1.0, t / 0.002), t0, g)

    def cascabel(t0, g):
        dd = 0.3
        t = _t(dd)
        x = sum(a * np.sin(PI2 * f * r.uniform(0.99, 1.01) * t + r.uniform(0, 6)) * np.exp(-t / tau) for f, a, tau in ((2350, 1.0, 0.07), (3120, 0.6, 0.05), (4070, 0.3, 0.03)))
        _poner(v, x * np.minimum(1.0, t / 0.0015), t0, g)
    for k in range(5):
        pata(0.03 + 0.085 * k, 0.5 + 0.06 * k)
    pata(0.62, 1.0)                                              # cae encima
    pata(0.65, 0.8)
    for t0, g in ((0.63, 0.42), (0.74, 0.3), (0.83, 0.34), (0.97, 0.24), (1.08, 0.18), (1.2, 0.12)):
        cascabel(t0, g)
    return _norm(_bordes(_filtro(v, 90, 5300), 30), 0.45)


def _sonidos_gato():
    return {"gato_ronronea": _ronronea(), "gato_bufa": _bufa(), "gato_juega": _juega()}
