"""Los sonidos de los sueños al dormir y de las sustancias que quitan la voluntad (suenos_noche.py y voluntad.py): entrar y
salir del sueño, el sobresalto, el giro sin lógica, los dos fondos (sueño bonito y pesadilla) y los tres de la voluntad.
Cada uno con su propio generador de azar (semillas 15101 a 15109), para no mover el ruido de los demás sonidos."""
import numpy as np

from .sintesis_base import PI2, SR, _bordes, _bucle, _campana, _filtro, _norm, _poner, _t


def _acorde(fs, d, tau, brillo=0.5):
    """Un acorde de campanillas suaves, cada nota con su campana."""
    return sum(_campana(f, d, tau, 1.0 / (1 + k * brillo)) for k, f in enumerate(fs))


def _soplo(r, d, lo, hi, sube=True):
    """Un soplo de aire que sube o baja de volumen, filtrado."""
    t = _t(d)
    env = np.sin(np.pi * t / d) ** 1.5
    env *= (t / d) if sube else (1 - t / d)
    return _filtro(r.standard_normal(len(t)), lo, hi) * env


def _sueno_entrar():
    """Un acorde suave de campanillas que baja y se aleja, con un soplo largo: empiezas a soñar."""
    r = np.random.default_rng(15101)
    v = np.zeros(int(SR * 2.6))
    for k, f in enumerate((1568.0, 1318.5, 1046.5, 784.0, 659.3)):          # bajan, una tras otra
        _poner(v, _campana(f, 1.6, 0.6), 0.18 * k, 0.55 - 0.06 * k)
    _poner(v, _soplo(r, 2.4, 300, 1800, sube=False), 0.1, 0.35)
    return _norm(_bordes(_filtro(v, 120, 9000), 8), 0.55)


def _sueno_salir():
    """El mismo acorde al revés, que sube y se aclara, y una respiración honda: despiertas con calma."""
    r = np.random.default_rng(15102)
    v = np.zeros(int(SR * 2.4))
    for k, f in enumerate((659.3, 784.0, 1046.5, 1318.5, 1568.0)):
        _poner(v, _campana(f, 1.4, 0.5), 0.16 * k, 0.35 + 0.05 * k)
    _poner(v, _soplo(r, 0.9, 500, 2500, sube=True), 1.0, 0.45)            # aire que entra
    _poner(v, _soplo(r, 1.0, 250, 1500, sube=False), 1.9, 0.35)          # y sale
    return _norm(_bordes(v, 8), 0.55)


def _sueno_sobresalto():
    """Un golpe sordo de bombo, un tirón de cuerda y una inspiración brusca: te despiertas de golpe."""
    r = np.random.default_rng(15103)
    v = np.zeros(int(SR * 1.3))
    tg = _t(0.5)
    bombo = np.sin(PI2 * (90 - 55 * tg / 0.5) * tg) * np.exp(-tg / 0.12)
    _poner(v, bombo, 0.0, 1.0)
    tc = _t(0.35)
    cuerda = sum(np.sin(PI2 * f * tc) / (k + 1) for k, f in enumerate((196.0, 392.0, 588.0, 784.0))) * np.exp(-tc / 0.08) * (1 + 0.5 * np.sin(PI2 * 9 * tc))
    _poner(v, cuerda, 0.04, 0.5)
    ti = _t(0.45)
    inspira = _filtro(r.standard_normal(len(ti)), 900, 4500) * np.minimum(1.0, ti / 0.03) * np.exp(-ti / 0.18)
    _poner(v, inspira, 0.32, 0.6)
    return _norm(_bordes(v, 4), 0.65)


def _sueno_giro():
    """Un remolino de notas al revés que se tuerce y se para: algo cambia en el sueño sin ninguna lógica."""
    v = np.zeros(int(SR * 1.5))
    notas = (523.3, 659.3, 784.0, 987.8, 1174.7, 987.8, 784.0, 622.3)
    for k, f in enumerate(notas):
        d = 0.32
        t = _t(d)
        al_reves = np.minimum(1.0, t / d) ** 2.5 * (t < d - 0.01)          # crece y se corta: como una cinta al revés
        tono = np.sin(PI2 * f * (1 + 0.04 * np.sin(PI2 * 5 * t)) * t) + 0.3 * np.sin(PI2 * 2 * f * t)
        _poner(v, tono * al_reves, 0.13 * k, 0.4)
    t = _t(len(v) / SR)
    v *= 1 - 0.5 * (t / t[-1]) ** 2
    return _norm(_bordes(_filtro(v, 150, 8000), 6), 0.5)


def _amb_sueno():
    """Un colchón de sonido cálido y lejano con notas sueltas que flotan, en bucle de ocho segundos: un sueño bonito."""
    r = np.random.default_rng(15104)
    d = 8.0
    t = _t(d)
    colchon = sum(np.sin(PI2 * f * t + r.uniform(0, PI2)) * (0.6 + 0.4 * np.sin(PI2 * t / d * m + r.uniform(0, PI2)))
                  for f, m in ((130.8, 1), (196.0, 2), (261.6, 1), (329.6, 3)))
    v = 0.35 * _filtro(colchon, 80, 1200)
    for k in range(7):
        f = r.choice((523.3, 587.3, 659.3, 784.0, 880.0, 1046.5))
        _poner(v, _campana(f, 1.8, 0.7), r.uniform(0.2, d - 2.0), 0.18)
    _poner(v, 0.06 * _filtro(r.standard_normal(len(t)), 400, 2000), 0.0, 1.0)
    return _norm(_bucle(v, 400), 0.35)


def _amb_pesadilla():
    """Un zumbido grave que respira, un latido lejano y un roce metálico de vez en cuando, en bucle de seis segundos."""
    r = np.random.default_rng(15105)
    d = 6.0
    t = _t(d)
    zumbido = (np.sin(PI2 * 55 * t) + 0.6 * np.sin(PI2 * 58.3 * t) + 0.3 * np.sin(PI2 * 110 * t)) * (0.6 + 0.4 * np.sin(PI2 * t / 3.0))
    v = 0.5 * _filtro(zumbido, 30, 400)
    for t0 in np.arange(0.2, d - 0.4, 1.2):                                  # un latido lento y lejano
        tl = _t(0.18)
        golpe = np.sin(PI2 * 48 * tl) * np.exp(-tl / 0.05)
        _poner(v, golpe, t0, 0.5)
        _poner(v, golpe, t0 + 0.28, 0.35)
    for _ in range(3):
        tm = _t(0.9)
        roce = _filtro(r.standard_normal(len(tm)), 2500, 7000) * np.sin(np.pi * tm / 0.9) ** 2 * (1 + np.sin(PI2 * 31 * tm)) * 0.5
        _poner(v, roce, r.uniform(0.3, d - 1.3), 0.12)
    return _norm(_bucle(v, 300), 0.4)


def _voluntad_pierde():
    """Un tono que se ahoga y se hunde bajo el agua, con un pitido que se aleja: pierdes la voluntad."""
    r = np.random.default_rng(15106)
    d = 2.2
    t = _t(d)
    f = 440 * np.exp(-1.2 * t)
    tono = np.sin(PI2 * np.cumsum(f) / SR) * np.exp(-t / 1.2)
    agua = _filtro(r.standard_normal(len(t)), 100, 700) * np.minimum(1.0, t / 0.4) * 0.4
    pitido = np.sin(PI2 * 3800 * t) * np.exp(-t / 0.6) * 0.08
    v = _filtro(tono, hi=1500) + agua + pitido
    return _norm(_bordes(v, 8), 0.55)


def _amb_sin_voluntad():
    """Un fondo amortiguado, como oír desde dentro de una pecera, con el pulso lento: vas sin voluntad. Bucle de cuatro segundos."""
    r = np.random.default_rng(15107)
    d = 4.0
    t = _t(d)
    pecera = _filtro(r.standard_normal(len(t)), 60, 500) * (0.7 + 0.3 * np.sin(PI2 * t / 2.0))
    v = 0.5 * pecera + 0.2 * np.sin(PI2 * 98 * t) * (0.5 + 0.5 * np.sin(PI2 * 0.5 * t))
    for t0 in (0.3, 1.3, 2.3, 3.3):
        tl = _t(0.2)
        _poner(v, np.sin(PI2 * 52 * tl) * np.exp(-tl / 0.06), t0, 0.6)
    return _norm(_bucle(v, 300), 0.35)


def _voluntad_vuelve():
    """Una inspiración que sube de golpe y un tono que sale a la superficie: vuelves en ti."""
    r = np.random.default_rng(15108)
    d = 1.8
    t = _t(d)
    f = 180 * np.exp(1.0 * t)
    tono = np.sin(PI2 * np.cumsum(f) / SR) * np.minimum(1.0, t / 0.3) * np.exp(-np.maximum(0, t - 1.2) / 0.2)
    aire = _filtro(r.standard_normal(len(t)), 800, 5000) * np.minimum(1.0, t / 0.05) * np.exp(-t / 0.3)
    v = 0.6 * tono + 0.5 * aire
    _poner(v, _campana(880.0, 0.8, 0.3), 1.0, 0.3)
    return _norm(_bordes(v, 6), 0.55)


def _sonidos_suenos():
    return {"sueno_entrar": _sueno_entrar(), "sueno_salir": _sueno_salir(), "sueno_sobresalto": _sueno_sobresalto(), "sueno_giro": _sueno_giro(),
            "amb_sueno": _amb_sueno(), "amb_pesadilla": _amb_pesadilla(),
            "voluntad_pierde": _voluntad_pierde(), "amb_sin_voluntad": _amb_sin_voluntad(), "voluntad_vuelve": _voluntad_vuelve()}

