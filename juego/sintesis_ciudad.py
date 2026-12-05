"""Los sonidos de la ciudad: el constructor, el portátil, los golpes y oficios, el periódico y la feria, la red de talleres, la limpieza del agua, la defensa, las iglesias, la ciudad, los trabajos del mundo, los museos y la justicia.

Sale de juego/sintesis.py (issue 102, 1.8.5): cada grupo de sonidos en su módulo, con los ayudantes en sintesis_base."""

import numpy as np

from .sintesis_base import *  # noqa: F401,F403


def _sonidos_constructor(S):
    """El modo constructor (1.8.4, issue 91, constructor.py): el ambiente de una obra (en bucle: la hormigonera que gira,
    martillazos, una radial a ratos y voces de la cuadrilla), la paleta con el ladrillo, la hormigonera sola y el camión
    del almacén que descarga. Cada uno con su semilla (19141 a 19144), para no cambiar ningún otro."""
    r = np.random.default_rng(19141)                             # la obra: el tambor de la hormigonera, martillazos, la radial y la cuadrilla
    d = 6.0
    t = _t(d)
    tambor = _filtro(r.standard_normal(len(t)), 60, 420) * (0.7 + 0.3 * np.sin(PI2 * 0.75 * t)) + 0.35 * np.sin(PI2 * 48 * t) * (0.8 + 0.2 * np.sin(PI2 * 0.75 * t))
    grava = _filtro(r.standard_normal(len(t)), 1500, 6000) * (np.sin(PI2 * 0.75 * t) > 0.6) * 0.25
    ob = 0.45 * tambor / (np.max(np.abs(tambor)) or 1) + grava
    for k in range(9):                                           # martillazos sueltos, con su eco de chapa
        tg = _t(0.25)
        golpe = _filtro(r.standard_normal(len(tg)), 400, 5000) * np.exp(-tg / 0.012) + 0.5 * np.sin(PI2 * r.uniform(700, 1100) * tg) * np.exp(-tg / 0.05)
        _poner(ob, golpe, r.uniform(0.1, d - 0.4), r.uniform(0.35, 0.6))
    tr_ = _t(1.3)                                                # la radial: un silbido agudo que sube y se va
    radial = np.sin(PI2 * np.cumsum(2600 + 500 * np.sin(np.pi * tr_ / 1.3)) / SR) * np.sin(np.pi * tr_ / 1.3) ** 0.5
    _poner(ob, 0.18 * radial + 0.12 * _filtro(r.standard_normal(len(tr_)), 3000, 9000) * np.sin(np.pi * tr_ / 1.3), 3.6, 1.0)
    _poner(ob, _gentio(r, 2.2, n=4, f_lo=100, f_hi=200) / 4.0 * np.sin(np.pi * _t(2.2) / 2.2), 0.8, 0.35)
    S["lugar_obra"] = _norm(_bucle(ob, 120), 0.45)
    r = np.random.default_rng(19142)                             # la paleta: el raspado del mortero, el ladrillo que se asienta y dos toques con el mango
    lp = np.zeros(int(SR * 1.3))
    tt = _t(0.35)
    raspa = _filtro(r.standard_normal(len(tt)), 900, 4200) * np.sin(np.pi * tt / 0.35) ** 0.7
    _poner(lp, raspa, 0.0, 0.5)
    tt = _t(0.12)
    _poner(lp, _filtro(r.standard_normal(len(tt)), 100, 1500) * np.exp(-tt / 0.03), 0.42, 0.8)      # el ladrillo sobre el mortero, blando
    for k, t0 in enumerate((0.75, 0.95)):
        tt = _t(0.2)
        toque = np.sin(PI2 * (820 - 60 * k) * tt) * np.exp(-tt / 0.03) + 0.4 * _filtro(r.standard_normal(len(tt)), 1500, 6000) * np.exp(-tt / 0.006)
        _poner(lp, toque, t0, 0.55)
    S["ladrillo_paleta"] = _norm(_bordes(lp, 6), 0.55)
    r = np.random.default_rng(19143)                             # la hormigonera: el motor que zumba y el tambor que gira con la grava dentro
    d = 2.6
    t = _t(d)
    motor = sum(np.sin(PI2 * 52 * h * t) / h for h in range(1, 6)) * 0.3
    giro = 0.5 + 0.5 * np.sin(PI2 * 0.9 * t)
    piedras = _filtro(r.standard_normal(len(t)), 800, 5000) * (r.random(len(t)) < 0.02 + 0.05 * giro) * 2.0
    rumor = _filtro(r.standard_normal(len(t)), 80, 600) * (0.5 + 0.5 * giro)
    S["hormigonera"] = _norm(_bordes(motor + 0.6 * rumor + 0.4 * _filtro(piedras, 600, 6000), 60), 0.55)
    r = np.random.default_rng(19144)                             # el camión que descarga: tres pitidos de marcha atrás, el silbido hidráulico y dos golpes de palé
    cd = np.zeros(int(SR * 2.8))
    for k in range(3):
        _poner(cd, _seno(1050, 0.22) * _decae(0.22, 0.5, 0.01), 0.05 + 0.45 * k, 0.4)
    th = _t(0.7)
    _poner(cd, _filtro(r.standard_normal(len(th)), 2500, 8000) * np.sin(np.pi * th / 0.7), 1.45, 0.35)
    for t0 in (2.05, 2.4):
        tg = _t(0.3)
        pale = _filtro(r.standard_normal(len(tg)), 60, 1200) * np.exp(-tg / 0.05) + 0.6 * np.sin(PI2 * 85 * tg) * np.exp(-tg / 0.08)
        _poner(cd, pale, t0, 0.9)
    S["camion_descarga"] = _norm(_bordes(cd, 6), 0.6)


def _sonidos_portatil(S):
    """El ordenador portátil (1.8.4, portatil.py): la tapa que se abre y se cierra, el teclado, el arranque, el aviso de
    batería baja y la batería externa que se conecta. Cada uno con su semilla (18600 a 18605), para no cambiar ningún otro."""
    r = np.random.default_rng(18600)                             # abrir: la bisagra que roza al levantar la tapa y un clic suave al quedar abierta
    ab = np.zeros(int(SR * 0.7))
    tt = _t(0.35)
    roce = _filtro(r.standard_normal(len(tt)), 900, 5000) * np.sin(np.pi * tt / 0.35) * (0.6 + 0.4 * np.sin(PI2 * 7 * tt))
    _poner(ab, roce, 0.0, 0.35)
    tc = _t(0.03)
    _poner(ab, _filtro(r.standard_normal(len(tc)), 1500, 7000) * np.exp(-tc / 0.006), 0.36, 0.6)
    S["portatil_abrir"] = _norm(_bordes(ab, 4), 0.45)
    r = np.random.default_rng(18601)                             # cerrar: la tapa que baja y un golpe blando con el clic del imán
    ce = np.zeros(int(SR * 0.6))
    tt = _t(0.22)
    _poner(ce, _filtro(r.standard_normal(len(tt)), 700, 4000) * np.sin(np.pi * tt / 0.22), 0.0, 0.25)
    tg = _t(0.12)
    _poner(ce, (_filtro(r.standard_normal(len(tg)), 80, 900) * 0.8 + 0.4 * _seno(110, 0.12)) * np.exp(-tg / 0.03), 0.22, 0.8)
    tc = _t(0.02)
    _poner(ce, _filtro(r.standard_normal(len(tc)), 2500, 8000) * np.exp(-tc / 0.004), 0.24, 0.4)
    S["portatil_cerrar"] = _norm(_bordes(ce, 4), 0.45)
    r = np.random.default_rng(18602)                             # teclear: cuatro o cinco pulsaciones planas de un teclado de portátil, a ritmo irregular
    te = np.zeros(int(SR * 0.5))
    t0 = 0.0
    for k in range(5):
        tk = _t(0.025)
        tecla = _filtro(r.standard_normal(len(tk)), 1800, 7500) * np.exp(-tk / 0.005) + 0.25 * _seno(420 + 60 * k, 0.025) * np.exp(-tk / 0.004)
        _poner(te, tecla, t0, 0.5 + 0.2 * r.random())
        t0 += 0.06 + 0.05 * r.random()
    S["portatil_teclear"] = _norm(_bordes(te, 3), 0.35)
    r = np.random.default_rng(18603)                             # arranque: tras un momento, el ventilador que se pone en marcha y un acorde corto de bienvenida
    ar = np.zeros(int(SR * 2.0))
    tv = _t(1.2)
    vent = _filtro(r.standard_normal(len(tv)), 300, 2500) * np.minimum(1.0, tv / 0.6) * np.exp(-np.maximum(0, tv - 0.8) / 0.3)
    _poner(ar, vent, 0.35, 0.12)
    for k, f in enumerate((392.0, 523.0, 659.0, 784.0)):
        _poner(ar, _nota(f, 0.9, 0.35, arm=(1, 0.3, 0.1)), 0.6 + 0.06 * k, 0.28)
    S["portatil_arranque"] = _norm(_bordes(ar, 10), 0.45)
    r = np.random.default_rng(18604)                             # batería baja: dos pitidos cortos que bajan
    ba = np.zeros(int(SR * 0.55))
    for k, f in enumerate((880.0, 660.0)):
        _poner(ba, (_seno(f, 0.12) + 0.15 * _cuadrada(f, 0.12)) * _decae(0.12, 0.06, 0.004), 0.02 + 0.2 * k, 0.5)
    tt = _t(0.05)
    _poner(ba, _filtro(r.standard_normal(len(tt)), 3000, 8000) * np.exp(-tt / 0.01), 0.45, 0.05)
    S["portatil_bateria"] = _norm(_bordes(ba, 4), 0.45)
    r = np.random.default_rng(18605)                             # cargar: el clic del conector y un tono que sube, como al enchufarlo
    ca = np.zeros(int(SR * 0.7))
    tc = _t(0.03)
    _poner(ca, _filtro(r.standard_normal(len(tc)), 1200, 6000) * np.exp(-tc / 0.006), 0.0, 0.6)
    _poner(ca, _barrido(520, 1040, 0.4) * _decae(0.4, 0.2, 0.01), 0.08, 0.35)
    S["portatil_cargar"] = _norm(_bordes(ca, 6), 0.45)


def _sonidos_golpes_oficios(S):
    """Golpes, oficios y encargos (1.8.3, golpes_oficios.py y sus módulos): el móvil que graba, lo que se oye en un
    reconocimiento (la cámara que gira, la puerta de servicio, el cuadro de la luz, el perro de guardia), la sospecha de
    quien te cala con un uniforme, el duelo a navaja, la cinta que se rebobina, los sitios abandonados, la caída sobre el
    capó, la salida de una carrera ilegal, la abuela despistada y la moneda de los rituales. Todo sintetizado aquí. Cada
    uno con su semilla (10500 a 10521), para no cambiar ningún otro."""
    def tono(f, d, arm=4, caida=None):
        t = _t(d)
        x = sum(np.sin(PI2 * f * k * t) / k ** 1.5 for k in range(1, arm + 1))
        env = np.minimum(1.0, t / 0.005) * (np.exp(-t / caida) if caida else np.minimum(1.0, (d - t) / 0.03))
        return x * env

    r = np.random.default_rng(10500)                             # empezar a grabar con el móvil: dos pitidos cortos que suben y un clic
    gr = np.zeros(int(SR * 0.5))
    _poner(gr, tono(1320.0, 0.07, 2), 0.0, 0.5)
    _poner(gr, tono(1760.0, 0.09, 2), 0.1, 0.5)
    _poner(gr, _filtro(r.standard_normal(int(SR * 0.01)), 2000, 8000) * _decae(0.01, 0.002), 0.25, 0.4)
    S["go_grabar"] = _norm(_bordes(gr, 4), 0.5)
    r = np.random.default_rng(10501)                             # algo queda grabado: un clic de obturador y una nota limpia
    gd = np.zeros(int(SR * 0.6))
    _poner(gd, _filtro(r.standard_normal(int(SR * 0.03)), 1200, 7000) * _decae(0.03, 0.006), 0.0, 0.7)
    _poner(gd, tono(1047.0, 0.35, 3, 0.12), 0.06, 0.45)
    S["go_grabado"] = _norm(_bordes(gd, 4), 0.55)
    r = np.random.default_rng(10502)                             # la cámara de seguridad: el zumbido del motor que gira, se para, y vuelve (suena en bucle)
    ca = np.zeros(int(SR * 3.6))
    for t0 in (0.1, 1.9):
        d = 0.9
        t = _t(d)
        f0 = 180 + 60 * np.sin(np.pi * t / d)
        zum = np.sign(np.sin(PI2 * np.cumsum(f0) / SR)) * 0.4 + _filtro(r.standard_normal(len(t)), 1500, 5000) * 0.15
        _poner(ca, _filtro(zum, 150, 3000) * np.sin(np.pi * t / d) ** 0.5, t0, 0.5)
        _poner(ca, _filtro(r.standard_normal(int(SR * 0.008)), 2000, 7000) * _decae(0.008, 0.002), t0 + d, 0.6)
    S["go_camara"] = _norm(_bordes(ca, 8), 0.45)
    r = np.random.default_rng(10503)                             # la puerta de servicio: un chirrido metálico de bisagra y el golpe de la chapa (suena en bucle)
    pu = np.zeros(int(SR * 4.0))
    d = 0.8
    t = _t(d)
    f0 = 620 + 240 * np.sin(PI2 * 0.9 * t) + 40 * r.standard_normal(len(t)).cumsum() / np.sqrt(len(t))
    chi = np.sin(PI2 * np.cumsum(f0) / SR) * (0.6 + 0.4 * np.sin(PI2 * 17 * t))
    _poner(pu, _filtro(chi + 0.2 * r.standard_normal(len(t)), 400, 4000) * np.sin(np.pi * t / d), 0.1, 0.5)
    tg = _t(0.5)
    golpe = _filtro(r.standard_normal(len(tg)), 80, 900) * np.exp(-tg / 0.08) + 0.5 * np.sin(PI2 * 210 * tg) * np.exp(-tg / 0.2)
    _poner(pu, golpe, 1.0, 0.9)
    S["go_puerta_servicio"] = _norm(_bordes(pu, 8), 0.5)
    r = np.random.default_rng(10504)                             # el cuadro de la luz: un zumbido eléctrico de cincuenta hercios con chasquidos (suena en bucle)
    d = 3.0
    t = _t(d)
    cu = sum(np.sin(PI2 * 50 * k * t) / k for k in (1, 2, 3, 6)) * 0.4 + _filtro(r.standard_normal(len(t)), 3000, 9000) * 0.05
    for t0 in r.uniform(0.2, 2.7, 4):
        _poner(cu, _filtro(r.standard_normal(int(SR * 0.01)), 2000, 9000) * _decae(0.01, 0.002), float(t0), 0.6)
    S["go_cuadro"] = _norm(_bordes(cu, 30), 0.35)
    r = np.random.default_rng(10505)                             # el perro de guardia: un gruñido grave y dos ladridos fuertes, de perro grande (suena en bucle)
    pg = np.zeros(int(SR * 4.4))
    tg = _t(0.9)
    gru = _filtro(r.standard_normal(len(tg)), 80, 400) * (0.5 + 0.5 * np.sin(PI2 * 28 * tg))
    _poner(pg, gru * np.sin(np.pi * tg / 0.9), 0.05, 0.6)
    for t0 in (1.1, 1.45):
        d = 0.2
        t = _t(d)
        f0 = 240 - 80 * t / d
        voz = sum(np.sin(k * PI2 * np.cumsum(f0) / SR) / k for k in range(1, 12)) * 0.6 + r.standard_normal(len(t)) * 0.5
        _poner(pg, np.tanh(_filtro(voz, 250, 1400) * 2.5) * np.exp(-t / 0.08) * np.minimum(1.0, t / 0.006), t0, 1.0)
    S["go_perro_guardia"] = _norm(_bordes(pg, 8), 0.55)
    r = np.random.default_rng(10506)                             # la sospecha: un «hmm» grave y dudoso; sube de tono al reproducirse más agudo
    d = 0.7
    t = _t(d)
    f0 = 140 + 25 * np.sin(np.pi * t / d)
    hm = sum(np.sin(k * PI2 * np.cumsum(f0) / SR) / k ** 1.2 for k in range(1, 10))
    S["go_sospecha"] = _norm(_bordes(_filtro(hm, 100, 1500) * np.sin(np.pi * t / d) ** 0.7 + 0.02 * r.standard_normal(len(t)), 8), 0.5)
    r = np.random.default_rng(10507)                             # te descubren: un silbato y un «¡eh!» seco
    de = np.zeros(int(SR * 1.0))
    t = _t(0.5)
    sil = np.sin(PI2 * (2900 + 120 * np.sign(np.sin(PI2 * 22 * t))) * t) + 0.3 * _filtro(r.standard_normal(len(t)), 2500, 5000)
    _poner(de, sil * np.minimum(1.0, t / 0.01) * np.minimum(1.0, (0.5 - t) / 0.05), 0.0, 0.5)
    t = _t(0.25)
    eh = sum(np.sin(k * PI2 * (220 + 60 * t / 0.25) * t) / k for k in range(1, 8))
    _poner(de, _filtro(eh, 300, 2500) * np.sin(np.pi * t / 0.25), 0.6, 0.8)
    S["go_descubierto"] = _norm(_bordes(de, 6), 0.6)
    r = np.random.default_rng(10508)                             # ponerte un uniforme: el roce de la tela, una cremallera y un toque en la gorra
    un = np.zeros(int(SR * 1.2))
    ts = _t(0.4)
    _poner(un, _filtro(r.standard_normal(len(ts)), 500, 4000) * np.sin(np.pi * ts / 0.4) ** 2, 0.0, 0.5)
    for k in range(14):
        _poner(un, _filtro(r.standard_normal(int(SR * 0.006)), 2500, 9000) * _decae(0.006, 0.0015), 0.45 + k * 0.022, 0.5)
    _poner(un, _filtro(r.standard_normal(int(SR * 0.04)), 200, 1500) * _decae(0.04, 0.01), 0.95, 0.6)
    S["go_uniforme"] = _norm(_bordes(un, 4), 0.5)
    r = np.random.default_rng(10509)                             # el roce del acero que viene: un silbido metálico que se acerca
    d = 0.45
    t = _t(d)
    ac = _filtro(r.standard_normal(len(t)), 3000, 9000) * (t / d) ** 1.5 + 0.25 * np.sin(PI2 * (3200 + 1800 * t / d) * t) * (t / d)
    S["go_acero"] = _norm(_bordes(ac, 4), 0.55)
    r = np.random.default_rng(10510)                             # paras: el choque de dos hojas, un «cling» brillante
    d = 0.6
    t = _t(d)
    pa = sum(np.sin(PI2 * f * t) * np.exp(-t / dec) for f, dec in ((2310.0, 0.25), (3420.0, 0.18), (5130.0, 0.1), (7020.0, 0.06)))
    pa += _filtro(r.standard_normal(len(t)), 2000, 9000) * np.exp(-t / 0.01)
    S["go_parada"] = _norm(_bordes(pa, 4), 0.55)
    r = np.random.default_rng(10511)                             # el tajo: un corte rápido en la tela y algo que se rasga
    d = 0.35
    t = _t(d)
    ta = _filtro(r.standard_normal(len(t)), 1200, 7000) * np.exp(-t / 0.08) * np.minimum(1.0, t / 0.003)
    ta += 0.4 * _filtro(r.standard_normal(len(t)), 300, 1500) * np.exp(-t / 0.15)
    S["go_tajo"] = _norm(_bordes(ta, 4), 0.6)
    r = np.random.default_rng(10512)                             # el hueco: un respiro corto del rival y un tic de aviso, por el lado por donde atacar
    hu = np.zeros(int(SR * 0.45))
    t = _t(0.25)
    _poner(hu, _filtro(r.standard_normal(len(t)), 400, 2500) * np.sin(np.pi * t / 0.25) ** 2, 0.0, 0.4)
    _poner(hu, tono(880.0, 0.06, 2), 0.28, 0.5)
    S["go_hueco"] = _norm(_bordes(hu, 4), 0.5)
    r = np.random.default_rng(10513)                             # rebobinar la cinta: un chirrido que sube muy deprisa
    d = 0.4
    t = _t(d)
    f0 = 400 + 3000 * (t / d) ** 2
    rb = np.sin(PI2 * np.cumsum(f0) / SR) * 0.4 + _filtro(r.standard_normal(len(t)), 1500, 6000) * 0.4
    S["go_rebobinar"] = _norm(_bordes(rb * np.minimum(1.0, (d - t) / 0.03), 4), 0.4)
    r = np.random.default_rng(10514)                             # una pista: tres notas que suben, como un «¡eso es!»
    pi = np.zeros(int(SR * 0.7))
    for k, f in enumerate((784.0, 988.0, 1319.0)):
        _poner(pi, tono(f, 0.22, 3, 0.09), k * 0.09, 0.45)
    S["go_pista"] = _norm(_bordes(pi, 4), 0.5)
    r = np.random.default_rng(10515)                             # escombros: cascotes y una chapa suelta que el viento mueve (suena en bucle)
    es = np.zeros(int(SR * 3.0))
    for t0 in r.uniform(0.0, 0.8, 6):
        env = _decae(float(r.uniform(0.03, 0.09)), 0.02)
        _poner(es, _filtro(r.standard_normal(len(env)), 200, 3000) * env, float(t0), float(r.uniform(0.3, 0.8)))
    t = _t(0.7)
    chapa = sum(np.sin(PI2 * f * t) * np.exp(-t / 0.25) for f in (310.0, 467.0, 733.0)) * 0.4
    _poner(es, chapa, 1.6, 0.5)
    S["go_escombro"] = _norm(_bordes(es, 8), 0.45)
    r = np.random.default_rng(10516)                             # obras: martillazos a ritmo y el zumbido de una radial de fondo (suena en bucle)
    ob = np.zeros(int(SR * 3.2))
    for k in range(6):
        t = _t(0.15)
        _poner(ob, (_filtro(r.standard_normal(len(t)), 400, 4000) + 0.6 * np.sin(PI2 * 1700 * t)) * np.exp(-t / 0.03), 0.1 + k * 0.32, 0.6)
    t = _t(1.1)
    rad = (np.sin(PI2 * 2400 * t) * 0.3 + _filtro(r.standard_normal(len(t)), 2000, 7000) * 0.6) * np.sin(np.pi * t / 1.1) ** 0.5
    _poner(ob, rad, 2.0, 0.25)
    S["go_obras"] = _norm(_bordes(ob, 8), 0.45)
    r = np.random.default_rng(10517)                             # un sitio abandonado: viento que silba entre ruinas y una chapa que golpea (suena en bucle)
    d = 4.0
    t = _t(d)
    vi = _filtro(r.standard_normal(len(t)), 300, 1200) * (0.5 + 0.5 * np.sin(PI2 * 0.35 * t)) * 0.5
    vi += 0.15 * np.sin(PI2 * (700 + 80 * np.sin(PI2 * 0.25 * t)) * t) * (0.5 + 0.5 * np.sin(PI2 * 0.35 * t + 1.0))
    for t0 in (1.3, 1.55, 3.1):
        tt = _t(0.3)
        _poner(vi, _filtro(r.standard_normal(len(tt)), 150, 1500) * np.exp(-tt / 0.05), t0, 0.5)
    S["go_abandonado"] = _norm(_bordes(vi, 40), 0.4)
    r = np.random.default_rng(10518)                             # la caída sobre el capó: frenazo, golpe hueco de chapa y un cuerpo que rueda
    cc = np.zeros(int(SR * 1.6))
    t = _t(0.5)
    _poner(cc, _filtro(r.standard_normal(len(t)), 800, 4000) * np.sin(PI2 * (900 + 300 * t) * t) * np.minimum(1.0, (0.5 - t) / 0.05), 0.0, 0.35)
    t = _t(0.6)
    golpe = _filtro(r.standard_normal(len(t)), 60, 700) * np.exp(-t / 0.06) + 0.5 * sum(np.sin(PI2 * f * t) for f in (180.0, 260.0)) * np.exp(-t / 0.15)
    _poner(cc, golpe, 0.45, 1.0)
    for k in range(4):
        tt = _t(0.12)
        _poner(cc, _filtro(r.standard_normal(len(tt)), 100, 1200) * np.exp(-tt / 0.04), 0.8 + k * 0.17, 0.5 - 0.08 * k)
    S["go_caida_capo"] = _norm(_bordes(cc, 6), 0.65)
    r = np.random.default_rng(10519)                             # la salida de una carrera ilegal: motores que suben de vueltas y un grito de la gente
    sa = np.zeros(int(SR * 2.2))
    t = _t(1.8)
    for f_a, pan in ((70.0, 1.0), (85.0, 0.8)):
        f0 = f_a + 90 * (t / 1.8) ** 1.5
        mot = sum(np.sin(k * PI2 * np.cumsum(f0) / SR) / k for k in range(1, 9))
        _poner(sa, np.tanh(mot * 1.5) * np.minimum(1.0, t / 0.2) * np.minimum(1.0, (1.8 - t) / 0.2), 0.0, 0.4 * pan)
    tt = _t(0.8)
    _poner(sa, _filtro(r.standard_normal(len(tt)), 400, 3000) * np.sin(np.pi * tt / 0.8), 1.3, 0.35)
    S["go_salida_carrera"] = _norm(_bordes(sa, 6), 0.6)
    r = np.random.default_rng(10520)                             # la abuela despistada: un tarareo agudo y tembloroso, una tos y silencio (suena en bucle)
    ab = np.zeros(int(SR * 4.5))
    t0 = 0.05
    for f in (440.0, 494.0, 523.0, 494.0, 440.0):
        d = 0.32
        t = _t(d)
        f0 = f + 8 * np.sin(PI2 * 6 * t)
        voz = sum(np.sin(k * PI2 * np.cumsum(f0) / SR) / k ** 1.4 for k in range(1, 8))
        _poner(ab, _filtro(voz, 300, 2600) * np.sin(np.pi * t / d) ** 0.8, t0, 0.5)
        t0 += 0.3
    tt = _t(0.18)
    _poner(ab, _filtro(r.standard_normal(len(tt)), 300, 2500) * np.exp(-tt / 0.05), 2.0, 0.4)
    S["go_abuela"] = _norm(_bordes(ab, 8), 0.45)
    r = np.random.default_rng(10521)                             # la moneda de los rituales: una moneda que gira sobre la mesa y cae
    mo = np.zeros(int(SR * 1.0))
    t = _t(0.9)
    tic = np.zeros(len(t))
    paso, x = 0.09, 0.0
    while x < 0.75:
        i = int(x * SR)
        n = min(len(t) - i, int(SR * 0.01))
        tic[i:i + n] += np.sin(PI2 * 4200 * t[:n]) * np.exp(-t[:n] / 0.004)
        x += paso
        paso *= 0.8
        if paso < 0.008:
            break
    _poner(mo, tic + 0.1 * _filtro(r.standard_normal(len(t)), 3000, 9000) * np.exp(-t / 0.3), 0.0, 0.6)
    S["go_moneda"] = _norm(_bordes(mo, 4), 0.5)


def _sonidos_mundo_cuenta(S):
    """El mundo cuenta lo que pasa, y el tiempo y el calendario (1.8.3; narrador.py, periodico.py, cronica.py, clima.py y
    fiestas.py): los buenos días del narrador, el respiro de la calma, el periódico, la tertulia de la radio, los tiempos
    (niebla con su sirena, levante, calor, temporal con su ola y gota fría con el coche que se cala), las fiestas (hogueras,
    barcos, charanga, campanadas de Nochevieja, feria, verbena y cohetes), el carterista y la pluma de la crónica. Todo
    sintetizado aquí, cada uno con su semilla (10200 a 10221), para no cambiar ningún otro. Los fondos van en bucle."""

    def gente(r, d, nivel=1.0):
        """Un gentío lejano: murmullo de voces sin palabras que sube y baja."""
        n = int(SR * d)
        m = _filtro(r.standard_normal(n), 250, 1600)
        t = np.arange(n) / SR
        am = 0.6 + 0.25 * np.sin(PI2 * 0.37 * t + r.uniform(0, 6)) + 0.15 * np.sin(PI2 * 1.3 * t + r.uniform(0, 6))
        return m * am * nivel

    def golpe(r, d, f, tau):
        """Un golpe grave de tambor."""
        t = _t(d)
        fq = f * (1 + 0.6 * np.exp(-t / 0.02))
        return np.sin(PI2 * np.cumsum(fq) / SR) * np.exp(-t / tau) + 0.2 * _filtro(r.standard_normal(len(t)), 100, 2000) * np.exp(-t / 0.01)

    def campana(f, d, tau=1.6):
        x = sum(a * _seno(f * k, d) for k, a in ((1.0, 1.0), (2.0, 0.6), (2.76, 0.4), (5.4, 0.25), (8.9, 0.12)))
        return x * _decae(d, tau, 0.002)

    # 10200: los buenos días del narrador, tres notas suaves que suben, como una sintonía de madrugada
    r = np.random.default_rng(10200)
    bd = np.zeros(int(SR * 1.6))
    for k, f in enumerate((523.25, 659.25, 783.99)):
        _poner(bd, _nota(f, 0.9, 0.35, (1, 0.25, 0.08)), 0.02 + 0.22 * k, 0.6)
    bd += 0.003 * r.standard_normal(len(bd))
    S["narrador_buenos_dias"] = _norm(_bordes(bd, 10), 0.5)

    # 10201: el respiro de la calma, un aire que se suelta y un acorde mayor que se abre despacio
    r = np.random.default_rng(10201)
    d = 2.2
    t = _t(d)
    aire = _filtro(r.standard_normal(len(t)), 300, 1800) * np.sin(np.pi * np.minimum(1.0, t / 1.2)) ** 2 * np.exp(-np.maximum(0, t - 1.2) / 0.4)
    acorde = sum(_seno(f, d) for f in (261.63, 329.63, 392.0)) * np.minimum(1.0, t / 0.8) * np.exp(-np.maximum(0, t - 0.9) / 0.6)
    S["calma_respiro"] = _norm(_bordes(0.5 * aire + 0.35 * acorde, 20), 0.45)

    # 10202: el periódico, el golpe sordo de la rotativa y el papel que se abre
    r = np.random.default_rng(10202)
    pe = np.zeros(int(SR * 1.3))
    for k in range(3):
        _poner(pe, golpe(r, 0.18, 70, 0.05), 0.02 + 0.14 * k, 0.5)
    tp = _t(0.6)
    papel = _filtro(r.standard_normal(len(tp)), 1500, 7000) * (0.5 + 0.5 * np.abs(np.sin(PI2 * 9 * tp))) * np.sin(np.pi * tp / 0.6)
    _poner(pe, papel, 0.55, 0.8)
    S["periodico_diario"] = _norm(_bordes(pe, 6), 0.55)

    # 10203: la sintonía de la tertulia, cuatro notas de metal, como sonando por la radio
    r = np.random.default_rng(10203)
    st = np.zeros(int(SR * 2.0))
    for k, (f, dur) in enumerate(((392.0, 0.25), (523.25, 0.25), (659.25, 0.25), (587.33, 0.8))):
        x = _sierra(f, dur) * np.minimum(1.0, _t(dur) / 0.02) * np.exp(-_t(dur) / (dur * 0.9))
        _poner(st, x, 0.05 + 0.26 * k, 0.6)
    st = _filtro(st + 0.01 * r.standard_normal(len(st)), 300, 3400)
    S["tertulia_sintonia"] = _norm(_bordes(st, 8), 0.5)

    # 10204: una llamada a la tertulia, el timbre del teléfono doble oído por la radio
    r = np.random.default_rng(10204)
    ll = np.zeros(int(SR * 1.5))
    for t0 in (0.02, 0.5):
        dur = 0.35
        tt = _t(dur)
        x = (_seno(440, dur) + _seno(480, dur)) * (0.5 + 0.5 * np.sign(np.sin(PI2 * 20 * tt)))
        _poner(ll, x * np.minimum(1.0, tt / 0.01) * np.minimum(1.0, (dur - tt) / 0.02), t0, 0.5)
    ll = _filtro(ll + 0.02 * r.standard_normal(len(ll)), 350, 3200)
    S["tertulia_llamada"] = _norm(_bordes(ll, 6), 0.45)

    # 10205: la niebla, un aire quieto y apagado, con gotas que caen de los aleros (en bucle)
    r = np.random.default_rng(10205)
    d = 8.0
    t = _t(d)
    ni = _filtro(r.standard_normal(len(t)), 80, 500) * (0.7 + 0.3 * np.sin(PI2 * 0.125 * t))
    for _ in range(9):
        gt = _t(0.08)
        _poner(ni, np.sin(PI2 * r.uniform(900, 1400) * gt) * np.exp(-gt / 0.015), r.uniform(0.2, 7.6), 0.25)
    S["tiempo_niebla"] = _norm(_bucle(ni, 300), 0.4)

    # 10206: la sirena del ferry en la niebla, un bramido grave y largo que se apaga
    r = np.random.default_rng(10206)
    d = 3.0
    t = _t(d)
    fq = 138 + 3 * np.sin(PI2 * 4 * t)
    fase = PI2 * np.cumsum(fq) / SR
    si = sum(a * np.sin(k * fase) for k, a in ((1, 1.0), (2, 0.7), (3, 0.5), (4, 0.3), (5, 0.15)))
    si = _filtro(si, 60, 1200) * np.minimum(1.0, t / 0.35) * np.minimum(1.0, (d - t) / 0.8)
    S["niebla_sirena"] = _norm(_bordes(si + 0.01 * r.standard_normal(len(t)), 20), 0.6)

    # 10207: el levante, ráfagas de viento que silban entre los edificios (en bucle)
    r = np.random.default_rng(10207)
    d = 8.0
    t = _t(d)
    racha = 0.45 + 0.35 * np.sin(PI2 * 0.25 * t) + 0.2 * np.sin(PI2 * 0.61 * t + 1.0)
    le = _filtro(r.standard_normal(len(t)), 200, 2500) * racha
    silbo = np.sin(PI2 * np.cumsum(780 + 160 * np.sin(PI2 * 0.25 * t)) / SR) * np.maximum(0.0, racha - 0.55) * 0.5
    S["tiempo_levante"] = _norm(_bucle(le + silbo, 300), 0.45)

    # 10208: el calor, las chicharras que chirrían a ratos (en bucle)
    r = np.random.default_rng(10208)
    d = 6.0
    t = _t(d)
    ch = np.zeros(len(t))
    for k, (f0, vel) in enumerate(((5200, 38), (6100, 44))):
        ciclo = (np.sin(PI2 * (0.33 + 0.07 * k) * t + k) > -0.2).astype(float)
        ciclo = _filtro(ciclo, None, 3)
        chirr = _filtro(r.standard_normal(len(t)), f0 - 900, f0 + 900) * (0.5 + 0.5 * np.sign(np.sin(PI2 * vel * t)))
        ch += chirr * ciclo
    S["tiempo_calor"] = _norm(_bucle(ch, 300), 0.3)

    # 10209: el temporal en la costa, olas que rompen contra el espigón cada pocos segundos, con su retumbo (en bucle)
    r = np.random.default_rng(10209)
    d = 8.1
    te = _filtro(r.standard_normal(int(SR * d)), 40, 300) * 0.5
    for t0 in (0.2, 2.9, 5.6):
        dur = 2.4
        tt = _t(dur)
        ola = _filtro(r.standard_normal(len(tt)), 150, 5000) * np.minimum(1.0, tt / 0.25) ** 2 * np.exp(-np.maximum(0, tt - 0.3) / 0.6)
        _poner(te, ola, t0, 1.0)
        _poner(te, golpe(r, 0.6, 45, 0.25), t0 + 0.25, 0.8)
    S["tiempo_temporal"] = _norm(_bucle(te, 300), 0.5)

    # 10210: una ola que golpea el barco, un golpe hueco y el agua que cae sobre la cubierta
    r = np.random.default_rng(10210)
    d = 1.8
    t = _t(d)
    ga = golpe(r, d, 55, 0.3) + 0.7 * _filtro(r.standard_normal(len(t)), 400, 6000) * np.minimum(1.0, t / 0.05) * np.exp(-t / 0.5)
    S["temporal_ola"] = _norm(_bordes(ga, 8), 0.75)

    # 10211: la gota fría, la tromba de agua y las calles que corren como ríos, con borbotones (en bucle)
    r = np.random.default_rng(10211)
    d = 7.0
    t = _t(d)
    gf = 0.7 * _filtro(r.standard_normal(len(t)), 800, 9000) + 0.6 * _filtro(r.standard_normal(len(t)), 60, 400) * (0.8 + 0.2 * np.sin(PI2 * 0.4 * t))
    for _ in range(40):
        dur = r.uniform(0.04, 0.09)
        bt = _t(dur)
        burbuja = np.sin(PI2 * np.cumsum(r.uniform(300, 700) * (1 + 1.5 * bt / dur)) / SR) * np.sin(np.pi * bt / dur)
        _poner(gf, burbuja, r.uniform(0.1, d - 0.2), 0.35)
    S["tiempo_gota_fria"] = _norm(_bucle(gf, 300), 0.5)

    # 10212: el coche que se cala con el agua, el motor que tose cada vez más despacio y se para con un chapoteo
    r = np.random.default_rng(10212)
    ca = np.zeros(int(SR * 1.6))
    t0, paso = 0.0, 0.07
    for k in range(9):
        tos = _filtro(r.standard_normal(int(SR * 0.06)), 60, 900) * _decae(0.06, 0.02)
        _poner(ca, tos, t0, 1.0 - k * 0.08)
        t0 += paso
        paso *= 1.25
    tc = _t(0.5)
    _poner(ca, _filtro(r.standard_normal(len(tc)), 500, 5000) * np.exp(-tc / 0.15), 1.05, 0.5)
    S["coche_calado"] = _norm(_bordes(ca, 6), 0.6)

    # 10213: las hogueras de San Juan, el fuego que crepita y la gente alrededor (en bucle)
    r = np.random.default_rng(10213)
    d = 8.0
    t = _t(d)
    ho = 0.4 * _filtro(r.standard_normal(len(t)), 80, 600) * (0.8 + 0.2 * np.sin(PI2 * 0.7 * t)) + 0.35 * gente(r, d)
    for _ in range(120):
        _poner(ho, _filtro(r.standard_normal(int(SR * 0.006)), 1500, 8000), r.uniform(0, d - 0.01), r.uniform(0.2, 0.9))
    S["fiesta_hogueras"] = _norm(_bucle(ho, 300), 0.55)

    # 10214: la procesión de barcos de la Virgen del Carmen, sirenas de barco de varios tonos sobre el agua (en bucle)
    r = np.random.default_rng(10214)
    d = 8.0
    ba = 0.25 * _filtro(r.standard_normal(int(SR * d)), 100, 800)
    for t0, f, dur in ((0.3, 180, 1.8), (2.2, 240, 1.4), (4.0, 150, 2.2), (6.1, 300, 1.2)):
        tt = _t(dur)
        x = sum(a * _seno(f * k, dur) for k, a in ((1, 1.0), (2, 0.5), (3, 0.3)))
        _poner(ba, x * np.minimum(1.0, tt / 0.2) * np.minimum(1.0, (dur - tt) / 0.3), t0, 0.45)
    S["fiesta_barcos"] = _norm(_bucle(ba, 300), 0.55)

    # 10215: la charanga del Carnaval, bombo, caja y una melodía de metales, con la gente (en bucle; también los Reyes)
    r = np.random.default_rng(10215)
    d = 8.0
    cn = 0.25 * gente(r, d)
    negra = 0.5
    for k in range(16):
        _poner(cn, golpe(r, 0.25, 60, 0.08), k * negra, 0.8 if k % 2 == 0 else 0.0)
        if k % 2 == 1:
            _poner(cn, _filtro(r.standard_normal(int(SR * 0.12)), 1500, 6000) * _decae(0.12, 0.04), k * negra, 0.5)
    melodia = (392, 440, 494, 523, 494, 440, 392, 330, 349, 392, 440, 392, 349, 330, 294, 262)
    for k, f in enumerate(melodia):
        _poner(cn, _filtro(_sierra(f, 0.45), None, 2500) * np.minimum(1.0, _t(0.45) / 0.03) * np.exp(-_t(0.45) / 0.4), k * negra, 0.35)
    S["fiesta_carnaval"] = _norm(_bucle(cn, 200), 0.55)

    # 10216: las campanadas de Nochevieja, los cuartos y las doce campanadas, y el grito de feliz año
    r = np.random.default_rng(10216)
    nv = np.zeros(int(SR * 13.0))
    for k in range(4):
        _poner(nv, campana(880.0, 0.8, 0.5), 0.1 + 0.35 * k, 0.4)
    for k in range(12):
        _poner(nv, campana(392.0, 1.4, 1.0), 1.8 + 0.8 * k, 0.8)
    tg = _t(2.0)
    _poner(nv, gente(r, 2.0, 1.5) * np.minimum(1.0, tg / 0.1) * np.exp(-tg / 1.2) + 0.3 * _filtro(r.standard_normal(len(tg)), 2000, 7000) * np.exp(-tg / 0.6), 11.4, 1.0)
    S["fiesta_nochevieja"] = _norm(_bordes(nv, 20), 0.7)

    # 10217: la feria, un organillo de vals y la gente entre las casetas (en bucle)
    r = np.random.default_rng(10217)
    d = 7.2
    fe = 0.3 * gente(r, d)
    compas = 0.6
    acordes = ((196, 247, 294), (220, 277, 330), (147, 185, 220), (196, 247, 294))
    for k in range(12):
        ac = acordes[(k // 3) % 4]
        f = ac[0] if k % 3 == 0 else ac[1]
        dur = 0.55
        _poner(fe, _filtro(_cuadrada(f, dur) * 0.6 + _sierra(f * 2, dur) * 0.3, None, 2200) * np.minimum(1.0, _t(dur) / 0.02) * np.exp(-_t(dur) / 0.3),
               k * compas, 0.3 if k % 3 == 0 else 0.18)
    melodia = (587, 659, 587, 494, 440, 494, 587, 659, 740, 659, 587, 494)
    for k, f in enumerate(melodia):
        _poner(fe, _filtro(_cuadrada(f, 0.5), None, 3000) * np.minimum(1.0, _t(0.5) / 0.02) * np.exp(-_t(0.5) / 0.35), k * compas, 0.22)
    S["fiesta_feria"] = _norm(_bucle(fe, 200), 0.5)

    # 10218: la verbena, un acordeón de pasodoble con el bombo y la gente que baila (en bucle; fiestas mayores)
    r = np.random.default_rng(10218)
    d = 8.0
    vb = 0.3 * gente(r, d)
    for k in range(16):
        _poner(vb, golpe(r, 0.2, 70, 0.07), k * 0.5, 0.5 if k % 2 == 0 else 0.25)
    melodia = (330, 349, 392, 440, 392, 349, 330, 294, 262, 294, 330, 349, 330, 294, 262, 247)
    for k, f in enumerate(melodia):
        dur = 0.48
        x = _sierra(f, dur) + _sierra(f * 1.004, dur) + 0.5 * _sierra(f * 1.5, dur)
        _poner(vb, _filtro(x, 200, 2800) * np.minimum(1.0, _t(dur) / 0.04) * np.minimum(1.0, (dur - _t(dur)) / 0.05), k * 0.5, 0.25)
    S["fiesta_verbena"] = _norm(_bucle(vb, 200), 0.5)

    # 10219: los cohetes que anuncian la fiesta, el silbido que sube, el estallido y el chisporroteo
    r = np.random.default_rng(10219)
    co = np.zeros(int(SR * 2.6))
    sube = _filtro(_barrido(800, 2600, 0.7) * 0.5 + 0.5 * r.standard_normal(int(SR * 0.7)), 600, 5000) * np.linspace(0.3, 1.0, int(SR * 0.7))
    _poner(co, sube, 0.0, 0.4)
    _poner(co, golpe(r, 0.8, 50, 0.2) + 0.8 * _filtro(r.standard_normal(int(SR * 0.8)), 200, 6000) * _decae(0.8, 0.12), 0.75, 1.0)
    for _ in range(40):
        _poner(co, _filtro(r.standard_normal(int(SR * 0.008)), 2000, 9000), r.uniform(0.9, 2.4), r.uniform(0.1, 0.4))
    S["fiesta_cohetes"] = _norm(_bordes(co, 8), 0.7)

    # 10220: el carterista, un empujón sordo, el roce rápido de la ropa y unas monedas
    r = np.random.default_rng(10220)
    ct = np.zeros(int(SR * 0.9))
    _poner(ct, golpe(r, 0.2, 90, 0.05), 0.0, 0.7)
    tr_ = _t(0.25)
    _poner(ct, _filtro(r.standard_normal(len(tr_)), 1200, 6000) * np.sin(np.pi * tr_ / 0.25), 0.12, 0.5)
    for k in range(3):
        _poner(ct, _nota(r.uniform(2500, 3500), 0.15, 0.04, (1, 0.5, 0.3)), 0.4 + 0.07 * k, 0.25)
    S["carterista_tiron"] = _norm(_bordes(ct, 6), 0.55)

    # 10221: la pluma de la crónica, unos trazos rápidos sobre el papel
    r = np.random.default_rng(10221)
    pl = np.zeros(int(SR * 0.9))
    for k in range(5):
        dur = r.uniform(0.08, 0.14)
        tt = _t(dur)
        _poner(pl, _filtro(r.standard_normal(len(tt)), 2500, 8000) * np.sin(np.pi * tt / dur), 0.03 + 0.16 * k, 0.6)
    S["cronica_pluma"] = _norm(_bordes(pl, 6), 0.4)


def _sonidos_taller_red(S):
    """Los mecánicos entre jugadores en un servidor (1.8.1, taller_red.py): el aviso de avería que les llega a los mecánicos,
    la petición aceptada, el coche de otro jugador que llega a tu taller y tu coche listo. Cada uno con su semilla (8701 a
    8704), para no cambiar ningún otro; lo bueno sube y lo urgente se repite."""
    r = np.random.default_rng(8701)                              # el aviso de avería: la emisora de la grúa, dos tonos que se repiten tres veces
    av = np.zeros(int(SR * 1.5))
    for k in range(3):
        for j, f in enumerate((988.0, 1319.0)):
            tv = _t(0.11)
            tono = (_seno(f, 0.11) + 0.25 * _seno(f * 2, 0.11)) * np.minimum(1.0, np.minimum(tv / 0.006, (0.11 - tv) / 0.012))
            _poner(av, tono, k * 0.42 + j * 0.13, 0.9)
    _poner(av, 0.08 * _filtro(r.standard_normal(len(av)), 400, 3500) * np.exp(-_t(1.5) / 0.9), 0.0)          # el soplido de la radio
    _poner(av, _metal(2300.0, 0.25, 0.05, r) * 0.25, 1.28, 0.6)                                                # y una llave que choca
    S["taller_aviso"] = _norm(_filtro(av, 250, 7000), 0.6)
    r = np.random.default_rng(8702)                              # aceptado: tres notas que suben, claras
    ac = np.zeros(int(SR * 0.9))
    for k, f in enumerate((523.3, 659.3, 784.0)):
        _poner(ac, _nota(f, 0.45, 0.16, (1, 0.35, 0.12)), k * 0.11, 0.8 + 0.1 * k)
    ac += 0.002 * r.standard_normal(len(ac))
    S["taller_aceptado"] = _norm(ac, 0.5)
    r = np.random.default_rng(8703)                              # llega el coche de otro jugador: el motor al ralentí y dos toques de claxon
    d = 1.6
    cl = _filtro(_motor_taller(d, r, rpm=780.0), 30, 900) * 0.35
    for t0, dur in ((0.35, 0.16), (0.62, 0.3)):
        tv = _t(dur)
        bocina = (_cuadrada(415.0, dur) + 0.8 * _cuadrada(523.0, dur)) * np.minimum(1.0, np.minimum(tv / 0.01, (dur - tv) / 0.02))
        _poner(cl, _filtro(bocina, 300, 2600) * 0.5, t0)
    S["taller_cliente"] = _norm(cl * np.minimum(1.0, (d - _t(d)) / 0.25), 0.6)
    r = np.random.default_rng(8704)                              # tu coche, listo: las llaves que tintinean y un ding que sube
    li = np.zeros(int(SR * 1.6))
    for k in range(9):
        _poner(li, _metal(r.uniform(2800, 4600), 0.12, 0.03, r) * r.uniform(0.3, 0.7), 0.04 + k * 0.06 + r.uniform(0, 0.02))
    for k, f in enumerate((659.3, 987.8)):
        _poner(li, _nota(f, 0.8, 0.3, (1, 0.5, 0.2)), 0.72 + k * 0.16, 0.7)
    S["taller_listo"] = _norm(li, 0.55)
    for n in ("taller_aviso", "taller_aceptado", "taller_cliente", "taller_listo"):
        S[n] = _bordes(S[n], 20)                     # sin chasquido al empezar ni al acabar


def _sonidos_limpieza(S):
    """El agua limpia (issue 67, 1.8.1): la bolsa de basura, el contenedor, el aviso de una pieza que flota, sacarla del
    agua, subir chatarra del fondo, alguien que tira basura y el agua que mejora. Cada uno con su propia semilla, para no
    cambiar ningún otro, y sin parecerse a las señales de orientación (la baliza, el sonar, el cruce)."""
    r = np.random.default_rng(6701)                              # la bolsa de basura: el plástico que cruje al meter algo y un golpe blando
    bo = np.zeros(int(SR * 0.6))
    t0 = 0.0
    while t0 < 0.42:
        _poner(bo, _filtro(r.standard_normal(int(SR * 0.012)), 2500, 9000) * _decae(0.012, 0.003, 0.0005), t0, r.uniform(0.3, 1.0))
        t0 += r.uniform(0.006, 0.03)
    _poner(bo, _filtro(r.standard_normal(int(SR * 0.4)), 1500, 6000) * np.sin(np.pi * _t(0.4) / 0.4) ** 2, 0.02, 0.15)
    _poner(bo, _filtro(r.standard_normal(int(SR * 0.12)), 60, 400) * _decae(0.12, 0.03), 0.44, 0.8)
    S["basura_bolsa"] = _norm(bo, 0.45)
    r = np.random.default_rng(6702)                              # el contenedor: la tapa que se levanta, la basura que cae dentro y la tapa que se cierra
    co = np.zeros(int(SR * 1.3))
    _poner(co, _filtro(_barrido(180, 240, 0.25, "sierra"), 150, 1600) * np.sin(np.pi * _t(0.25) / 0.25), 0.0, 0.25)
    for k in range(6):
        tk = 0.3 + 0.07 * k + r.uniform(0, 0.03)
        _poner(co, _filtro(r.standard_normal(int(SR * 0.1)), 80, 900) * _decae(0.1, 0.025), tk, r.uniform(0.4, 0.8))
        if k % 2:
            f = r.uniform(1800, 2600)
            _poner(co, (_seno(f, 0.15) + 0.4 * _seno(f * 2.3, 0.15)) * _decae(0.15, 0.03), tk + 0.01, 0.25)
    _poner(co, _filtro(r.standard_normal(int(SR * 0.25)), 40, 700) * _decae(0.25, 0.06) + 0.5 * _seno(110, 0.25) * _decae(0.25, 0.07), 0.95, 1.0)
    S["basura_contenedor"] = _norm(co, 0.55)
    r = np.random.default_rng(6703)                              # una pieza que flota: el toque hueco de un bidón de plástico que cabecea, con un chapoteo pequeño
    fl = np.zeros(int(SR * 0.5))
    for t0, f, g in ((0.0, 340.0, 1.0), (0.13, 285.0, 0.7)):
        golpe = (_seno(f, 0.18) + 0.5 * _seno(f * 2.71, 0.18) + 0.25 * _seno(f * 4.1, 0.18)) * _decae(0.18, 0.045, 0.001)
        _poner(fl, _filtro(golpe, hi=2500), t0, g)
    agua = _filtro(r.standard_normal(int(SR * 0.22)), 400, 3000) * _decae(0.22, 0.06, 0.01)
    _poner(fl, agua, 0.05, 0.35)
    for t0 in (0.08, 0.2, 0.3):
        f0 = r.uniform(700, 1200)
        _poner(fl, _barrido(f0, f0 * 1.5, 0.03) * _decae(0.03, 0.01, 0.001), t0, 0.2)
    S["basura_flota"] = _norm(_bordes(fl, 5), 0.5)
    r = np.random.default_rng(6704)                              # sacar algo del agua: el chapoteo al tirar de ello y el agua que escurre a gotas
    sa = np.zeros(int(SR * 1.0))
    _poner(sa, _filtro(r.standard_normal(int(SR * 0.35)), 300, 4500) * _decae(0.35, 0.09, 0.02), 0.0, 1.0)
    _poner(sa, _filtro(r.standard_normal(int(SR * 0.2)), 80, 500) * _decae(0.2, 0.05), 0.02, 0.6)
    for k in range(9):
        f0 = r.uniform(900, 1800)
        _poner(sa, _barrido(f0, f0 * 1.7, 0.025) * _decae(0.025, 0.008, 0.001), 0.35 + k * r.uniform(0.04, 0.08), r.uniform(0.15, 0.35))
    S["basura_sacar"] = _norm(sa, 0.5)
    r = np.random.default_rng(6705)                              # subir chatarra del fondo: el metal que rasca la roca y un golpe sordo, apagados por el agua, con burbujas
    ch = np.zeros(int(SR * 1.4))
    tv = _t(0.8)
    rasca = _filtro(_barrido(95, 70, 0.8, "sierra") + 0.6 * r.standard_normal(len(tv)), 200, 1800) * (0.6 + 0.4 * np.sin(PI2 * 9 * tv)) * np.sin(np.pi * tv / 0.8)
    _poner(ch, rasca, 0.0, 0.6)
    _poner(ch, _filtro(r.standard_normal(int(SR * 0.3)), 30, 300) * _decae(0.3, 0.08) + 0.6 * _seno(70, 0.3) * _decae(0.3, 0.09), 0.78, 1.0)
    for _ in range(10):
        db = r.uniform(0.02, 0.05)
        f0 = r.uniform(400, 1000)
        _poner(ch, _barrido(f0, f0 * 1.6, db) * _decae(db, db / 3, 0.002), r.uniform(0.85, 1.3), r.uniform(0.1, 0.25))
    S["basura_chatarra"] = _norm(_filtro(ch, hi=2400), 0.55)
    r = np.random.default_rng(6706)                              # alguien tira basura: un motor grave al ralentí y bolsas y bidones que caen al agua uno tras otro
    ve = np.zeros(int(SR * 2.2))
    tv = _t(2.2)
    motor = _filtro(r.standard_normal(len(tv)), 40, 220) * (0.7 + 0.3 * np.sin(PI2 * 7 * tv)) + 0.4 * _filtro(_sierra(46, 2.2), hi=300)
    ve += 0.35 * motor * np.minimum(1.0, tv / 0.2) * np.minimum(1.0, (2.2 - tv) / 0.3) / (np.max(np.abs(motor)) or 1.0)
    for k, t0 in enumerate((0.35, 0.75, 1.05, 1.5)):
        _poner(ve, _filtro(r.standard_normal(int(SR * 0.3)), 200, 3500) * _decae(0.3, 0.07, 0.008), t0, 0.9)
        _poner(ve, _filtro(r.standard_normal(int(SR * 0.15)), 50, 350) * _decae(0.15, 0.04), t0, 0.7 if k % 2 else 0.4)
    S["vertido"] = _norm(ve, 0.55)
    r = np.random.default_rng(6707)                              # el agua mejora: un chapoteo limpio y tres notas de marimba que suben
    al = np.zeros(int(SR * 0.9))
    _poner(al, _filtro(r.standard_normal(int(SR * 0.15)), 800, 5000) * _decae(0.15, 0.04, 0.005), 0.0, 0.3)
    for k, f in enumerate((659.3, 830.6, 987.8)):
        _poner(al, _nota(f, 0.4, 0.12, (1, 0.3, 0.08)), 0.06 + 0.12 * k, 0.8)
    S["agua_limpia"] = _norm(al, 0.45)


def _sonidos_defensa(S):
    """El gas pimienta (1.8.1): la pulverización, el espray vacío, la tos, el quejido de escozor y el aviso de que alguien
    te sigue. Cada uno con su propia semilla, para no cambiar ningún otro; la tos y el quejido son voces sin palabras,
    a las que el juego cambia el tono según quien tose."""
    r = np.random.default_rng(8101)                              # la pulverización: el clic del pulsador y el siseo a presión que sale
    es = np.zeros(int(SR * 0.7))
    _poner(es, _filtro(r.standard_normal(int(SR * 0.012)), 1500, 7000) * _decae(0.012, 0.003, 0.0003), 0.0, 0.7)
    tv = _t(0.55)
    sis = _filtro(r.standard_normal(len(tv)), 3500, 11000) * np.minimum(1.0, tv / 0.015) * np.exp(-tv / 0.32) * (0.85 + 0.15 * np.sin(PI2 * 23 * tv))
    _poner(es, sis, 0.02, 1.0)
    _poner(es, _filtro(r.standard_normal(len(tv)), 900, 3000) * np.minimum(1.0, tv / 0.02) * np.exp(-tv / 0.12), 0.02, 0.25)
    S["espray"] = _norm(_bordes(es, 6), 0.55)
    r = np.random.default_rng(8102)                              # el espray vacío: el clic del pulsador y dos escupitajos flojos de aire, sin gas
    va = np.zeros(int(SR * 0.45))
    _poner(va, _filtro(r.standard_normal(int(SR * 0.012)), 1500, 7000) * _decae(0.012, 0.003, 0.0003), 0.0, 0.8)
    for t0, g in ((0.03, 0.5), (0.17, 0.3)):
        _poner(va, _filtro(r.standard_normal(int(SR * 0.06)), 2000, 6000) * _decae(0.06, 0.012, 0.002), t0, g)
    _poner(va, _filtro(r.standard_normal(int(SR * 0.012)), 1200, 5000) * _decae(0.012, 0.003, 0.0003), 0.3, 0.5)
    S["espray_vacio"] = _norm(va, 0.45)
    r = np.random.default_rng(8103)                              # la tos: dos golpes de tos ronca, con la voz cerrada y el aire que raspa
    to = np.zeros(int(SR * 0.85))
    for t0, f0, g in ((0.0, 150.0, 1.0), (0.36, 135.0, 0.8)):
        d = 0.26
        tv = _t(d)
        env = np.minimum(1.0, tv / 0.006) * np.exp(-tv / 0.07)
        voz = _filtro(_barrido(f0, f0 * 0.8, d, "sierra"), 250, 2200) * 0.6
        aire = _filtro(r.standard_normal(len(tv)), 400, 3500)
        golpe = (voz + aire) * env
        _poner(to, golpe, t0, g)
        _poner(to, _filtro(r.standard_normal(int(SR * 0.12)), 600, 2500) * _decae(0.12, 0.05, 0.02), t0 + 0.12, 0.15 * g)
    S["tos"] = _norm(_bordes(to, 5), 0.55)
    r = np.random.default_rng(8104)                              # el quejido de escozor: un «ah» ahogado que baja, con la respiración entrecortada
    qu = np.zeros(int(SR * 1.0))
    tv = _t(0.75)
    fv = 230 - 70 * (tv / 0.75) + 6 * np.sin(PI2 * 6 * tv)
    fase = PI2 * np.cumsum(fv) / SR
    glot = 2 * ((fase / PI2) % 1.0) - 1
    voz = _filtro(glot, 500, 1300) + 0.5 * _filtro(glot, 1800, 2600)
    voz = voz * np.minimum(1.0, tv / 0.04) * np.minimum(1.0, (0.75 - tv) / 0.25)
    _poner(qu, voz, 0.0, 0.7)
    _poner(qu, _filtro(r.standard_normal(len(tv)), 800, 4000) * np.minimum(1.0, tv / 0.04) * np.exp(-tv / 0.5), 0.0, 0.2)
    for t0 in (0.8, 0.9):
        _poner(qu, _filtro(r.standard_normal(int(SR * 0.07)), 1500, 5000) * _decae(0.07, 0.02, 0.01), t0, 0.25)
    S["escozor"] = _norm(_bordes(qu, 5), 0.5)
    r = np.random.default_rng(8105)                              # alguien te sigue: un zumbido grave que crece, con un batido inquieto y una nota aguda disonante
    ac = np.zeros(int(SR * 1.8))
    tv = _t(1.6)
    sube = np.minimum(1.0, tv / 1.1) * np.minimum(1.0, (1.6 - tv) / 0.3)
    dron = _seno(55, 1.6) + 0.8 * _seno(58.3, 1.6) + 0.3 * _filtro(_sierra(110, 1.6), hi=400)
    _poner(ac, dron * sube, 0.0, 0.8)
    _poner(ac, (_seno(1244.5, 1.6) + 0.6 * _seno(1318.5, 1.6)) * sube ** 2 * 0.12, 0.0, 1.0)
    _poner(ac, _filtro(r.standard_normal(len(tv)), 60, 300) * sube * 0.3, 0.0, 1.0)
    S["acecho"] = _norm(_bordes(ac, 8), 0.5)


def _sonidos_iglesia(S):
    """La vida en las iglesias (1.8.1): la nave de piedra, las campanas de misa, el órgano, el canto de la asamblea, el rezo,
    los pasos en la nave, la puerta pesada, el confesionario, las monedas en el cepillo, la banda de la procesión, el arroz y
    los aplausos de la boda, la vela, el toque de difuntos, la campanilla del altar y los anillos. Cada uno con su propia
    semilla, para no cambiar ningún otro, y sin parecerse a las señales de orientación (lugar_iglesia es la campana de la calle)."""
    r = np.random.default_rng(6801)                              # la nave: un aire grave y quieto, una tos lejana, un banco que cruje y pasos al fondo
    d = 8.0
    na = _filtro(r.standard_normal(int(SR * d)), 40, 380) * 0.5 + 0.08 * _filtro(r.standard_normal(int(SR * d)), 800, 3000)
    secos = np.zeros(int(SR * d))
    for t0 in (1.2, 1.7, 2.2, 2.7):
        _poner(secos, _filtro(r.standard_normal(int(SR * 0.06)), 200, 2000) * _decae(0.06, 0.012), t0, 0.35)
    _poner(secos, _filtro(r.standard_normal(int(SR * 0.25)), 300, 2500) * _decae(0.25, 0.06) * (0.6 + 0.4 * np.sin(PI2 * 30 * _t(0.25))), 4.6, 0.3)
    _poner(secos, _filtro(_barrido(320, 260, 0.35, "sierra"), 200, 1500) * np.sin(np.pi * _t(0.35) / 0.35), 6.1, 0.15)
    lejos = _eco_nave(secos, r, 1.8, 0.8)[: int(SR * d)]
    S["nave_iglesia"] = _norm(_bucle(na / (np.max(np.abs(na)) or 1) * 0.5 + lejos * 0.45, 200), 0.4)
    r = np.random.default_rng(6802)                              # las campanas que llaman a misa: dos campanas que repican alternándose
    ca = np.zeros(int(SR * 5.5))
    for k in range(8):
        f = 392.0 if k % 2 == 0 else 330.0
        _poner(ca, _campana(f, 2.2, 0.9), k * 0.42, 0.9 if k % 2 == 0 else 0.75)
    S["campanas_misa"] = _norm(_eco_nave(ca, r, 1.2, 0.25)[: int(SR * 6.2)], 0.6)
    r = np.random.default_rng(6803)                              # el órgano: cuatro acordes de tubo, con el bajo del pedal, que se pierden en la nave
    org = np.zeros(int(SR * 6.0))
    for k, ac in enumerate(((130.8, 196.0, 261.6, 329.6), (174.6, 220.0, 261.6, 349.2), (196.0, 246.9, 293.7, 392.0), (130.8, 196.0, 261.6, 329.6))):
        dd = 1.6
        tt = _t(dd)
        x = sum(sum((0.55 ** h) * _seno(f * (h + 1), dd) for h in range(6)) for f in ac) + 0.8 * _seno(ac[0] / 2, dd)
        x *= np.minimum(1.0, tt / 0.06) * np.minimum(1.0, (dd - tt) / 0.12)
        _poner(org, x + 0.02 * r.standard_normal(len(x)), k * 1.4)
    S["organo"] = _norm(_eco_nave(_filtro(org, hi=4000), r, 2.5, 0.5)[: int(SR * 7.5)], 0.55)
    r = np.random.default_rng(6804)                              # el canto de la asamblea: una melodía sencilla cantada por mucha gente
    can = np.zeros(int(SR * 5.0))
    for k, f in enumerate((220.0, 246.9, 261.6, 246.9, 220.0, 196.0, 220.0)):
        dd = 0.75 if k < 6 else 1.0
        _poner(can, _voces((f, f * 1.5 if k % 3 == 0 else f * 1.26), dd + 0.15, r), k * 0.68)
    S["canto_asamblea"] = _norm(_eco_nave(can, r, 2.2, 0.5)[: int(SR * 6.0)], 0.5)
    r = np.random.default_rng(6805)                              # el murmullo del rezo: muchas voces graves hablando bajito a la vez, sin palabras
    d = 3.2
    tt = _t(d)
    mu = np.zeros(len(tt))
    for _ in range(14):
        f0 = r.uniform(95, 210)
        ritmo = r.uniform(3.0, 5.5)
        silabas = 0.5 + 0.5 * np.sin(PI2 * ritmo * tt + r.uniform(0, 6))
        mu += _filtro(_sierra(f0, d) + 0.4 * r.standard_normal(len(tt)), 250, 1400) * silabas ** 2
    mu *= np.minimum(1.0, tt / 0.4) * np.minimum(1.0, (d - tt) / 0.6)
    S["rezo_murmullo"] = _norm(_eco_nave(mu, r, 1.6, 0.4)[: int(SR * 3.8)], 0.4)
    r = np.random.default_rng(6806)                              # pasos en la nave: zapatos sobre losas de piedra, con su eco
    pa = np.zeros(int(SR * 2.2))
    for k in range(4):
        _poner(pa, _filtro(r.standard_normal(int(SR * 0.05)), 400, 5000) * _decae(0.05, 0.01) + 0.4 * _seno(180, 0.05) * _decae(0.05, 0.015), k * 0.48, 0.8 if k % 2 else 1.0)
    S["pasos_nave"] = _norm(_eco_nave(pa, r, 1.6, 0.55)[: int(SR * 3.0)], 0.5)
    r = np.random.default_rng(6807)                              # la puerta de la iglesia: madera gruesa que cruje en los goznes y un golpe hondo
    pu = np.zeros(int(SR * 1.6))
    tv = _t(0.8)
    gozne = _filtro(_barrido(140, 95, 0.8, "sierra") * (0.6 + 0.4 * np.sin(PI2 * 23 * tv)), 300, 2600) * np.sin(np.pi * tv / 0.8)
    _poner(pu, gozne, 0.0, 0.5)
    _poner(pu, _filtro(r.standard_normal(int(SR * 0.3)), 30, 260) * _decae(0.3, 0.08) + 0.7 * _seno(62, 0.3) * _decae(0.3, 0.1), 0.82, 1.0)
    S["puerta_iglesia"] = _norm(_eco_nave(pu, r, 1.8, 0.35)[: int(SR * 2.6)], 0.6)
    r = np.random.default_rng(6808)                              # el confesionario: la portezuela de madera, la rejilla que se corre y alguien que se arrodilla
    co = np.zeros(int(SR * 1.5))
    _poner(co, _filtro(r.standard_normal(int(SR * 0.08)), 300, 3000) * _decae(0.08, 0.02) + 0.5 * _seno(240, 0.08) * _decae(0.08, 0.03), 0.0, 0.9)
    tv = _t(0.35)
    _poner(co, _filtro(r.standard_normal(len(tv)), 1500, 6000) * np.sin(np.pi * tv / 0.35) * (0.7 + 0.3 * np.sin(PI2 * 40 * tv)), 0.35, 0.35)
    _poner(co, _filtro(r.standard_normal(int(SR * 0.04)), 800, 4000) * _decae(0.04, 0.01), 0.72, 0.5)
    _poner(co, _filtro(r.standard_normal(int(SR * 0.2)), 60, 500) * _decae(0.2, 0.05), 1.0, 0.7)
    S["confesionario"] = _norm(co, 0.5)
    r = np.random.default_rng(6809)                              # monedas en el cepillo: caen en una caja de madera y tintinean entre ellas
    ce = np.zeros(int(SR * 1.2))
    for k in range(6):
        t0 = 0.05 + k * r.uniform(0.06, 0.12)
        f = r.uniform(3200, 5200)
        _poner(ce, (_seno(f, 0.12) + 0.5 * _seno(f * 1.47, 0.12)) * _decae(0.12, 0.025), t0, r.uniform(0.3, 0.7))
        _poner(ce, _filtro(r.standard_normal(int(SR * 0.05)), 150, 1200) * _decae(0.05, 0.012), t0, 0.5)
    _poner(ce, _filtro(r.standard_normal(int(SR * 0.12)), 80, 600) * _decae(0.12, 0.04), 0.7, 0.4)
    S["cepillo_monedas"] = _norm(ce, 0.5)
    r = np.random.default_rng(6810)                              # la banda de la procesión: una marcha lenta de trompetas y tuba, el bombo y la caja
    d = 8.0
    ba = np.zeros(int(SR * d))
    mel = (392.0, 392.0, 440.0, 392.0, 349.2, 329.6, 293.7, 329.6, 349.2, 392.0, 349.2, 329.6, 293.7, 261.6, 293.7, 329.6)
    paso = d / len(mel)
    for k, f in enumerate(mel):
        dd = paso * 0.95
        tt = _t(dd)
        trompeta = sum((0.7 ** h) * _seno(f * (h + 1), dd) for h in range(7)) * np.minimum(1.0, tt / 0.04) * np.minimum(1.0, (dd - tt) / 0.06)
        _poner(ba, trompeta, k * paso, 0.45)
        if k % 2 == 0:
            fb = (98.0, 87.3, 73.4, 65.4)[(k // 4) % 4]
            _poner(ba, _filtro(_sierra(fb, paso * 1.8), hi=500) * _decae(paso * 1.8, 0.4), k * paso, 0.4)
            _poner(ba, _filtro(r.standard_normal(int(SR * 0.3)), 30, 160) * _decae(0.3, 0.09) + 0.8 * _seno(55, 0.3) * _decae(0.3, 0.1), k * paso, 0.8)
        else:
            _poner(ba, _filtro(r.standard_normal(int(SR * 0.12)), 800, 6000) * _decae(0.12, 0.03), k * paso, 0.35)
    S["procesion_banda"] = _norm(_bucle(_filtro(ba, hi=5000), 120), 0.55)
    r = np.random.default_rng(6811)                              # la salida de la boda: el arroz que cae como lluvia fina, aplausos y un «¡vivan!»
    bo = np.zeros(int(SR * 3.0))
    for _ in range(900):
        _poner(bo, _filtro(r.standard_normal(int(SR * 0.006)), 3000, 12000) * _decae(0.006, 0.0015, 0.0003), r.uniform(0.0, 2.2), r.uniform(0.05, 0.25))
    for _ in range(140):
        _poner(bo, _filtro(r.standard_normal(int(SR * 0.025)), 600, 5000) * _decae(0.025, 0.006), r.uniform(0.2, 2.8), r.uniform(0.2, 0.5))
    _poner(bo, _voces((523.3, 659.3), 0.6, r, vib=6.0, aire=0.4) * np.linspace(1.0, 0.6, int(SR * 0.6)), 1.3, 0.12)
    S["boda_arroz"] = _norm(bo, 0.55)
    r = np.random.default_rng(6812)                              # encender una vela: la cerilla que se rasca, prende y una llama suave
    ve = np.zeros(int(SR * 1.6))
    _poner(ve, _filtro(r.standard_normal(int(SR * 0.12)), 1500, 9000) * _decae(0.12, 0.03), 0.0, 0.8)
    _poner(ve, _filtro(r.standard_normal(int(SR * 0.3)), 300, 3000) * _decae(0.3, 0.08, 0.01), 0.1, 0.9)
    tv = _t(1.1)
    _poner(ve, _filtro(r.standard_normal(len(tv)), 80, 700) * (0.5 + 0.5 * np.abs(_filtro(r.standard_normal(len(tv)), hi=6) * 6)) * np.minimum(1.0, (1.1 - tv) / 0.3), 0.35, 0.25)
    S["vela_encender"] = _norm(ve, 0.45)
    r = np.random.default_rng(6813)                              # el toque de difuntos: una campana grave, sola y muy despacio
    di = np.zeros(int(SR * 7.0))
    for k in range(3):
        _poner(di, _campana(196.0, 4.0, 1.6), k * 2.2, 1.0)
    S["toque_difuntos"] = _norm(_eco_nave(di, r, 1.5, 0.3)[: int(SR * 7.5)], 0.6)
    r = np.random.default_rng(6814)                              # la campanilla del altar: tres sacudidas de una campanilla de mano, aguda y limpia
    cm = np.zeros(int(SR * 2.0))
    for k in range(3):
        for q in range(5):
            _poner(cm, _campana(2350.0, 0.6, 0.18), k * 0.45 + q * 0.035, 0.5)
    S["campanilla"] = _norm(_eco_nave(cm, r, 1.6, 0.45)[: int(SR * 2.8)], 0.45)
    r = np.random.default_rng(6815)                              # los anillos: dos aros de oro que tintinean al tocarse y un acorde pequeño que sube
    an = np.zeros(int(SR * 1.8))
    for t0, f in ((0.0, 4100.0), (0.18, 4650.0)):
        _poner(an, (_seno(f, 0.7) + 0.4 * _seno(f * 2.76, 0.7)) * _decae(0.7, 0.18, 0.001), t0, 0.5)
    for k, f in enumerate((523.3, 659.3, 784.0)):
        _poner(an, _nota(f, 0.8, 0.3, (1, 0.3, 0.1)), 0.45 + 0.15 * k, 0.5)
    S["anillos"] = _norm(_eco_nave(an, r, 1.4, 0.35)[: int(SR * 2.6)], 0.45)


def _sonidos_ciudad(S):
    """El estadio, la universidad y la biblioteca (1.8.1): el público del Municipal, los cánticos, el silbato del árbitro, el
    gol, la ocasión, los pitos, el balón al larguero y la megafonía; el aula, la tiza, el timbre, el aprobado, el suspenso y la
    graduación; la sala de la biblioteca, la página, el sello y el aviso del audiolibro. Cada uno con su propia semilla (8301 a
    8318), para no cambiar ningún otro, y sin parecerse a las señales de orientación."""
    r = np.random.default_rng(8301)                              # el público del estadio: un gentío grande y lejano, con olas de cántico y algún grito
    d = 8.0
    ge = _gentio(r, d, 26, 120, 300) / 26.0
    ola = 0.6 + 0.4 * np.sin(PI2 * 0.25 * _t(d)) ** 2
    pu = ge * ola + 0.25 * _filtro(r.standard_normal(int(SR * d)), 200, 2500)
    for t0 in (1.3, 4.1, 6.6):
        _poner(pu, _filtro(_barrido(320, 420, 0.4, "sierra"), 400, 2200) * np.sin(np.pi * _t(0.4) / 0.4), t0, 0.15)
    for t0 in (0.5, 2.5, 4.5, 6.5):
        _poner(pu, _filtro(r.standard_normal(int(SR * 0.2)), 30, 150) * _decae(0.2, 0.06) + 0.6 * _seno(60, 0.2) * _decae(0.2, 0.07), t0, 0.12)
    S["estadio_publico"] = _norm(_bucle(_filtro(pu, 80, 5000), 200), 0.45)
    r = np.random.default_rng(8302)                              # los cánticos: «¡A-tlé-ti-co!» dos veces, con el bombo en cada golpe
    ca = np.zeros(int(SR * 4.2))
    silabas = ((0.0, 0.28, 330.0), (0.3, 0.28, 392.0), (0.6, 0.28, 392.0), (0.9, 0.55, 330.0))
    for rep in (0.0, 1.9):
        for t0, dd, f in silabas:
            _poner(ca, _voces((f, f * 1.5), dd, r, vib=4.0, aire=0.5), rep + t0, 0.5)
            _poner(ca, _filtro(r.standard_normal(int(SR * 0.25)), 30, 160) * _decae(0.25, 0.07) + 0.8 * _seno(58, 0.25) * _decae(0.25, 0.08), rep + t0, 0.9)
    ca += 0.15 * _gentio(r, 4.2, 12, 140, 300) / 12.0
    S["estadio_canticos"] = _norm(ca, 0.55)
    r = np.random.default_rng(8303)                              # el silbato del árbitro: dos toques cortos y uno largo, agudo y con el trino de la bolita
    sb = np.zeros(int(SR * 1.2))
    for t0, dd in ((0.0, 0.12), (0.2, 0.12), (0.42, 0.5)):
        tv = _t(dd)
        trino = np.sin(PI2 * 3500.0 * tv + 1.1 * np.sin(PI2 * 45.0 * tv)) * (0.6 + 0.4 * np.sin(PI2 * 45.0 * tv))
        _poner(sb, (trino + 0.3 * _filtro(r.standard_normal(len(tv)), 2500, 8000)) * np.minimum(1.0, tv / 0.01) * np.minimum(1.0, (dd - tv) / 0.03), t0)
    S["silbato_arbitro"] = _norm(sb, 0.5)
    r = np.random.default_rng(8304)                              # el gol: el estadio entero que ruge de golpe, el bombo y una bocina
    d = 3.6
    t = _t(d)
    rugido = _filtro(r.standard_normal(len(t)), 300, 3200) * (0.7 + 0.3 * np.sin(PI2 * 3 * t)) + 0.8 * _gentio(r, d, 18, 180, 380, 1.4) / 18.0
    env = np.minimum(1.0, t / 0.15) * np.minimum(1.0, (d - t) / 1.2)
    go = rugido * env
    for k in range(5):
        _poner(go, _filtro(r.standard_normal(int(SR * 0.25)), 30, 160) * _decae(0.25, 0.07) + _seno(58, 0.25) * _decae(0.25, 0.08), 0.4 + k * 0.42, 0.7)
    _poner(go, _filtro(_sierra(233.1, 1.0) + _sierra(277.2, 1.0), hi=2500) * np.minimum(1.0, _t(1.0) / 0.05) * np.minimum(1.0, (1.0 - _t(1.0)) / 0.2), 0.6, 0.2)
    S["estadio_gol"] = _norm(go, 0.6)
    r = np.random.default_rng(8305)                              # la ocasión: el «¡uyyy!» de la grada que sube y se apaga de golpe
    d = 1.8
    t = _t(d)
    voz = 0.0
    for _ in range(16):
        f0 = r.uniform(150, 320)
        fv = f0 * (1 + 0.35 * np.minimum(1.0, t / 0.6)) * (1 - 0.25 * np.maximum(0.0, t - 0.9))
        fase = PI2 * np.cumsum(fv) / SR
        voz = voz + _filtro(2 * ((fase / PI2) % 1.0) - 1, 250, 900)
    env = np.minimum(1.0, t / 0.5) * np.exp(-np.maximum(0.0, t - 0.8) / 0.25)
    oc = (voz / 16.0 + 0.2 * _filtro(r.standard_normal(len(t)), 300, 1200)) * env
    S["estadio_ocasion"] = _norm(_bordes(oc, 10), 0.5)
    r = np.random.default_rng(8306)                              # los pitos: silbidos de dedos por toda la grada y un abucheo grave
    d = 2.6
    pi = np.zeros(int(SR * d))
    for _ in range(24):
        dd = r.uniform(0.3, 0.9)
        f0 = r.uniform(2200, 3600)
        _poner(pi, _barrido(f0, f0 * r.uniform(0.85, 1.1), dd) * np.sin(np.pi * _t(dd) / dd) ** 0.5, r.uniform(0.0, d - dd), r.uniform(0.05, 0.15))
    t = _t(d)
    bu = 0.0
    for _ in range(12):
        f0 = r.uniform(110, 190)
        fase = PI2 * np.cumsum(f0 * (1 - 0.12 * t / d)) / SR
        bu = bu + _filtro(2 * ((fase / PI2) % 1.0) - 1, 200, 700)
    pi += 0.5 * bu / 12.0 * np.minimum(1.0, t / 0.3) * np.minimum(1.0, (d - t) / 0.6)
    S["estadio_pitos"] = _norm(pi, 0.5)
    r = np.random.default_rng(8307)                              # el balón al larguero: el golpe seco y el metal del poste que vibra
    po = np.zeros(int(SR * 1.3))
    _poner(po, _filtro(r.standard_normal(int(SR * 0.05)), 80, 900) * _decae(0.05, 0.012) + _seno(110, 0.05) * _decae(0.05, 0.015), 0.0, 0.8)
    metal = sum(g * _seno(f, 1.2) * _decae(1.2, tau, 0.001) for f, g, tau in ((612.0, 1.0, 0.35), (1689.0, 0.5, 0.22), (3310.0, 0.3, 0.12), (5470.0, 0.15, 0.08)))
    _poner(po, metal, 0.01, 0.7)
    S["balon_poste"] = _norm(po, 0.55)
    r = np.random.default_rng(8308)                              # la megafonía del estadio: dos notas de aviso por altavoces, con el eco de la grada
    me = np.zeros(int(SR * 1.6))
    for t0, f in ((0.0, 784.0), (0.45, 659.3)):
        _poner(me, _nota(f, 0.9, 0.35, (1, 0.6, 0.35, 0.2)), t0, 0.8)
    me = _filtro(me, 350, 3500)
    S["megafonia_estadio"] = _norm(_eco_nave(me, r, 1.0, 0.35)[: int(SR * 2.4)], 0.4)
    r = np.random.default_rng(8309)                              # el aula: el murmullo de una clase, sillas, una tos y bolígrafos
    d = 8.0
    au = _gentio(r, d, 8, 110, 240, 0.8) / 8.0 * 0.35 + 0.15 * _filtro(r.standard_normal(int(SR * d)), 60, 600)
    for t0 in (1.1, 3.7, 6.2):
        _poner(au, _filtro(_barrido(180, 140, 0.3, "sierra"), 200, 1200) * np.sin(np.pi * _t(0.3) / 0.3), t0, 0.12)
    for t0 in (2.4, 5.3):
        _poner(au, _filtro(r.standard_normal(int(SR * 0.2)), 300, 2500) * _decae(0.2, 0.05), t0, 0.15)
    for t0 in (0.6, 4.6, 7.0):
        _poner(au, _filtro(r.standard_normal(int(SR * 0.03)), 1500, 6000) * _decae(0.03, 0.006), t0, 0.1)
    S["aula_clase"] = _norm(_bucle(au, 200), 0.35)
    r = np.random.default_rng(8310)                              # la tiza en la pizarra: trazos ásperos, cortos, y el golpe del punto final
    ti = np.zeros(int(SR * 1.5))
    t0 = 0.0
    for k in range(5):
        dd = r.uniform(0.12, 0.24)
        tv = _t(dd)
        _poner(ti, _filtro(r.standard_normal(len(tv)), 2000, 8000) * (0.6 + 0.4 * np.sin(PI2 * r.uniform(40, 70) * tv)) * np.sin(np.pi * tv / dd), t0, 0.6)
        t0 += dd + r.uniform(0.04, 0.1)
    _poner(ti, _filtro(r.standard_normal(int(SR * 0.03)), 600, 4000) * _decae(0.03, 0.006), t0 + 0.05, 0.8)
    S["tiza_pizarra"] = _norm(ti, 0.4)
    r = np.random.default_rng(8311)                              # el timbre de clase: una campana eléctrica que repica un segundo
    tb = np.zeros(int(SR * 1.6))
    for k in range(int(1.2 * 22)):
        _poner(tb, _campana(1850.0, 0.25, 0.08), k / 22.0, 0.35)
    S["timbre_clase"] = _norm(_filtro(tb, 300, 9000), 0.4)
    r = np.random.default_rng(8312)                              # el aprobado: tres notas que suben, limpias, y un brillo al final
    ap = _sec([523.3, 659.3, 784.0, 1046.5], 0.12, 0.45, 0.2, (1, 0.35, 0.12))
    S["examen_aprobado"] = _norm(ap, 0.5)
    r = np.random.default_rng(8313)                              # el suspenso: dos notas que bajan, suaves, sin drama
    su = _sec([392.0, 311.1], 0.25, 0.6, 0.3, (1, 0.25, 0.08))
    S["examen_suspenso"] = _norm(su, 0.45)
    r = np.random.default_rng(8314)                              # la graduación: una fanfarria de metales y los aplausos del paraninfo
    gr = np.zeros(int(SR * 4.5))
    for k, ac in enumerate(((261.6, 329.6, 392.0), (349.2, 440.0, 523.3), (392.0, 493.9, 587.3), (523.3, 659.3, 784.0))):
        dd = 0.55 if k < 3 else 1.4
        tv = _t(dd)
        x = sum(sum((0.65 ** h) * _seno(f * (h + 1), dd) for h in range(6)) for f in ac) * np.minimum(1.0, tv / 0.03) * np.minimum(1.0, (dd - tv) / 0.1)
        _poner(gr, _filtro(x, hi=4500), k * 0.5, 0.4)
    for _ in range(260):
        _poner(gr, _filtro(r.standard_normal(int(SR * 0.025)), 600, 5000) * _decae(0.025, 0.006), r.uniform(1.6, 4.4), r.uniform(0.1, 0.35))
    S["graduacion"] = _norm(_eco_nave(gr, r, 1.2, 0.25)[: int(SR * 5.0)], 0.55)
    r = np.random.default_rng(8315)                              # la sala de la biblioteca: casi silencio, una página, una silla, pasos lejanos y una tos tapada
    d = 9.0
    bi = 0.06 * _filtro(r.standard_normal(int(SR * d)), 50, 400)
    for t0 in (1.5, 5.8):
        tv = _t(0.35)
        _poner(bi, _filtro(r.standard_normal(len(tv)), 1200, 6000) * np.sin(np.pi * tv / 0.35) * (0.6 + 0.4 * np.sin(PI2 * 25 * tv)), t0, 0.12)
    for k in range(4):
        _poner(bi, _filtro(r.standard_normal(int(SR * 0.04)), 300, 3000) * _decae(0.04, 0.01), 3.0 + k * 0.55, 0.05)
    _poner(bi, _filtro(r.standard_normal(int(SR * 0.18)), 250, 1500) * _decae(0.18, 0.05), 7.6, 0.08)
    S["biblioteca_sala"] = _norm(_bucle(_eco_nave(bi, r, 0.8, 0.3)[: int(SR * d)], 200), 0.25)
    r = np.random.default_rng(8316)                              # pasar una página: el papel que se levanta, vuela y cae
    pg = np.zeros(int(SR * 0.6))
    tv = _t(0.45)
    _poner(pg, _filtro(r.standard_normal(len(tv)), 900, 7000) * np.sin(np.pi * tv / 0.45) ** 1.5 * (0.5 + 0.5 * np.abs(np.sin(PI2 * 18 * tv))), 0.0, 0.8)
    _poner(pg, _filtro(r.standard_normal(int(SR * 0.05)), 500, 3000) * _decae(0.05, 0.012), 0.42, 0.4)
    S["pasar_pagina"] = _norm(pg, 0.4)
    r = np.random.default_rng(8317)                              # el sello de la biblioteca: el pitido del lector de códigos y el golpe del sello
    se = np.zeros(int(SR * 0.8))
    _poner(se, _seno(1900.0, 0.09) * np.minimum(1.0, _t(0.09) / 0.005) * np.minimum(1.0, (0.09 - _t(0.09)) / 0.01), 0.0, 0.35)
    _poner(se, _filtro(r.standard_normal(int(SR * 0.12)), 60, 900) * _decae(0.12, 0.03) + 0.6 * _seno(95, 0.12) * _decae(0.12, 0.035), 0.32, 1.0)
    S["sello_biblioteca"] = _norm(se, 0.5)
    r = np.random.default_rng(8318)                              # el audiolibro: el clic de los cascos y dos notas suaves de campanita
    al = np.zeros(int(SR * 1.3))
    _poner(al, _filtro(r.standard_normal(int(SR * 0.01)), 1000, 6000) * _decae(0.01, 0.002, 0.0003), 0.0, 0.4)
    for t0, f in ((0.08, 1318.5), (0.3, 1760.0)):
        _poner(al, _seno(f, 0.9) * _decae(0.9, 0.3, 0.003) + 0.2 * _seno(f * 2.01, 0.9) * _decae(0.9, 0.12, 0.003), t0, 0.45)
    S["audiolibro"] = _norm(al, 0.35)


def _sonidos_trabajos_mundo(S):
    """Los trabajos de la mina, el campo y el ferry (issue 68, 1.8.1): la jaula, la galería, la perforadora, el pico, la
    vagoneta, el entibado que cruje, el detector de grisú, el derrumbe y la pala; el surco, la linde, la vara, la aceituna en
    la manta, la tijera, el saco, las hojas de la rama y el riego; y la bocina, el motor, la megafonía, las olas contra el
    casco, el cabo y la rampa del ferry. Cada uno con su propia semilla (8201 a 8223), para no cambiar ningún otro."""
    r = np.random.default_rng(8201)                              # la jaula: el cable que chirría, la reja, el traqueteo y el viento del pozo
    d = 4.0
    tt = _t(d)
    ja = 0.5 * _filtro(r.standard_normal(len(tt)), 80, 900) * (0.6 + 0.4 * np.sin(PI2 * 0.7 * tt))
    ja += 0.25 * _filtro(_barrido(900, 700, d, "sierra"), 600, 2500) * (0.5 + 0.5 * np.sin(PI2 * 3.1 * tt)) ** 4
    for k in range(int(d * 2.2)):
        _poner(ja, _filtro(r.standard_normal(int(SR * 0.05)), 200, 2500) * _decae(0.05, 0.012), 0.2 + k / 2.2 + r.uniform(-0.05, 0.05), 0.5)
    _poner(ja, _filtro(r.standard_normal(int(SR * 0.25)), 100, 3000) * _decae(0.25, 0.06) + 0.6 * _seno(110, 0.25) * _decae(0.25, 0.08), 0.0, 1.0)
    ja *= np.minimum(1.0, tt / 0.1) * np.minimum(1.0, (d - tt) / 0.5)
    S["jaula_mina"] = _norm(ja, 0.6)
    r = np.random.default_rng(8202)                              # la galería: goteo, el aire de la ventilación y martillos muy lejos
    d = 8.0
    tt = _t(d)
    ga = 0.6 * _filtro(r.standard_normal(len(tt)), 50, 400) * (0.8 + 0.2 * np.sin(PI2 * 0.15 * tt))
    for _ in range(14):
        f = r.uniform(900, 1800)
        _poner(ga, _barrido(f, f * 1.6, 0.05) * _decae(0.05, 0.015), r.uniform(0, d - 0.1), r.uniform(0.15, 0.35))
    lejos = np.zeros(len(tt))
    for k in range(int(d * 6)):
        _poner(lejos, _filtro(r.standard_normal(int(SR * 0.03)), 150, 900) * _decae(0.03, 0.01), 2.0 + k / 6.0 if k < 18 else 5.5 + (k - 18) / 6.0, 0.12)
    S["galeria_mina"] = _norm(_bucle(ga + lejos, 200), 0.4)
    r = np.random.default_rng(8203)                              # la perforadora: el martillo neumático contra la roca, muy rápido y metálico
    d = 2.0
    tt = _t(d)
    golpes = (0.5 + 0.5 * np.sign(np.sin(PI2 * 28 * tt))) * _filtro(r.standard_normal(len(tt)), 300, 4500)
    pe = golpes + 0.4 * _filtro(_sierra(56, d), 100, 1200) + 0.3 * _filtro(r.standard_normal(len(tt)), 2000, 8000)
    S["perforadora"] = _norm(_bucle(pe, 80), 0.6)
    r = np.random.default_rng(8204)                              # el pico: un golpe seco de acero en la roca y las esquirlas que caen
    pi_ = np.zeros(int(SR * 0.7))
    _poner(pi_, (_seno(1850, 0.15) + 0.5 * _seno(3100, 0.15)) * _decae(0.15, 0.03, 0.0005), 0.0, 0.6)
    _poner(pi_, _filtro(r.standard_normal(int(SR * 0.1)), 200, 4000) * _decae(0.1, 0.02, 0.0005), 0.0, 1.0)
    for _ in range(8):
        _poner(pi_, _filtro(r.standard_normal(int(SR * 0.02)), 1500, 6000) * _decae(0.02, 0.005), r.uniform(0.12, 0.55), r.uniform(0.15, 0.35))
    S["pico_roca"] = _norm(pi_, 0.6)
    r = np.random.default_rng(8205)                              # la vagoneta: ruedas de hierro por los raíles, con el golpe de cada junta
    d = 2.2
    tt = _t(d)
    va = 0.5 * _filtro(r.standard_normal(len(tt)), 100, 1500) * (0.7 + 0.3 * np.sin(PI2 * 9 * tt)) + 0.25 * _filtro(_sierra(70, d), hi=600)
    for k in range(5):
        _poner(va, _filtro(r.standard_normal(int(SR * 0.06)), 80, 1200) * _decae(0.06, 0.015) + 0.5 * _seno(90, 0.06) * _decae(0.06, 0.02), 0.2 + k * 0.42, 0.9)
    va *= np.minimum(1.0, tt / 0.3) * np.minimum(1.0, (d - tt) / 0.4)
    S["vagoneta"] = _norm(va, 0.6)
    r = np.random.default_rng(8206)                              # el entibado que cruje: madera que se queja bajo el peso, a tirones
    cr = np.zeros(int(SR * 2.0))
    for k in range(4):
        dd = r.uniform(0.18, 0.4)
        tv = _t(dd)
        f0 = r.uniform(70, 130)
        tir = _filtro(_barrido(f0, f0 * 0.8, dd, "sierra") * (0.5 + 0.5 * np.sign(np.sin(PI2 * r.uniform(25, 45) * tv))), 200, 3000) * np.sin(np.pi * tv / dd)
        _poner(cr, tir, 0.1 + k * 0.42 + r.uniform(0, 0.1), 0.8)
    _poner(cr, _filtro(r.standard_normal(int(SR * 0.12)), 400, 3000) * _decae(0.12, 0.03), 1.75, 0.6)
    S["crujido_entibado"] = _norm(cr, 0.7)
    tt = _t(0.12)                                                # el detector de grisú: un pitido agudo y rápido, como una alarma de bolsillo
    bi = np.zeros(int(SR * 1.2))
    for k in range(6):
        _poner(bi, _cuadrada(3150, 0.12) * np.minimum(1.0, tt / 0.004) * np.minimum(1.0, (0.12 - tt) / 0.004), k * 0.2, 0.35)
    S["alarma_grisu"] = _norm(_filtro(bi, hi=7000), 0.45)
    r = np.random.default_rng(8208)                              # el derrumbe: piedras que caen, un golpe grave y polvo
    de = np.zeros(int(SR * 2.6))
    _poner(de, _filtro(r.standard_normal(int(SR * 0.6)), 30, 300) * _decae(0.6, 0.2) + 0.7 * _seno(45, 0.6) * _decae(0.6, 0.25), 0.0, 1.0)
    for _ in range(70):
        dd = r.uniform(0.03, 0.09)
        _poner(de, _filtro(r.standard_normal(int(SR * dd)), r.uniform(200, 800), 5000) * _decae(dd, dd / 4), r.uniform(0.0, 2.0), r.uniform(0.1, 0.5))
    _poner(de, _filtro(r.standard_normal(int(SR * 1.5)), 500, 4000) * np.linspace(0.3, 0.0, int(SR * 1.5)), 0.8, 0.3)
    S["derrumbe"] = _norm(de, 0.75)
    r = np.random.default_rng(8209)                              # la pala: rasca el suelo, carga y echa el mineral en la vagoneta de hierro
    pa = np.zeros(int(SR * 1.1))
    tv = _t(0.3)
    _poner(pa, _filtro(r.standard_normal(len(tv)), 800, 6000) * np.sin(np.pi * tv / 0.3), 0.0, 0.5)
    for _ in range(25):
        _poner(pa, _filtro(r.standard_normal(int(SR * 0.025)), 300, 3500) * _decae(0.025, 0.007), r.uniform(0.55, 0.85), r.uniform(0.2, 0.5))
    _poner(pa, (_seno(420, 0.3) + 0.4 * _seno(1130, 0.3)) * _decae(0.3, 0.07), 0.55, 0.4)
    S["palada_mineral"] = _norm(pa, 0.6)
    r = np.random.default_rng(8210)                              # el surco: la reja que abre la tierra, un rumor terroso continuo
    d = 4.0
    tt = _t(d)
    su = _filtro(r.standard_normal(len(tt)), 120, 1400) * (0.75 + 0.25 * np.sin(PI2 * 1.3 * tt) * np.sin(PI2 * 0.37 * tt))
    for _ in range(40):
        _poner(su, _filtro(r.standard_normal(int(SR * 0.02)), 300, 2500) * _decae(0.02, 0.006), r.uniform(0, d - 0.05), r.uniform(0.2, 0.5))
    S["surco_tierra"] = _norm(_bucle(su, 150), 0.5)
    r = np.random.default_rng(8211)                              # la linde: piedras y rastrojo seco bajo la rueda, áspero y claro
    li = np.zeros(int(SR * 0.6))
    for _ in range(18):
        _poner(li, _filtro(r.standard_normal(int(SR * 0.025)), 1200, 7000) * _decae(0.025, 0.006), r.uniform(0, 0.45), r.uniform(0.3, 0.8))
    for _ in range(4):
        _poner(li, (_seno(r.uniform(900, 1400), 0.06)) * _decae(0.06, 0.012), r.uniform(0, 0.4), 0.4)
    S["linde_aviso"] = _norm(li, 0.6)
    r = np.random.default_rng(8212)                              # varear: el varazo silbando en las ramas y las aceitunas que caen
    vr = np.zeros(int(SR * 1.4))
    tv = _t(0.12)
    _poner(vr, _filtro(r.standard_normal(len(tv)), 1500, 6000) * np.sin(np.pi * tv / 0.12), 0.0, 0.6)
    _poner(vr, _filtro(r.standard_normal(int(SR * 0.08)), 200, 3000) * _decae(0.08, 0.02), 0.12, 0.9)
    _poner(vr, _filtro(r.standard_normal(int(SR * 0.5)), 2000, 8000) * _decae(0.5, 0.15), 0.12, 0.3)
    for _ in range(30):
        _poner(vr, _filtro(r.standard_normal(int(SR * 0.012)), 800, 4000) * _decae(0.012, 0.003), r.uniform(0.25, 1.2), r.uniform(0.15, 0.45))
    S["varear"] = _norm(vr, 0.6)
    r = np.random.default_rng(8213)                              # la aceituna en la manta: muchos frutos pequeños cayendo sobre tela
    am = np.zeros(int(SR * 1.5))
    for _ in range(90):
        _poner(am, _filtro(r.standard_normal(int(SR * 0.015)), 150, 1500) * _decae(0.015, 0.004), r.uniform(0, 1.3), r.uniform(0.1, 0.4))
    am += 0.08 * _filtro(r.standard_normal(len(am)), 300, 2000) * np.linspace(1, 0, len(am))
    S["aceitunas_manta"] = _norm(am, 0.5)
    r = np.random.default_rng(8214)                              # la tijera de vendimia: dos cortes secos y metálicos y el racimo que cae en el cubo
    ti = np.zeros(int(SR * 0.9))
    for t0 in (0.0, 0.18):
        _poner(ti, (_seno(4200, 0.05) + 0.6 * _seno(6100, 0.05)) * _decae(0.05, 0.008, 0.0003), t0, 0.5)
        _poner(ti, _filtro(r.standard_normal(int(SR * 0.03)), 2500, 9000) * _decae(0.03, 0.006, 0.0003), t0, 0.6)
    _poner(ti, _filtro(r.standard_normal(int(SR * 0.15)), 100, 1200) * _decae(0.15, 0.04) + 0.4 * _seno(160, 0.15) * _decae(0.15, 0.05), 0.5, 0.8)
    S["tijera_vendimia"] = _norm(ti, 0.55)
    r = np.random.default_rng(8215)                              # el saco: el roce de la arpillera al cargarlo y un golpe sordo y pesado
    sa = np.zeros(int(SR * 1.0))
    tv = _t(0.35)
    _poner(sa, _filtro(r.standard_normal(len(tv)), 600, 4000) * np.sin(np.pi * tv / 0.35), 0.0, 0.4)
    _poner(sa, _filtro(r.standard_normal(int(SR * 0.3)), 40, 400) * _decae(0.3, 0.07) + 0.8 * _seno(70, 0.3) * _decae(0.3, 0.08), 0.4, 1.0)
    S["saco_cargar"] = _norm(sa, 0.6)
    r = np.random.default_rng(8216)                              # las hojas de la rama: un susurro de hojas de olivo que se mueven
    ho = np.zeros(int(SR * 0.8))
    tv = _t(0.7)
    _poner(ho, _filtro(r.standard_normal(len(tv)), 2500, 9000) * np.sin(np.pi * tv / 0.7) * (0.6 + 0.4 * np.abs(_filtro(r.standard_normal(len(tv)), hi=25) * 8)), 0.0, 0.7)
    S["hojas_rama"] = _norm(ho, 0.45)
    r = np.random.default_rng(8217)                              # el riego: el agua que sale de la acequia y corre por los surcos
    d = 2.5
    tt = _t(d)
    ri = _filtro(r.standard_normal(len(tt)), 400, 5000) * (0.7 + 0.3 * np.sin(PI2 * 2.3 * tt)) * np.minimum(1.0, tt / 0.4) * np.minimum(1.0, (d - tt) / 0.6)
    for _ in range(25):
        f = r.uniform(500, 1100)
        _poner(ri, _barrido(f, f * 1.4, 0.04) * _decae(0.04, 0.012), r.uniform(0.2, 2.2), 0.15)
    S["riego"] = _norm(ri, 0.5)
    ft = _t(2.4)                                                 # la bocina del ferry: dos notas graves y largas, como un buque grande
    fb = np.zeros(int(SR * 2.6))
    for f, g in ((87.3, 1.0), (110.0, 0.7)):
        x = sum((0.75 ** h) * _seno(f * (h + 1), 2.4) for h in range(10)) * np.minimum(1.0, ft / 0.15) * np.minimum(1.0, (2.4 - ft) / 0.3)
        _poner(fb, x, 0.0, g)
    S["ferry_bocina"] = _norm(_filtro(fb, hi=2500), 0.7)
    r = np.random.default_rng(8219)                              # el motor del ferry: un diésel grande y lento, con la vibración del casco
    d = 4.0
    tt = _t(d)
    fm = 0.6 * _filtro(_sierra(38, d), hi=300) * (0.7 + 0.3 * np.sin(PI2 * 6.3 * tt)) + 0.4 * _filtro(r.standard_normal(len(tt)), 40, 250) + 0.15 * _filtro(_seno(152, d), hi=500)
    S["ferry_motor"] = _norm(_bucle(fm, 120), 0.5)
    mf = np.zeros(int(SR * 1.6))                                 # la megafonía del ferry: tres notas que bajan, ding, dong, dang
    for k, f in enumerate((784.0, 659.3, 523.3)):
        _poner(mf, _nota(f, 0.9, 0.35, (1, 0.25, 0.08)), k * 0.33, 0.6)
    S["megafonia_ferry"] = _norm(mf, 0.5)
    r = np.random.default_rng(8221)                              # las olas contra el casco: golpes de agua lentos y el siseo de la espuma
    d = 6.0
    tt = _t(d)
    ol = 0.25 * _filtro(r.standard_normal(len(tt)), 300, 3000)
    for k in range(5):
        dd = 1.0
        tv = _t(dd)
        _poner(ol, _filtro(r.standard_normal(len(tv)), 60, 900) * np.sin(np.pi * tv / dd) ** 2, 0.3 + k * 1.15, 1.0)
        _poner(ol, _filtro(r.standard_normal(len(tv)), 2000, 7000) * np.sin(np.pi * tv / dd) ** 3, 0.6 + k * 1.15, 0.3)
    S["olas_casco"] = _norm(_bucle(ol, 200), 0.45)
    r = np.random.default_rng(8222)                              # el cabo: la estacha que vuela, cae y se tensa crujiendo
    ca = np.zeros(int(SR * 1.3))
    tv = _t(0.3)
    _poner(ca, _filtro(r.standard_normal(len(tv)), 800, 5000) * np.sin(np.pi * tv / 0.3), 0.0, 0.4)
    _poner(ca, _filtro(r.standard_normal(int(SR * 0.1)), 100, 1500) * _decae(0.1, 0.025), 0.32, 0.8)
    tv = _t(0.5)
    _poner(ca, _filtro(_barrido(180, 240, 0.5, "sierra") * (0.5 + 0.5 * np.sign(np.sin(PI2 * 30 * tv))), 300, 2500) * np.sin(np.pi * tv / 0.5), 0.6, 0.35)
    S["cabo_amarre"] = _norm(ca, 0.55)
    r = np.random.default_rng(8223)                              # la rampa del ferry: el chirrido de las bisagras y el golpe de hierro en el muelle
    ra = np.zeros(int(SR * 2.2))
    tv = _t(1.4)
    _poner(ra, _filtro(_barrido(200, 150, 1.4, "sierra") * (0.6 + 0.4 * np.sin(PI2 * 11 * tv)), 400, 3000) * np.sin(np.pi * tv / 1.4), 0.0, 0.4)
    _poner(ra, _filtro(r.standard_normal(int(SR * 0.4)), 50, 1500) * _decae(0.4, 0.1) + (_seno(140, 0.4) + 0.5 * _seno(390, 0.4)) * _decae(0.4, 0.12), 1.4, 1.0)
    S["rampa_ferry"] = _norm(ra, 0.65)


def _sonidos_museo(S):
    """Los museos y el cementerio (1.8.1): la sala del museo, la audioguía, el planetario, el péndulo, el canto de la ballena,
    un grupo de visita, la alarma del museo, una vitrina, el higrómetro, la inauguración, el cementerio, las flores y la
    grava. Cada uno con su propia semilla (8401 a 8413), para no cambiar ningún otro."""
    r = np.random.default_rng(8401)                              # la sala del museo: el aire acondicionado, pasos lejanos con eco y un murmullo bajito
    d = 8.0
    aire = _filtro(r.standard_normal(int(SR * d)), 60, 500) * 0.35 + 0.05 * _filtro(r.standard_normal(int(SR * d)), 1500, 5000)
    lejos = np.zeros(int(SR * d))
    for k, t0 in enumerate((0.8, 1.4, 2.0, 2.6, 5.1, 5.7, 6.3)):
        _poner(lejos, _filtro(r.standard_normal(int(SR * 0.05)), 300, 3500) * _decae(0.05, 0.012), t0, 0.5 if k % 2 else 0.4)
    for _ in range(6):
        f0 = r.uniform(110, 220)
        dd = r.uniform(0.8, 1.6)
        tt = _t(dd)
        _poner(lejos, _filtro(_sierra(f0, dd), 300, 1300) * (0.5 + 0.5 * np.sin(PI2 * r.uniform(3, 5) * tt)) ** 2 * np.sin(np.pi * tt / dd), r.uniform(0.2, 6.5), 0.05)
    eco = _eco_nave(lejos, r, 1.4, 0.7)[: int(SR * d)]
    S["museo_sala"] = _norm(_bucle(aire / (np.max(np.abs(aire)) or 1) * 0.4 + eco * 0.5, 200), 0.35)
    r = np.random.default_rng(8402)                              # la audioguía: el clic de la tecla y dos tonos suaves que suben
    au = np.zeros(int(SR * 0.6))
    _poner(au, _filtro(r.standard_normal(int(SR * 0.015)), 1500, 8000) * _decae(0.015, 0.003, 0.0005), 0.0, 0.6)
    _poner(au, _nota(880.0, 0.18, 0.08, (1, 0.2)), 0.08, 0.5)
    _poner(au, _nota(1318.5, 0.25, 0.1, (1, 0.2)), 0.22, 0.5)
    S["audioguia"] = _norm(au, 0.45)
    r = np.random.default_rng(8403)                              # el planetario: un acorde grave que respira despacio y destellos agudos, como estrellas
    d = 10.0
    tt = _t(d)
    pl = np.zeros(len(tt))
    for f, fase in ((65.4, 0.0), (98.0, 1.3), (130.8, 2.1), (196.0, 0.7), (261.6, 2.9)):
        pl += (0.6 + 0.4 * np.sin(PI2 * tt / d + fase)) * np.sin(PI2 * f * tt + 0.3 * np.sin(PI2 * 0.2 * tt + fase)) * (1.0 if f < 150 else 0.5)
    for _ in range(26):
        f = r.uniform(1800, 4200)
        _poner(pl, _seno(f, 0.9) * _decae(0.9, 0.3, 0.05), r.uniform(0.0, d - 1.0), r.uniform(0.04, 0.12))
    S["planetario"] = _norm(_bucle(_filtro(pl, hi=6000), 300), 0.4)
    r = np.random.default_rng(8404)                              # el péndulo: el silbido largo de la bola al pasar y un bolo de madera que cae
    pe = np.zeros(int(SR * 3.2))
    tv = _t(2.4)
    paso = _filtro(r.standard_normal(len(tv)), 200, 1200) * np.sin(np.pi * tv / 2.4) ** 4
    _poner(pe, paso, 0.0, 0.6)
    _poner(pe, _filtro(r.standard_normal(int(SR * 0.04)), 600, 4000) * _decae(0.04, 0.01) + 0.6 * _seno(420, 0.04) * _decae(0.04, 0.015), 2.2, 0.8)
    _poner(pe, _filtro(r.standard_normal(int(SR * 0.06)), 300, 2500) * _decae(0.06, 0.015) + 0.5 * _seno(300, 0.06) * _decae(0.06, 0.02), 2.45, 0.5)
    S["pendulo"] = _norm(_eco_nave(pe, r, 1.5, 0.35)[: int(SR * 3.8)], 0.5)
    r = np.random.default_rng(8405)                              # el canto de la ballena: gemidos graves que suben y bajan, con agua alrededor
    d = 5.0
    ba = np.zeros(int(SR * d))
    for t0, f0, f1, dd in ((0.2, 180, 320, 1.6), (2.0, 300, 140, 1.4), (3.6, 160, 240, 1.2)):
        tt = _t(dd)
        x = _barrido(f0, f1, dd) + 0.4 * _barrido(f0 * 2, f1 * 2, dd)
        _poner(ba, x * np.sin(np.pi * tt / dd) ** 2 * (0.8 + 0.2 * np.sin(PI2 * 7 * tt)), t0, 0.7)
    ba += 0.08 * _filtro(r.standard_normal(len(ba)), 80, 600)
    S["ballena_canto"] = _norm(_eco_nave(_filtro(ba, hi=2500), r, 2.0, 0.6)[: int(SR * 6.0)], 0.5)
    r = np.random.default_rng(8406)                              # un grupo de visita: muchas voces hablando a la vez, bajito, y pies que se arrastran
    d = 6.0
    tt = _t(d)
    gr = np.zeros(len(tt))
    for _ in range(12):
        f0 = r.uniform(120, 280)
        gr += _filtro(_sierra(f0, d) + 0.4 * r.standard_normal(len(tt)), 300, 2200) * (0.5 + 0.5 * np.sin(PI2 * r.uniform(2.5, 5.0) * tt + r.uniform(0, 6))) ** 2 * r.uniform(0.3, 1.0)
    for _ in range(10):
        _poner(gr, _filtro(r.standard_normal(int(SR * 0.12)), 300, 3000) * _decae(0.12, 0.04), r.uniform(0, d - 0.2), 2.0)
    S["grupo_visita"] = _norm(_bucle(_eco_nave(gr, r, 1.0, 0.3)[: int(SR * d)], 200), 0.35)
    r = np.random.default_rng(8407)                              # la alarma del museo: un timbre metálico continuo que se corta y vuelve
    al = np.zeros(int(SR * 3.0))
    for k in range(3):
        tv = _t(0.8)
        timbre = (_cuadrada(1250.0, 0.8) * 0.4 + _seno(2500.0, 0.8) * 0.3) * (0.6 + 0.4 * np.sign(np.sin(PI2 * 28 * tv)))
        _poner(al, _filtro(timbre, 400, 6000) * np.minimum(1.0, tv / 0.01), k * 1.0, 0.8)
    S["alarma_museo"] = _norm(al, 0.6)
    r = np.random.default_rng(8408)                              # una vitrina: el clic de la cerradura y el cristal que vibra al abrirse
    vi = np.zeros(int(SR * 1.6))
    _poner(vi, _filtro(r.standard_normal(int(SR * 0.02)), 1500, 9000) * _decae(0.02, 0.004, 0.0005) + 0.5 * _seno(3100, 0.02) * _decae(0.02, 0.006), 0.0, 0.7)
    for f, g in ((2210.0, 0.4), (3470.0, 0.3), (5120.0, 0.2)):
        _poner(vi, _seno(f, 1.2) * _decae(1.2, 0.35, 0.002), 0.18, g)
    _poner(vi, _filtro(r.standard_normal(int(SR * 0.25)), 200, 2000) * _decae(0.25, 0.08), 0.2, 0.25)
    S["vitrina"] = _norm(vi, 0.45)
    r = np.random.default_rng(8409)                              # el higrómetro: dos pitidos electrónicos cortos y un tic
    hi_ = np.zeros(int(SR * 0.7))
    _poner(hi_, _seno(2700.0, 0.07) * _decae(0.07, 0.05, 0.002), 0.0, 0.5)
    _poner(hi_, _seno(2700.0, 0.07) * _decae(0.07, 0.05, 0.002), 0.14, 0.5)
    _poner(hi_, _filtro(r.standard_normal(int(SR * 0.01)), 2000, 9000) * _decae(0.01, 0.002, 0.0003), 0.45, 0.4)
    S["higrometro"] = _norm(hi_, 0.4)
    r = np.random.default_rng(8410)                              # la inauguración: el chasquido de unas tijeras que cortan la cinta y un aplauso
    ina = np.zeros(int(SR * 3.0))
    for t0 in (0.0, 0.12):
        _poner(ina, _filtro(r.standard_normal(int(SR * 0.03)), 2500, 10000) * _decae(0.03, 0.006, 0.0005), t0, 0.8)
    for _ in range(160):
        _poner(ina, _filtro(r.standard_normal(int(SR * 0.025)), 600, 5000) * _decae(0.025, 0.006), r.uniform(0.4, 2.8), r.uniform(0.2, 0.5))
    S["inauguracion"] = _norm(ina, 0.5)
    r = np.random.default_rng(8411)                              # el cementerio: el viento entre los cipreses, un pájaro lejano y una campana muy lejos
    d = 10.0
    tt = _t(d)
    vi_ = _filtro(r.standard_normal(len(tt)), 200, 1600) * (0.5 + 0.5 * np.sin(PI2 * tt / d * 2 + 0.5)) ** 2
    pj = np.zeros(len(tt))
    for t0 in (1.5, 1.8, 6.2, 6.45):
        dd = 0.18
        _poner(pj, _barrido(3200, 2600, dd) * np.sin(np.pi * _t(dd) / dd), t0, 0.08)
    S["cementerio"] = _norm(_bucle(vi_ * 0.6 + pj, 300), 0.3)
    r = np.random.default_rng(8412)                              # las flores: el papel de envolver que cruje y el ramo que se deja en el jarrón
    fl = np.zeros(int(SR * 1.6))
    for _ in range(40):
        _poner(fl, _filtro(r.standard_normal(int(SR * 0.02)), 2000, 9000) * _decae(0.02, 0.005), r.uniform(0.0, 0.9), r.uniform(0.2, 0.6))
    _poner(fl, _filtro(r.standard_normal(int(SR * 0.08)), 300, 2500) * _decae(0.08, 0.02) + 0.4 * _seno(520, 0.08) * _decae(0.08, 0.03), 1.1, 0.6)
    S["flores_tumba"] = _norm(fl, 0.4)
    r = np.random.default_rng(8413)                              # pasos en la grava: el crujido de las piedrecitas bajo cada pisada
    gv = np.zeros(int(SR * 2.4))
    for k in range(4):
        tv = _t(0.22)
        _poner(gv, _filtro(r.standard_normal(len(tv)), 700, 6000) * np.exp(-tv / 0.07) * (0.6 + 0.4 * np.abs(_filtro(r.standard_normal(len(tv)), hi=60) * 4)), 0.1 + k * 0.55, 0.8 if k % 2 else 1.0)
    S["grava_pasos"] = _norm(gv, 0.45)


def _sonidos_justicia(S):
    """El juicio y la cárcel (1.8.1): el ambiente de la galería, la cancela de la prisión, el mazo del juez, la sala del juicio,
    el timbre del recuento, el patio, el comedor, el taller, el telefonillo del locutorio, la alarma de una fuga y el roce
    de quien se arrastra por un conducto. Cada uno con su semilla (8501 a 8511), para no cambiar ningún otro; la galería y
    la sala se repiten sin corte."""
    r = np.random.default_rng(8501)                              # la galería: un zumbido de ventilación, puertas de metal a lo lejos y voces
    d = 9.0
    ga = _filtro(r.standard_normal(int(SR * d)), 50, 300) * 0.35 + 0.15 * _seno(100, d) * (0.6 + 0.4 * _seno(0.3, d))
    secos = np.zeros(int(SR * d))
    for t0, f in ((1.1, 180.0), (4.3, 150.0), (7.0, 210.0)):
        _poner(secos, _metal(f, 1.2, 0.35, r), t0, 0.5)
    _poner(secos, _murmullo(d, r, 6) * 0.25, 0.0)
    _poner(secos, _filtro(_barrido(420, 300, 0.5, "sierra"), 300, 2200) * np.sin(np.pi * _t(0.5) / 0.5), 5.6, 0.12)
    lejos = _galeria(_filtro(secos, hi=3500), r, 1.6, 0.9)[: int(SR * d)]
    S["carcel_ambiente"] = _norm(_bucle(ga / (np.max(np.abs(ga)) or 1) * 0.45 + lejos * 0.5, 250), 0.4)
    r = np.random.default_rng(8502)                              # la cancela: los rodillos que arrastran la reja, el golpe de hierro y el cerrojo
    ca = np.zeros(int(SR * 2.4))
    tv = _t(1.0)
    _poner(ca, _filtro(r.standard_normal(len(tv)), 120, 1500) * (0.6 + 0.4 * np.sin(PI2 * 17 * tv)) * np.sin(np.pi * tv / 1.0), 0.0, 0.5)
    _poner(ca, _metal(95.0, 1.4, 0.45, r), 1.0, 1.0)
    _poner(ca, _filtro(r.standard_normal(int(SR * 0.05)), 1500, 8000) * _decae(0.05, 0.01) + 0.5 * _seno(900, 0.05) * _decae(0.05, 0.01), 1.55, 0.6)
    S["cancela_prision"] = _norm(_galeria(ca, r, 1.4, 0.4)[: int(SR * 3.2)], 0.65)
    r = np.random.default_rng(8503)                              # el mazo del juez: dos golpes de madera secos sobre el estrado
    ma = np.zeros(int(SR * 1.1))
    for k in range(2):
        golpe = 0.9 * _seno(190, 0.18) * _decae(0.18, 0.04)
        _poner(golpe, _filtro(r.standard_normal(int(SR * 0.08)), 200, 3000) * _decae(0.08, 0.012), 0.0)
        _poner(golpe, 0.4 * _seno(520, 0.1) * _decae(0.1, 0.02), 0.0)
        _poner(ma, golpe, k * 0.32, 1.0 if k else 0.85)
    S["mazo_juez"] = _norm(_galeria(ma, r, 0.8, 0.25)[: int(SR * 1.6)], 0.7)
    r = np.random.default_rng(8504)                              # la sala del juicio: el aire quieto, un murmullo bajo, un papel, una tos y una silla
    d = 8.0
    sa = _filtro(r.standard_normal(int(SR * d)), 60, 500) * 0.12
    _poner(sa, _murmullo(d, r, 5, 120, 230) * 0.18, 0.0)
    tv = _t(0.4)
    _poner(sa, _filtro(r.standard_normal(len(tv)), 2000, 8000) * np.sin(np.pi * tv / 0.4) * (0.5 + 0.5 * np.sin(PI2 * 22 * tv)), 1.8, 0.25)
    _poner(sa, _filtro(r.standard_normal(int(SR * 0.2)), 300, 2500) * _decae(0.2, 0.05) * (0.6 + 0.4 * np.sin(PI2 * 30 * _t(0.2))), 4.4, 0.35)
    _poner(sa, _filtro(_barrido(260, 210, 0.3, "sierra"), 200, 1400) * np.sin(np.pi * _t(0.3) / 0.3), 6.3, 0.12)
    S["sala_juicio"] = _norm(_bucle(_galeria(sa, r, 0.9, 0.3)[: int(SR * d)], 200), 0.35)
    r = np.random.default_rng(8505)                              # el timbre del recuento: un timbre eléctrico que retumba en la galería
    tv = _t(1.4)
    ti = (_cuadrada(880, 1.4) * 0.5 + _seno(1760, 1.4) * 0.3) * (0.55 + 0.45 * np.sign(np.sin(PI2 * 24 * tv))) * np.minimum(1.0, tv / 0.01) * np.minimum(1.0, (1.4 - tv) / 0.05)
    S["timbre_carcel"] = _norm(_galeria(_filtro(ti, 300, 4000), r, 1.2, 0.45)[: int(SR * 2.4)], 0.55)
    r = np.random.default_rng(8506)                              # el patio: un balón contra el muro, unas pesas que caen y voces al aire libre
    pa = np.zeros(int(SR * 4.0))
    for t0 in (0.2, 0.9, 1.6, 2.6, 3.2):
        _poner(pa, _filtro(r.standard_normal(int(SR * 0.12)), 80, 1200) * _decae(0.12, 0.015) + 0.8 * _seno(110, 0.12) * _decae(0.12, 0.03), t0, 0.8)
    _poner(pa, _metal(240.0, 0.8, 0.25, r) * 0.6, 2.1, 0.6)
    _poner(pa, _murmullo(4.0, r, 7, 130, 300) * 0.3, 0.0)
    _poner(pa, _filtro(_barrido(500, 700, 0.35, "sierra"), 400, 2500) * np.sin(np.pi * _t(0.35) / 0.35), 1.2, 0.12)
    S["patio_carcel"] = _norm(_galeria(pa, r, 0.7, 0.2)[: int(SR * 4.4)], 0.55)
    r = np.random.default_rng(8507)                              # el comedor: bandejas de metal, cucharas que tintinean y mucha gente hablando
    co = np.zeros(int(SR * 3.2))
    for _ in range(9):
        _poner(co, _metal(r.uniform(500, 900), 0.4, 0.08, r), r.uniform(0.0, 2.8), r.uniform(0.15, 0.4))
    for _ in range(14):
        f = r.uniform(2800, 4600)
        _poner(co, (_seno(f, 0.1) + 0.4 * _seno(f * 1.5, 0.1)) * _decae(0.1, 0.02), r.uniform(0.0, 3.0), r.uniform(0.1, 0.3))
    _poner(co, _murmullo(3.2, r, 10, 120, 280) * 0.35, 0.0)
    S["comedor_carcel"] = _norm(_galeria(co, r, 1.0, 0.35)[: int(SR * 3.8)], 0.55)
    r = np.random.default_rng(8508)                              # el taller: el clic de las pinzas, golpes de martillo y el zumbido de una máquina
    d = 3.6
    ta = 0.25 * _filtro(_sierra(120, d) + 0.5 * r.standard_normal(int(SR * d)), 80, 600)
    for k in range(18):
        _poner(ta, _filtro(r.standard_normal(int(SR * 0.02)), 2000, 9000) * _decae(0.02, 0.004) + 0.4 * _seno(2600, 0.02) * _decae(0.02, 0.005), 0.1 + k * 0.19, 0.6)
    for t0 in (0.5, 1.4, 2.3, 3.0):
        _poner(ta, _filtro(r.standard_normal(int(SR * 0.1)), 300, 4000) * _decae(0.1, 0.012) + 0.6 * _seno(340, 0.1) * _decae(0.1, 0.02), t0, 0.7)
    S["taller_carcel"] = _norm(_galeria(ta, r, 0.8, 0.25)[: int(SR * 4.0)], 0.5)
    r = np.random.default_rng(8509)                              # el locutorio: se descuelga el telefonillo, un pitido corto y el soplido de la línea
    lo = np.zeros(int(SR * 1.6))
    _poner(lo, _filtro(r.standard_normal(int(SR * 0.04)), 800, 5000) * _decae(0.04, 0.008) + 0.4 * _seno(700, 0.04) * _decae(0.04, 0.01), 0.0, 0.9)
    _poner(lo, _seno(1020, 0.18) * np.minimum(1.0, _t(0.18) / 0.005) * np.minimum(1.0, (0.18 - _t(0.18)) / 0.01), 0.25, 0.35)
    tv = _t(1.0)
    _poner(lo, _filtro(r.standard_normal(len(tv)), 300, 3400) * 0.12 * np.minimum(1.0, tv / 0.1) * np.minimum(1.0, (1.0 - tv) / 0.2), 0.5)
    S["locutorio"] = _norm(lo, 0.45)
    r = np.random.default_rng(8510)                              # la alarma de una fuga: una sirena lenta y grave que sube y baja, con su eco en el monte
    d = 4.2
    tv = _t(d)
    f = 420 + 300 * (0.5 - 0.5 * np.cos(PI2 * tv / 2.1))
    fase = PI2 * np.cumsum(f) / SR
    al = (np.sin(fase) + 0.5 * np.sin(2 * fase) + 0.25 * np.sin(3 * fase)) * np.minimum(1.0, tv / 0.2) * np.minimum(1.0, (d - tv) / 0.3)
    S["alarma_fuga"] = _norm(_galeria(_filtro(al, 200, 3000), r, 2.0, 0.5)[: int(SR * 5.0)], 0.6)
    r = np.random.default_rng(8511)                              # el conducto: alguien se arrastra rozando la chapa, despacio, con un golpe sordo
    tu = np.zeros(int(SR * 2.4))
    for k in range(4):
        tv = _t(0.35)
        _poner(tu, _filtro(r.standard_normal(len(tv)), 600, 3500) * np.sin(np.pi * tv / 0.35) ** 2 * (0.7 + 0.3 * np.sin(PI2 * 35 * tv)), 0.1 + k * 0.55, 0.5)
    _poner(tu, _metal(70.0, 0.6, 0.2, r) * 0.4, 1.3, 0.4)
    S["tunel_fuga"] = _norm(_filtro(tu, hi=5000), 0.45)
