"""Los sonidos de los animales de casa: los pollitos (patio_casa.py), ordeñar, cepillar a un caballo y echar paja
(establo_casa.py). Cada uno con su propio generador de azar (semillas 22031 a 22034), para no mover el ruido de los demás."""
import numpy as np

from .sintesis_base import PI2, SR, _bordes, _filtro, _norm, _poner, _t


def _uno(x):
    return x / (np.max(np.abs(x)) or 1.0)


def _pollitos():
    """Varios pollitos que pían a la vez: notas cortas y agudas que caen, en grupos de dos o tres, cada uno con su tono."""
    r = np.random.default_rng(22031)
    d = 2.0
    v = np.zeros(int(SR * d))
    for base in (2900, 3300, 3750, 4150):
        t0 = r.uniform(0.0, 0.25)
        while t0 < d - 0.3:
            for _ in range(int(r.integers(2, 4))):
                dd = r.uniform(0.06, 0.1)
                t = _t(dd)
                f = base * r.uniform(0.96, 1.05) * (1.12 - 0.3 * (t / dd) ** 1.4)
                fase = PI2 * np.cumsum(f) / SR
                pio = (np.sin(fase) + 0.22 * np.sin(2 * fase)) * np.sin(np.pi * t / dd) ** 0.8
                if t0 + dd < d - 0.05:
                    _poner(v, pio, t0, r.uniform(0.35, 0.8))
                t0 += dd + r.uniform(0.04, 0.09)
            t0 += r.uniform(0.15, 0.5)
    return _norm(_bordes(_filtro(v, 1200, 8500), 20), 0.4)


def _ordenar():
    """Chorros de leche, uno por mano: al principio golpean el cubo de metal y, según se llena, caen sobre la espuma."""
    r = np.random.default_rng(22032)
    d = 3.2
    v = np.zeros(int(SR * d))
    t0, k = 0.08, 0
    while t0 < d - 0.4:
        lleno = t0 / d
        dd = r.uniform(0.2, 0.26)
        t = _t(dd)
        env = np.minimum(1.0, t / 0.02) * np.minimum(1.0, (dd - t) / 0.07)
        chorro = _uno(_filtro(r.standard_normal(len(t)), 900, 5200 - 2600 * lleno)) * env
        metal = sum(np.sin(PI2 * f * t + r.uniform(0, 6)) * np.exp(-t / tau) for f, tau in ((820, 0.11), (1390, 0.08), (2260, 0.05)))
        espuma = _uno(_filtro(r.standard_normal(len(t)), 200, 900)) * env
        _poner(v, chorro * 0.6 + _uno(metal) * 0.5 * (1 - lleno) ** 1.5 + espuma * 0.7 * lleno, t0, 1.0 if k % 2 else 0.82)
        t0 += 0.36 * r.uniform(0.94, 1.06)
        k += 1
    return _norm(_bordes(v, 30), 0.45)


def _cepillar():
    """Tres pasadas largas de cepillo por el pelo y el resoplido del caballo, que hace temblar los belfos."""
    r = np.random.default_rng(22033)
    d = 2.9
    v = np.zeros(int(SR * d))
    for t0 in (0.05, 0.62, 1.2):
        dd = r.uniform(0.42, 0.5)
        t = _t(dd)
        cerdas = 0.75 + 0.25 * np.sin(PI2 * r.uniform(50, 65) * t)
        _poner(v, _uno(_filtro(r.standard_normal(len(t)), 700, 4200)) * cerdas * np.sin(np.pi * t / dd) ** 0.7, t0, 0.6)
    dd = 0.85
    t = _t(dd)
    belfos = 0.35 + 0.65 * np.maximum(0.0, np.sin(PI2 * np.cumsum(26 - 9 * t / dd) / SR)) ** 0.6
    soplo = _uno(_filtro(r.standard_normal(len(t)), 120, 1900)) * belfos * np.minimum(1.0, t / 0.04) * np.exp(-t / 0.38)
    _poner(v, soplo, 1.9, 1.0)
    return _norm(_bordes(v, 30), 0.45)


def _paja():
    """Una brazada de paja que cae en el comedero de madera y unos mordiscos tranquilos."""
    r = np.random.default_rng(22034)
    d = 2.4
    v = np.zeros(int(SR * d))
    for _ in range(170):                                         # los tallos que se rozan al caer
        dd = r.uniform(0.006, 0.022)
        t = _t(dd)
        cuando = abs(r.normal(0.32, 0.2))
        if cuando < d - 0.1:
            _poner(v, _uno(_filtro(r.standard_normal(len(t)), 1200, 6500)) * np.hanning(len(t)), cuando, r.uniform(0.15, 0.6))
    t = _t(0.18)
    _poner(v, (np.sin(PI2 * 130 * t) + 0.5 * np.sin(PI2 * 215 * t)) * np.exp(-t / 0.035), 0.3, 0.7)
    for t0 in (1.15, 1.5, 1.87):                                 # los dientes, que muelen
        dd = 0.2
        t = _t(dd)
        muele = _uno(_filtro(r.standard_normal(len(t)), 350, 2600)) * (0.5 + 0.5 * (r.standard_normal(len(t)).cumsum() % 1.0))
        _poner(v, muele * np.sin(np.pi * t / dd) ** 1.2, t0, 0.5)
    return _norm(_bordes(_filtro(v, 80, 7000), 30), 0.42)


def _sonidos_establo():
    return {"pollitos": _pollitos(), "ordenar_vaca": _ordenar(), "cepillar_caballo": _cepillar(), "paja_comedero": _paja()}
