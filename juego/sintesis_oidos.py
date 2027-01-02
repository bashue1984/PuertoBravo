"""Lo que se hace de oído y lo que se siente en la 1.8.11: los temblores (temblores.py), el tambor de la grada y el partido que
se para (tambor_grada.py, partido_parado.py), el cuadro eléctrico, la cerradura, la consulta del veterinario y la cabina del
locutor (oido_*.py), la radiobaliza y los bultos del mar, y las manualidades y la cabaña con los hijos.

Los golpes del tambor se tocan a ritmo: su ataque está en el primer milisegundo, sin nada delante, y el tuyo (tambor_grada) es
una membrana grave; el de la grada (tambor_guia), una palmada clara; y el aviso de tu turno (tambor_turno), dos maderas agudas.

Los bucles (temblor, estadio_silencio, circuito_zumbido) se hacen en redondo: no hay nada que fundir en la costura.
Cada uno con su propio generador de azar (semillas 22031 a 22053), para no mover el ruido de los demás sonidos."""
import numpy as np

from .sintesis_base import PI2, SR, _bordes, _decae, _filtro, _metal, _norm, _poner, _seno, _t
from .sintesis_granja import _arco, _cristal, _granulado
from .sintesis_interiores import _a_nivel
from .sintesis_monte import _golpe_sordo, _gota, _sala
from .sintesis_viaje_casa import _en_redondo, _modos, _pasada, _ruido, _uno, _vaiven

PASO_RITMO = 0.3                                                # lo que dura cada hueco del patrón: cien pulsos por minuto
PATRON = "x.x.xxx."


def _cola(x, ms=15):
    """Apaga solo el final: el principio se queda como está, para que el ataque no se retrase."""
    n = min(int(SR * ms / 1000), len(x))
    x = x.copy()
    x[-n:] *= np.linspace(1, 0, n)
    return x


# ------------------------------------------------------------------ la familia
def _manualidades():
    """Tres cortes de tijera en la cartulina, el papel que se desliza y dos golpes de la palma al pegarlo."""
    r = np.random.default_rng(22031)
    v = np.zeros(int(SR * 2.5))
    for t0 in (0.03, 0.4, 0.75):
        dd = r.uniform(0.2, 0.25)
        _poner(v, _pasada(r, dd, 900, 4200, 0.6), t0, 0.35)                                       # las hojas que se cierran
        _poner(v, _uno(_granulado(r, dd, 420, 700, 3400, 3, 0.8)) * _arco(dd, 0.02, 0.05), t0, 0.3)  # la fibra que cede
        _poner(v, _modos(r, 0.09, ((1750, 1.0, 0.016), (2900, 0.5, 0.01), (620, 0.5, 0.012))), t0 + dd - 0.01, 0.5)
    _poner(v, _pasada(r, 0.55, 500, 2800), 1.15, 0.4)
    for t0, g in ((1.8, 0.85), (2.12, 1.0)):
        _poner(v, _uno(_golpe_sordo(r, 0.2, 150, 0.03)), t0, 0.6 * g)
        _poner(v, _ruido(r, 0.06, 400, 2200) * _decae(0.06, 0.012, 0.001), t0, 0.4 * g)
    return _norm(_bordes(_filtro(v, 70, 5200), 6), 0.6)


def _cabana_salon():
    """Tres cojines que caen, blandos y graves, y una sábana ancha que se sacude y baja despacio."""
    r = np.random.default_rng(22032)
    v = np.zeros(int(SR * 3.0))
    for t0, f in ((0.03, 88), (0.53, 74), (1.03, 82)):
        _poner(v, _uno(_golpe_sordo(r, 0.35, f, 0.06)), t0, 0.8)
        _poner(v, _ruido(r, 0.25, 180, 1100) * _decae(0.25, 0.06, 0.006), t0, 0.45)
    _poner(v, _pasada(r, 0.4, 250, 2400, 0.7), 1.5, 0.75)                                         # la sacudida
    _poner(v, _ruido(r, 0.16, 120, 900) * _decae(0.16, 0.035, 0.004), 1.82, 0.7)                  # la tela que da el golpe de aire
    tt = _t(1.05)
    _poner(v, _ruido(r, 1.05, 220, 1900) * np.exp(-tt / 0.38) * np.minimum(1, tt / 0.12), 1.92, 0.6)
    return _norm(_bordes(_filtro(v, 45, 4200), 10), 0.6)


# ------------------------------------------------------------------ el mar
def _radiobaliza_mar():
    """Dos pitidos de radio, 440 y 660 Hz, con el soplo de la emisora debajo y una cola corta."""
    r = np.random.default_rng(22033)
    d = 0.8
    v = np.zeros(int(SR * d))
    for f, t0 in ((440, 0.0), (660, 0.23)):
        tt = _t(0.15)
        tono = sum(g * np.sin(PI2 * f * k * tt) for k, g in ((1, 1.0), (3, 0.3), (5, 0.1)))       # cuadrada, con lo agudo limado
        _poner(v, _uno(tono) * np.minimum(1, tt / 0.002) * np.clip((0.15 - tt) / 0.012, 0, 1), t0)
    v = _sala(v, r, 0.35, 0.16, 300, 2600)
    v += 0.05 * _ruido(r, d, 800, 3000) * np.clip((d - _t(d)) / 0.35, 0, 1)
    return _norm(_cola(v, 30), 0.4)


def _bulto_flota():
    """Una caja que cabecea: tres golpes huecos, a destiempo, cada uno con su chapoteo."""
    r = np.random.default_rng(22034)
    v = np.zeros(int(SR * 1.4))
    for t0, g in ((0.0, 1.0), (0.37, 0.7), (0.92, 0.9)):
        k = r.uniform(0.96, 1.05)
        _poner(v, _modos(r, 0.45, ((140 * k, 1.0, 0.15), (210 * k, 0.7, 0.13), (330 * k, 0.5, 0.1))), t0, 0.55 * g)
        _poner(v, _ruido(r, 0.02, 300, 1800) * _decae(0.02, 0.005, 0.0008), t0, 0.35 * g)
        _poner(v, _ruido(r, 0.45, 500, 2500) * _decae(0.45, 0.25 / 2.3, 0.02), t0 + 0.04, 0.4 * g)
        for _ in range(3):
            _poner(v, _gota(r, r.uniform(420, 900), 0.06), t0 + r.uniform(0.08, 0.3), 0.14 * g)
    return _norm(_cola(_filtro(v, 70, 4500), 40), 0.65)


# ------------------------------------------------------------------ los temblores
def _temblor():
    """La tierra que ruge por debajo de los 90 Hz, a sacudidas, y todo lo de alrededor que traquetea."""
    r = np.random.default_rng(22035)
    d = 4.0
    n = int(SR * d)
    f = np.fft.rfftfreq(n, 1.0 / SR)
    X = np.fft.rfft(r.standard_normal(n)) / np.maximum(f, 20.0)
    rugido = _uno(_filtro(np.fft.irfft(X, n), 24, 90))
    sacude = 0.62 + 0.38 * _uno(sum(np.sin(PI2 * k * _t(d) / d + r.uniform(0, 6)) for k in (12, 15, 17, 21, 24)))
    v = rugido * sacude
    v += 0.22 * _uno(_filtro(rugido ** 2 * np.sign(rugido), 90, 320)) * sacude                     # lo que se oye en altavoces pequeños
    for _ in range(48):                                                                            # doce golpecitos por segundo
        f0 = r.uniform(800, 2500)
        _en_redondo(v, _modos(r, 0.05, ((f0, 1.0, 0.008), (f0 * 1.47, 0.4, 0.005))), r.uniform(0, d), r.uniform(0.03, 0.085))
    return _a_nivel(v, -14.0)


def _temblor_aviso():
    """Un zumbido que sube desde el suelo y, al final, los vasos que tintinean."""
    r = np.random.default_rng(22036)
    d = 3.0
    t = _t(d)
    fase = PI2 * np.cumsum(np.interp(t, (0, 2.5, d), (38, 55, 55))) / SR
    sube = np.interp(t, (0, 2.5, d), (0.0, 1.0, 0.0)) ** 1.4
    v = np.sin(fase) + 0.34 * np.sin(2 * fase) + 0.22 * np.sin(3 * fase) + 0.1 * _ruido(r, d, 60, 260)
    v = _uno(v * sube)
    for i, t0 in enumerate((2.05, 2.19, 2.3, 2.4, 2.52, 2.63)):
        _poner(v, _uno(_cristal(r, 1500 + 140 * (i % 3), 0.3)), t0, 0.07 + 0.012 * i)
    return _norm(_bordes(v, 12), 0.6)


# ------------------------------------------------------------------ el estadio
def _golpe_tambor(r, d=0.35, f0=95.0, f1=70.0, tau=0.085):
    """Un golpe de tambor: la membrana que baja de tono y la baqueta. Empieza ya sonando, para que el ataque sea inmediato."""
    t = _t(d)
    f = f1 + (f0 - f1) * np.clip(1 - t / 0.12, 0, 1)
    sube = np.minimum(1.0, t / 0.0006)
    v = np.sin(PI2 * np.cumsum(f) / SR + 0.9) * np.exp(-t / tau) * sube
    v += 0.38 * np.sin(PI2 * np.cumsum(f * 1.59) / SR + 1.2) * np.exp(-t / (tau * 0.4)) * sube      # el segundo modo de la piel
    _poner(v, _ruido(r, 0.02, 900, 3200) * _decae(0.02, 0.0025, 0.0004), 0.0, 0.5)                  # la baqueta
    return _cola(v, 25)


def _palmada_grada(r, d=0.3):
    """La palmada de muchas manos casi a la vez sobre un bombo suave y lejano."""
    t = _t(d)
    v = 0.3 * np.sin(PI2 * 130 * t + 0.9) * np.exp(-t / 0.05) * np.minimum(1.0, t / 0.0006)
    manos = np.zeros(len(t))
    for i in range(16):
        t0 = 0.0 if i < 4 else abs(r.normal(0, 0.006))                                              # las primeras, justo en el golpe
        lo = r.uniform(900, 1300)
        _poner(manos, _ruido(r, 0.1, lo, lo * 2.2) * _decae(0.1, 0.016, 0.0004), t0, r.uniform(0.5, 1.0))
    return _cola(v + _uno(manos), 25)


def _tambor_grada():
    return _norm(_golpe_tambor(np.random.default_rng(22037)), 0.9)


def _tambor_guia():
    return _norm(_palmada_grada(np.random.default_rng(22038)), 0.9)


def _tambor_turno():
    """Dos toques secos de madera, el segundo más alto: te toca."""
    r = np.random.default_rng(22039)
    v = np.zeros(int(SR * 0.35))
    for f, t0 in ((1200, 0.0), (1600, 0.12)):
        _poner(v, _modos(r, 0.11, ((f, 1.0, 0.018), (f * 1.52, 0.25, 0.009), (f * 0.5, 0.2, 0.012))), t0)
    return _norm(_cola(v), 0.6)


def _tambor_ronda():
    """Dos vueltas del ritmo, con el tambor y las palmas juntos. Cada vuelta dura ocho huecos de 0,3 segundos."""
    r = np.random.default_rng(22040)
    v = np.zeros(int(SR * 5.0))
    for i, c in enumerate(PATRON * 2):
        if c == "x":
            g = r.uniform(0.9, 1.0)
            _poner(v, _golpe_tambor(r), i * PASO_RITMO, 0.8 * g)
            _poner(v, _palmada_grada(r), i * PASO_RITMO, 0.5 * g)
    return _norm(_cola(v, 40), 0.85)


def _tambor_redoble():
    """Un redoble que crece durante segundo y medio y acaba en un golpe grave con cola."""
    r = np.random.default_rng(22041)
    v = np.zeros(int(SR * 2.0))
    for i in range(25):
        _poner(v, _golpe_tambor(r, 0.2, r.uniform(93, 98), 74, 0.035), i * 0.06, 0.55 * (0.4 + 0.6 * i / 24))
    _poner(v, _golpe_tambor(r, 0.5, 80, 52, 0.14), 1.5, 1.0)
    return _norm(_cola(v, 60), 0.9)


def _bandera(r, d):
    """Una bandera que se agita: golpes de tela, seguidos y desiguales."""
    v = np.zeros(int(SR * d))
    t0 = 0.0
    while t0 < d - 0.15:
        _poner(v, _ruido(r, 0.13, 180, 1300) * _decae(0.13, 0.03, 0.012), t0, r.uniform(0.3, 1.0))
        t0 += r.uniform(0.09, 0.2)
    return v * _arco(d, 0.3, 0.4)


def _murmullo_lejos(r, d, f0):
    """Una voz suelta muy lejos, sin palabras: sílabas con la garganta a media altura."""
    t = _t(d)
    f = f0 * (1 + 0.08 * np.sin(PI2 * 1.3 * t + r.uniform(0, 6)))
    pulso = 2 * ((np.cumsum(f) / SR) % 1.0) - 1
    silabas = np.clip(np.sin(PI2 * 3.4 * t + r.uniform(0, 6)) * 0.6 + 0.4, 0, 1)
    return _uno(_filtro(pulso, 300, 1000)) * silabas * _arco(d, 0.15, 0.25)


def _tos(r):
    v = np.zeros(int(SR * 0.5))
    for t0, g in ((0.0, 1.0), (0.24, 0.7)):
        _poner(v, _ruido(r, 0.16, 300, 1300) * _decae(0.16, 0.04, 0.004), t0, g)
    return v


def _estadio_silencio():
    """Miles de personas calladas: el aire del estadio, una bandera, dos voces sueltas y una tos, lejos."""
    r = np.random.default_rng(22042)
    d = 8.0
    n = int(SR * d)
    f = np.fft.rfftfreq(n, 1.0 / SR)
    rosa = np.fft.irfft(np.fft.rfft(r.standard_normal(n)) / np.sqrt(np.maximum(f, 50.0)), n)
    v = _uno(_filtro(rosa, 200, 1500)) * _vaiven(d, 1, 0.35) * _vaiven(d, 3, 0.2, 1.3)
    _en_redondo(v, _bandera(r, 2.3), 0.9, 0.3)
    _en_redondo(v, _bandera(r, 1.7), 5.6, 0.22)
    for t0, dd, f0 in ((2.6, 1.1, 128), (6.9, 1.4, 205)):
        _en_redondo(v, _murmullo_lejos(r, dd, f0), t0, 0.2)
    _en_redondo(v, _tos(r), 4.5, 0.4)
    return _a_nivel(v, -25.0)


# ------------------------------------------------------------------ los oficios de oído
def _circuito_zumbido():
    """El zumbido parejo de la corriente: 100 Hz y sus armónicos, sin nada que tiemble."""
    r = np.random.default_rng(22043)
    d = 2.0
    v = sum(g * np.sin(PI2 * f * _t(d) + k) for k, (f, g) in enumerate(((100, 1.0), (200, 0.6), (300, 0.45), (500, 0.22))))
    return _a_nivel(_uno(v) + 0.05 * _ruido(r, d, 300, 2200), -18.0)


def _interruptor_cuadro():
    """El muelle que salta y la palanca que da en el tope: un clac de dos partes, seco."""
    r = np.random.default_rng(22044)
    v = np.zeros(int(SR * 0.25))
    for t0, g in ((0.0, 0.55), (0.045, 1.0)):
        _poner(v, _modos(r, 0.1, ((200, 1.0, 0.018), (330, 0.4, 0.012))), t0, 0.8 * g)
        _poner(v, _modos(r, 0.05, ((2500, 1.0, 0.006), (1500, 0.6, 0.008))), t0, 0.5 * g)
        _poner(v, _ruido(r, 0.02, 800, 3800) * _decae(0.02, 0.003, 0.0005), t0, 0.35 * g)
    return _norm(_cola(v), 0.75)


def _cerradura_pin():
    """El clic de un pin que encaja: claro, de metal pequeño, con un toque grave."""
    r = np.random.default_rng(22045)
    v = _modos(r, 0.15, ((2800, 1.0, 0.017), (4150, 0.25, 0.007), (310, 0.45, 0.014)))
    _poner(v, _ruido(r, 0.006, 1500, 4500) * _decae(0.006, 0.0012, 0.0003), 0.0, 0.4)
    return _norm(_cola(v), 0.75)


def _cerradura_abre():
    """Tres clics cada vez más seguidos, el bombín que gira y el pestillo que se retira."""
    r = np.random.default_rng(22046)
    v = np.zeros(int(SR * 0.9))
    for t0, f in ((0.0, 2300), (0.17, 2450), (0.28, 2600)):
        _poner(v, _modos(r, 0.06, ((f, 1.0, 0.009), (f * 0.45, 0.5, 0.008))), t0, 0.5)
    _poner(v, _uno(_granulado(r, 0.3, 260, 500, 2600, 4, 1.2)) * _arco(0.3, 0.05, 0.05), 0.32, 0.4)
    _poner(v, _pasada(r, 0.3, 350, 1700), 0.32, 0.3)
    _poner(v, _modos(r, 0.25, ((150, 1.0, 0.045), (290, 0.6, 0.03), (880, 0.3, 0.015))), 0.62, 1.0)
    _poner(v, _ruido(r, 0.03, 400, 2600) * _decae(0.03, 0.006, 0.0008), 0.62, 0.4)
    return _norm(_cola(v, 30), 0.75)


def _cerradura_rota():
    """El metal que cede de golpe y cuatro piececitas que rebotan en el suelo."""
    r = np.random.default_rng(22047)
    v = np.zeros(int(SR * 1.0))
    _poner(v, _ruido(r, 0.09, 350, 3600) * _decae(0.09, 0.016, 0.0006), 0.0, 1.0)
    _poner(v, _uno(_metal(410, 0.3, 0.05, r)), 0.0, 0.6)
    _poner(v, _modos(r, 0.2, ((170, 1.0, 0.035), (760, 0.5, 0.03))), 0.0, 0.7)
    for t0, f in ((0.26, 1900), (0.33, 2650), (0.4, 1500), (0.47, 2250)):
        salto, g = 0.13, 0.4
        while g > 0.05 and t0 < 0.93:                                                              # cada rebote, más bajo y más seguido
            _poner(v, _modos(r, 0.06, ((f * r.uniform(0.98, 1.02), 1.0, 0.014), (f * 1.63, 0.4, 0.008))), t0, g)
            t0, salto, g = t0 + salto, salto * 0.62, g * 0.58
    return _norm(_cola(_filtro(v, 90, 5500), 30), 0.75)


def _latido_soplo():
    """El mismo latido de siempre, con un soplido entre el primer golpe y el segundo."""
    r = np.random.default_rng(22048)
    v = np.zeros(int(SR * 0.9))
    lat = _seno(55, 0.16) * _decae(0.16, 0.05)
    _poner(v, lat, 0.0)
    _poner(v, lat, 0.28, 0.7)
    _poner(v, _ruido(r, 0.2, 200, 600) * np.sin(np.pi * _t(0.2) / 0.2) ** 0.8, 0.075, 0.42)
    return _norm(_cola(v, 30), 0.8)


def _aire(r, d, sube, lo=90, hi=800):
    """El aire que entra (hasta `sube`) y sale, oído con el fonendo: ruido rosa, oscuro."""
    n = int(SR * d)
    f = np.fft.rfftfreq(n, 1.0 / SR)
    v = _uno(_filtro(np.fft.irfft(np.fft.rfft(r.standard_normal(n)) / np.sqrt(np.maximum(f, 40.0)), n), lo, hi))
    t = _t(d)
    entra = np.where(t < sube, np.sin(np.pi * np.clip(t / sube, 0, 1)) ** 0.8, 0.0)
    sale = np.where(t >= sube, np.sin(np.pi * np.clip((t - sube) / (d - 0.08 - sube), 0, 1) ** 0.7) ** 1.1, 0.0)
    return v * (0.85 * entra + sale), sale


def _animal_respira():
    r = np.random.default_rng(22049)
    v, _sale = _aire(r, 1.9, 0.8)
    return _a_nivel(_bordes(v, 15), -19.0)


def _animal_silbido():
    """Al soltar el aire silba, temblando alrededor de los 1000 Hz, y algo burbujea."""
    r = np.random.default_rng(22050)
    d = 1.6
    v, sale = _aire(r, d, 0.65)
    t = _t(d)
    f = 1000 + 70 * np.sin(PI2 * 5.2 * t) + 30 * np.sin(PI2 * 8.7 * t + 1)
    v += 0.28 * np.sin(PI2 * np.cumsum(f) / SR) * sale ** 1.5 * (0.75 + 0.25 * np.sin(PI2 * 9 * t))
    for t0 in (0.45, 0.83, 1.02, 1.2):
        _poner(v, _gota(r, r.uniform(210, 340), 0.07), t0, 0.35)
    return _a_nivel(_bordes(v, 15), -18.0)


def _animal_tripas():
    """Tres burbujas graves y húmedas que suben, separadas."""
    r = np.random.default_rng(22051)
    v = np.zeros(int(SR * 1.1))
    for t0, f0, f1, dd in ((0.02, 92, 175, 0.24), (0.4, 120, 250, 0.2), (0.74, 98, 205, 0.27)):
        t = _t(dd)
        b = np.sin(PI2 * np.cumsum(f0 + (f1 - f0) * (t / dd) ** 1.5) / SR) * np.sin(np.pi * t / dd) ** 0.7
        b *= 0.7 + 0.3 * np.sin(PI2 * r.uniform(17, 24) * t)                                       # el gorgoteo
        _poner(v, b + 0.25 * _ruido(r, dd, 250, 900) * np.sin(np.pi * t / dd) ** 2, t0)
        for _ in range(3):
            _poner(v, _gota(r, r.uniform(230, 420), 0.05), t0 + r.uniform(0.02, dd), 0.25)
    return _a_nivel(_bordes(_filtro(v, 55, 2200), 10), -18.0)


def _caricia_animal():
    """La mano que pasa dos veces por el pelo y un resoplido tranquilo por la nariz."""
    r = np.random.default_rng(22052)
    v = np.zeros(int(SR * 1.1))
    for t0, dd in ((0.01, 0.34), (0.38, 0.32)):
        _poner(v, _pasada(r, dd, 350, 2600), t0, 0.5)
        _poner(v, _uno(_granulado(r, dd, 700, 700, 2800, 2.5, 0.6)) * _arco(dd, 0.1, 0.12), t0, 0.16)
    t = _t(0.34)
    soplo = _ruido(r, 0.34, 220, 1500) * np.minimum(1, t / 0.03) * np.exp(-t / 0.1) * (0.75 + 0.25 * np.sin(PI2 * 27 * t))
    _poner(v, soplo, 0.74, 1.0)
    return _a_nivel(_bordes(v, 10), -20.0)


def _luz_roja():
    """El interruptor de la mesa y un tono corto y cálido: el micrófono está abierto."""
    r = np.random.default_rng(22053)
    v = np.zeros(int(SR * 0.35))
    _poner(v, _modos(r, 0.05, ((1300, 1.0, 0.006), (420, 0.8, 0.01))), 0.0, 0.7)
    t = _t(0.27)
    tono = (np.sin(PI2 * 440 * t) + 0.25 * np.sin(PI2 * 880 * t)) * np.minimum(1, t / 0.015) * np.clip((0.27 - t) / 0.12, 0, 1)
    _poner(v, tono, 0.07, 0.6)
    return _norm(_cola(v), 0.4)


def _sonidos_oidos():
    """Los de este archivo, con su nombre."""
    return {"manualidades": _manualidades(), "cabana_salon": _cabana_salon(), "radiobaliza_mar": _radiobaliza_mar(),
            "bulto_flota": _bulto_flota(), "temblor": _temblor(), "temblor_aviso": _temblor_aviso(), "tambor_grada": _tambor_grada(),
            "tambor_guia": _tambor_guia(), "tambor_turno": _tambor_turno(), "tambor_ronda": _tambor_ronda(),
            "tambor_redoble": _tambor_redoble(), "estadio_silencio": _estadio_silencio(), "circuito_zumbido": _circuito_zumbido(),
            "interruptor_cuadro": _interruptor_cuadro(), "cerradura_pin": _cerradura_pin(), "cerradura_abre": _cerradura_abre(),
            "cerradura_rota": _cerradura_rota(), "latido_soplo": _latido_soplo(), "animal_respira": _animal_respira(),
            "animal_silbido": _animal_silbido(), "animal_tripas": _animal_tripas(), "caricia_animal": _caricia_animal(),
            "luz_roja": _luz_roja()}
