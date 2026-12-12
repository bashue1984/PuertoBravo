"""Los sonidos de las carreteras y los tráileres (issue 156): el motor diésel del tráiler, el soplido del freno de aire, el
pitido de la marcha atrás, la báscula de los camiones y las ruedas sobre la grava de los caminos de terracería. Cada uno
con su propio generador de azar (semillas 15601 a 15605), para no mover el ruido de los demás sonidos."""
import numpy as np

from .sintesis_base import PI2, SR, _bordes, _bucle, _decae, _filtro, _norm, _poner, _t


def _motor_trailer():
    """Un diésel grande al ralentí, en bucle de un segundo exacto: golpes graves de seis cilindros, el traqueteo de los
    inyectores y el silbido suave del turbo. El juego le sube el tono con la velocidad."""
    r = np.random.default_rng(15601)
    d = 1.0
    t = _t(d)
    f0 = 30.0                                                    # treinta explosiones por segundo: encaja con el bucle
    golpes = np.zeros_like(t)
    for k in range(int(f0 * d)):
        t0 = k / f0
        tg = t - t0
        m = tg >= 0
        golpes[m] += np.exp(-tg[m] / 0.012) * np.sin(PI2 * 62.0 * tg[m]) * (0.85 + 0.3 * r.random())
    cuerpo = sum(np.sin(PI2 * f0 * h * t + r.uniform(0, PI2)) / h ** 1.2 for h in range(1, 9))
    traqueteo = _filtro(r.standard_normal(len(t)), 1500, 4500) * (0.5 + 0.5 * np.sign(np.sin(PI2 * f0 * 2 * t)))
    turbo = np.sin(PI2 * 3100.0 * t + 0.4 * np.sin(PI2 * 3.0 * t))
    x = 0.9 * golpes + 0.55 * cuerpo + 0.12 * traqueteo + 0.035 * turbo
    return _norm(np.tanh(1.4 * _filtro(x, 25, 6000)), 0.6)


def _freno_aire():
    """El soplido del freno de aire al soltar el pedal: un chasquido de válvula y el aire que escapa con fuerza y se apaga."""
    r = np.random.default_rng(15602)
    v = np.zeros(int(SR * 0.95))
    clic = _filtro(r.standard_normal(int(SR * 0.02)), 2000, 7000) * _decae(0.02, 0.004)
    _poner(v, clic, 0.0, 0.6)
    ta = _t(0.85)
    aire = _filtro(r.standard_normal(len(ta)), 2200, 9000) * np.minimum(1.0, ta / 0.015) * np.exp(-ta / 0.28)
    silbo = np.sin(PI2 * (4200 - 1200 * ta / 0.85) * ta) * np.exp(-ta / 0.2) * 0.15
    _poner(v, aire / (np.max(np.abs(aire)) or 1.0) + silbo, 0.03, 0.9)
    return _norm(_bordes(v, 5), 0.6)


def _marcha_atras():
    """Un pitido de aviso de marcha atrás, áspero y penetrante, de un tercio de segundo. El juego lo repite mientras retrocedes."""
    d = 0.34
    t = _t(d)
    tono = np.sign(np.sin(PI2 * 1150.0 * t)) * 0.6 + np.sin(PI2 * 2300.0 * t) * 0.3
    env = np.minimum(1.0, t / 0.01) * np.minimum(1.0, (d - t) / 0.02)
    return _norm(_filtro(tono, 600, 5000) * env, 0.5)


def _bascula_camion():
    """La báscula: las ruedas del tráiler suben a la plataforma de acero (tres ejes, tres golpes que retumban), la chapa
    que cruje con el peso y, al final, el pitido del visor y la impresora que saca el tique."""
    r = np.random.default_rng(15603)
    v = np.zeros(int(SR * 3.2))
    for k, t0 in enumerate((0.0, 0.45, 0.8)):
        tg = _t(0.5)
        golpe = (np.sin(PI2 * (55 - 20 * tg) * tg) * np.exp(-tg / 0.12) + 0.5 * _filtro(r.standard_normal(len(tg)), 80, 900) * np.exp(-tg / 0.05))
        metal = sum(np.sin(PI2 * f * tg) * np.exp(-tg / 0.3) / (i + 1) for i, f in enumerate((310.0, 487.0, 702.0)))
        _poner(v, golpe + 0.25 * metal, t0, 0.9 - 0.1 * k)
    tc = _t(0.9)
    crujido = _filtro(r.standard_normal(len(tc)), 300, 1600) * (0.5 + 0.5 * np.sin(PI2 * 7.0 * tc)) * np.sin(np.pi * tc / 0.9)
    _poner(v, crujido / (np.max(np.abs(crujido)) or 1.0), 1.1, 0.3)
    for t0, f in ((2.05, 1600.0), (2.2, 2100.0)):
        tb = _t(0.12)
        _poner(v, np.sin(PI2 * f * tb) * np.sin(np.pi * tb / 0.12) ** 0.5, t0, 0.35)
    ti = _t(0.6)
    impresora = _filtro(r.standard_normal(len(ti)), 1500, 6000) * (0.5 + 0.5 * np.sign(np.sin(PI2 * 38.0 * ti)))
    _poner(v, impresora * np.minimum(1.0, (0.6 - ti) / 0.05), 2.45, 0.25)
    return _norm(_bordes(v, 6), 0.75)


def _grava_ruedas():
    """Las ruedas sobre un camino de tierra y grava, en bucle: un rumor grave y muchos chasquidos de piedrecillas."""
    r = np.random.default_rng(15604)
    d = 1.6
    n = int(SR * d)
    rumor = _filtro(r.standard_normal(n), 60, 700)
    chasquidos = np.zeros(n)
    for _ in range(int(d * 140)):
        i = int(r.integers(0, n - 400))
        largo = int(r.integers(60, 380))
        chasquidos[i:i + largo] += _filtro(r.standard_normal(largo), 1200, 6000) * np.exp(-np.arange(largo) / (largo / 4.0)) * r.uniform(0.3, 1.0)
    x = rumor / (np.max(np.abs(rumor)) or 1.0) * 0.6 + chasquidos / (np.max(np.abs(chasquidos)) or 1.0) * 0.7
    return _norm(_bucle(x, 80), 0.45)


def _sonidos_carretera():
    return {"motor_trailer": _motor_trailer(), "freno_aire": _freno_aire(), "marcha_atras": _marcha_atras(),
            "bascula_camion": _bascula_camion(), "grava_ruedas": _grava_ruedas()}
