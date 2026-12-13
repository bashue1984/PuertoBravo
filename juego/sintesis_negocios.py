"""Los sonidos de los negocios nuevos y de las tragaperras (1.8.6, issue 135), sintetizados para el pack de serie.

Las tragaperras: los rodillos que giran y se paran, el premio, el gran bote y la rueda de la fortuna. Los negocios: el
lavado de coches, el proyector del cine, la imprenta de noche, el sello de la gestoría, el salón recreativo y la sintonía de
tu emisora. Semillas 19601 a 19610."""
import numpy as np

from .sintesis_base import *  # noqa: F401,F403


def _sonidos_negocios(S):
    r = np.random.default_rng(19601)
    v = np.zeros(int(SR * 1.7))                                   # los rodillos: un traqueteo que va deprisa y tres paradas secas
    t = 0.0
    while t < 1.35:
        _poner(v, _filtro(r.standard_normal(int(SR * 0.012)), 1500, 6000) * _decae(0.012, 0.003), t, 0.35)
        t += 0.035
    _poner(v, _filtro(r.standard_normal(len(_t(1.35))), 150, 900) * 0.15, 0.0, 0.5)          # el motor del tambor
    for t0 in (0.95, 1.18, 1.42):
        _poner(v, _filtro(r.standard_normal(int(SR * 0.05)), 120, 2500) * _decae(0.05, 0.01) + 0.5 * _seno(180, 0.05) * _decae(0.05, 0.015), t0, 0.9)
    S["tragaperras_giro"] = _norm(_bordes(v, 6), 0.55)

    r = np.random.default_rng(19602)
    v = np.zeros(int(SR * 1.5))                                   # el premio: campanitas que suben y monedas que caen en la bandeja
    for k, f in enumerate((1046.5, 1318.5, 1568.0, 2093.0)):
        _poner(v, (_seno(f, 0.4) + 0.3 * _seno(f * 2.0, 0.4)) * _decae(0.4, 0.12), 0.08 * k, 0.32)
    for k in range(9):
        t0 = 0.4 + 0.08 * k + r.uniform(0, 0.03)
        f = r.uniform(3200, 5200)
        _poner(v, (_seno(f, 0.12) + 0.5 * _seno(f * 1.47, 0.12)) * _decae(0.12, 0.03), t0, 0.22)
    S["tragaperras_premio"] = _norm(_bordes(v, 6), 0.55)

    r = np.random.default_rng(19603)
    v = np.zeros(int(SR * 3.2))                                   # el gran bote: campanas que alternan, una sirena que sube y una lluvia de monedas
    for k in range(16):
        f = 1568.0 if k % 2 else 1318.5
        _poner(v, (_seno(f, 0.25) + 0.4 * _seno(f * 2.76, 0.25)) * _decae(0.25, 0.08), 0.12 * k, 0.28)
    ts = _t(2.0)
    sirena = np.sin(PI2 * np.cumsum(600 + 500 * (0.5 + 0.5 * np.sin(PI2 * 1.5 * ts))) / SR) * np.minimum(1.0, ts / 0.2) * np.minimum(1.0, (2.0 - ts) / 0.4)
    _poner(v, sirena, 0.2, 0.18)
    for k in range(40):
        t0 = 0.5 + r.uniform(0, 2.4)
        f = r.uniform(3000, 6000)
        _poner(v, (_seno(f, 0.1) + 0.5 * _seno(f * 1.5, 0.1)) * _decae(0.1, 0.025), t0, 0.12)
    S["tragaperras_bote"] = _norm(_bordes(v, 8), 0.6)

    r = np.random.default_rng(19604)
    v = np.zeros(int(SR * 3.4))                                   # la rueda de la fortuna: la carraca que va frenando y se para
    t, paso = 0.0, 0.045
    while t < 3.0 and paso < 0.6:
        _poner(v, _filtro(r.standard_normal(int(SR * 0.015)), 2000, 7000) * _decae(0.015, 0.004) + 0.3 * _seno(2600, 0.015) * _decae(0.015, 0.004), t, 0.5)
        t += paso
        paso *= 1.07
    _poner(v, _filtro(r.standard_normal(int(SR * 0.06)), 300, 3000) * _decae(0.06, 0.015), min(3.2, t), 0.8)
    S["rueda_fortuna"] = _norm(_bordes(v, 6), 0.55)

    r = np.random.default_rng(19605)
    d = 3.0                                                       # el lavado: el chorro a presión y los cepillos que giran
    ts = _t(d)
    chorro = _filtro(r.standard_normal(len(ts)), 1500, 7500) * (0.7 + 0.3 * np.sin(PI2 * 6 * ts))
    cepillos = _filtro(r.standard_normal(len(ts)), 80, 600) * (0.5 + 0.5 * np.sin(PI2 * 3.5 * ts)) ** 2
    v = chorro / (np.max(np.abs(chorro)) or 1.0) * 0.6 + cepillos / (np.max(np.abs(cepillos)) or 1.0) * 0.5
    v *= np.minimum(1.0, ts / 0.3) * np.minimum(1.0, (d - ts) / 0.4)
    S["lavado_coches"] = _norm(_bordes(v, 8), 0.5)

    r = np.random.default_rng(19606)
    d = 3.0                                                       # el proyector: el traqueteo de la película y el zumbido del motor
    ts = _t(d)
    v = 0.35 * np.sin(PI2 * 120 * ts) + 0.15 * np.sin(PI2 * 240 * ts)
    for k in range(int(d * 24)):
        _poner(v, _filtro(r.standard_normal(int(SR * 0.008)), 800, 5000) * _decae(0.008, 0.002), k / 24.0, 0.45)
    v *= np.minimum(1.0, ts / 0.3) * np.minimum(1.0, (d - ts) / 0.3)
    S["proyector_cine"] = _norm(_bordes(v, 8), 0.45)

    r = np.random.default_rng(19607)
    v = np.zeros(int(SR * 3.0))                                   # la imprenta: el golpe de la prensa y el pliego que sale, una y otra vez
    for k in range(4):
        t0 = 0.1 + 0.7 * k
        _poner(v, _filtro(r.standard_normal(int(SR * 0.09)), 60, 900) * _decae(0.09, 0.025) + 0.6 * _seno(70, 0.09) * _decae(0.09, 0.03), t0, 0.85)
        pliego = _filtro(r.standard_normal(int(SR * 0.25)), 2500, 8000) * np.sin(np.pi * _t(0.25) / 0.25)
        _poner(v, pliego, t0 + 0.25, 0.3)
    S["imprenta_billetes"] = _norm(_bordes(v, 6), 0.55)

    r = np.random.default_rng(19608)
    v = np.zeros(int(SR * 0.7))                                   # el sello: un toque blando en la almohadilla y el golpe en el papel
    _poner(v, _filtro(r.standard_normal(int(SR * 0.05)), 200, 1500) * _decae(0.05, 0.015), 0.0, 0.4)
    _poner(v, _filtro(r.standard_normal(int(SR * 0.07)), 90, 2500) * _decae(0.07, 0.012) + 0.5 * _seno(140, 0.07) * _decae(0.07, 0.02), 0.32, 0.9)
    S["sello_documentos"] = _norm(_bordes(v, 4), 0.55)

    r = np.random.default_rng(19609)
    v = np.zeros(int(SR * 3.0))                                   # el recreativo: pitidos de máquinas por todas partes
    for k in range(26):
        t0 = r.uniform(0, 2.7)
        f = float(r.choice([523.3, 659.3, 784.0, 880.0, 1046.5, 1318.5, 1568.0]))
        d = float(r.choice([0.06, 0.09, 0.14]))
        _poner(v, 0.6 * _cuadrada(f, d) * _decae(d, d * 0.6), t0, 0.12)
    for k in range(3):
        t0 = r.uniform(0.2, 2.2)
        ts = _t(0.4)
        barrido = np.sign(np.sin(PI2 * np.cumsum(400 + 1600 * ts / 0.4) / SR)) * 0.5 * np.exp(-ts / 0.25)
        _poner(v, barrido, t0, 0.12)
    S["recreativo_ambiente"] = _norm(_bordes(v, 8), 0.45)

    v = np.zeros(int(SR * 2.3))                                   # la sintonía de tu emisora: cinco notas con su acorde, como por la radio
    for f, t0, d in ((523.3, 0.0, 0.25), (659.3, 0.25, 0.25), (784.0, 0.5, 0.25), (1046.5, 0.75, 0.45), (880.0, 1.2, 0.8)):
        nota = (_seno(f, d) + 0.35 * _seno(f * 2, d) + 0.15 * _seno(f * 3, d)) * _decae(d, d * 0.7)
        _poner(v, nota, t0, 0.35)
    for f in (523.3, 659.3, 784.0):
        _poner(v, _seno(f, 0.9) * _decae(0.9, 0.45), 1.2, 0.12)
    v = _filtro(v, 300, 3400)                                     # el ancho de banda de una radio
    S["emisora_sintonia"] = _norm(_bordes(v, 8), 0.5)
