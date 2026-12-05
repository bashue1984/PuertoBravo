"""Los sonidos de la vida social y del ocio: los trucos, la acústica de los sitios, los juegos de mesa y el karaoke, el servidor social y la vida social.

Sale de juego/sintesis.py (issue 102, 1.8.5): cada grupo de sonidos en su módulo, con los ayudantes en sintesis_base."""

import numpy as np

from .sintesis_base import *  # noqa: F401,F403


def _sonidos_trucos(S):
    """Los trucos (1.8.2): poner y quitar un truco, una acción al momento, aparecer en otro sitio, el extintor (sintetizado
    aquí, sin grabaciones de nadie), el lanzallamas, dejar una mina, la mina que se arma y el fuego que salta. Cada uno con
    su semilla (9600 a 9608), para no cambiar ningún otro, y sin parecerse a las señales de orientación."""
    r = np.random.default_rng(9600)                              # poner un truco: un arpegio brillante de campanitas que sube
    ac = np.zeros(int(SR * 0.9))
    for k, f0 in enumerate((659.3, 830.6, 987.8, 1318.5)):
        _poner(ac, _nota(f0, 0.45, 0.12, (1, 0.5, 0.3, 0.15)), 0.07 * k, 0.5)
    _poner(ac, _filtro(r.standard_normal(int(SR * 0.4)), 5000, 12000) * np.linspace(0.15, 0.0, int(SR * 0.4)), 0.2)
    S["truco_activar"] = _norm(_bordes(ac, 10), 0.45)
    r = np.random.default_rng(9601)                              # quitar un truco: el mismo brillo, pero baja y se apaga
    de = np.zeros(int(SR * 0.8))
    for k, f0 in enumerate((1318.5, 987.8, 830.6, 659.3)):
        _poner(de, _nota(f0 * 0.98, 0.4, 0.1, (1, 0.3, 0.1)), 0.07 * k, 0.4)
    _poner(de, 0.002 * r.standard_normal(int(SR * 0.3)), 0.0)
    S["truco_desactivar"] = _norm(_bordes(de, 10), 0.4)
    r = np.random.default_rng(9602)                              # una acción al momento: un destello de chispas y un acorde que se abre
    co = np.zeros(int(SR * 1.0))
    for _ in range(40):
        _poner(co, _seno(2000 + 3000 * r.random(), 0.05) * _decae(0.05, 0.015), 0.4 * r.random(), 0.12)
    for f0 in (523.3, 784.0, 1046.5):
        _poner(co, _nota(f0, 0.7, 0.2, (1, 0.3, 0.1)), 0.15, 0.3)
    S["truco_accion"] = _norm(_bordes(co, 10), 0.45)
    r = np.random.default_rng(9603)                              # aparecer en otro sitio: un soplido que se recoge y estalla suave
    tw = _t(0.7)
    te = np.zeros(int(SR * 1.0))
    _poner(te, _filtro(r.standard_normal(len(tw)), 400, 6000) * (tw / 0.7) ** 2 * 0.6, 0.0)
    _poner(te, _barrido(1800, 200, 0.7) * (tw / 0.7) * 0.25, 0.0)
    _poner(te, (_seno(90, 0.3) + 0.6 * _filtro(r.standard_normal(int(SR * 0.3)), 60, 900)) * _decae(0.3, 0.1), 0.68, 0.8)
    S["teletransporte"] = _norm(_bordes(te, 15), 0.5)
    r = np.random.default_rng(9604)                              # extintor: el chasquido de la palanca y un siseo de polvo a presión que se corta
    d = 1.1
    tx = _t(d)
    ex = np.zeros(int(SR * (d + 0.1)))
    _poner(ex, _filtro(r.standard_normal(int(SR * 0.025)), 1500, 7000) * _decae(0.025, 0.005), 0.0, 0.7)
    corte = np.minimum(1.0, (d - tx) / 0.12)
    silb = _filtro(r.standard_normal(len(tx)), 1800, 11000) * (0.8 + 0.2 * np.sin(PI2 * 9 * tx)) * np.minimum(1.0, tx / 0.04) * corte
    _poner(ex, silb + 0.3 * _filtro(r.standard_normal(len(tx)), 200, 900) * corte, 0.03, 0.8)
    S["extintor"] = _norm(_bordes(ex, 10), 0.45)
    r = np.random.default_rng(9605)                              # lanzallamas: la ignición y un rugido de llama grave que ondula
    d = 0.9
    tl = _t(d)
    ru = _filtro(r.standard_normal(len(tl)), 60, 1800) * (1 + 0.4 * np.sin(PI2 * 13 * tl + 2 * np.sin(PI2 * 3 * tl)))
    ru = ru * np.minimum(1.0, tl / 0.05) * np.minimum(1.0, (d - tl) / 0.2)
    la = np.zeros(int(SR * (d + 0.1)))
    _poner(la, _filtro(r.standard_normal(int(SR * 0.06)), 2000, 8000) * _decae(0.06, 0.02), 0.0, 0.5)
    _poner(la, ru + 0.2 * _filtro(r.standard_normal(len(tl)), 3000, 8000) * np.minimum(1.0, (d - tl) / 0.2), 0.03, 1.0)
    S["lanzallamas"] = _norm(_bordes(la, 10), 0.55)
    r = np.random.default_rng(9606)                              # dejar una mina: el golpe metálico contra el suelo y dos clics del seguro
    mc = np.zeros(int(SR * 0.6))
    _poner(mc, (_filtro(r.standard_normal(int(SR * 0.12)), 150, 2500) + 0.5 * _seno(320, 0.12)) * _decae(0.12, 0.04), 0.0, 0.8)
    for t0 in (0.25, 0.36):
        _poner(mc, _filtro(r.standard_normal(int(SR * 0.012)), 3000, 9000) * _decae(0.012, 0.003), t0, 0.6)
    S["mina_colocar"] = _norm(_bordes(mc, 6), 0.45)
    r = np.random.default_rng(9607)                              # la mina se arma: tres pitidos agudos y cortos que se aceleran
    ma = np.zeros(int(SR * 0.5))
    for t0 in (0.0, 0.18, 0.3):
        _poner(ma, _cuadrada(2600, 0.04) * _decae(0.04, 0.02) + 0.001 * r.standard_normal(int(SR * 0.04)), t0, 0.25)
    S["mina_armada"] = _norm(_bordes(_filtro(ma, hi=7000), 6), 0.35)
    r = np.random.default_rng(9608)                              # el fuego salta: un soplo que prende y un crepitar
    fp = np.zeros(int(SR * 1.3))
    tw = _t(0.5)
    _poner(fp, _filtro(r.standard_normal(len(tw)), 100, 2500) * np.sin(np.pi * tw / 0.5) * 0.7, 0.0)
    for _ in range(35):
        _poner(fp, _filtro(r.standard_normal(int(SR * 0.01)), 1500, 7000) * _decae(0.01, 0.003), 0.3 + 0.95 * r.random(), 0.5 * r.random())
    S["fuego_propaga"] = _norm(_bordes(fp, 12), 0.5)


def _sonidos_acustica(S):
    """Las capas del sonido del mundo (1.7.8): cambio de marcha, suspensión, suelas, lluvia según dónde caiga,
    la música y la charla que salen por la puerta de un local y una risa. Con su propia semilla, para no cambiar
    ningún otro sonido, y sin parecerse a ninguna señal de orientación (bordillo, intermitente, lugar_club)."""
    rng = np.random.default_rng(1708)

    def ruido(d):
        return rng.standard_normal(int(SR * d))

    # cambio de marcha: el golpe seco de la palanca y el tirón grave de la transmisión, sin tono que recuerde a un aviso
    ma = np.zeros(int(SR * 0.26))
    _poner(ma, _filtro(ruido(0.03), 1200, 4500) * _decae(0.03, 0.006), 0.0, 0.35)
    _poner(ma, _filtro(ruido(0.2), 40, 260) * _decae(0.2, 0.06, 0.01), 0.02, 1.0)
    S["marcha"] = _norm(ma, 0.35)
    # suspensión: un golpe sordo de ruido grave y el traqueteo corto de los muelles (el bordillo es un tono cuadrado de 85 Hz)
    su = np.zeros(int(SR * 0.34))
    _poner(su, _filtro(ruido(0.22), 30, 180) * _decae(0.22, 0.07, 0.004), 0.0, 1.0)
    for k in range(3):
        _poner(su, _filtro(ruido(0.025), 1500, 3800) * _decae(0.025, 0.007), 0.05 + 0.045 * k, 0.18 / (k + 1))
    S["suspension"] = _norm(su, 0.45)
    # suelas: una capa breve que acompaña al paso del jugador, nunca un segundo paso
    S["suela_bota"] = _norm(_filtro(ruido(0.07), 70, 420) * _decae(0.07, 0.018, 0.001), 0.3)
    sd = _filtro(ruido(0.035), 2500, 7000) * _decae(0.035, 0.005, 0.0005) + 0.4 * _seno(950, 0.035) * _decae(0.035, 0.008, 0.0005)
    S["suela_dura"] = _norm(sd, 0.25)
    S["suela_blanda"] = _norm(_filtro(ruido(0.09), 300, 1400) * np.sin(np.pi * _t(0.09) / 0.09) ** 2, 0.15)

    def gotas(d, n, lo, hi, dur, tau, g):
        x = np.zeros(int(SR * d))
        for t0 in rng.uniform(0, d - dur, n):
            _poner(x, _filtro(ruido(dur), lo, hi) * _decae(dur, tau, 0.0005), t0, g * rng.uniform(0.4, 1.0))
        return x

    # lluvia sobre el asfalto: un siseo denso y brillante, con gotas finas
    ls = _filtro(ruido(4.0), 2000, 10000) * 0.6 + gotas(4.0, 500, 2500, 9000, 0.012, 0.003, 0.9)
    S["lluvia_suelo"] = _norm(_bucle(ls, 300), 0.4)
    # lluvia en los charcos: gotas que caen en agua, con un pequeño «plic» de tono
    lc = _filtro(ruido(4.0), 600, 4000) * 0.35
    for t0 in rng.uniform(0, 3.9, 140):
        f0 = rng.uniform(650, 1500)
        _poner(lc, _barrido(f0, f0 * 1.6, 0.03) * _decae(0.03, 0.01, 0.001), t0, rng.uniform(0.2, 0.5))
    S["lluvia_charco"] = _norm(_bucle(lc, 300), 0.4)
    # lluvia sobre el techo del coche: un tamborileo apagado, más grave
    lv = _filtro(gotas(4.0, 900, 150, 2200, 0.02, 0.006, 1.0) + 0.3 * _filtro(ruido(4.0), 80, 600), hi=2500)
    S["lluvia_cabina"] = _norm(_bucle(lv, 300), 0.4)
    # lluvia sobre un tejado de chapa, oída desde dentro: golpecitos metálicos que resuenan
    lt = 0.25 * _filtro(ruido(4.0), 200, 1200)
    for t0 in rng.uniform(0, 3.85, 260):
        f0 = rng.uniform(1600, 4200)
        _poner(lt, _seno(f0, 0.05) * _decae(0.05, 0.012, 0.0005), t0, rng.uniform(0.08, 0.25))
    S["lluvia_chapa"] = _norm(_bucle(lt, 300), 0.35)

    # música de un local, oída desde la calle: un bajo con melodía y acordes a 96 por minuto, apagados por la pared.
    # Tiene notas y no lleva el bombo a negras ni las copas de lugar_club, la señal del club, para no confundirse con ella.
    pulso = 60.0 / 96
    ml = np.zeros(int(SR * pulso * 8))
    bajo = (110.0, 110.0, 130.8, 98.0, 87.3, 87.3, 98.0, 130.8)       # la, do, sol, fa
    for k, f0 in enumerate(bajo):
        _poner(ml, _nota(f0, pulso * 0.9, 0.2, (1, 0.5, 0.2)), k * pulso, 0.9)
        if k % 2 == 1:                                                     # acorde a contratiempo
            acorde = sum(_nota(f0 * m, pulso * 0.4, 0.08, (1, 0.3)) for m in (2.0, 2.52, 3.0))
            _poner(ml, acorde, k * pulso + pulso * 0.5, 0.35)
        if k % 4 == 0:
            _poner(ml, _barrido(80, 50, 0.15) * _decae(0.15, 0.05), k * pulso, 0.6)
    S["musica_local"] = _norm(_bucle(_filtro(ml, hi=900), 60), 0.4)

    def vocal(f0, f1, d, formantes, tau):
        x = _barrido(f0, f1, d, "sierra")
        return sum(_filtro(x, fo * 0.8, fo * 1.25, 6) for fo in formantes) * _decae(d, tau, 0.02)

    # charla dentro de un local: varias voces a la vez, más cerca y más claras que el murmullo de la calle, y alguna taza
    ch = np.zeros(int(SR * 6.0))
    for t0 in np.arange(0.0, 5.6, 0.22):
        f0 = rng.uniform(105, 240)
        d = rng.uniform(0.18, 0.4)
        _poner(ch, vocal(f0, f0 * rng.uniform(0.8, 1.15), d, (rng.uniform(450, 750), rng.uniform(1200, 1900)), d * 0.6),
               t0 + rng.uniform(0, 0.15), rng.uniform(0.3, 0.7))
    for t0 in (1.7, 4.3):
        _poner(ch, _nota(3100, 0.2, 0.04, (1, 0.5)), t0, 0.15)
    S["charla"] = _norm(_bucle(_filtro(ch, 150, 3500), 200), 0.3)
    # risa: cinco «ja» que bajan de tono
    ri = np.zeros(int(SR * 0.85))
    for k in range(5):
        f0 = 260 - 18 * k
        _poner(ri, vocal(f0, f0 * 0.92, 0.11, (800, 1300), 0.05), 0.14 * k, 1.0 - 0.12 * k)
    S["risa"] = _norm(ri, 0.45)


def _sonidos_ocio_mesa(S):
    """Los juegos de mesa, el karaoke y los torneos (1.8.3, ocio_mesa.py, mesa_ajedrez.py, karaoke.py y torneos.py): barajar,
    repartir, la carta en la mesa, el cante, el dado, la ficha que avanza, come o llega a la meta, la pieza de ajedrez que se
    mueve o come y el jaque, el órdago, los aplausos y los abucheos, las tres notas del karaoke (grave a la izquierda, media
    en el centro y aguda a la derecha) con el fallo, las tres bases (rumba, balada y rock, de ocho pulsos exactos para que
    empalmen) y la sintonía de los torneos. Cada uno con su semilla (10600 a 10621), para no cambiar ningún otro."""
    def golpe_carta(r, d=0.05, lo=900, hi=7000):
        return _filtro(r.standard_normal(int(SR * d)), lo, hi) * _decae(d, d / 4, 0.001)

    r = np.random.default_rng(10600)                             # barajar: el riffle, decenas de cartas que caen rápidas, y el golpe del mazo al cuadrarlo
    ba = np.zeros(int(SR * 1.3))
    t0 = 0.05
    for k in range(38):
        _poner(ba, golpe_carta(r, 0.012, 1500, 8000), t0, 0.35 + 0.3 * r.random())
        t0 += 0.022 + 0.006 * r.random()
    _poner(ba, _filtro(r.standard_normal(int(SR * 0.08)), 200, 2500) * _decae(0.08, 0.02, 0.001), 1.12, 1.0)
    S["mesa_barajar"] = _norm(_bordes(ba, 6), 0.55)
    r = np.random.default_rng(10601)                             # repartir: varias cartas que se deslizan por el tapete, una tras otra
    re_ = np.zeros(int(SR * 1.2))
    for k in range(6):
        d = 0.09
        ts = _t(d)
        roce = _filtro(r.standard_normal(len(ts)), 2500, 9000) * np.sin(np.pi * ts / d) ** 2
        _poner(re_, roce, 0.04 + 0.18 * k, 0.5)
        _poner(re_, golpe_carta(r, 0.03, 600, 4000), 0.04 + 0.18 * k + d * 0.9, 0.4)
    S["mesa_repartir"] = _norm(_bordes(re_, 6), 0.5)
    r = np.random.default_rng(10602)                             # la carta en la mesa: un roce corto y el golpe seco del cartón sobre el tapete
    ca = np.zeros(int(SR * 0.3))
    ts = _t(0.06)
    _poner(ca, _filtro(r.standard_normal(len(ts)), 3000, 9000) * np.sin(np.pi * ts / 0.06), 0.0, 0.35)
    _poner(ca, golpe_carta(r, 0.08, 400, 3500), 0.05, 1.0)
    S["mesa_carta"] = _norm(_bordes(ca, 4), 0.55)
    r = np.random.default_rng(10603)                             # el cante: dos cartas que se golpean contra la mesa y dos notas que suben, lo bueno
    ct = np.zeros(int(SR * 0.9))
    _poner(ct, golpe_carta(r, 0.07, 400, 3500), 0.0, 1.0)
    _poner(ct, golpe_carta(r, 0.07, 400, 3500), 0.12, 0.9)
    _poner(ct, _nota(784.0, 0.35, 0.14), 0.3, 0.45)
    _poner(ct, _nota(1175.0, 0.4, 0.16), 0.45, 0.45)
    S["mesa_cante"] = _norm(_bordes(ct, 6), 0.55)
    r = np.random.default_rng(10604)                             # el dado: agitado en el cubilete y tres botes que se paran sobre el tablero
    da = np.zeros(int(SR * 1.0))
    for k in range(7):
        _poner(da, _filtro(r.standard_normal(int(SR * 0.02)), 1200, 6000) * _decae(0.02, 0.005, 0.001), 0.02 + 0.045 * k + 0.01 * r.random(), 0.5)
    t0, g = 0.42, 1.0
    for k in range(4):
        bote = _filtro(r.standard_normal(int(SR * 0.04)), 700, 5000) * _decae(0.04, 0.008, 0.0005) + 0.4 * _seno(1800 + 200 * k, 0.04) * _decae(0.04, 0.01)
        _poner(da, bote, t0, g)
        t0 += 0.16 * (0.65 ** k)
        g *= 0.6
    S["mesa_dado"] = _norm(_bordes(da, 4), 0.55)
    r = np.random.default_rng(10605)                             # la ficha que avanza: unos toquecitos de plástico, casilla a casilla
    av = np.zeros(int(SR * 0.6))
    for k in range(5):
        tq = _filtro(r.standard_normal(int(SR * 0.015)), 2000, 8000) * _decae(0.015, 0.003, 0.0005) + 0.5 * _seno(2400 + 120 * k, 0.015) * _decae(0.015, 0.004)
        _poner(av, tq, 0.02 + 0.1 * k, 0.6 + 0.08 * k)
    S["parchis_avanza"] = _norm(_bordes(av, 4), 0.45)
    r = np.random.default_rng(10606)                             # comer: un golpe fuerte de ficha contra ficha y otra que se aleja rodando hacia su casa, bajando
    co = np.zeros(int(SR * 1.1))
    _poner(co, _filtro(r.standard_normal(int(SR * 0.05)), 600, 6000) * _decae(0.05, 0.01, 0.0005) + 0.6 * _seno(1500, 0.05) * _decae(0.05, 0.015), 0.0, 1.0)
    for k in range(10):
        _poner(co, _filtro(r.standard_normal(int(SR * 0.012)), 1500, 6000) * _decae(0.012, 0.003, 0.0005), 0.12 + 0.07 * k, 0.6 * (1 - k / 11.0))
    tb = _t(0.6)
    _poner(co, np.sin(PI2 * np.cumsum(700 - 400 * tb / 0.6) / SR) * np.exp(-tb / 0.3) * 0.4, 0.15, 0.5)
    S["parchis_come"] = _norm(_bordes(co, 6), 0.55)
    r = np.random.default_rng(10607)                             # llegar a la meta: la ficha que entra y un arpegio corto que sube
    me = np.zeros(int(SR * 1.0))
    _poner(me, _filtro(r.standard_normal(int(SR * 0.02)), 2000, 8000) * _decae(0.02, 0.005, 0.0005), 0.0, 0.6)
    for k, f in enumerate((523.3, 659.3, 784.0, 1046.5)):
        _poner(me, _nota(f, 0.4, 0.15), 0.08 + 0.09 * k, 0.4)
    S["parchis_casa"] = _norm(_bordes(me, 6), 0.5)
    r = np.random.default_rng(10608)                             # la pieza de ajedrez que se posa: madera hueca con fieltro, un toc grave
    aj = np.zeros(int(SR * 0.35))
    toc = (_seno(420, 0.12) + 0.4 * _seno(1130, 0.12)) * _decae(0.12, 0.03, 0.001) + 0.3 * _filtro(r.standard_normal(int(SR * 0.12)), 300, 2500) * _decae(0.12, 0.01, 0.0005)
    _poner(aj, _filtro(r.standard_normal(int(SR * 0.05)), 1500, 6000) * np.sin(np.pi * _t(0.05) / 0.05) * 0.2, 0.0, 1.0)
    _poner(aj, toc, 0.04, 1.0)
    S["ajedrez_mueve"] = _norm(_bordes(aj, 4), 0.5)
    r = np.random.default_rng(10609)                             # comer en el ajedrez: dos tocs de madera, uno contra otro, y la pieza comida que se retira deslizando
    ac = np.zeros(int(SR * 0.7))
    for k, (f, g) in enumerate(((520.0, 0.8), (380.0, 1.0))):
        toc = (_seno(f, 0.12) + 0.4 * _seno(f * 2.7, 0.12)) * _decae(0.12, 0.025, 0.001)
        _poner(ac, toc, 0.02 + 0.09 * k, g)
    ts = _t(0.3)
    _poner(ac, _filtro(r.standard_normal(len(ts)), 900, 5000) * np.sin(np.pi * ts / 0.3) ** 2 * 0.3, 0.3, 1.0)
    S["ajedrez_captura"] = _norm(_bordes(ac, 6), 0.55)
    r = np.random.default_rng(10610)                             # jaque: dos campanadas de aviso, la segunda más aguda y tensa
    ja = np.zeros(int(SR * 1.0))
    for k, f in enumerate((880.0, 1244.5)):
        x = sum(a * _seno(f * m, 0.6) for a, m in ((1.0, 1.0), (0.5, 2.76), (0.25, 5.4)))
        _poner(ja, x * _decae(0.6, 0.2, 0.002), 0.02 + 0.22 * k, 0.6)
    S["ajedrez_jaque"] = _norm(_bordes(ja, 6), 0.55)
    r = np.random.default_rng(10611)                             # el órdago: un puñetazo en la mesa que hace saltar los vasos y un acorde grave de tensión
    od = np.zeros(int(SR * 1.3))
    _poner(od, _filtro(r.standard_normal(int(SR * 0.15)), 50, 900) * _decae(0.15, 0.04, 0.001) + _seno(70, 0.15) * _decae(0.15, 0.06), 0.0, 1.0)
    for k in range(3):
        _poner(od, (_seno(2600 + 400 * k, 0.15) + 0.5 * _seno(4100 + 300 * k, 0.15)) * _decae(0.15, 0.05, 0.001), 0.03 + 0.02 * k, 0.15)
    for f in (110.0, 130.8, 155.6):
        _poner(od, _nota(f, 1.0, 0.45, (1, 0.6, 0.3, 0.15)), 0.2, 0.3)
    S["mus_ordago"] = _norm(_bordes(od, 8), 0.6)
    r = np.random.default_rng(10612)                             # aplausos: un bar entero que aplaude, cientos de palmadas sueltas que crecen y se apagan
    n = 2.6
    ap = np.zeros(int(SR * n))
    for k in range(420):
        t0 = r.uniform(0.0, n - 0.1)
        env = np.sin(np.pi * min(1.0, t0 / n)) ** 0.6
        palma = _filtro(r.standard_normal(int(SR * 0.025)), 700 + 900 * r.random(), 6000) * _decae(0.025, 0.006, 0.0005)
        _poner(ap, palma, t0, env * (0.3 + 0.4 * r.random()))
    S["aplausos"] = _norm(_bordes(ap, 30), 0.55)
    r = np.random.default_rng(10613)                             # abucheos: voces graves que bajan en un «uuuh» largo y algún silbido
    ab = np.zeros(int(SR * 2.2))
    for k in range(9):
        d = r.uniform(1.0, 1.8)
        ts = _t(d)
        f0 = r.uniform(140, 260) * (1 - 0.18 * ts / d) + 4 * np.sin(PI2 * r.uniform(4, 7) * ts)
        fase = PI2 * np.cumsum(f0) / SR
        voz = _filtro(sum(np.sin(m * fase) / m for m in range(1, 8)), 200, 900)
        _poner(ab, voz * np.sin(np.pi * ts / d) ** 1.5, r.uniform(0.0, 0.4), 0.3)
    ts = _t(0.5)
    _poner(ab, np.sin(PI2 * np.cumsum(2400 - 900 * ts / 0.5) / SR) * np.sin(np.pi * ts / 0.5) * 0.2, 1.3, 1.0)
    S["abucheos"] = _norm(_bordes(ab, 20), 0.5)
    for semilla, nombre, f in ((10614, "karaoke_izq", 330.0), (10615, "karaoke_centro", 523.3), (10616, "karaoke_der", 880.0)):
        r = np.random.default_rng(semilla)                       # las notas: grave a la izquierda, media en el centro y aguda a la derecha, timbre de campanita
        d = 0.32
        x = (_seno(f, d) + 0.35 * _seno(f * 2, d) + 0.12 * _seno(f * 3.01, d)) * _decae(d, 0.11, 0.002)
        x += 0.05 * _filtro(r.standard_normal(len(x)), 3000, 9000) * _decae(d, 0.01, 0.0005)
        S[nombre] = _norm(_bordes(x, 4), 0.6)
    r = np.random.default_rng(10617)                             # el fallo del karaoke: un zumbido desafinado que baja, como un micro que se acopla mal
    d = 0.3
    ts = _t(d)
    fa = _sierra(196, d) * 0.5 + _sierra(207, d) * 0.5
    fa = _filtro(fa, 150, 2000) * np.exp(-ts / 0.15)
    S["karaoke_fallo"] = _norm(_bordes(fa, 4), 0.4)

    def base(semilla, bpm, acordes, estilo):
        """Ocho pulsos exactos, para que el bucle empalme con el ritmo: bajo, acordes y percusión, sin melodía ni letra."""
        rr = np.random.default_rng(semilla)
        pulso = 60.0 / bpm
        out = np.zeros(int(round(SR * pulso * 8)))
        for k in range(8):
            raiz = acordes[(k // 2) % len(acordes)]
            t0 = k * pulso
            bajo = (_seno(raiz / 2, pulso * 0.9) + 0.3 * _seno(raiz, pulso * 0.9)) * _decae(pulso * 0.9, pulso * 0.35, 0.005)
            _poner(out, bajo, t0, 0.5)
            if estilo == "balada":
                if k % 2 == 0:
                    for m in (1.0, 1.26, 1.5):
                        _poner(out, _nota(raiz * m, pulso * 1.9, pulso * 0.9, (1, 0.3, 0.1)), t0, 0.12)
                cl = _filtro(rr.standard_normal(int(SR * 0.04)), 2000, 8000) * _decae(0.04, 0.008, 0.0005)
                _poner(out, cl, t0 + (pulso / 2 if k % 2 else 0), 0.08)
            elif estilo == "rumba":
                for sub in (0.0, 0.5, 0.75):                      # el rasgueo de la guitarra
                    for m in (1.0, 1.26, 1.5, 2.0):
                        _poner(out, _nota(raiz * m, pulso * 0.3, pulso * 0.1, (1, 0.5, 0.2)), t0 + sub * pulso + 0.004 * m, 0.06)
                palma = _filtro(rr.standard_normal(int(SR * 0.03)), 1000, 6000) * _decae(0.03, 0.007, 0.0005)
                if k % 2:
                    _poner(out, palma, t0, 0.35)
                _poner(out, _filtro(rr.standard_normal(int(SR * 0.08)), 60, 300) * _decae(0.08, 0.03, 0.001), t0, 0.3 if k % 2 == 0 else 0.0)
            else:                                                 # rock: bombo, caja y una quinta distorsionada
                _poner(out, (_seno(60, 0.15) * _decae(0.15, 0.05, 0.001)), t0, 0.6 if k % 2 == 0 else 0.0)
                if k % 2:
                    _poner(out, _filtro(rr.standard_normal(int(SR * 0.12)), 800, 7000) * _decae(0.12, 0.04, 0.001), t0, 0.35)
                riff = np.tanh(3 * (_sierra(raiz, pulso * 0.45) + _sierra(raiz * 1.5, pulso * 0.45))) * _decae(pulso * 0.45, pulso * 0.3, 0.003)
                _poner(out, _filtro(riff, 80, 2500), t0, 0.12)
                _poner(out, _filtro(rr.standard_normal(int(SR * 0.02)), 6000, 12000) * _decae(0.02, 0.005, 0.0005), t0 + pulso / 2, 0.15)
        return _norm(out, 0.55)
    S["karaoke_base_1"] = base(10618, 100, (220.0, 196.0, 174.6, 164.8), "rumba")
    S["karaoke_base_2"] = base(10619, 76, (261.6, 220.0, 174.6, 196.0), "balada")
    S["karaoke_base_3"] = base(10620, 126, (164.8, 164.8, 196.0, 220.0), "rock")
    r = np.random.default_rng(10621)                             # la sintonía de los torneos: un redoble corto y tres notas de trompeta que suben
    to = np.zeros(int(SR * 1.5))
    for k in range(10):
        _poner(to, _filtro(r.standard_normal(int(SR * 0.03)), 900, 6000) * _decae(0.03, 0.008, 0.0005), 0.02 + 0.035 * k, 0.25 + 0.04 * k)
    for k, (f, d) in enumerate(((523.3, 0.18), (659.3, 0.18), (784.0, 0.6))):
        x = sum(a * _seno(f * m, d) for a, m in ((1.0, 1), (0.7, 2), (0.45, 3), (0.25, 4))) * np.minimum(1.0, _t(d) / 0.02) * np.minimum(1.0, (d - _t(d)) / 0.06)
        _poner(to, x, 0.42 + 0.2 * k, 0.35)
    S["torneo_anuncio"] = _norm(_bordes(to, 6), 0.55)


def _sonidos_servidor_social(S):
    """La calle entre jugadores en un servidor (1.8.3, social_red.py): el papel de una nota que alguien dejó, el eco de quien
    cayó, el apretón de manos de un trato de la lonja, la sintonía del boletín económico, la radio pirata que se cuela en
    el dial y el cierre de un suceso de temporada. Todo sintetizado aquí. Cada uno con su semilla (10800 a 10805), para no
    cambiar ningún otro."""
    r = np.random.default_rng(10800)                             # una nota: un papel que se desdobla, dos crujidos secos y un roce
    no = np.zeros(int(SR * 0.9))
    for t0, g in ((0.0, 0.8), (0.18, 1.0), (0.33, 0.6)):
        d = 0.09
        t = _t(d)
        cr = _filtro(r.standard_normal(len(t)), 1800, 7000) * np.exp(-t / 0.025) * (0.6 + 0.4 * r.random(len(t)))
        _poner(no, cr, t0, g)
    ts = _t(0.4)
    _poner(no, _filtro(r.standard_normal(len(ts)), 900, 4000) * np.sin(np.pi * ts / 0.4) ** 2, 0.42, 0.35)
    S["social_nota"] = _norm(_bordes(no, 6), 0.5)
    r = np.random.default_rng(10801)                             # un eco: un golpe sordo lejano que se repite cada vez más flojo, con un soplo frío
    ec = np.zeros(int(SR * 2.2))
    d = 0.35
    t = _t(d)
    golpe = (np.sin(PI2 * np.cumsum(110 - 50 * t / d) / SR) + 0.4 * _filtro(r.standard_normal(len(t)), 80, 900)) * np.exp(-t / 0.1)
    for k in range(5):
        _poner(ec, _filtro(golpe, 60, 1500 - 220 * k), 0.02 + 0.32 * k, 0.9 * 0.55 ** k)
    tv = _t(2.0)
    _poner(ec, _filtro(r.standard_normal(len(tv)), 300, 1200) * np.sin(np.pi * tv / 2.0) ** 2, 0.1, 0.12)
    S["social_eco"] = _norm(_bordes(ec, 10), 0.45)
    r = np.random.default_rng(10802)                             # un trato de la lonja: dos palmas que se chocan y un tintineo de monedas
    tr_ = np.zeros(int(SR * 0.9))
    for t0 in (0.0, 0.12):
        d = 0.05
        t = _t(d)
        _poner(tr_, _filtro(r.standard_normal(len(t)), 500, 3500) * np.exp(-t / 0.012), t0, 0.8)
    for k in range(5):
        f = r.uniform(2800, 4200)
        _poner(tr_, (_seno(f, 0.18) + 0.5 * _seno(f * 1.5, 0.18)) * _decae(0.18, 0.05), 0.3 + 0.07 * k + r.uniform(0, 0.02), 0.25)
    S["social_trato"] = _norm(_bordes(tr_, 6), 0.5)
    r = np.random.default_rng(10803)                             # la sintonía del boletín: un teletipo que repiquetea y tres notas de campanilla
    bo = np.zeros(int(SR * 1.8))
    for k in range(14):
        d = 0.025
        t = _t(d)
        _poner(bo, _filtro(r.standard_normal(len(t)), 2000, 6000) * np.exp(-t / 0.006), 0.02 + 0.055 * k + r.uniform(0, 0.012), 0.5)
    for k, f in enumerate((784.0, 988.0, 1175.0)):
        nota = _seno(f, 0.6) + 0.25 * _seno(2 * f, 0.6) + 0.1 * _seno(3.01 * f, 0.6)
        _poner(bo, nota * _decae(0.6, 0.25), 0.85 + 0.16 * k, 0.55)
    S["boletin_radio"] = _norm(_bordes(bo, 8), 0.5)
    r = np.random.default_rng(10804)                             # la radio pirata: el dial que se mueve entre interferencias y un tono que se engancha
    rp = np.zeros(int(SR * 1.6))
    t = _t(1.0)
    barrido = np.sin(PI2 * np.cumsum(400 + 1800 * np.abs(np.sin(PI2 * 1.3 * t))) / SR)
    ruido = _filtro(r.standard_normal(len(t)), 800, 6000) * (0.6 + 0.4 * np.sin(PI2 * 17 * t))
    _poner(rp, (0.35 * barrido + ruido) * np.sin(np.pi * t / 1.0) ** 0.5, 0.0, 0.5)
    t2 = _t(0.6)
    tono = np.sign(np.sin(PI2 * 523.0 * t2)) * 0.3 + np.sin(PI2 * 1046.0 * t2) * 0.4
    _poner(rp, _filtro(tono, 300, 3000) * np.minimum(1.0, t2 / 0.02) * np.exp(-t2 / 0.4), 0.95, 0.6)
    S["radio_pirata"] = _norm(_bordes(rp, 8), 0.5)
    r = np.random.default_rng(10805)                             # se acaba un suceso: un ruido de dial que se corta y dos notas que bajan, de cierre
    fi = np.zeros(int(SR * 1.4))
    t = _t(0.3)
    _poner(fi, _filtro(r.standard_normal(len(t)), 900, 5000) * np.exp(-t / 0.08), 0.0, 0.5)
    for k, f in enumerate((659.0, 494.0)):
        nota = _seno(f, 0.7) + 0.3 * _seno(2 * f, 0.7) + 0.15 * _seno(3 * f, 0.7)
        _poner(fi, nota * _decae(0.7, 0.3), 0.3 + 0.28 * k, 0.6)
    S["temporada_fin"] = _norm(_bordes(fi, 8), 0.5)


def _sonidos_social_foro(S):
    """La vida social del foro (1.8.3, social_foro.py y sus módulos): el coche que te deja tu pareja y el que devuelves, el
    dinero para el sueño de alguien y el sueño cumplido, y dormir en la calle: echarte, el frío o la lluvia, la policía que
    te despierta, el robo y la manta de alguien amable. Todo sintetizado aquí. Cada uno con su semilla (18470 a 18478)."""
    def tintineo(r, n):                                          # un llavero: notas metálicas sueltas, agudas y desafinadas
        out = np.zeros(int(SR * (0.03 * n + 0.45)))
        for k in range(n):
            f = r.uniform(2400, 5400)
            nota = _seno(f, 0.3) + 0.5 * _seno(f * 1.47, 0.3) + 0.3 * _seno(f * 2.11, 0.3)
            _poner(out, nota * _decae(0.3, r.uniform(0.03, 0.07), 0.001), k * r.uniform(0.02, 0.05), r.uniform(0.3, 0.6))
        return out

    def pitido(f, d=0.09):                                       # el mando del coche: un pitido corto y limpio
        return (_seno(f, d) + 0.3 * _seno(2 * f, d)) * np.minimum(1.0, _t(d) / 0.005) * np.minimum(1.0, (d - _t(d)) / 0.01)

    def roce(r, d, lo, hi):                                      # un ruido filtrado que sube y baja: tela, cartón, viento
        t = _t(d)
        return _filtro(r.standard_normal(len(t)), lo, hi) * np.sin(np.pi * t / d) ** 2

    r = np.random.default_rng(18470)                             # te deja su coche: el llavero, dos pitidos del mando y dos notas que suben
    cp = np.zeros(int(SR * 1.6))
    _poner(cp, tintineo(r, 6), 0.02, 0.9)
    _poner(cp, pitido(1900), 0.55, 0.5)
    _poner(cp, pitido(1900), 0.72, 0.5)
    _poner(cp, _nota(523.0, 0.5, 0.2), 1.0, 0.35)
    _poner(cp, _nota(659.0, 0.5, 0.25), 1.15, 0.35)
    S["coche_prestado"] = _norm(_bordes(cp, 8), 0.55)
    r = np.random.default_rng(18471)                             # lo devuelves: el coche que se cierra con un pitido y las llaves en una mano
    cd = np.zeros(int(SR * 1.3))
    _poner(cd, _filtro(r.standard_normal(int(SR * 0.2)), 70, 900) * _decae(0.2, 0.04) + 0.6 * _seno(90, 0.2) * _decae(0.2, 0.05), 0.02, 0.9)
    _poner(cd, pitido(1500, 0.14), 0.35, 0.45)
    _poner(cd, tintineo(r, 4), 0.7, 0.6)
    _poner(cd, _filtro(r.standard_normal(int(SR * 0.07)), 400, 2500) * _decae(0.07, 0.02), 0.95, 0.3)
    S["coche_devuelto"] = _norm(_bordes(cd, 8), 0.5)
    r = np.random.default_rng(18472)                             # dinero para su sueño: billetes que se cuentan y dos notas cálidas
    sa = np.zeros(int(SR * 1.6))
    for k in range(5):
        b = _filtro(r.standard_normal(int(SR * 0.07)), 1800, 7000) * _decae(0.07, 0.018)
        _poner(sa, b, 0.02 + 0.12 * k + r.uniform(0, 0.02), 0.5)
    _poner(sa, _nota(392.0, 0.7, 0.3), 0.75, 0.4)
    _poner(sa, _nota(494.0, 0.7, 0.35), 0.92, 0.4)
    S["sueno_ayuda"] = _norm(_bordes(sa, 8), 0.5)
    r = np.random.default_rng(18473)                             # un sueño cumplido: una campanilla y cuatro notas que suben y se quedan sonando
    sc = np.zeros(int(SR * 2.6))
    _poner(sc, (_seno(2093.0, 1.0) + 0.4 * _seno(3140.0, 1.0)) * _decae(1.0, 0.35, 0.001), 0.02, 0.3)
    for k, f in enumerate((523.0, 659.0, 784.0, 1047.0)):
        _poner(sc, _nota(f, 1.4 - 0.2 * k, 0.45), 0.25 + 0.18 * k, 0.4)
    S["sueno_cumplido"] = _norm(_bordes(sc, 12), 0.55)
    r = np.random.default_rng(18474)                             # echarte en la calle: cartones que se extienden, la ropa que roza, un suspiro y el tráfico lejos
    ca = np.zeros(int(SR * 3.0))
    _poner(ca, _filtro(r.standard_normal(int(SR * 3.0)), 60, 400) * 0.12, 0.0, 1.0)                 # el tráfico lejano
    _poner(ca, roce(r, 0.35, 300, 2500), 0.1, 0.7)
    _poner(ca, _filtro(r.standard_normal(int(SR * 0.12)), 80, 900) * _decae(0.12, 0.03), 0.48, 0.6)  # el cartón en el suelo
    _poner(ca, roce(r, 0.6, 600, 4000), 0.8, 0.35)
    ts = _t(1.1)
    suspiro = _filtro(r.standard_normal(len(ts)), 300, 1800) * np.sin(np.pi * ts / 1.1) ** 1.5 * (1 - 0.5 * ts / 1.1)
    _poner(ca, suspiro, 1.6, 0.45)
    S["calle_acostarse"] = _norm(_bordes(ca, 15), 0.5)
    r = np.random.default_rng(18475)                             # frío o lluvia: el viento que silba, gotas en el cartón y un tiritón
    cf = np.zeros(int(SR * 2.6))
    tv = _t(2.5)
    viento = _filtro(r.standard_normal(len(tv)), 500, 1600) * (0.5 + 0.5 * np.sin(PI2 * 0.6 * tv)) * np.sin(np.pi * tv / 2.5)
    _poner(cf, viento, 0.0, 0.6)
    for _ in range(18):
        g = _filtro(r.standard_normal(int(SR * 0.03)), 1500, 6000) * _decae(0.03, 0.006, 0.001)
        _poner(cf, g, r.uniform(0.1, 2.3), r.uniform(0.15, 0.4))
    tt = _t(0.5)
    tiriton = _filtro(r.standard_normal(len(tt)), 200, 1500) * (0.5 + 0.5 * np.sign(np.sin(PI2 * 14 * tt))) * np.sin(np.pi * tt / 0.5)
    _poner(cf, tiriton, 1.7, 0.4)
    S["calle_frio"] = _norm(_bordes(cf, 15), 0.5)
    r = np.random.default_rng(18476)                             # la policía te despierta: dos golpes de linterna en el banco, la radio y un aviso
    po = np.zeros(int(SR * 2.0))
    for k in range(2):
        golpe = (_seno(820, 0.12) + 0.5 * _seno(1310, 0.12)) * _decae(0.12, 0.025, 0.001) + _filtro(r.standard_normal(int(SR * 0.12)), 500, 4000) * _decae(0.12, 0.01)
        _poner(po, golpe, 0.02 + 0.22 * k, 0.7)
    tr_ = _t(0.7)
    radio = _filtro(r.standard_normal(len(tr_)), 1200, 3500) * (0.4 + 0.6 * (r.random(len(tr_)) > 0.6)) * np.sin(np.pi * tr_ / 0.7)
    _poner(po, radio, 0.6, 0.35)
    _poner(po, pitido(880, 0.12), 1.4, 0.35)
    _poner(po, pitido(660, 0.18), 1.56, 0.35)
    S["calle_policia"] = _norm(_bordes(po, 8), 0.55)
    r = np.random.default_rng(18477)                             # el robo: una cremallera despacio, pasos que se van corriendo y dos notas que caen
    ro = np.zeros(int(SR * 2.4))
    tz = _t(0.6)
    dientes = 0.3 + 0.7 * (np.sin(PI2 * np.cumsum(40 + 30 * tz / 0.6) / SR) > 0.6)
    _poner(ro, _filtro(r.standard_normal(len(tz)), 2000, 7000) * dientes * np.sin(np.pi * tz / 0.6), 0.05, 0.45)
    for k in range(7):
        paso = _filtro(r.standard_normal(int(SR * 0.06)), 100, 1200) * _decae(0.06, 0.015)
        _poner(ro, paso, 0.85 + 0.15 * k, 0.7 * (1 - k / 8))
    _poner(ro, _nota(440.0, 0.4, 0.15), 1.9, 0.3)
    _poner(ro, _nota(349.0, 0.45, 0.2), 2.05, 0.3)
    S["calle_robo"] = _norm(_bordes(ro, 10), 0.55)
    r = np.random.default_rng(18478)                             # la manta: una tela grande que se despliega encima y dos notas suaves
    ma = np.zeros(int(SR * 1.8))
    _poner(ma, roce(r, 0.7, 200, 2200), 0.02, 0.7)
    _poner(ma, _filtro(r.standard_normal(int(SR * 0.25)), 80, 700) * _decae(0.25, 0.08), 0.6, 0.4)
    _poner(ma, _nota(587.0, 0.7, 0.3, arm=(1, 0.2)), 0.9, 0.3)
    _poner(ma, _nota(740.0, 0.8, 0.35, arm=(1, 0.2)), 1.05, 0.3)
    S["calle_manta"] = _norm(_bordes(ma, 12), 0.45)
