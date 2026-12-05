"""Los sonidos de las épocas: Rocaviva y New Calder.

Sale de juego/sintesis.py (issue 102, 1.8.5): cada grupo de sonidos en su módulo, con los ayudantes en sintesis_base."""

import numpy as np

from .sintesis_base import *  # noqa: F401,F403


def _sonidos_rocaviva(S):
    """Rocaviva, la ciudad de la sierra (expansión de la 1.8.1): el ambiente de cada zona propia y dos sonidos sueltos.
    La fundición cerrada del Barrio del Horno, el mercado de abastos, las canteras de mármol con su viento, el embalse de
    Peñanegra con el agua que lame la orilla y la campana del pueblo ahogado, el rugido del aliviadero de la presa y el
    motor del volquete de cantera. Cada uno con su semilla (9201 a 9206), para no cambiar ningún otro; los ambientes y el
    aliviadero se repiten sin corte."""
    r = np.random.default_rng(9201)                              # la fundición cerrada: una nave enorme y vacía con el viento dentro, chapas que crujen y gotas
    d = 10.0
    tt = _t(d)
    nave = _filtro(r.standard_normal(len(tt)), 30, 260) * (0.55 + 0.45 * (0.5 - 0.5 * np.cos(PI2 * tt / 5.0)))
    silbo = _filtro(r.standard_normal(len(tt)), 700, 900, 6) * (0.5 - 0.5 * np.cos(PI2 * tt / 10.0)) ** 2 * 0.5
    fu = nave + silbo
    for t0, f in ((1.3, 180.0), (5.8, 143.0), (8.2, 210.0)):     # una chapa suelta que golpea contra una viga, con su eco metálico
        dd = 1.6
        golpe = sum(a * _seno(f * k, dd) * _decae(dd, 0.5 / k ** 0.5) for k, a in ((1, 1.0), (2.76, 0.5), (5.4, 0.3), (8.9, 0.15)))
        _poner(fu, golpe + 0.4 * _filtro(r.standard_normal(int(SR * dd)), 200, 3000) * _decae(dd, 0.05), t0, 0.35)
    for t0 in np.sort(r.uniform(0.2, 9.6, 9)):                  # gotas desde el techo hundido, sobre un charco
        gota = _barrido(1700, 2600, 0.05) * _decae(0.05, 0.012)
        _poner(fu, gota, t0, r.uniform(0.08, 0.16))
    S["amb_rv_fundicion"] = _norm(_bucle(fu, 300), 0.45)
    r = np.random.default_rng(9202)                              # el mercado de abastos: mucha gente hablando bajo un techo de hierro, cajas, una báscula y una voz que pregona
    d = 10.0
    tt = _t(d)
    me = 0.15 * _filtro(r.standard_normal(len(tt)), 150, 2500)
    for _ in range(18):
        f0 = r.uniform(110, 260)
        silabas = (0.5 + 0.5 * np.sin(PI2 * r.uniform(2.5, 5.0) * tt + r.uniform(0, 6))) ** 2
        frase = (0.5 + 0.5 * np.sin(PI2 * r.uniform(0.1, 0.3) * tt + r.uniform(0, 6))) ** 3
        me += _filtro(_sierra(f0, d) + 0.5 * r.standard_normal(len(tt)), 300, 1800) * silabas * frase * 0.25
    for t0 in (0.9, 4.1, 7.3):                                   # una caja de fruta que se deja en el suelo
        _poner(me, _filtro(r.standard_normal(int(SR * 0.12)), 80, 900) * _decae(0.12, 0.03), t0, 0.7)
    for t0 in (2.6, 8.4):                                        # el timbre de la báscula
        _poner(me, (_seno(2350, 0.4) + 0.4 * _seno(4700, 0.4)) * _decae(0.4, 0.12), t0, 0.18)
    pre = np.zeros(int(SR * 1.1))                                # el pregón de un vendedor, sin palabras: dos sílabas largas que bajan
    for k, (fa, fb) in enumerate(((320, 300), (300, 240))):
        tv = _t(0.5)
        fase = PI2 * np.cumsum(fa + (fb - fa) * tv / 0.5) / SR
        voz = sum((0.8 ** h) * np.sin(fase * h) for h in range(1, 10))
        _poner(pre, _filtro(voz, 250, 2400) * np.sin(np.pi * tv / 0.5) ** 0.7, k * 0.55)
    _poner(me, pre, 5.4, 0.25)
    S["amb_rv_mercado"] = _norm(_bucle(me, 300), 0.45)
    r = np.random.default_rng(9203)                              # las canteras: el viento que silba entre los cortes de piedra, guijarros que ruedan y un cincel lejano
    d = 10.0
    tt = _t(d)
    racha = (0.35 + 0.65 * (0.5 - 0.5 * np.cos(PI2 * tt / 5.0)) ** 2)
    ca = _filtro(r.standard_normal(len(tt)), 120, 1500) * racha
    ca += 0.6 * _filtro(r.standard_normal(len(tt)), 950, 1150, 8) * racha ** 2       # el silbido en las aristas
    for t0 in (2.1, 6.7):                                        # guijarros que ruedan por la ladera
        n = int(r.integers(7, 12))
        for k in range(n):
            choque = _filtro(r.standard_normal(int(SR * 0.03)), 1200, 6000) * _decae(0.03, 0.006)
            _poner(ca, choque, t0 + k * r.uniform(0.05, 0.12), r.uniform(0.1, 0.3) * (1 - k / n))
    for t0 in (0.6, 1.25, 1.9, 8.0, 8.65):                       # un cincel contra el mármol, muy lejos
        _poner(ca, (sum(_seno(f, 0.2) for f in (1650, 2900, 4100)) + _filtro(r.standard_normal(int(SR * 0.2)), 2000, 7000)) * _decae(0.2, 0.025), t0, 0.08)
    S["amb_rv_cantera"] = _norm(_bucle(ca, 300), 0.42)
    r = np.random.default_rng(9204)                              # el embalse: agua quieta que lame la orilla, el zumbido hondo de la presa y, muy lejos, una campana
    d = 12.0
    tt = _t(d)
    em = 0.25 * _filtro(r.standard_normal(len(tt)), 40, 160) + 0.2 * _seno(50, d) * (0.6 + 0.4 * np.sin(PI2 * 0.1 * tt))
    for t0 in np.arange(0.3, d - 0.6, 1.45):                     # cada ola pequeña contra las piedras
        dd = 0.6
        tv = _t(dd)
        ola = _filtro(r.standard_normal(len(tv)), 300, 2200) * np.sin(np.pi * tv / dd) ** 2 + 0.5 * _filtro(r.standard_normal(len(tv)), 2000, 5000) * np.exp(-tv / 0.05)
        _poner(em, ola, t0 + r.uniform(-0.15, 0.15), r.uniform(0.25, 0.45))
    _poner(em, _campana(523.0, 3.5, 0.9), 6.5, 0.06)             # la campana de Santa Olvido, que dicen que suena bajo el agua
    S["amb_rv_embalse"] = _norm(_bucle(em, 300), 0.42)
    r = np.random.default_rng(9205)                              # el aliviadero de la presa: el agua que cae de sesenta metros, un rugido ancho con el retumbe del fondo
    d = 4.0
    tt = _t(d)
    al = _filtro(r.standard_normal(len(tt)), 200, 7000) * (0.8 + 0.2 * np.abs(_filtro(r.standard_normal(len(tt)), hi=6)) * 6)
    al += 1.2 * _filtro(r.standard_normal(len(tt)), 25, 140) * (0.7 + 0.3 * np.sin(PI2 * 0.5 * tt))
    S["lugar_rv_presa"] = _norm(_bucle(np.tanh(al * 0.8), 200), 0.5)
    r = np.random.default_rng(9206)                              # el volquete de cantera: un diésel grave y renqueante, con el traqueteo de la caja vacía
    d = 1.0
    tt = _t(d)
    x = np.zeros(len(tt))
    for k in range(1, 11):
        x += np.sin(PI2 * 36 * k * tt + r.uniform(0, PI2)) / (k ** 1.15)
    x *= 1.0 + 0.4 * np.sin(PI2 * 18 * tt) + 0.2 * np.sin(PI2 * 9 * tt)
    x += 0.55 * _filtro(r.standard_normal(len(tt)), 90, 1100)
    caja = np.zeros(len(tt))
    for t0 in np.arange(0.0, d, 1.0 / 9):                        # la caja basculante que tiembla sobre el chasis
        _poner(caja, _filtro(r.standard_normal(int(SR * 0.03)), 400, 2500) * _decae(0.03, 0.008), t0, r.uniform(0.15, 0.3))
    S["motor_rv_volquete"] = _norm(np.tanh((x + caja) * 1.2), 0.55)


def _sonidos_new_calder(S):
    """New Calder, 1929 (el mod de la Ley Seca): el club clandestino de jazz, los muelles, el barrio italiano, las cervecerías
    y fábricas de hielo, el paseo marítimo con su organillo, el gramófono, el motor de la berlina de 1928, el subfusil de
    tambor, el baúl con el diario y la sirena del vapor. Cada uno con su semilla (18300 a 18309), para no cambiar ningún otro.
    Las músicas son inventadas, notas al azar sobre progresiones propias, y se repiten sin corte: se escriben en un bucle
    exacto, donde lo que sobra por el final vuelve a entrar por el principio."""
    nb = int(SR * 0.3)                                           # lo que se funde al cerrar el bucle de los fondos de ruido
    memo = {}

    def mf(m):
        return 440.0 * 2.0 ** ((m - 69) / 12.0)

    def ajusta(x, n):
        return x[:n] if len(x) >= n else np.concatenate([x, np.zeros(n - len(x))])

    def pc(dest, x, t0, g=1.0):
        """Pone x en un bucle exacto: lo que se sale por el final entra por el principio."""
        L = len(dest)
        i = int(round(t0 * SR)) % L
        x = x[:L] * g
        k = min(len(x), L - i)
        dest[i:i + k] += x[:k]
        if len(x) > k:
            dest[:len(x) - k] += x[k:]

    def sala_c(x, r, cola=0.9, lo=200, hi=4000):
        """El eco de una sala sobre un bucle exacto (convolución circular): la cola del final suena sobre el principio."""
        n = int(SR * cola)
        ir = _filtro(r.standard_normal(n), lo, hi) * np.exp(-_t(cola) / (cola / 5.0))
        ir[: int(SR * 0.01)] = 0.0
        y = np.fft.irfft(np.fft.rfft(x) * np.fft.rfft(ir, len(x)), len(x))
        return y / (np.max(np.abs(y)) or 1.0)

    def uno(x):
        return x / (np.max(np.abs(x)) or 1.0)

    def ruido(r, n, lo=None, hi=None):
        """Ruido filtrado de n muestras, hecho con segundos enteros: la FFT va mucho más deprisa con esas longitudes."""
        return _filtro(r.standard_normal(SR * int(np.ceil(n / SR))), lo, hi)[:n]

    def murmullo(r, n, voces):
        return ajusta(_murmullo(float(np.ceil(n / SR)), r, voces=voces), n)

    INT = {"6": (0, 4, 7, 9), "7": (0, 4, 7, 10), "m": (0, 3, 7), "m7": (0, 3, 7, 10), "M": (0, 4, 7)}

    def tonos(raiz, q, lo, hi):
        return [m for m in range(lo, hi + 1) if (m - raiz) % 12 in INT[q]]

    def melodia(r, acordes, lo, hi, patrones):
        """Una melodía inventada: en cada compás, un ritmo de la lista y notas del acorde que se mueven a saltos cortos."""
        notas, m = [], None
        for i, (raiz, q) in enumerate(acordes):
            pool = tonos(raiz, q, lo, hi)
            for s in patrones[int(r.integers(len(patrones)))]:
                if m is None:
                    m = pool[len(pool) // 2]
                else:
                    cerca = [p for p in pool if 0 < abs(p - m) <= 5] or pool
                    m = cerca[int(r.integers(len(cerca)))]
                notas.append((i, s, m))
        return notas

    def piano(m, d=0.7):
        """Un piano vertical de bar, algo desafinado: dos cuerdas por nota que baten un poco."""
        clave = ("piano", m, d)
        if clave not in memo:
            f, t = mf(m), _t(d)
            x = np.zeros(len(t))
            for k in range(1, 7):
                fk = f * k * (1 + 0.0004 * k * k) ** 0.5
                if fk > 9000:
                    break
                tau = 0.7 * (262.0 / f) ** 0.3 / k ** 0.7
                x += (0.6 ** (k - 1)) * (np.sin(PI2 * fk * t) + 0.5 * np.sin(PI2 * fk * 1.0035 * t + 1.0)) * np.exp(-t / tau)
            memo[clave] = x * np.minimum(1.0, t / 0.002) * np.minimum(1.0, (d - t) / 0.03)
        return memo[clave]

    def contrabajo(m):
        clave = ("contrabajo", m)
        if clave not in memo:
            d = 0.5
            f, t = mf(m), _t(d)
            x = sum(a * np.sin(PI2 * f * k * t) for k, a in ((1, 1.0), (2, 0.6), (3, 0.3), (4, 0.12))) * np.exp(-t / 0.28)
            memo[clave] = x * np.minimum(1.0, t / 0.004) * np.minimum(1.0, (d - t) / 0.03)
        return memo[clave]

    def gaviota(r, f0):
        dg = 0.32
        t = _t(dg)
        f = f0 * (1.15 - 0.3 * t / dg) + 40 * np.sin(PI2 * 22 * t)
        fase = PI2 * np.cumsum(f) / SR
        return _filtro((np.sin(fase) + 0.5 * np.sin(2 * fase) + 0.25 * np.sin(3 * fase)) * np.sin(np.pi * t / dg) ** 1.5, 600, 5000)

    # ---- 18300: el club clandestino de jazz: piano de stride, contrabajo, escobillas, la gente hablando y los vasos
    r = np.random.default_rng(18300)
    d, pulso = 12.0, 0.375                                       # ocho compases de cuatro tiempos, a 160 por minuto
    L = int(SR * d)
    acordes = [(53, "6"), (50, "7"), (55, "m7"), (48, "7"), (53, "6"), (53, "7"), (58, "6"), (48, "7")]
    mu = np.zeros(L)
    for i, (raiz, q) in enumerate(acordes):
        t0 = i * 4 * pulso
        b = 36 + (raiz - 36) % 12
        quinta = b + 7 if b + 7 <= 47 else b - 5
        for p, nota in ((0, b), (2, quinta)):                    # la mano izquierda: el bajo en octavas en el uno y el tres...
            pc(mu, piano(nota) + 0.6 * piano(nota + 12), t0 + p * pulso, 0.6)
            pc(mu, contrabajo(nota - 12 if nota - 12 >= 28 else nota), t0 + p * pulso, 0.9)
        for p in (1, 3):                                         # ... y el acorde en el dos y el cuatro
            for nota in tonos(raiz, q, 55, 67):
                pc(mu, piano(nota, 0.35), t0 + p * pulso, 0.22)
    for i, s, m in melodia(r, acordes, 65, 81, ((0, 3, 4, 6), (0, 2, 3, 5, 6), (1, 3, 4, 6, 7), (0, 3, 6), (0, 1, 2, 4, 6, 7))):
        t0 = i * 4 * pulso + (s // 2) * pulso + (s % 2) * pulso * 2 / 3          # las corcheas con swing
        pc(mu, piano(m, 0.6), t0, 0.42)
        debajo = tonos(acordes[i][0], acordes[i][1], m - 9, m - 1)
        if debajo:
            pc(mu, piano(debajo[-1], 0.6), t0, 0.2)
    for k in range(32):                                          # las escobillas: un barrido en cada tiempo y el golpe en el dos y el cuatro
        pc(mu, _filtro(r.standard_normal(int(SR * 0.3)), 2500, 9000) * np.sin(np.pi * _t(0.3) / 0.3) ** 2, k * pulso, 0.05)
        if k % 2:
            pc(mu, _filtro(r.standard_normal(int(SR * 0.12)), 1200, 7000) * _decae(0.12, 0.04), k * pulso, 0.12)
    mu = uno(_filtro(mu, 50, 6000))
    mu = uno(mu + 0.3 * sala_c(mu, r))
    n = L + nb
    le = uno(murmullo(r, n, 12)) * 0.7 + 0.15 * uno(ruido(r, n, 40, 220))
    for t0 in np.sort(r.uniform(0.3, d - 0.3, 7)):                # vasos que chocan y se dejan en la barra
        vaso = sum(a * _seno(f * r.uniform(0.97, 1.03), 0.4) * _decae(0.4, tau, 0.0005) for f, a, tau in ((2650, 1.0, 0.2), (4200, 0.6, 0.12), (6100, 0.3, 0.08)))
        _poner(le, vaso + 0.5 * _filtro(r.standard_normal(int(SR * 0.4)), 2000, 8000) * _decae(0.4, 0.004, 0.0003), t0, r.uniform(0.12, 0.25))
    S["amb_nc_jazz"] = _norm(0.75 * mu + 0.5 * uno(_bucle(le, 300)), 0.45)

    # ---- 18301: los muelles de 1929: el agua contra los pilotes, la grúa de cadena, gaviotas y una sirena de vapor lejana
    r = np.random.default_rng(18301)
    d = 16.0
    n = int(SR * d) + nb
    tt = np.arange(n) / SR
    mue = 0.5 * ruido(r, n, 60, 400) * (0.7 + 0.3 * np.sin(PI2 * tt / 4.0))
    for t0 in np.arange(0.4, d, 1.3):                           # el agua que golpea los pilotes huecos
        dd = 0.35
        golpe = _filtro(r.standard_normal(int(SR * dd)), 180, 1100) * _decae(dd, 0.06, 0.01) + 0.6 * _seno(r.uniform(150, 210), dd) * _decae(dd, 0.09, 0.01)
        _poner(mue, golpe, t0 + r.uniform(-0.2, 0.2), r.uniform(0.5, 1.0))
    for t0 in r.uniform(0, d, 18):                               # gorgoteo bajo las tablas
        _poner(mue, _barrido(r.uniform(500, 800), r.uniform(900, 1400), 0.04) * _decae(0.04, 0.012), t0, r.uniform(0.05, 0.15))
    for t0 in (5.2, 13.1):                                       # la madera del muelle que cruje con un barco amarrado
        dc = 1.1
        _poner(mue, _filtro(_barrido(r.uniform(45, 60), r.uniform(30, 40), dc, "sierra"), 350, 1500) * np.sin(np.pi * _t(dc) / dc) ** 0.8, t0, 0.25)
    t0c, dc = 2.5, 3.6                                           # la grúa: la cadena que corre eslabón a eslabón y el resoplido del torno de vapor
    tk = t0c
    while tk < t0c + dc:
        env = np.sin(np.pi * (tk - t0c) / dc) ** 0.5
        eslabon = sum(a * _seno(f * r.uniform(0.95, 1.05), 0.05) * _decae(0.05, tau, 0.0004) for f, a, tau in ((2300, 1.0, 0.02), (3500, 0.6, 0.012), (5200, 0.4, 0.008)))
        eslabon = eslabon + 0.5 * _filtro(r.standard_normal(int(SR * 0.05)), 2000, 8000) * _decae(0.05, 0.004, 0.0003)
        _poner(mue, eslabon, tk, 0.35 * env * r.uniform(0.6, 1.0))
        tk += r.uniform(0.055, 0.085)
    for tk in np.arange(t0c, t0c + dc, 0.25):
        _poner(mue, _filtro(r.standard_normal(int(SR * 0.2)), 400, 3000) * _decae(0.2, 0.06, 0.01), tk, 0.25 * np.sin(np.pi * (tk - t0c) / dc))
    _poner(mue, _metal(140, 1.4, 0.35, r), 6.6, 0.45)           # la carga que toca el suelo del muelle
    for t0, k in ((1.2, 3), (8.4, 2), (12.0, 4)):               # gaviotas
        for j in range(k):
            _poner(mue, gaviota(r, r.uniform(1300, 1700)), t0 + j * r.uniform(0.32, 0.45), 0.3 * r.uniform(0.6, 1.0))
    ds = 3.2                                                     # la sirena de un vapor, muy lejos, con su eco en los almacenes
    ts = _t(ds)
    sube = 0.96 + 0.04 * np.minimum(1.0, ts / 0.3)
    f1, f2 = PI2 * np.cumsum(98 * sube) / SR, PI2 * np.cumsum(123 * sube) / SR
    si = sum(a * (np.sin(k * f1) + 0.8 * np.sin(k * f2)) for k, a in ((1, 1.0), (2, 0.6), (3, 0.4), (4, 0.2)))
    si = _filtro(si, 60, 700) * np.minimum(1.0, ts / 0.4) * np.minimum(1.0, (ds - ts) / 0.9)
    _poner(mue, si, 10.2, 0.12)
    _poner(mue, _filtro(si, hi=400), 10.9, 0.05)
    _poner(mue, 0.15 * uno(_murmullo(4.0, r, voces=3)), 7.5)    # estibadores que se gritan algo, lejos
    S["amb_nc_muelles"] = _norm(_bucle(mue, 300), 0.45)

    # ---- 18302: Piccola Irpinia: adoquines, una mandolina lejana, voces, pasos y un carro de caballo
    r = np.random.default_rng(18302)
    d, compas = 12.0, 1.5                                        # ocho compases de tres tiempos
    L = int(SR * d)
    acordes = [(57, "m"), (62, "m"), (52, "7"), (57, "m"), (60, "M"), (55, "7"), (60, "M"), (52, "7")]

    def pua(m):
        clave = ("pua", m)
        if clave not in memo:
            dp = 0.18
            f, t = mf(m), _t(dp)
            x = sum((0.65 ** (k - 1)) * (np.sin(PI2 * f * k * t) + np.sin(PI2 * f * k * 1.002 * t + 0.7)) * np.exp(-t / (0.12 / k ** 0.5))
                    for k in range(1, 7) if f * k < 10000)
            memo[clave] = x * np.minimum(1.0, t / 0.001) * np.minimum(1.0, (dp - t) / 0.02)
        return memo[clave]

    md = np.zeros(L)
    notas = melodia(r, acordes, 69, 84, ((0,), (0, 2), (0, 1, 2), (0, 2)))
    for j, (i, s, m) in enumerate(notas):
        fin = notas[j + 1][1] if j + 1 < len(notas) and notas[j + 1][0] == i else 3
        ini, hasta = i * compas + s * compas / 3, i * compas + fin * compas / 3
        k = 0
        while ini + k / 12.0 < hasta - 0.02:                     # el trémolo: la púa que va y viene doce veces por segundo
            pc(md, pua(m), ini + k / 12.0, 0.9 if k % 2 == 0 else 0.7)
            k += 1
    for i, (raiz, q) in enumerate(acordes):                     # la guitarra: el bajo y dos rasgueos por compás
        pc(md, pua(raiz - 12), i * compas, 0.8)
        for p in (1, 2):
            pc(md, _rasgueo([mf(x) for x in tonos(raiz, q, 52, 64)], 0.4, r), i * compas + p * compas / 3, 0.35)
    md = uno(_filtro(md, 300, 3000))
    md = uno(md + 0.4 * sala_c(md, r, 1.2))
    n = L + nb
    le = 0.6 * uno(murmullo(r, n, 10)) + 0.1 * uno(ruido(r, n, 100, 1500))
    for t0, (fa, fb) in ((1.8, (390, 330)), (9.6, (250, 210))):  # alguien que llama desde una ventana: dos sílabas largas, sin palabras
        llamada = np.zeros(int(SR * 1.1))
        for k, (a, b) in enumerate(((fa, fa * 0.97), (fa * 0.97, fb))):
            tv = _t(0.5)
            fase = PI2 * np.cumsum(a + (b - a) * tv / 0.5) / SR
            _poner(llamada, _filtro(sum((0.8 ** h) * np.sin(fase * h) for h in range(1, 10)), 250, 2600) * np.sin(np.pi * tv / 0.5) ** 0.7, k * 0.55)
        _poner(le, uno(llamada), t0, 0.35)
    for k in range(7):                                           # unos tacones sobre los adoquines
        _poner(le, _filtro(r.standard_normal(int(SR * 0.05)), 900, 5000) * _decae(0.05, 0.01, 0.0005), 0.4 + k * 0.55 + r.uniform(-0.02, 0.02), 0.3)
    t0c, dc = 3.5, 6.0                                           # el carro: los cascos del caballo, las llantas de hierro y el eje que chirría

    def cerca(tk):
        return np.sin(np.pi * min(max((tk - t0c) / dc, 0.0), 1.0)) ** 2
    for c in np.arange(t0c, t0c + dc, 0.9):
        for off in (0.0, 0.13, 0.45, 0.58):
            tk = c + off
            if tk < t0c + dc:
                casco = _filtro(r.standard_normal(int(SR * 0.06)), 700, 3500) * _decae(0.06, 0.012, 0.0005) + 0.7 * _seno(r.uniform(650, 900), 0.06) * _decae(0.06, 0.018, 0.0005)
                _poner(le, casco, tk, 0.6 * cerca(tk) * r.uniform(0.7, 1.0))
    tk = t0c
    while tk < t0c + dc:
        _poner(le, _filtro(r.standard_normal(int(SR * 0.05)), 70, 700) * _decae(0.05, 0.015), tk, 0.5 * cerca(tk) * r.uniform(0.4, 1.0))
        tk += r.uniform(0.04, 0.11)
    for c in np.arange(t0c + 0.3, t0c + dc - 0.5, 1.4):
        _poner(le, _barrido(950, 1150, 0.25) * np.sin(np.pi * _t(0.25) / 0.25) ** 2, c, 0.08 * cerca(c))
    S["amb_nc_irpinia"] = _norm(0.35 * md + uno(_bucle(le, 300)), 0.45)

    # ---- 18303: Saltmarsh: el compresor de la fábrica de hielo, el zumbido de la red, goteo, vapor y barriles que ruedan
    r = np.random.default_rng(18303)
    d = 12.0
    L = int(SR * d)
    cm = np.zeros(L)
    for k in range(16):                                          # el compresor de doble efecto: dos golpes por vuelta y sus válvulas
        t0 = k * 0.75
        for off, g in ((0.0, 1.0), (0.375, 0.6)):
            golpe = _seno(52, 0.25) * _decae(0.25, 0.07, 0.004) + 0.6 * _filtro(r.standard_normal(int(SR * 0.25)), 70, 500) * _decae(0.25, 0.04)
            pc(cm, golpe, t0 + off, g)
        for off, g in ((0.2, 0.25), (0.55, 0.18)):
            valvula = (_seno(2100, 0.03) + 0.5 * _seno(3300, 0.03)) * _decae(0.03, 0.006) + 0.4 * _filtro(r.standard_normal(int(SR * 0.03)), 1500, 7000) * _decae(0.03, 0.003)
            pc(cm, valvula, t0 + off, g)
    tm = _t(d)
    cm += 0.12 * (np.sin(PI2 * 60 * tm) + 0.5 * np.sin(PI2 * 120 * tm) + 0.3 * np.sin(PI2 * 180 * tm))   # la red de sesenta ciclos, la americana
    cm = uno(cm)
    n = L + nb
    tt = np.arange(n) / SR
    le = 0.3 * uno(ruido(r, n, 40, 300)) + 0.08 * uno(ruido(r, n, 300, 2000)) * (0.6 + 0.4 * np.sin(PI2 * 6 * tt))
    for t0 in np.arange(0.2, d, 1.1):                           # dos goteras: una en un charco y otra en un cubo
        _poner(le, _barrido(r.uniform(1500, 1900), r.uniform(2300, 2800), 0.05) * _decae(0.05, 0.012), t0 + r.uniform(-0.08, 0.08), r.uniform(0.12, 0.18))
    for t0 in np.arange(0.7, d, 1.7):
        _poner(le, (_barrido(900, 1300, 0.08) + 0.4 * _seno(700, 0.08)) * _decae(0.08, 0.025), t0 + r.uniform(-0.1, 0.1), 0.12)
    for t0, dv in ((2.0, 1.8), (8.3, 1.2)):                     # una válvula que suelta vapor
        tv = _t(dv)
        vapor = _filtro(r.standard_normal(len(tv)), 2500, 9000) * np.minimum(1.0, tv / 0.04) * np.exp(-tv / (dv * 0.6))
        _poner(le, vapor, t0, 0.45)
        _poner(le, _metal(320, 0.3, 0.08, r), t0 - 0.03, 0.15)
    t0b, db = 4.6, 2.6                                           # un barril que rueda por las tablas y choca con los otros
    tv = _t(db)
    rueda = _filtro(r.standard_normal(len(tv)), 60, 450) * (0.6 + 0.4 * np.abs(np.sin(PI2 * 1.1 * tv))) * np.minimum(1.0, tv / 0.3)
    for tk in np.arange(0.1, db, 0.45):
        aro = _filtro(r.standard_normal(int(SR * 0.08)), 150, 1500) * _decae(0.08, 0.02) + 0.6 * _seno(r.uniform(180, 230), 0.08) * _decae(0.08, 0.03)
        _poner(rueda, aro, tk, 0.6)
    _poner(le, rueda, t0b, 0.5)
    choque = _seno(140, 0.6) * _decae(0.6, 0.18, 0.002) + 0.8 * _filtro(r.standard_normal(int(SR * 0.6)), 60, 900) * _decae(0.6, 0.05) + 0.4 * _seno(95, 0.6) * _decae(0.6, 0.25)
    _poner(le, choque, t0b + db - 0.05, 0.8)
    tv = _t(0.9)                                                 # una barra de hielo que baja por la rampa
    _poner(le, _filtro(r.standard_normal(len(tv)), 1200, 6000) * np.sin(np.pi * tv / 0.9) ** 0.5, 10.0, 0.15)
    _poner(le, _filtro(r.standard_normal(int(SR * 0.2)), 100, 1200) * _decae(0.2, 0.04), 10.9, 0.4)
    S["amb_nc_saltmarsh"] = _norm(0.55 * cm + 0.8 * uno(_bucle(le, 300)), 0.45)

    # ---- 18304: Gull Point: las olas, un organillo de feria con su vals, la gente del paseo, risas y tablas
    r = np.random.default_rng(18304)
    d, compas = 12.0, 1.2                                        # diez compases de vals
    L = int(SR * d)
    acordes = [(60, "M"), (60, "M"), (55, "7"), (55, "7"), (55, "7"), (60, "M"), (65, "M"), (60, "M"), (62, "m7"), (55, "7")]

    def tubo(m, dur):
        clave = ("tubo", m, round(dur, 3))
        if clave not in memo:
            f, t = mf(m), _t(dur)
            fase = PI2 * np.cumsum(f * (1 + 0.004 * np.sin(PI2 * 6.0 * t))) / SR
            x = np.sin(fase) + 0.5 * np.sin(2 * fase) + 0.35 * np.sin(3 * fase) + 0.15 * np.sin(4 * fase) + 0.1 * np.sin(5 * fase)
            memo[clave] = x * (0.85 + 0.15 * np.exp(-t / 0.2)) * np.minimum(1.0, t / 0.02) * np.minimum(1.0, np.maximum(0.0, dur - t) / 0.05)
        return memo[clave]

    og = np.zeros(L)
    tiempo = compas / 3
    notas = melodia(r, acordes, 72, 86, ((0,), (0, 2), (0, 1, 2), (0, 1)))
    for j, (i, s, m) in enumerate(notas):
        fin = notas[j + 1][1] if j + 1 < len(notas) and notas[j + 1][0] == i else 3
        dur = (fin - s) * tiempo - 0.03
        pc(og, tubo(m, dur), i * compas + s * tiempo, 0.5)
        pc(og, tubo(m - 12, dur), i * compas + s * tiempo, 0.2)
    for i, (raiz, q) in enumerate(acordes):                     # el «um» del bajo y el «pa, pa» de los acordes, y el bombo
        b = 48 + (raiz - 48) % 12
        pc(og, tubo(b, 0.35), i * compas, 0.45)
        pc(og, _seno(60, 0.3) * _decae(0.3, 0.08) + 0.5 * _filtro(r.standard_normal(int(SR * 0.3)), 50, 400) * _decae(0.3, 0.04), i * compas, 0.5)
        for p in (1, 2):
            for nota in tonos(raiz, q, 60, 67):
                pc(og, tubo(nota, 0.25), i * compas + p * tiempo, 0.15)
    og = uno(_filtro(og, 200, 3500))
    og = uno(og + 0.35 * sala_c(og, r, 1.0))
    n = L + nb
    le = 0.25 * uno(ruido(r, n, 150, 2500))
    for t0 in (0.5, 3.6, 6.8, 9.7):                              # las olas que llegan a la playa bajo el paseo
        dw = 3.0
        tv = _t(dw)
        env = np.minimum(1.0, tv / 1.2) ** 2 * np.exp(-np.maximum(0.0, tv - 1.2) / 0.6)
        ola = _filtro(r.standard_normal(len(tv)), 150, 2500) * env + 0.5 * _filtro(r.standard_normal(len(tv)), 2000, 7000) * env ** 3
        _poner(le, ola, t0, 0.8)
    le += 0.5 * uno(murmullo(r, n, 14))
    for t0, f0 in ((2.3, 290.0), (7.9, 180.0)):                  # alguien que se ríe
        for j in range(6):
            dv = 0.12
            ja = _filtro(_sierra(f0 * (1 - 0.03 * j), dv) + 0.5 * r.standard_normal(int(SR * dv)), 400, 2500) * np.sin(np.pi * _t(dv) / dv)
            _poner(le, ja, t0 + j * 0.17, 0.25 * (1 - 0.12 * j))
    for k in range(8):                                           # pasos sobre las tablas del paseo
        _poner(le, _filtro(r.standard_normal(int(SR * 0.08)), 150, 1200) * _decae(0.08, 0.025), 6.0 + k * 0.5, 0.3)
    _poner(le, gaviota(r, 1500), 4.4, 0.12)
    S["amb_nc_gull"] = _norm(0.3 * og + uno(_bucle(le, 300)), 0.45)

    # ---- 18305: el gramófono: un foxtrot inventado de clarinete y piano, por la bocina, con el crepitar del disco de pizarra
    r = np.random.default_rng(18305)
    d, pulso = 8.0, 0.5                                          # cuatro compases; el disco da una vuelta cada 0,8 segundos
    L = int(SR * d)
    acordes = [(55, "M"), (52, "7"), (57, "7"), (50, "7")]

    def clarinete(m, dur):
        clave = ("clarinete", m, round(dur, 3))
        if clave not in memo:
            f, t = mf(m), _t(dur)
            fase = PI2 * np.cumsum(f * (1 + 0.005 * np.sin(PI2 * 5.5 * t) * np.minimum(1.0, t / 0.15))) / SR
            x = sum(a * np.sin(k * fase) for k, a in ((1, 1.0), (2, 0.05), (3, 0.45), (4, 0.04), (5, 0.25), (7, 0.12)))
            memo[clave] = x * np.minimum(1.0, t / 0.03) * np.minimum(1.0, np.maximum(0.0, dur - t) / 0.06)
        return memo[clave]

    gr = np.zeros(L)
    notas = melodia(r, acordes, 67, 81, ((0, 2, 3, 4, 6), (0, 3, 4, 6), (0, 2, 4, 5, 6), (0, 1, 2, 4, 6)))

    def cuando(i, s):
        return i * 4 * pulso + (s // 2) * pulso + (s % 2) * pulso * 2 / 3
    for j, (i, s, m) in enumerate(notas):
        siguiente = cuando(*notas[j + 1][:2]) if j + 1 < len(notas) else d
        pc(gr, clarinete(m, 0.9 * (siguiente - cuando(i, s))), cuando(i, s), 0.55)
    for i, (raiz, q) in enumerate(acordes):
        b = 43 + (raiz - 43) % 12
        for p in (0, 2):
            pc(gr, piano(b if p == 0 else b + 7, 0.5), i * 4 * pulso + p * pulso, 0.5)
        for p in (1, 3):
            for nota in tonos(raiz, q, 55, 66):
                pc(gr, piano(nota, 0.3), i * 4 * pulso + p * pulso, 0.18)
    gr = _filtro(gr, 350, 3200) + 0.6 * _filtro(gr, 800, 1500, 2)            # la bocina: sin graves ni agudos, y con su nasalidad
    gr = uno(gr) * (1 + 0.04 * np.sin(PI2 * 1.25 * _t(d)))
    cr = np.zeros(L)
    for _ in range(90):                                          # el crepitar del disco
        pc(cr, _filtro(r.standard_normal(int(SR * 0.004)), 1500, 9000), r.uniform(0, d), min(1.0, r.exponential(0.25)))
    for _ in range(6):
        pc(cr, _filtro(r.standard_normal(int(SR * 0.012)), 200, 3000) * _decae(0.012, 0.003, 0.0003), r.uniform(0, d), 1.5)
    for k in range(10):                                          # el roce que vuelve con cada vuelta del disco
        pc(cr, _filtro(r.standard_normal(int(SR * 0.05)), 600, 4000) * np.sin(np.pi * _t(0.05) / 0.05), k * 0.8 + 0.13, 0.5)
    n = L + nb
    soplo = uno(_bucle(ruido(r, n, 2000, 9000), 300)) + 0.5 * uno(_bucle(ruido(r, n, 30, 120), 300))
    S["lugar_nc_gramofono"] = _norm(0.8 * gr + 0.3 * uno(cr) + 0.08 * soplo, 0.5)

    # ---- 18306: la berlina de 1928: cuatro cilindros lentos, ásperos, con el traqueteo de los taqués y de la carrocería
    r = np.random.default_rng(18306)
    tm = _t(1.0)                                                 # un segundo exacto: todo se repite sin corte y el juego le cambia el tono
    x = np.zeros(len(tm))
    for k in range(1, 15):
        x += np.sin(PI2 * 22 * k * tm + r.uniform(0, PI2)) / k ** 1.1
    for k in (1, 3, 5):                                          # los cilindros no empujan igual: media vuelta que cojea
        x += 0.3 * np.sin(PI2 * 11 * k * tm + r.uniform(0, PI2)) / k
    x *= 1.0 + 0.35 * np.sin(PI2 * 11 * tm) + 0.08 * np.sin(PI2 * 2 * tm)
    ex = np.zeros(len(tm))
    for i in range(22):                                          # cada explosión, por un escape sin silenciador moderno
        pc(ex, _filtro(r.standard_normal(int(SR * 0.03)), 60, 900) * _decae(0.03, 0.01, 0.001), i / 22 + r.uniform(-0.002, 0.002), r.uniform(0.7, 1.2))
    for i in range(44):                                          # los taqués
        pc(ex, _filtro(r.standard_normal(int(SR * 0.006)), 2000, 6000) * _decae(0.006, 0.0015, 0.0003), i / 44 + 0.007, 0.12 * r.uniform(0.5, 1.0))
    for i in range(7):                                           # la chapa y los guardabarros que tiemblan
        pc(ex, _filtro(r.standard_normal(int(SR * 0.03)), 300, 1600) * _decae(0.03, 0.008), i / 7 + r.uniform(0, 0.02), 0.25 * r.uniform(0.5, 1.0))
    y = _filtro(uno(x) + 0.9 * uno(ex), 25, 3000)                # el filtro es circular: el segundo sigue empalmando consigo mismo
    S["motor_nc_berlina"] = _norm(np.tanh(y * 1.6), 0.55)

    # ---- 18307: el subfusil de tambor: un disparo grueso y seco, con el golpe del cerrojo detrás
    r = np.random.default_rng(18307)
    d = 0.3
    t = _t(d)
    x = _filtro(r.standard_normal(len(t)), 250, 4500) * _decae(d, 0.035, 0.0006)
    x += 1.1 * _barrido(140, 45, d) * _decae(d, 0.05, 0.001) + 0.5 * _seno(210, d) * _decae(d, 0.035, 0.001)
    x = np.tanh(x * 3)
    cerrojo = sum(a * _seno(f, 0.06, r.uniform(0, 6)) * _decae(0.06, tau, 0.0004) for f, a, tau in ((1750, 1.0, 0.014), (2950, 0.7, 0.01), (4400, 0.4, 0.006)))
    _poner(x, cerrojo + 0.6 * _filtro(r.standard_normal(int(SR * 0.06)), 1500, 7000) * _decae(0.06, 0.004, 0.0003), 0.055, 0.35)
    S["disparo_nc_tambor"] = _norm(_bordes(x, 1), 0.95)

    # ---- 18308: el baúl: la cerradura de latón, las bisagras que crujen, la tapa que cae atrás y tres páginas del diario
    r = np.random.default_rng(18308)
    bau = np.zeros(int(SR * 4.3))
    tv = _t(0.15)
    _poner(bau, _filtro(r.standard_normal(len(tv)), 2000, 7000) * np.sin(np.pi * tv / 0.15), 0.02, 0.12)     # la llave que entra
    for t0, g in ((0.25, 0.5), (0.4, 0.7)):                      # el pestillo de latón, en dos tiempos
        laton = sum(a * _seno(f * r.uniform(0.98, 1.02), 0.4, r.uniform(0, 6)) * _decae(0.4, tau, 0.0004) for f, a, tau in ((2400, 1.0, 0.15), (3700, 0.6, 0.09), (5600, 0.35, 0.05)))
        _poner(bau, laton + 0.8 * _filtro(r.standard_normal(int(SR * 0.4)), 1500, 8000) * _decae(0.4, 0.005, 0.0003), t0, g)
    dc = 1.1                                                     # las bisagras: el roce a tirones del hierro viejo
    tv = _t(dc)
    sierra = _barrido(70, 35, dc, "sierra")
    bisagra = (_filtro(sierra, 500, 1600) + 0.6 * _filtro(sierra, 1800, 3000)) * np.sin(np.pi * tv / dc) ** 0.7
    bisagra += 0.5 * _filtro(_barrido(40, 28, dc, "sierra"), 150, 600) * np.sin(np.pi * tv / dc)          # y la madera que cede
    _poner(bau, bisagra, 0.7, 0.5)
    _poner(bau, _filtro(r.standard_normal(int(SR * 0.3)), 80, 600) * _decae(0.3, 0.05) + 0.7 * _seno(120, 0.3) * _decae(0.3, 0.08), 1.85, 0.6)
    for t0 in (2.1, 2.8, 3.4):                                   # las páginas, de papel seco
        dp = 0.45
        tv = _t(dp)
        aleteo = 0.6 + 0.4 * np.abs(_filtro(r.standard_normal(len(tv)), hi=40)) * 8
        hoja = _filtro(r.standard_normal(len(tv)), 1200, 7000) * np.sin(np.pi * tv / dp) ** 1.5 * aleteo
        for tc in r.uniform(0.05, dp - 0.05, 5):
            _poner(hoja, _filtro(r.standard_normal(int(SR * 0.004)), 2000, 9000), tc, 0.6)
        _poner(hoja, _filtro(r.standard_normal(int(SR * 0.05)), 300, 2000) * _decae(0.05, 0.02), dp - 0.05, 0.6)
        _poner(bau, hoja, t0, 0.35)
    S["nc_baul"] = _norm(_bordes(bau, 20), 0.55)

    # ---- 18309: la sirena grave de un vapor de pasajeros que entra en puerto: dos toques largos, con eco
    r = np.random.default_rng(18309)
    sv = np.zeros(int(SR * 7.8))

    def toque(dt):
        tv = _t(dt)
        sube = 0.94 + 0.06 * np.minimum(1.0, tv / 0.25)          # la presión del vapor que llega
        f1, f2 = PI2 * np.cumsum(82 * sube) / SR, PI2 * np.cumsum(103 * sube) / SR
        x = sum((0.75 ** k) * (np.sin(k * f1) + 0.8 * np.sin(k * f2 + 0.5)) for k in range(1, 9))
        x *= 1 + 0.05 * np.sin(PI2 * 30 * tv)
        x += 0.12 * _filtro(r.standard_normal(len(tv)), 1500, 6000) * (1 + 2 * np.exp(-tv / 0.15))
        return x * np.minimum(1.0, tv / 0.15) * np.minimum(1.0, (dt - tv) / 0.4)
    for t0 in (0.05, 3.5):
        si = _filtro(toque(2.6), 50, 2500)
        _poner(sv, si, t0, 1.0)
        _poner(sv, _filtro(si, hi=900), t0 + 0.55, 0.35)         # el eco en los tinglados del puerto
        _poner(sv, _filtro(si, hi=600), t0 + 1.2, 0.15)
    S["nc_sirena_vapor"] = _norm(_bordes(sv, 20), 0.6)
