"""Los ayudantes de la síntesis: tiempo, filtros, envolventes, ondas, notas y los timbres que comparten varios grupos.

Sale de juego/sintesis.py (issue 102, 1.8.5): cada grupo de sonidos en su módulo, con los ayudantes en sintesis_base."""

import numpy as np

__all__ = ["PI2", "SR", "_aplausos", "_barrido", "_bordes", "_bucle", "_campana", "_cuadrada", "_decae", "_eco_nave", "_filtro", "_galeria", "_gentio", "_metal", "_motor_taller", "_murmullo", "_norm", "_nota", "_poner", "_rasgueo", "_sec", "_seno", "_sierra", "_t", "_voces", "_voz_nino"]


SR = 44100


PI2 = 2 * np.pi


def _t(d):
    return np.arange(int(SR * d)) / SR


def _filtro(x, lo=None, hi=None, orden=4):
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1.0 / SR)
    g = np.ones_like(f)
    if hi:
        g *= 1.0 / (1.0 + (f / hi) ** orden)
    if lo:
        r = (f / lo) ** orden
        g *= r / (1.0 + r)
    return np.fft.irfft(X * g, len(x))


def _norm(x, pico=0.8):
    m = np.max(np.abs(x)) if len(x) else 0
    if m > 0:
        x = x * (pico / m)
    return x.astype(np.float32)


def _bordes(x, ms=4):
    n = min(int(SR * ms / 1000), len(x) // 2)
    if n > 0:
        r = np.linspace(0, 1, n)
        x = x.copy()
        x[:n] *= r
        x[-n:] *= r[::-1]
    return x


def _decae(d, tau, ataque=0.003):
    t = _t(d)
    return np.minimum(1.0, t / ataque) * np.exp(-t / tau)


def _bucle(x, ms=60):
    """Funde el final con el principio para que el bucle no haga clic."""
    n = min(int(SR * ms / 1000), len(x) // 3)
    r = np.linspace(0, 1, n)
    cuerpo = x[:-n].copy()
    cuerpo[:n] = cuerpo[:n] * r + x[-n:] * (1 - r)
    return cuerpo


def _seno(f, d, fase=0.0):
    return np.sin(PI2 * f * _t(d) + fase)


def _barrido(f0, f1, d, forma="seno"):
    t = _t(d)
    f = f0 + (f1 - f0) * (t / d)
    fase = PI2 * np.cumsum(f) / SR
    if forma == "sierra":
        return 2 * ((fase / PI2) % 1.0) - 1
    if forma == "cuadrada":
        return np.sign(np.sin(fase))
    return np.sin(fase)


def _sierra(f, d):
    return 2 * ((f * _t(d)) % 1.0) - 1


def _cuadrada(f, d):
    return np.sign(np.sin(PI2 * f * _t(d)))


def _nota(f, d, tau=0.25, arm=(1, 0.4, 0.2)):
    x = sum(a * _seno(f * (k + 1), d) for k, a in enumerate(arm))
    return x * _decae(d, tau)


def _poner(dest, x, t0, g=1.0):
    i = int(t0 * SR)
    if i >= len(dest):
        return
    n = min(len(x), len(dest) - i)
    dest[i:i + n] += x[:n] * g


def _sec(notas, paso, d_nota, tau=0.2, arm=(1, 0.4, 0.2)):
    out = np.zeros(int(SR * (paso * len(notas) + d_nota)))
    for k, f in enumerate(notas):
        if f:
            _poner(out, _nota(f, d_nota, tau, arm), k * paso)
    return out


def _eco_nave(x, r, cola=2.4, mezcla=0.45):
    """La cola larga de una nave de piedra: el sonido seco y su reverberación oscura, de una respuesta de ruido que se apaga."""
    n = int(SR * cola)
    ir = _filtro(r.standard_normal(n), 150, 2600) * np.exp(-_t(cola) / (cola / 5.0))
    ir[: int(SR * 0.012)] = 0.0
    L = len(x) + n
    y = np.fft.irfft(np.fft.rfft(x, L) * np.fft.rfft(ir, L), L)
    y /= np.max(np.abs(y)) or 1.0
    out = np.zeros(L)
    out[: len(x)] += x / (np.max(np.abs(x)) or 1.0)
    return out + mezcla * y


def _campana(f, d, tau, a=1.0):
    """Una campana de bronce: parciales inarmónicos que se apagan a distinto ritmo."""
    return a * sum(g * _seno(f * k, d) * _decae(d, tau * t, 0.002) for k, g, t in ((0.5, 0.5, 1.4), (1.0, 1.0, 1.0), (1.19, 0.6, 0.7), (1.5, 0.45, 0.6),
                                                                              (2.0, 0.35, 0.45), (2.74, 0.2, 0.3), (3.76, 0.12, 0.2)))


def _voces(fs, d, r, vib=5.0, aire=0.15):
    """Un grupo de voces cantando una vocal: varias voces por nota, algo desafinadas y con vibrato, por formantes."""
    t = _t(d)
    out = np.zeros(len(t))
    for f in fs:
        for _ in range(4):
            fv = f * (1 + r.uniform(-0.006, 0.006))
            fase = PI2 * np.cumsum(fv * (1 + 0.006 * np.sin(PI2 * r.uniform(vib - 1, vib + 1) * t + r.uniform(0, 6)))) / SR
            out += sum((0.9 ** k) * np.sin(fase * k) for k in range(1, 12))
    out = _filtro(out, 180, 3200) + 0.5 * _filtro(out, 600, 1100) + aire * _filtro(r.standard_normal(len(t)), 800, 5000)
    env = np.minimum(1.0, t / 0.25) * np.minimum(1.0, (d - t) / 0.4)
    return out * env


def _gentio(r, d, n=22, f_lo=110, f_hi=260, brillo=1.0):
    """Mucha gente hablando y gritando a la vez, sin palabras: voces de ruido con su ritmo de sílabas."""
    t = _t(d)
    out = np.zeros(len(t))
    for _ in range(n):
        f0 = r.uniform(f_lo, f_hi)
        silabas = 0.5 + 0.5 * np.sin(PI2 * r.uniform(2.5, 5.5) * t + r.uniform(0, 6))
        out += _filtro(_sierra(f0, d) + 0.6 * r.standard_normal(len(t)), 250, 1800 * brillo) * silabas ** 2
    return out


def _metal(f, d, tau, r):
    """Un golpe de metal grueso (una reja, una puerta de celda): parciales inarmónicos y un chasquido de ruido."""
    x = sum(g * _seno(f * k, d, r.uniform(0, 6)) * _decae(d, tau * t, 0.001) for k, g, t in ((1.0, 1.0, 1.0), (2.32, 0.7, 0.6), (3.87, 0.5, 0.4), (5.41, 0.35, 0.3),
                                                                                             (7.13, 0.2, 0.2), (0.53, 0.6, 1.2)))
    return x + 0.6 * _filtro(r.standard_normal(int(SR * d)), 500, 7000) * _decae(d, 0.03, 0.0005)


def _galeria(x, r, cola=1.6, mezcla=0.5):
    """El eco de una galería de cárcel: hormigón y metal, más brillante y más corto que una iglesia."""
    n = int(SR * cola)
    ir = _filtro(r.standard_normal(n), 300, 5000) * np.exp(-_t(cola) / (cola / 6.0))
    ir[: int(SR * 0.02)] = 0.0
    L = len(x) + n
    y = np.fft.irfft(np.fft.rfft(x, L) * np.fft.rfft(ir, L), L)
    y /= np.max(np.abs(y)) or 1.0
    out = np.zeros(L)
    out[: len(x)] += x / (np.max(np.abs(x)) or 1.0)
    return out + mezcla * y


def _murmullo(d, r, voces=8, lo=110, hi=260):
    """Gente que habla a la vez, lejos, sin que se entienda nada."""
    tt = _t(d)
    mu = np.zeros(len(tt))
    for _ in range(voces):
        f0 = r.uniform(lo, hi)
        silabas = 0.5 + 0.5 * np.sin(PI2 * r.uniform(2.5, 5.0) * tt + r.uniform(0, 6))
        frase = (np.sin(PI2 * r.uniform(0.15, 0.35) * tt + r.uniform(0, 6)) > -0.2).astype(float)
        mu += _filtro(_sierra(f0, d) + 0.4 * r.standard_normal(len(tt)), 250, 1800) * silabas ** 2 * frase
    return mu


def _motor_taller(d, r, rpm=850.0, rpm_fin=None, fallos=0.0, irregular=0.0):
    """Un motor de cuatro cilindros oído de cerca, con el capó abierto: las explosiones una a una (dos por vuelta), el
    zumbido grave del cigüeñal y el siseo de la admisión. Con `fallos`, la parte de explosiones que no llegan."""
    n = int(SR * d)
    rpm_fin = rpm if rpm_fin is None else rpm_fin
    tt = _t(d)
    f = (rpm + (rpm_fin - rpm) * tt / d) / 60.0 * 2.0
    fase = np.cumsum(f) / SR
    out = np.zeros(n)
    golpe = _filtro(r.standard_normal(int(SR * 0.03)), 60, 900) * _decae(0.03, 0.008, 0.0005)
    for i in np.nonzero(np.diff(np.floor(fase)) > 0)[0]:
        if r.random() >= fallos:
            _poner(out, golpe * (1.0 + irregular * r.uniform(-1, 1)), i / SR, 1.0)
    cuerpo = _filtro(2 * (fase % 1.0) - 1, 30, 260) * 0.5
    siseo = _filtro(r.standard_normal(n), 600, 3000) * 0.05
    return _filtro(out, hi=2500) + cuerpo + siseo


def _voz_nino(f0, r, formantes=((1000, 1.0), (2600, 0.6), (4200, 0.25)), aire=0.12):
    """Una voz pequeña sin palabras: un tren de pulsos con su curva de tono (f0, un valor por muestra) y sus formantes."""
    fase = PI2 * np.cumsum(f0) / SR
    pulsos = sum((0.8 ** k) * np.sin(fase * k) for k in range(1, 14))
    out = sum(g * _filtro(pulsos, f * 0.75, f * 1.3) for f, g in formantes)
    return out + aire * _filtro(r.standard_normal(len(f0)), 1500, 6000)


def _aplausos(r, d, n=260, brillo=1.0):
    """Mucha gente aplaudiendo: palmadas cortas de ruido, cada una a su ritmo, que crecen y se apagan."""
    ap = np.zeros(int(SR * d))
    for _ in range(n):
        dd = r.uniform(0.012, 0.03)
        _poner(ap, _filtro(r.standard_normal(int(SR * dd)), 600, 6500 * brillo) * _decae(dd, dd / 3.5, 0.0005), r.uniform(0, d - 0.05), r.uniform(0.3, 1.0))
    tt = _t(d)
    return ap * np.minimum(1.0, tt / 0.4) * np.minimum(1.0, (d - tt) / 0.8)


def _rasgueo(acorde, d, r, t0=0.0):
    """Un rasgueo de guitarra española: las cuerdas una tras otra, muy deprisa, que se apagan."""
    x = np.zeros(int(SR * d))
    for k, f in enumerate(acorde):
        cuerda = sum((0.6 ** h) * _seno(f * (h + 1), d - 0.02 * k, r.uniform(0, 6)) for h in range(6)) * _decae(d - 0.02 * k, 0.35, 0.001)
        _poner(x, cuerda, t0 + 0.012 * k, 0.5)
    return x
