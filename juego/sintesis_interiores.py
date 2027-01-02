"""El tren que pasa por fuera y el ambiente de dentro de cada clase de sitio (transporte.py y ambiente_interiores.py).

El tren: el rodar del vagón por dentro (tren), el que pasa por la vía visto desde la calle (tren_pasa), con su locomotora,
sus ruedas y las juntas del raíl, y la locomotora parada en la estación (tren_ralenti).

Los interiores (amb_dentro_...): la estación, la comisaría, la armería, el bar... Cada uno es una sala (_Sala) en la que se
ponen cosas a la izquierda y a la derecha: gente que habla sin que se entienda, pasos, teléfonos, tazas, máquinas, y todo
pasa por el eco de un sitio de ese tamaño. De serie se guardan en mono, como los demás ambientes; `en_estereo` los da con
su anchura, para los packs.

Todo se hace en redondo: lo que se sale por el final sigue por el principio, y el eco también da la vuelta, así que no hay
nada que fundir en la costura. Cada uno con su propio generador de azar (semillas 22001 a 22030), para no mover el ruido
de los demás sonidos."""
import numpy as np

from .sintesis_base import PI2, SR, _barrido, _decae, _filtro, _metal, _poner, _seno, _sierra, _t
from .sintesis_granja import _cristal, _madera
from .sintesis_monte import _chapoteo, _golpe_sordo, _gota
from .sintesis_viaje_casa import _en_redondo, _modos, _ruido, _uno, _vaiven


def _a_nivel(x, db, pico=0.95):
    """Deja el sonido con esa fuerza (la del tramo de 0,3 s más fuerte, como la miden los packs) sin que pase del pico."""
    m = x if x.ndim == 1 else x.mean(axis=1)
    k = int(SR * 0.3)
    e = np.concatenate([[0.0], np.cumsum(np.square(m, dtype=np.float64))])
    fuerza = np.sqrt(np.max(e[k:] - e[:-k]) / k) if len(m) > k else np.sqrt(np.mean(m ** 2))
    x = x * (10 ** (db / 20.0) / (fuerza or 1.0))
    alto = np.max(np.abs(x))
    return (pico * np.tanh(x / pico) if alto > pico else x).astype(np.float32)


# ------------------------------------------------------------------ el tren
def _rueda(r, grave=72.0, brillo=1.0):
    """Una rueda que pasa por la junta del raíl: el golpe en el suelo, el hierro que resuena y el roce."""
    v = np.zeros(int(SR * 0.24))
    _poner(v, _golpe_sordo(r, 0.2, grave, 0.04), 0.0, 0.9)
    _poner(v, _modos(r, 0.24, ((245, 1.0, 0.035), (530, 0.8, 0.028), (980, 0.5, 0.02), (1620, 0.25, 0.012))), 0.0, 0.6 * brillo)
    _poner(v, _ruido(r, 0.05, 350, 3200) * _decae(0.05, 0.009, 0.001), 0.0, 0.4 * brillo)
    return v


def _tren_dentro():
    """Dentro del vagón: el rodar grave, el aire acondicionado y las cuatro ruedas de cada bogie en la junta, a compás."""
    r = np.random.default_rng(22001)
    d = 4.0
    v = 0.9 * _ruido(r, d, 40, 420) * _vaiven(d, 2, 0.2) + 0.28 * _ruido(r, d, 300, 1500) * _vaiven(d, 4, 0.25, 1.0)
    v += 0.05 * np.sin(PI2 * 100 * _t(d)) + 0.1 * _ruido(r, d, 900, 2600)
    for c in range(4):
        for k, dt in enumerate((0.0, 0.16, 0.44, 0.6)):
            _en_redondo(v, _filtro(_rueda(r, 66, 0.6), 50, 1700), c * 1.0 + 0.1 + dt + r.uniform(-0.006, 0.006), (0.62, 0.5, 0.34, 0.28)[k])
    return _a_nivel(_filtro(v, 45, 3200), -17.5)


def _diesel(r, d, rpm, vueltas_irregular=3):
    """El motor diésel de una locomotora: un golpe por explosión, grande y grave, y el silbido del turbo por encima."""
    golpes = int(round(rpm / 60.0 * 6 * d))                 # doce cilindros: seis explosiones por vuelta, en un número entero
    v = np.zeros(int(SR * d))
    explosion = _filtro(r.standard_normal(int(SR * 0.09)), 45, 620) * _decae(0.09, 0.022, 0.002)
    for i in range(golpes):
        g = (1.0, 0.78, 0.9, 0.7, 0.95, 0.8)[i % 6] * r.uniform(0.92, 1.05)
        _en_redondo(v, explosion, i * d / golpes, g)
    v = _uno(v) * _vaiven(d, vueltas_irregular, 0.12)
    f = round(golpes / d / 2 * d) / d                        # el cigüeñal, a la mitad de las explosiones
    v += 0.35 * sum(g * np.sin(PI2 * f * k * _t(d)) for k, g in ((1, 1.0), (2, 0.8), (3, 0.5), (4, 0.3)))
    return _uno(v)


def _tren_pasa():
    """El tren visto desde la calle, en bucle mientras anda: la locomotora que tira, las ruedas de los vagones en las
    juntas, el retumbo del suelo, el chirrido de las pestañas en el raíl y el hierro de los enganches. La distancia, la
    llegada y la marcha las pone el juego moviéndolo."""
    r = np.random.default_rng(22002)
    d = 8.0
    coches = 8
    paso = d / coches
    v = 0.5 * _diesel(r, d, 600)
    v += 0.55 * _ruido(r, d, 42, 240) * _vaiven(d, coches, 0.3) + 0.3 * _ruido(r, d, 220, 1300) * _vaiven(d, coches, 0.45, 0.9)
    v += 0.24 * _ruido(r, d, 1100, 3800) * _vaiven(d, coches, 0.55, 0.9)
    for c in range(coches):
        for k, dt in enumerate((0.0, 0.14, 0.52, 0.66)):
            _en_redondo(v, _rueda(r, 70, 1.5), c * paso + 0.08 + dt + r.uniform(-0.007, 0.007), 0.95 * r.uniform(0.85, 1.0) * (1.0 if k % 2 == 0 else 0.8))
    for t0, f, largo in ((1.3, 1480, 0.7), (4.1, 1730, 0.5), (6.2, 1390, 0.8)):      # las pestañas, que cantan un momento
        t = _t(largo)
        canta = sum(g * np.sin(PI2 * f * k * t + 0.6 * np.sin(PI2 * 23 * t)) for k, g in ((1, 1.0), (1.51, 0.5))) * np.sin(np.pi * t / largo) ** 2
        _en_redondo(v, canta, t0, 0.07)
    for t0 in (2.6, 5.4):
        _en_redondo(v, _uno(_metal(190, 0.5, 0.12, r)), t0, 0.22)
    return _a_nivel(_filtro(v, 42, 5200), -11.5)


def _tren_ralenti():
    """La locomotora parada en el andén: el diésel grande al ralentí, el compresor que arranca un rato y el aire de los
    frenos que se escapa."""
    r = np.random.default_rng(22003)
    d = 8.0
    v = 0.9 * _diesel(r, d, 280, 2) + 0.16 * _ruido(r, d, 300, 1400) + 0.35 * _ruido(r, d, 42, 160)
    t = _t(2.6)
    sube = np.minimum(1.0, t / 0.3) * np.minimum(1.0, (2.6 - t) / 0.4)
    compresor = (0.5 * np.sign(np.sin(PI2 * 13 * t)) * np.sin(PI2 * 92 * t) + 0.5 * _ruido(r, 2.6, 250, 1500)) * sube
    _en_redondo(v, _filtro(compresor, 70, 1800), 1.2, 0.3)
    _en_redondo(v, _ruido(r, 0.9, 900, 4200) * _decae(0.9, 0.22, 0.015), 4.1, 0.4)
    _en_redondo(v, _ruido(r, 0.35, 900, 4000) * _decae(0.35, 0.08, 0.01), 6.7, 0.28)
    return _a_nivel(_filtro(v, 42, 4200), -14.0)


# ------------------------------------------------------------------ una sala y lo que hay dentro
class _Sala:
    """Un sitio cerrado en estéreo y en redondo. `pon` coloca algo de golpe, con su lado (-1 izquierda, 1 derecha) y lo
    lejos que está; `fondo` echa una capa que suena siempre; `acaba` le pone el eco."""

    def __init__(self, semilla, d=12.0):
        self.r, self.d = np.random.default_rng(semilla), d
        self.v = np.zeros((int(SR * d), 2))
        self.lejos = np.zeros_like(self.v)                  # lo que va al eco: cuanto más lejos está algo, más

    def pon(self, x, t0, g=1.0, lado=0.0, lejos=0.35):
        i = (int(t0 * SR) + np.arange(len(x))) % len(self.v)
        a = (lado + 1) * np.pi / 4
        for c, gc in ((0, np.cos(a)), (1, np.sin(a))):
            np.add.at(self.v[:, c], i, x * g * gc * (1 - lejos))
            np.add.at(self.lejos[:, c], i, x * g * gc * (0.35 + lejos))

    def fondo(self, lo, hi, g, hondo=0.15, vueltas=2):
        for c in (0, 1):
            self.v[:, c] += 1.8 * g * _ruido(self.r, self.d, lo, hi) * _vaiven(self.d, vueltas, hondo, c * 1.3)

    def zumbido(self, f, g, arm=(1.0, 0.5, 0.3, 0.12)):
        """Una máquina que no para (una nevera, un fluorescente): la frecuencia se ajusta a vueltas enteras."""
        f = round(f * self.d) / self.d
        x = sum(a * np.sin(PI2 * f * (k + 1) * _t(self.d) + k) for k, a in enumerate(arm))
        self.v += (g * x)[:, None]

    def acaba(self, db, cola=0.8, eco=0.5, lo=70, hi=5200):
        n = len(self.v)
        sale = np.zeros_like(self.v)
        t = np.arange(n) / SR
        for c in (0, 1):
            ir = _filtro(self.r.standard_normal(n), 160, 3400) * np.exp(-t * 6.9 / cola) * (t > 0.011)
            ir /= np.sqrt(np.sum(ir ** 2))
            mojado = np.fft.irfft(np.fft.rfft(0.75 * self.lejos[:, c] + 0.25 * self.lejos[:, 1 - c]) * np.fft.rfft(ir), n)
            sale[:, c] = _filtro(self.v[:, c] + eco * mojado, lo, hi)
        return _a_nivel(sale, db, 0.9)

    # ---- la gente
    def habla(self, n, g=0.3, lejos=0.5, bajo=(95, 135), alto=(170, 235), dura=(0.9, 2.4)):
        """Frases de gente que habla sin que se entienda nada: repartidas por la sala y por el tiempo, mujeres y hombres."""
        for k in range(n):
            f0 = self.r.uniform(*(bajo if k % 2 else alto))
            self.pon(_frase(self.r, f0, self.r.uniform(*dura)), (k + self.r.uniform(0, 0.9)) * self.d / n, g * self.r.uniform(0.6, 1.0),
                     self.r.uniform(-0.9, 0.9), lejos)

    def pasos(self, t0, cuantos, g=0.25, de=-0.8, a=0.8, tacon=False, paso=0.52, lejos=0.5):
        for k in range(cuantos):
            x = _madera(self.r, 620 if tacon else 300, 0.09, 1.0) if tacon else _golpe_sordo(self.r, 0.12, 95, 0.02)
            self.pon(_uno(_filtro(x, 90, 3000 if tacon else 1500)), t0 + k * paso * self.r.uniform(0.97, 1.03), g * self.r.uniform(0.8, 1.0),
                     de + (a - de) * k / max(1, cuantos - 1), lejos)

    def puerta(self, t0, g=0.3, lado=0.0, lejos=0.5):
        x = np.zeros(int(SR * 0.5))
        _poner(x, _uno(_golpe_sordo(self.r, 0.35, 88, 0.06)), 0.02, 0.9)
        _poner(x, _uno(_madera(self.r, 260, 0.2)), 0.02, 0.6)
        _poner(x, _uno(_madera(self.r, 900, 0.05)), 0.07, 0.25)
        self.pon(x, t0, g, lado, lejos)

    def telefono(self, t0, g=0.12, lado=0.3, toques=2, f=(620, 780), lejos=0.5):
        for k in range(toques):
            t = _t(0.7)
            x = (np.sin(PI2 * f[0] * t) + np.sin(PI2 * f[1] * t)) * (0.6 + 0.4 * np.sign(np.sin(PI2 * 18 * t))) * np.sin(np.pi * t / 0.7) ** 0.3
            self.pon(_uno(_filtro(x, 300, 2500)), t0 + 1.5 * k, g, lado, lejos)

    def teclas(self, t0, cuantas, g=0.07, lado=0.4, lejos=0.2):
        for _ in range(cuantas):
            self.pon(_uno(_madera(self.r, self.r.uniform(900, 1500), 0.035)), t0, g * self.r.uniform(0.5, 1.0), lado, lejos)
            t0 += self.r.choice((0.1, 0.13, 0.17, 0.32))

    def tazas(self, cuantas, g=0.1, lejos=0.3, lo=1500, hi=2600):
        for k in range(cuantas):
            t0, lado = self.r.uniform(0, self.d), self.r.uniform(-0.9, 0.9)
            for j in range(int(self.r.integers(1, 4))):
                self.pon(_cristal(self.r, self.r.uniform(lo, hi), 0.25), t0 + j * self.r.uniform(0.07, 0.2), g * self.r.uniform(0.4, 1.0), lado, lejos)

    def pitidos(self, tiempos, f=1050.0, d=0.09, g=0.1, lado=0.5, lejos=0.35):
        for t0 in tiempos:
            self.pon(_seno(f, d) * np.sin(np.pi * _t(d) / d) ** 0.5, t0, g, lado, lejos)

    def hierro(self, t0, f, g=0.15, lado=0.0, tau=0.12, lejos=0.45, d=0.6):
        self.pon(_uno(_filtro(_metal(f, d, tau, self.r), 120, 3600)), t0, g, lado, lejos)

    def roce(self, t0, d, lo, hi, g=0.15, lado=0.0, lejos=0.3):
        """Algo que roza o sopla: ropa, papel, una percha, la ruleta, el vapor."""
        self.pon(_ruido(self.r, d, lo, hi) * np.sin(np.pi * _t(d) / d) ** 0.8, t0, g, lado, lejos)


VOCALES = ((700, 1150), (480, 1750), (330, 2100), (520, 900), (380, 780))      # los dos formantes de a, e, i, o, u


def _frase(r, f0, d):
    """Una frase dicha por alguien, sin palabras: sílabas de distinta vocal, con su acento y el tono que cae al final."""
    n = int(SR * d)
    v = np.zeros(n)
    t0 = 0.0
    while t0 < d - 0.12:
        ds = min(r.uniform(0.11, 0.24), d - t0)
        t = _t(ds)
        alto = f0 * (1.12 - 0.26 * t0 / d) * r.uniform(0.94, 1.08)
        fase = PI2 * np.cumsum(alto * (1 - 0.05 * t / ds)) / SR
        f1, f2 = VOCALES[int(r.integers(len(VOCALES)))]
        arriba = f0 > 150
        voz = np.zeros(len(t))
        for k in range(1, int(3000 / alto)):
            f = alto * k / (1.12 if arriba else 1.0)
            voz += (np.exp(-((f - f1) / 130) ** 2) + 0.45 * np.exp(-((f - f2) / 190) ** 2) + 0.05) / k ** 0.35 * np.sin(k * fase)
        ataca = _ruido(r, ds, 1400, 4200) * np.exp(-t / 0.014) * r.choice((0.0, 0.25, 0.4))
        _poner(v, (_uno(voz) + ataca) * np.sin(np.pi * t / ds) ** 0.6, t0, r.uniform(0.55, 1.0))
        t0 += ds * r.uniform(0.85, 1.0) + (0.16 if r.random() < 0.12 else 0.0)
    return v * np.clip((n - np.arange(n)) / (0.08 * SR), 0.0, 1.0)


def _megafonia(r, d=2.6, f0=185):
    """Un aviso por megafonía que no se entiende: dos notas de campana y una voz estrecha, de altavoz."""
    v = np.zeros(int(SR * (1.3 + d)))
    for k, f in enumerate((659.3, 523.3)):
        _poner(v, _seno(f, 0.9) * _decae(0.9, 0.3, 0.004), 0.42 * k, 0.55)
    _poner(v, _uno(_filtro(_frase(r, f0, d), 420, 2400)), 1.25, 0.8)
    return v


# ------------------------------------------------------------------ cada sitio
def _dentro_tren():
    """El vestíbulo de la estación de tren: techos altos, gente, maletas con ruedas, un aviso y un tren parado al fondo."""
    s = _Sala(22004, 14.0)
    s.fondo(50, 220, 0.1)
    s.fondo(200, 900, 0.03, 0.3, 3)
    s.habla(13, 0.3, 0.7)
    s.pasos(0.6, 12, 0.22, -0.9, 0.7)
    s.pasos(7.4, 9, 0.17, 0.8, -0.5, tacon=True)
    maleta = np.zeros(int(SR * 3.0))
    for k in range(40):
        _poner(maleta, _ruido(s.r, 0.03, 300, 2200) * _decae(0.03, 0.007, 0.001), k * 0.072 + s.r.uniform(0, 0.01), s.r.uniform(0.5, 1.0))
    s.pon(maleta * np.sin(np.pi * _t(3.0) / 3.0), 9.6, 0.3, 0.5, 0.45)
    s.pon(_megafonia(s.r), 3.4, 0.34, 0.0, 0.85)
    s.pon(_filtro(_diesel(s.r, 5.0, 280), 45, 500) * np.sin(np.pi * _t(5.0) / 5.0), 10.0, 0.16, -0.7, 0.7)
    s.pon(_ruido(s.r, 0.8, 900, 3800) * _decae(0.8, 0.2, 0.02), 12.6, 0.14, -0.7, 0.7)
    return s.acaba(-18.5, 2.2, 0.75)


def _dentro_autobuses():
    """La estación de autobuses: el motor de un autobús en la dársena, la puerta de aire, las máquinas de billetes y la cola."""
    s = _Sala(22005, 14.0)
    s.fondo(55, 260, 0.13, 0.25, 3)
    t = _t(14.0)
    f = 28.0
    motor = sum(g * np.sin(PI2 * f * k * t + k) for k, g in ((1, 1.0), (2, 0.8), (3, 0.6), (4, 0.35), (6, 0.2))) * _vaiven(14.0, 2, 0.5)
    s.pon(_uno(motor), 0.0, 0.17, 0.75, 0.3)
    s.habla(10, 0.3, 0.5)
    s.pon(_ruido(s.r, 0.7, 900, 4200) * _decae(0.7, 0.2, 0.015), 2.2, 0.24, 0.7, 0.4)
    s.pon(_ruido(s.r, 0.5, 900, 4200) * _decae(0.5, 0.14, 0.015), 9.1, 0.18, 0.7, 0.4)
    s.pitidos((4.6, 4.9, 5.2), 920, 0.11, 0.11, -0.5)
    for k in range(7):
        s.pon(_cristal(s.r, s.r.uniform(1900, 2700), 0.14), 5.9 + 0.11 * k, 0.07, -0.5, 0.3)
    s.pasos(6.6, 10, 0.2, 0.8, -0.8)
    s.pasos(11.3, 7, 0.14, -0.3, 0.6, tacon=True)
    s.pon(_megafonia(s.r, 1.9, 125), 10.3, 0.26, 0.0, 0.8)
    return s.acaba(-18.5, 1.3, 0.6)


def _dentro_terminal():
    """La terminal del aeropuerto: el aire acondicionado, mucha gente lejos, maletas, el aviso de un vuelo y un avión fuera."""
    s = _Sala(22006, 16.0)
    s.fondo(60, 420, 0.1, 0.1)
    s.fondo(400, 1800, 0.03, 0.15, 3)
    s.habla(16, 0.27, 0.75)
    s.pon(_megafonia(s.r, 3.2, 200), 1.6, 0.32, 0.1, 0.85)
    avion = _ruido(s.r, 7.0, 60, 700) * np.sin(np.pi * _t(7.0) / 7.0) ** 2
    s.pon(avion, 7.5, 0.3, -0.6, 0.6)
    for de, t0 in ((-0.8, 5.6), (0.6, 12.0)):
        maleta = _ruido(s.r, 2.6, 250, 1700) * (0.6 + 0.4 * np.sign(np.sin(PI2 * 13 * _t(2.6)))) * np.sin(np.pi * _t(2.6) / 2.6)
        s.pon(maleta, t0, 0.13, de, 0.45)
    s.pasos(6.0, 9, 0.17, 0.7, -0.6, tacon=True)
    s.pitidos((10.4, 10.9, 11.6), 1180, 0.08, 0.08, 0.7)
    return s.acaba(-18.5, 2.0, 0.7)


def _dentro_comisaria():
    """La comisaría: teléfonos, teclados, la radio de la policía que se abre y se cierra, una silla y una puerta de celda."""
    s = _Sala(22007, 14.0)
    s.zumbido(100, 0.012)
    s.fondo(80, 500, 0.05)
    s.habla(8, 0.28, 0.4, bajo=(95, 130))
    s.telefono(1.0, 0.16, 0.6)
    s.telefono(9.6, 0.1, -0.7, 2, (540, 680), 0.7)
    s.teclas(0.4, 22, 0.13, -0.45)
    s.teclas(7.3, 20, 0.11, 0.35)
    for t0, d in ((4.6, 1.3), (11.9, 1.0)):
        radio = np.zeros(int(SR * (d + 0.3)))
        _poner(radio, _ruido(s.r, 0.1, 700, 3200), 0.0, 0.5)
        _poner(radio, _uno(np.tanh(2.5 * _filtro(_frase(s.r, 130, d), 500, 2300))), 0.1, 0.9)
        _poner(radio, _ruido(s.r, 0.14, 700, 3200), d + 0.1, 0.5)
        s.pon(radio, t0, 0.24, 0.85, 0.35)
    s.hierro(8.4, 150, 0.24, -0.8, 0.25, 0.8, 1.0)
    s.pasos(5.9, 7, 0.2, -0.7, 0.3)
    s.roce(12.9, 0.35, 250, 1200, 0.16, 0.1)
    return s.acaba(-18.5, 0.9, 0.5)


def _dentro_armeria():
    """La armería: un local pequeño y serio. Un cerrojo que corre, cargadores que encajan, la vitrina y el fluorescente."""
    s = _Sala(22008, 12.0)
    s.zumbido(100, 0.022, (1.0, 0.6, 0.4, 0.25))
    s.fondo(80, 420, 0.05)
    for t0, lado in ((1.2, -0.3), (7.6, 0.4)):                # el cerrojo: atrás, y adelante con más golpe
        s.hierro(t0, 620, 0.2, lado, 0.035, 0.3, 0.2)
        s.roce(t0 + 0.03, 0.12, 900, 3200, 0.1, lado)
        s.hierro(t0 + 0.32, 480, 0.28, lado, 0.045, 0.3, 0.25)
    for t0 in (4.2, 4.75, 5.3):
        s.hierro(t0, 760, 0.13, 0.5, 0.025, 0.25, 0.15)
    s.pon(_uno(_madera(s.r, 210, 0.2)), 3.1, 0.2, -0.6, 0.35)
    s.pon(_cristal(s.r, 900, 0.4), 9.4, 0.12, -0.7, 0.35)
    s.habla(3, 0.26, 0.3, dura=(0.9, 1.6))
    s.pasos(10.0, 4, 0.2, -0.2, 0.4)
    s.pon(_uno(_golpe_sordo(s.r, 0.3, 75, 0.05)), 6.5, 0.22, 0.1, 0.8)      # alguien que dispara al fondo, en la galería del sótano
    s.pon(_uno(_golpe_sordo(s.r, 0.3, 75, 0.05)), 11.2, 0.18, 0.1, 0.8)
    return s.acaba(-20.0, 0.5, 0.4)


def _dentro_bar():
    """El bar: la barra, vasos, la cafetera, taburetes y gente que habla y se ríe. La música, si la hay, la pone
    el hilo musical del local."""
    s = _Sala(22009, 16.0)
    s.fondo(90, 600, 0.05, 0.2)
    s.habla(17, 0.33, 0.35, dura=(1.0, 2.6))
    s.tazas(9, 0.13)
    t = _t(2.3)
    vapor = _ruido(s.r, 2.3, 900, 4600) * np.minimum(1.0, t / 0.15) * np.minimum(1.0, (2.3 - t) / 0.3) * (0.8 + 0.2 * np.sin(PI2 * 31 * t))
    s.pon(vapor, 5.2, 0.15, -0.7, 0.25)
    s.pon(_uno(_madera(s.r, 240, 0.15)), 4.5, 0.2, -0.7, 0.3)
    s.roce(2.6, 0.4, 180, 900, 0.2, 0.5)
    s.roce(13.4, 0.35, 180, 900, 0.16, -0.3)
    for k in range(5):                                          # una risa
        s.pon(_frase(s.r, 205 - 9 * k, 0.15), 11.2 + 0.19 * k, 0.28, 0.3, 0.3)
    return s.acaba(-18.0, 0.6, 0.45)


def _dentro_comedor():
    """El comedor: cubiertos y platos, conversaciones en las mesas y la cocina detrás, con la plancha y una campanilla."""
    s = _Sala(22010, 14.0)
    s.fondo(90, 520, 0.05)
    s.habla(13, 0.3, 0.4)
    s.tazas(20, 0.14, 0.3, 1700, 3000)
    chispas = np.zeros(int(SR * 4.5))
    for _ in range(260):
        _poner(chispas, _ruido(s.r, 0.012, 1100, 4600) * _decae(0.012, 0.003, 0.0005), s.r.uniform(0, 4.4), s.r.uniform(0.2, 1.0))
    s.pon((chispas + 0.25 * _ruido(s.r, 4.5, 1200, 4500)) * np.sin(np.pi * _t(4.5) / 4.5) ** 0.5, 3.0, 0.14, 0.8, 0.5)
    s.pon(_seno(1568, 0.9) * _decae(0.9, 0.25, 0.002), 8.6, 0.13, 0.8, 0.4)
    s.roce(10.4, 0.45, 220, 1100, 0.17, -0.4)
    s.pasos(8.9, 7, 0.17, 0.8, -0.5)
    return s.acaba(-18.5, 0.7, 0.45)


def _dentro_tienda():
    """La tienda: la caja que pita y se abre, bolsas, perchas, la campanilla de la puerta y una cámara que zumba."""
    s = _Sala(22011, 14.0)
    s.zumbido(100, 0.012)
    s.fondo(90, 480, 0.05)
    s.habla(7, 0.28, 0.4)
    s.pitidos((1.1, 1.9, 2.5, 3.6), 1240, 0.08, 0.12, 0.6)
    s.hierro(4.4, 420, 0.13, 0.6, 0.05, 0.3, 0.3)
    for k in range(5):
        s.pon(_cristal(s.r, s.r.uniform(1900, 2800), 0.12), 4.55 + 0.07 * k, 0.08, 0.6, 0.3)
    for t0, lado in ((5.4, 0.4), (10.8, -0.5)):
        for k in range(6):
            s.roce(t0 + 0.13 * k, 0.14, 900, 4200, 0.1 * s.r.uniform(0.5, 1.0), lado)
    for t0 in (7.0, 7.35, 7.6, 12.2):
        s.hierro(t0, 1150, 0.06, -0.8, 0.04, 0.3, 0.2)
    for k, f in enumerate((1318.5, 1046.5)):
        s.pon(_seno(f, 1.0) * _decae(1.0, 0.3, 0.002), 8.6 + 0.16 * k, 0.1, -0.2, 0.5)
    s.pasos(8.9, 8, 0.17, -0.2, 0.7)
    return s.acaba(-19.0, 0.7, 0.4)


def _dentro_clinica():
    """El hospital: el pasillo largo, un monitor que pita a su ritmo, una camilla, pasos de suela de goma y una llamada."""
    s = _Sala(22012, 14.0)
    s.zumbido(100, 0.01)
    s.fondo(100, 700, 0.05, 0.1)
    s.habla(6, 0.24, 0.6)
    s.pitidos([0.5 + k for k in range(14)], 880, 0.075, 0.075, 0.8, 0.5)
    for k in range(22):
        s.pon(_ruido(s.r, 0.04, 250, 1800) * _decae(0.04, 0.01, 0.001), 3.3 + 0.13 * k, 0.1 * s.r.uniform(0.6, 1.0), -0.8 + 0.07 * k, 0.5)
    s.hierro(4.6, 880, 0.07, -0.3, 0.05, 0.5, 0.25)
    s.pasos(8.0, 9, 0.15, 0.7, -0.7)
    s.pon(_megafonia(s.r, 1.6, 205), 9.7, 0.2, 0.0, 0.85)
    s.puerta(12.6, 0.2, -0.7, 0.7)
    return s.acaba(-20.0, 1.3, 0.55)


def _dentro_oficina():
    """La oficina: teclados, la impresora, un teléfono discreto, hojas que pasan y el aire acondicionado."""
    s = _Sala(22013, 14.0)
    s.fondo(90, 900, 0.06, 0.08)
    s.zumbido(100, 0.008)
    s.teclas(0.2, 30, 0.13, -0.6)
    s.teclas(5.2, 24, 0.1, 0.7, 0.35)
    s.teclas(10.2, 18, 0.12, -0.2)
    s.telefono(3.0, 0.11, 0.5, 2, (520, 660))
    for k in range(9):                                          # la impresora: el carro que va y viene
        s.roce(6.8 + 0.34 * k, 0.28, 350, 1900, 0.13, 0.85)
        s.pon(_uno(_madera(s.r, 480, 0.05)), 7.08 + 0.34 * k, 0.07, 0.85, 0.35)
    for t0 in (2.1, 9.0, 12.4):
        s.roce(t0, 0.3, 1000, 4200, 0.09, -0.4)
    s.habla(6, 0.24, 0.45)
    s.pon(_uno(_madera(s.r, 520, 0.08)), 12.9, 0.15, -0.4, 0.3)
    return s.acaba(-20.0, 0.6, 0.35)


def _dentro_hotel():
    """El vestíbulo del hotel: la campanilla del mostrador, el ascensor que llega, una fuente, maletas y pasos en el mármol."""
    s = _Sala(22014, 16.0)
    s.fondo(80, 400, 0.045)
    for _ in range(70):
        s.pon(_gota(s.r, s.r.uniform(600, 1300), 0.07), s.r.uniform(0, 16), 0.05 * s.r.uniform(0.4, 1.0), -0.75, 0.35)
    s.fondo(600, 2400, 0.012, 0.2, 4)
    for t0, d in ((1.0, 0.5), (7.2, 0.7)):                      # una maleta con ruedas por el mármol
        s.roce(t0, d * 2.4, 250, 1500, 0.12, 0.5, 0.5)
    s.habla(7, 0.24, 0.55)
    s.pon(_seno(2093, 1.3) * _decae(1.3, 0.35, 0.001), 3.5, 0.09, 0.1, 0.4)
    s.pon(_seno(987.8, 1.0) * _decae(1.0, 0.3, 0.004), 10.5, 0.1, -0.5, 0.5)
    s.roce(11.1, 1.0, 150, 900, 0.12, -0.5, 0.5)
    s.pasos(11.9, 7, 0.16, -0.5, 0.4, tacon=True)
    return s.acaba(-20.0, 1.4, 0.5)


def _dentro_casa():
    """Dentro de una casa: la nevera, el reloj de pared, una cañería, la madera que se queja y la calle muy apagada detrás."""
    s = _Sala(22015, 12.0)
    s.zumbido(50, 0.05, (1.0, 0.7, 0.35, 0.3, 0.1))
    s.fondo(50, 300, 0.09, 0.3, 1)
    for k in range(12):
        s.pon(_uno(_madera(s.r, 1150 if k % 2 else 900, 0.05)), float(k), 0.075, 0.6, 0.25)
    t = _t(0.8)
    s.pon(_uno(np.sin(PI2 * np.cumsum(190 + 60 * np.sin(PI2 * 1.1 * t)) / SR) * np.sin(np.pi * t / 0.8) * (np.sin(PI2 * 24 * t) > 0)), 4.3, 0.06, -0.6, 0.4)
    for t0 in (7.4, 7.9):
        s.pon(_gota(s.r, 900, 0.07), t0, 0.11, -0.7, 0.4)
    s.pon(_filtro(_ruido(s.r, 5.0, 60, 380), 50, 400) * np.sin(np.pi * _t(5.0) / 5.0) ** 2, 5.5, 0.15, 0.2, 0.4)
    s.habla(2, 0.07, 0.9)
    return s.acaba(-22.0, 0.45, 0.35, hi=4200)


def _dentro_gimnasio():
    """El gimnasio: discos de hierro, la cinta de correr, un saco que recibe golpes y resoplidos."""
    s = _Sala(22016, 12.0)
    s.fondo(70, 420, 0.07)
    for k in range(36):                                          # quien corre en la cinta, a tres pisadas por segundo
        s.pon(_uno(_golpe_sordo(s.r, 0.14, 82, 0.025)), k / 3.0, 0.15 * (1.0 if k % 2 else 0.85), 0.7, 0.35)
    s.zumbido(118, 0.025, (1.0, 0.4, 0.2))
    for t0, f in ((1.4, 340), (1.55, 410), (6.1, 300), (9.3, 380), (9.42, 330)):
        s.hierro(t0, f, 0.24, -0.5, 0.14, 0.4, 0.7)
    for t0 in (3.0, 3.35, 4.1, 4.4, 4.62, 7.7, 8.0, 8.5):
        s.pon(_uno(_golpe_sordo(s.r, 0.2, 105, 0.035)), t0, 0.26, -0.85, 0.35)
    for t0 in (2.3, 6.4, 10.6):
        s.roce(t0, 0.5, 400, 2200, 0.1, -0.4)
    s.habla(5, 0.24, 0.5)
    return s.acaba(-18.5, 1.0, 0.45)


def _dentro_casino():
    """El casino: las tragaperras, la bola en la ruleta, las fichas y la gente alrededor de las mesas."""
    s = _Sala(22017, 16.0)
    s.fondo(80, 500, 0.05)
    s.habla(15, 0.29, 0.45)
    escala = (523.3, 587.3, 659.3, 784.0, 880.0, 1046.5)
    for t0, lado, vueltas in ((0.4, -0.8, 14), (5.0, 0.8, 18), (10.4, -0.5, 14)):
        for k in range(vueltas):
            f = escala[int(s.r.integers(6))]
            s.pon((_seno(f, 0.2) + 0.25 * _seno(2 * f, 0.2)) * _decae(0.2, 0.06, 0.003), t0 + 0.12 * k, 0.07, lado, 0.5)
    t = 0.0
    while t < 4.2:                                                # la bola, cada vez más despacio
        s.pon(_uno(_madera(s.r, 1300, 0.04)), 6.3 + t, 0.1 * (1 - t / 6), 0.3, 0.3)
        t += 0.055 + 0.035 * t
    for t0 in (2.8, 3.1, 9.0, 12.6, 12.9, 13.1):
        for k in range(4):
            s.pon(_uno(_cristal(s.r, s.r.uniform(1500, 2100), 0.07)), t0 + 0.035 * k, 0.09, 0.1, 0.25)
    for k in range(12):
        s.pon(_cristal(s.r, s.r.uniform(2000, 2900), 0.12), 14.0 + 0.09 * k, 0.07, -0.8, 0.4)
    return s.acaba(-18.5, 0.9, 0.45)


def _dentro_animales():
    """La protectora: perros que ladran en las jaulas, uno que gime, los cuencos de metal y la manguera."""
    s = _Sala(22018, 14.0)
    s.fondo(80, 500, 0.05)
    for t0, f0, lado, lejos, n in ((0.7, 430, -0.7, 0.5, 3), (3.4, 300, 0.6, 0.6, 2), (6.0, 520, 0.2, 0.7, 4), (9.5, 330, -0.5, 0.5, 2), (12.0, 440, 0.8, 0.6, 2)):
        for k in range(n):
            d = s.r.uniform(0.15, 0.22)
            tt = _t(d)
            alto = f0 * (1.0 + 0.5 * np.sin(np.pi * np.minimum(1, tt / d * 1.3)))
            fase = PI2 * np.cumsum(alto) / SR
            ladra = sum(np.sin(fase * h) / h ** 0.7 for h in range(1, 7)) + 1.1 * _ruido(s.r, d, 500, 3000)
            s.pon(_uno(_filtro(ladra, 250, 3000)) * np.sin(np.pi * tt / d) ** 0.5, t0 + 0.38 * k, 0.3, lado, lejos)
    tt = _t(1.1)
    gime = np.sin(PI2 * np.cumsum(720 - 190 * tt + 25 * np.sin(PI2 * 7 * tt)) / SR) * np.sin(np.pi * tt / 1.1) ** 1.5
    s.pon(gime, 4.9, 0.08, -0.3, 0.35)
    s.hierro(8.2, 620, 0.12, 0.4, 0.14, 0.4)
    s.hierro(8.5, 560, 0.08, 0.4, 0.14, 0.4)
    s.roce(10.3, 1.8, 500, 3200, 0.11, 0.7, 0.4)
    s.hierro(2.3, 210, 0.15, -0.8, 0.1, 0.5)
    s.habla(3, 0.22, 0.4, dura=(0.7, 1.3))
    return s.acaba(-19.0, 1.0, 0.45)


def _dentro_almacen():
    """El almacén o el local escondido: una nave fría que retumba, una carretilla, cajas que se arrastran y una gota."""
    s = _Sala(22019, 14.0)
    s.fondo(45, 240, 0.13, 0.25, 1)
    s.zumbido(50, 0.03, (1.0, 0.6, 0.3))
    for t0 in (1.0, 4.9, 8.6, 12.7):
        s.pon(_gota(s.r, s.r.uniform(700, 1000), 0.08), t0, 0.17, 0.75, 0.75)
    s.roce(2.2, 1.1, 120, 900, 0.3, -0.5, 0.5)
    s.pon(_uno(_golpe_sordo(s.r, 0.4, 72, 0.08)), 3.4, 0.35, -0.4, 0.6)
    s.pon(_uno(_madera(s.r, 200, 0.2)), 3.4, 0.2, -0.4, 0.6)
    t = _t(3.0)
    carro = (_sierra(74, 3.0) + 0.6 * _ruido(s.r, 3.0, 150, 1200)) * np.sin(np.pi * t / 3.0)
    s.pon(_uno(_filtro(carro, 60, 1100)), 6.2, 0.2, 0.4, 0.6)
    s.hierro(10.2, 130, 0.3, 0.6, 0.35, 0.8, 1.4)
    s.pasos(10.9, 6, 0.2, -0.6, 0.2, lejos=0.7)
    s.habla(2, 0.18, 0.75)
    return s.acaba(-20.0, 2.0, 0.7)


def _dentro_lonja():
    """La pescadería: hielo que se echa a paladas, agua, el cuchillo en la tabla, las cámaras y la gente que pide."""
    s = _Sala(22020, 12.0)
    s.zumbido(50, 0.035, (1.0, 0.8, 0.4, 0.2))
    s.fondo(90, 600, 0.05)
    for t0, lado in ((0.8, -0.6), (1.9, -0.6), (8.3, 0.3)):
        for _ in range(45):
            s.pon(_uno(_cristal(s.r, s.r.uniform(1100, 2100), 0.05)), t0 + abs(s.r.normal(0, 0.28)), 0.06 * s.r.uniform(0.3, 1.0), lado, 0.3)
        s.roce(t0, 0.5, 700, 3600, 0.16, lado)
    for t0 in (4.0, 4.5, 5.0, 5.9, 6.3):
        s.pon(_uno(_madera(s.r, 330, 0.12)), t0, 0.22, 0.6, 0.3)
    s.pon(_uno(_chapoteo(s.r, 0.5)), 7.1, 0.16, -0.2, 0.35)
    s.roce(9.6, 2.0, 500, 3600, 0.12, -0.7, 0.35)
    s.habla(8, 0.3, 0.4, dura=(0.8, 1.8))
    return s.acaba(-18.5, 1.1, 0.45)


def _dentro_cine():
    """El vestíbulo del cine: las palomitas que saltan, la gente de la cola y la película que retumba detrás de la puerta."""
    s = _Sala(22021, 14.0)
    s.fondo(70, 380, 0.05)
    s.habla(9, 0.28, 0.45)
    for _ in range(75):
        s.pon(_uno(_madera(s.r, s.r.uniform(500, 1100), 0.04)), s.r.uniform(1.5, 9.5), 0.11 * s.r.uniform(0.3, 1.0), 0.75, 0.3)
    for t0, g in ((3.2, 0.9), (3.9, 0.6), (10.6, 1.0)):
        s.pon(_uno(_barrido(75, 42, 1.4)) * _decae(1.4, 0.4, 0.02), t0, 0.2 * g, -0.7, 0.6)
    for k, f in enumerate((146.8, 174.6, 220.0, 196.0)):
        acorde = sum(_sierra(f * h, 3.2) for h in (1, 1.5, 2)) * np.sin(np.pi * _t(3.2) / 3.2)
        s.pon(_uno(_filtro(acorde, 90, 480)), 0.5 + 3.3 * k, 0.1, -0.7, 0.7)
    s.pitidos((11.6, 12.0), 1120, 0.08, 0.08, 0.5)
    s.pasos(11.5, 5, 0.16, 0.4, -0.5)
    return s.acaba(-19.0, 0.8, 0.45)


INTERIORES = {
    "amb_dentro_tren": _dentro_tren, "amb_dentro_autobuses": _dentro_autobuses, "amb_dentro_terminal": _dentro_terminal,
    "amb_dentro_comisaria": _dentro_comisaria, "amb_dentro_armeria": _dentro_armeria, "amb_dentro_bar": _dentro_bar,
    "amb_dentro_comedor": _dentro_comedor, "amb_dentro_tienda": _dentro_tienda, "amb_dentro_clinica": _dentro_clinica,
    "amb_dentro_oficina": _dentro_oficina, "amb_dentro_hotel": _dentro_hotel, "amb_dentro_casa": _dentro_casa,
    "amb_dentro_gimnasio": _dentro_gimnasio, "amb_dentro_casino": _dentro_casino, "amb_dentro_animales": _dentro_animales,
    "amb_dentro_almacen": _dentro_almacen, "amb_dentro_lonja": _dentro_lonja, "amb_dentro_cine": _dentro_cine,
}


def en_estereo(nombre):
    """El ambiente con su anchura, para los packs (herramientas/crear_packs.py)."""
    return INTERIORES[nombre]()


def _sonidos_interiores():
    S = {"tren": _tren_dentro(), "tren_pasa": _tren_pasa(), "tren_ralenti": _tren_ralenti()}
    for nombre, hacer in INTERIORES.items():
        S[nombre] = hacer().mean(axis=1).astype(np.float32)
    return S
