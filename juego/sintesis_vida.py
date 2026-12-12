"""Los sonidos de la vida: el protagonista, la familia, las mascotas, la mudanza, la mente, el poder, la orientación y las motos.

Sale de juego/sintesis.py (issue 102, 1.8.5): cada grupo de sonidos en su módulo, con los ayudantes en sintesis_base."""

import numpy as np

from .sintesis_base import *  # noqa: F401,F403


def _sonidos_vida_protagonista(S):
    """La vida del protagonista (issue 60, 1.8.2): la peluquería y el estudio de tatuajes, la tele y la consola de casa, la
    red social y la aplicación de citas del móvil, la báscula y el cambio de protagonista. Cada uno con su semilla (9401 a
    9420), para no cambiar ningún otro, y sin parecerse a las señales de orientación. La aguja del tatuaje se repite sin corte."""
    r = np.random.default_rng(9401)                              # tijeras: cuatro tijeretazos metálicos y secos, con el roce de las hojas
    ti = np.zeros(int(SR * 1.2))
    for k in range(4):
        t0 = 0.05 + 0.27 * k + 0.03 * r.random()
        _poner(ti, _filtro(r.standard_normal(int(SR * 0.05)), 2500, 9000) * _decae(0.05, 0.008), t0, 0.7)
        _poner(ti, (_seno(3400 + 300 * r.random(), 0.04) + 0.5 * _seno(5200, 0.04)) * _decae(0.04, 0.006), t0 + 0.01, 0.35)
    S["tijeras_pelo"] = _norm(ti, 0.5)
    r = np.random.default_rng(9402)                              # maquinilla: el zumbido eléctrico que arranca, sigue y se para
    d = 1.6
    t = _t(d)
    zum = (_sierra(120, d) * 0.6 + _cuadrada(240, d) * 0.2) * (1 + 0.15 * np.sin(PI2 * 7 * t))
    zum = _filtro(zum + 0.15 * r.standard_normal(len(t)), 80, 3500)
    env = np.minimum(1.0, t / 0.08) * np.minimum(1.0, (d - t) / 0.15)
    S["maquinilla_pelo"] = _norm(zum * env, 0.45)
    r = np.random.default_rng(9403)                              # aguja de tatuar: un zumbido de bobina a golpes rápidos, un segundo que empalma
    d = 1.0
    t = _t(d)
    bob = _seno(100, d) * 0.5 + _cuadrada(100, d) * 0.15 + 0.3 * np.sign(np.sin(PI2 * 50 * t)) * _filtro(r.standard_normal(len(t)), 800, 4000)
    S["aguja_tatuaje"] = _norm(_filtro(bob, 60, 5000), 0.4)
    r = np.random.default_rng(9404)                              # láser: chasquidos secos uno tras otro, con un pitido fino de fondo
    la = np.zeros(int(SR * 1.4))
    _poner(la, _seno(6000, 1.4) * 0.05, 0.0)
    for k in range(7):
        _poner(la, _filtro(r.standard_normal(int(SR * 0.02)), 2000, 9000) * _decae(0.02, 0.004), 0.08 + 0.18 * k, 0.9)
    S["laser_tatuaje"] = _norm(_bordes(la, 20), 0.45)
    r = np.random.default_rng(9405)                              # la tele se enciende: el chasquido del botón, un silbido agudo que cae y el rumor
    te = np.zeros(int(SR * 1.1))
    _poner(te, _filtro(r.standard_normal(int(SR * 0.03)), 1000, 6000) * _decae(0.03, 0.006), 0.0, 0.9)
    _poner(te, _barrido(15600, 9000, 0.5) * np.exp(-_t(0.5) / 0.2) * 0.12, 0.05)
    _poner(te, _filtro(r.standard_normal(int(SR * 0.9)), 300, 3000) * np.linspace(0.2, 0.05, int(SR * 0.9)), 0.15)
    S["tele_encender"] = _norm(_bordes(te, 15), 0.45)
    r = np.random.default_rng(9406)                              # sintonía del informativo: cuatro golpes de timbal y un acorde de metal que se abre
    no = np.zeros(int(SR * 2.4))
    for k, g in enumerate((0.8, 0.6, 0.6, 1.0)):
        _poner(no, (_seno(70, 0.4) + 0.4 * _filtro(r.standard_normal(int(SR * 0.4)), 60, 400)) * _decae(0.4, 0.12), 0.22 * k, g)
    for f0 in (293.7, 440.0, 587.3, 740.0):
        _poner(no, _filtro(_sierra(f0, 1.4), hi=3000) * np.minimum(1, _t(1.4) / 0.1) * np.exp(-_t(1.4) / 0.8), 0.9, 0.25)
    S["tele_noticias"] = _norm(_bordes(no, 20), 0.55)
    r = np.random.default_rng(9407)                              # fanfarria del concurso: unas notas alegres que suben y aplausos
    co = np.zeros(int(SR * 2.2))
    for k, f0 in enumerate((523.3, 659.3, 784.0, 1046.5, 784.0, 1046.5)):
        _poner(co, _nota(f0, 0.35, 0.15, (1, 0.6, 0.3, 0.2)), 0.12 * k, 0.6)
    ap = np.zeros(int(SR * 1.4))
    for _ in range(90):
        _poner(ap, _filtro(r.standard_normal(int(SR * 0.02)), 700, 6000) * _decae(0.02, 0.005), r.random() * 1.35, 0.25)
    _poner(co, ap * np.linspace(1, 0.2, len(ap)), 0.75)
    S["tele_concurso"] = _norm(_bordes(co, 20), 0.55)
    r = np.random.default_rng(9408)                              # acierto: dos notas limpias que suben
    ac = _sec([880.0, 1318.5], 0.09, 0.3, 0.12, (1, 0.5, 0.2))
    S["concurso_acierto"] = _norm(_bordes(ac + 0.002 * r.standard_normal(len(ac)), 10), 0.45)
    r = np.random.default_rng(9409)                              # fallo: un zumbador grave y áspero
    fa = _cuadrada(110, 0.55) + 0.6 * _cuadrada(116, 0.55) + 0.05 * r.standard_normal(int(SR * 0.55))
    S["concurso_fallo"] = _norm(_bordes(_filtro(fa, hi=1800) * _decae(0.55, 0.4, 0.01), 15), 0.45)
    r = np.random.default_rng(9410)                              # película: cuerdas graves que crecen y un golpe de timbal
    pe = np.zeros(int(SR * 2.6))
    tp = _t(2.2)
    for f0 in (110.0, 164.8, 220.0):
        _poner(pe, _filtro(_sierra(f0 * (1 + 0.003 * r.standard_normal()), 2.2), hi=1500) * (tp / 2.2) ** 2, 0.0, 0.25)
    _poner(pe, (_seno(55, 0.8) + 0.5 * _filtro(r.standard_normal(int(SR * 0.8)), 40, 300)) * _decae(0.8, 0.3), 2.0, 0.9)
    S["tele_pelicula"] = _norm(_bordes(pe, 25), 0.55)
    r = np.random.default_rng(9411)                              # la consola arranca: un acorde de ocho bits que sube y un brillo
    ce = np.zeros(int(SR * 1.3))
    for k, f0 in enumerate((392.0, 523.3, 659.3, 1046.5)):
        _poner(ce, _cuadrada(f0, 0.25) * _decae(0.25, 0.12), 0.09 * k, 0.3)
    _poner(ce, _seno(2093, 0.6) * _decae(0.6, 0.25) + 0.002 * r.standard_normal(int(SR * 0.6)), 0.4, 0.3)
    S["consola_encender"] = _norm(_bordes(ce, 15), 0.45)
    r = np.random.default_rng(9412)                              # la nota del juego: un toque de onda cuadrada corto; el juego le cambia el tono y el lado
    S["consola_nota"] = _norm(_bordes(_filtro(_cuadrada(660, 0.14) + 0.01 * r.standard_normal(int(SR * 0.14)), hi=5000) * _decae(0.14, 0.06), 8), 0.4)
    r = np.random.default_rng(9413)                              # choque: un ruido de ocho bits que cae
    ch = _barrido(400, 60, 0.45, "cuadrada") * 0.5 + _filtro(r.standard_normal(int(SR * 0.45)), 100, 2000) * 0.6
    S["consola_choque"] = _norm(_bordes(ch * _decae(0.45, 0.18), 10), 0.45)
    r = np.random.default_rng(9414)                              # fin de la partida: una melodía corta de ocho bits que acaba arriba
    vi = np.zeros(int(SR * 1.6))
    for k, f0 in enumerate((523.3, 523.3, 659.3, 784.0, 659.3, 1046.5)):
        _poner(vi, _cuadrada(f0, 0.22) * _decae(0.22, 0.12 if k < 5 else 0.4), 0.13 * k, 0.3)
    _poner(vi, 0.002 * r.standard_normal(int(SR * 0.2)), 0.0)
    S["consola_victoria"] = _norm(_bordes(vi, 15), 0.45)
    r = np.random.default_rng(9415)                              # notificación de la red social: una gota de agua y dos notas de marimba
    rn = np.zeros(int(SR * 0.7))
    _poner(rn, _barrido(900, 1700, 0.06) * _decae(0.06, 0.02), 0.0, 0.5)
    _poner(rn, _nota(1174.7, 0.3, 0.08, (1, 0.1, 0.3)), 0.08, 0.5)
    _poner(rn, _nota(1567.98, 0.35, 0.1, (1, 0.1, 0.3)) + 0.001 * r.standard_normal(int(SR * 0.35)), 0.2, 0.45)
    S["red_notificacion"] = _norm(_bordes(rn, 8), 0.4)
    r = np.random.default_rng(9416)                              # publicar: un soplido que se va hacia arriba y un toque
    rp = np.zeros(int(SR * 0.8))
    tw = _t(0.45)
    _poner(rp, _filtro(r.standard_normal(len(tw)), 1500, 7000) * np.sin(np.pi * tw / 0.45) ** 2 * 0.5, 0.0)
    _poner(rp, _barrido(600, 1800, 0.35) * np.sin(np.pi * _t(0.35) / 0.35) * 0.3, 0.05)
    _poner(rp, _nota(1760, 0.3, 0.08, (1, 0.3)), 0.42, 0.4)
    S["red_publicar"] = _norm(_bordes(rp, 8), 0.4)
    r = np.random.default_rng(9417)                              # coincidencia en las citas: un latido doble y tres notas dulces que suben
    cm = np.zeros(int(SR * 1.4))
    for t0 in (0.0, 0.22):
        _poner(cm, (_seno(60, 0.15) + 0.3 * _filtro(r.standard_normal(int(SR * 0.15)), 30, 200)) * _decae(0.15, 0.05), t0, 0.8)
    for k, f0 in enumerate((659.3, 830.6, 987.8)):
        _poner(cm, _nota(f0, 0.6, 0.3, (1, 0.2, 0.1)), 0.55 + 0.15 * k, 0.4)
    S["citas_match"] = _norm(_bordes(cm, 15), 0.45)
    r = np.random.default_rng(9418)                              # deslizar: el dedo que roza el cristal, de un lado a otro
    tw = _t(0.25)
    S["citas_deslizar"] = _norm(_bordes(_filtro(r.standard_normal(len(tw)), 2500, 8000) * np.sin(np.pi * tw / 0.25) ** 2, 8), 0.3)
    r = np.random.default_rng(9419)                              # báscula: el golpe al subirse, el muelle que tiembla y dos pitidos
    ba = np.zeros(int(SR * 1.3))
    _poner(ba, _filtro(r.standard_normal(int(SR * 0.08)), 100, 1500) * _decae(0.08, 0.02), 0.0, 0.9)
    _poner(ba, _seno(180, 0.4) * np.exp(-_t(0.4) / 0.12) * (1 + 0.5 * np.sin(PI2 * 14 * _t(0.4))), 0.03, 0.4)
    for t0 in (0.8, 0.95):
        _poner(ba, _seno(2400, 0.08) * _decae(0.08, 0.03), t0, 0.35)
    S["bascula"] = _norm(_bordes(ba, 10), 0.45)
    r = np.random.default_rng(9420)                              # cambio de protagonista: un barrido de aire que pasa de un lado a otro y un golpe grave
    cp = np.zeros(int(SR * 1.5))
    tw = _t(1.0)
    _poner(cp, _filtro(r.standard_normal(len(tw)), 300, 5000) * np.sin(np.pi * tw / 1.0) ** 2 * 0.5, 0.0)
    _poner(cp, _barrido(200, 1200, 1.0) * np.sin(np.pi * tw / 1.0) * 0.25, 0.0)
    _poner(cp, (_seno(55, 0.5) + 0.4 * _seno(82.4, 0.5)) * _decae(0.5, 0.18), 0.95, 0.8)
    S["cambio_protagonista"] = _norm(_bordes(cp, 20), 0.55)


def _sonidos_mejoras_foro(S):
    """Las mejoras del foro de la 1.8.2: ceder un negocio (unas llaves que pasan de mano y un aplauso corto), la alarma del
    robo vigilado (el silbato del vigilante y un timbre), la separación (la cremallera de una maleta y un portazo) y la firma
    del divorcio (la pluma sobre el papel y dos sellos). Cada uno con su semilla (9550 a 9553), para no cambiar ningún otro."""
    r = np.random.default_rng(9550)                              # ceder: un manojo de llaves que tintinea al pasar de mano y unas palmas
    ce = np.zeros(int(SR * 2.2))
    for k in range(7):
        f = r.uniform(2600, 4800)
        _poner(ce, (_seno(f, 0.18) + 0.4 * _seno(f * 1.53, 0.18)) * _decae(0.18, 0.04, 0.001), 0.05 + 0.06 * k + 0.02 * r.random(), r.uniform(0.3, 0.6))
    _poner(ce, _filtro(r.standard_normal(int(SR * 0.08)), 200, 2000) * _decae(0.08, 0.02), 0.5, 0.4)
    for _ in range(46):
        _poner(ce, _filtro(r.standard_normal(int(SR * 0.03)), 700, 5000) * _decae(0.03, 0.007), r.uniform(0.8, 1.9), r.uniform(0.25, 0.55))
    for k, f in enumerate((523.3, 659.3, 784.0)):
        _poner(ce, _nota(f, 0.5, 0.2, (1, 0.3, 0.1)), 0.75 + 0.12 * k, 0.25)
    S["ceder_llaves"] = _norm(_bordes(ce, 15), 0.5)
    r = np.random.default_rng(9551)                              # la alarma del robo: dos silbatazos con su trino y un timbre que suena tres veces
    al = np.zeros(int(SR * 2.4))
    for t0, dd in ((0.0, 0.45), (0.6, 0.7)):
        tt = _t(dd)
        trino = 1 + 0.08 * np.sign(np.sin(PI2 * 28 * tt))
        silbato = np.sin(PI2 * np.cumsum(2950.0 * trino) / SR) + 0.3 * _filtro(r.standard_normal(len(tt)), 2000, 7000)
        _poner(al, silbato * np.minimum(1.0, tt / 0.02) * np.minimum(1.0, (dd - tt) / 0.04), t0, 0.7)
    for k in range(3):
        tt = _t(0.3)
        _poner(al, (_cuadrada(880, 0.3) * 0.5 + _seno(1320, 0.3) * 0.3) * (0.5 + 0.5 * np.sign(np.sin(PI2 * 25 * tt))) * np.minimum(1.0, (0.3 - tt) / 0.03), 1.45 + 0.32 * k, 0.4)
    S["alarma_robo"] = _norm(_filtro(al, 200, 8000), 0.6)
    r = np.random.default_rng(9552)                              # la separación: la cremallera de una maleta, unos pasos y un portazo que retumba
    se = np.zeros(int(SR * 2.6))
    tz = _t(0.9)
    dientes = 0.5 + 0.5 * np.sign(np.sin(PI2 * (60 + 40 * tz) * tz))
    _poner(se, _filtro(r.standard_normal(len(tz)), 1800, 7000) * dientes * np.minimum(1.0, tz / 0.05) * np.minimum(1.0, (0.9 - tz) / 0.05), 0.0, 0.45)
    for k in range(3):
        _poner(se, _filtro(r.standard_normal(int(SR * 0.05)), 300, 3000) * _decae(0.05, 0.012), 1.05 + 0.32 * k, 0.4)
    _poner(se, _filtro(r.standard_normal(int(SR * 0.4)), 40, 400) * _decae(0.4, 0.1) + 0.8 * _seno(70, 0.4) * _decae(0.4, 0.12), 2.05, 1.0)
    _poner(se, _filtro(r.standard_normal(int(SR * 0.05)), 1500, 5000) * _decae(0.05, 0.01), 2.08, 0.3)
    S["separacion_maleta"] = _norm(_bordes(se, 15), 0.6)
    r = np.random.default_rng(9553)                              # la firma: la pluma que rasca el papel, una rúbrica, y dos sellos que golpean la mesa
    fi = np.zeros(int(SR * 2.2))
    tf = _t(1.1)
    trazo = 0.4 + 0.6 * np.abs(np.sin(PI2 * 3.5 * tf)) * (0.6 + 0.4 * np.sin(PI2 * 1.3 * tf))
    _poner(fi, _filtro(r.standard_normal(len(tf)), 2500, 9000) * trazo * np.minimum(1.0, tf / 0.03) * np.minimum(1.0, (1.1 - tf) / 0.08), 0.0, 0.35)
    for t0 in (1.35, 1.75):
        _poner(fi, _filtro(r.standard_normal(int(SR * 0.12)), 60, 900) * _decae(0.12, 0.03) + 0.6 * _seno(140, 0.12) * _decae(0.12, 0.035), t0, 1.0)
    S["firma_divorcio"] = _norm(_bordes(fi, 12), 0.55)


def _sonidos_igualdad(S):
    """La 1.8.3, igualdad y arreglos: lo que se cancela al ceder un negocio (dos notas que bajan y un tachón), el GPS que
    recalcula la ruta tras un salto (tres pitidos que suben), y la estética para todos: el tirón de la cera, la lima de
    las uñas y la brocha del maquillaje. Cada uno con su semilla (9700 a 9704), para no cambiar ningún otro."""
    r = np.random.default_rng(9700)                              # lo que se cancela: dos notas que bajan y un tachón de bolígrafo
    tc = np.zeros(int(SR * 0.9))
    _poner(tc, _nota(784.0, 0.28, 0.12, (1, 0.3, 0.1)), 0.0, 0.45)
    _poner(tc, _nota(523.3, 0.4, 0.16, (1, 0.3, 0.1)), 0.18, 0.45)
    tt = _t(0.22)
    _poner(tc, _filtro(r.standard_normal(len(tt)), 1500, 6000) * np.sin(np.pi * tt / 0.22) ** 2, 0.55, 0.35)
    S["tarea_cancelada"] = _norm(_bordes(tc, 8), 0.5)
    r = np.random.default_rng(9701)                              # el GPS recalcula: tres pitidos cortos que suben y un acorde suave
    gp = np.zeros(int(SR * 0.9))
    for k, fr in enumerate((880.0, 1108.7, 1318.5)):
        _poner(gp, (_seno(fr, 0.09) + 0.25 * _seno(fr * 2, 0.09)) * _decae(0.09, 0.05, 0.002), 0.1 * k, 0.5)
    _poner(gp, (_seno(659.3, 0.45) + _seno(880.0, 0.45) * 0.6) * _decae(0.45, 0.18), 0.34, 0.3)
    _poner(gp, _filtro(r.standard_normal(int(SR * 0.04)), 3000, 8000) * _decae(0.04, 0.01), 0.0, 0.08)
    S["gps_recalcula"] = _norm(_bordes(gp, 6), 0.5)
    r = np.random.default_rng(9702)                              # la cera: se alisa la tira, un tirón seco que rasga, y otro
    ce = np.zeros(int(SR * 1.5))
    tl = _t(0.35)
    _poner(ce, _filtro(r.standard_normal(len(tl)), 300, 1800) * np.sin(np.pi * tl / 0.35) * 0.4, 0.0, 0.5)
    for t0 in (0.5, 1.05):
        tr_ = _t(0.12)
        rasgo = _filtro(r.standard_normal(len(tr_)), 900, 7000) * np.minimum(1.0, tr_ / 0.01) * np.exp(-tr_ / 0.05)
        rasgo *= 0.6 + 0.4 * np.sign(np.sin(PI2 * 180 * tr_))
        _poner(ce, rasgo, t0, 0.9)
        _poner(ce, _filtro(r.standard_normal(int(SR * 0.03)), 80, 600) * _decae(0.03, 0.01), t0, 0.4)
    S["depilacion_cera"] = _norm(_bordes(ce, 8), 0.55)
    r = np.random.default_rng(9703)                              # la lima: pasadas que raspan, de ida y vuelta, y el clic del bote de esmalte
    li = np.zeros(int(SR * 1.7))
    for k in range(6):
        dd = 0.16 if k % 2 == 0 else 0.13
        tl = _t(dd)
        pasada = _filtro(r.standard_normal(len(tl)), 2500 if k % 2 == 0 else 3200, 9000) * np.sin(np.pi * tl / dd) ** 1.5
        pasada *= 0.7 + 0.3 * np.abs(np.sin(PI2 * 90 * tl))
        _poner(li, pasada, 0.05 + 0.2 * k, 0.55)
    _poner(li, (_seno(2400, 0.05) + _filtro(r.standard_normal(int(SR * 0.05)), 1500, 6000)) * _decae(0.05, 0.008), 1.4, 0.5)
    S["lima_unas"] = _norm(_bordes(li, 8), 0.5)
    r = np.random.default_rng(9704)                              # la brocha: tres barridos suaves por la piel y la polvera que se cierra
    br = np.zeros(int(SR * 1.8))
    for k in range(3):
        tb = _t(0.38)
        barrido = _filtro(r.standard_normal(len(tb)), 700 + 200 * k, 4200) * np.sin(np.pi * tb / 0.38) ** 2
        _poner(br, barrido, 0.05 + 0.42 * k, 0.35)
    _poner(br, _filtro(r.standard_normal(int(SR * 0.04)), 400, 3500) * _decae(0.04, 0.008) + 0.4 * _seno(900, 0.04) * _decae(0.04, 0.01), 1.45, 0.6)
    S["maquillaje_brocha"] = _norm(_bordes(br, 8), 0.45)


def _sonidos_familia(S):
    """Los hijos (1.8.3, familia.py): el llanto del bebé, sus balbuceos, la risa de un niño, el timbre del colegio con
    los niños, el latido en la ecografía, el sonajero, la cajita de música de la nana, la fiesta de cumpleaños, la página
    del cuento y el primer llanto de un recién nacido. Todo sintetizado aquí, sin grabaciones de nadie. Cada uno con su
    semilla (10050 a 10059), para no cambiar ningún otro."""
    r = np.random.default_rng(10050)                             # el llanto: tres «ueeeh» que suben y caen, con su respiración entre medias
    ll = np.zeros(int(SR * 3.2))
    for k, (t0, d, pico) in enumerate(((0.05, 0.85, 560.0), (1.15, 0.7, 600.0), (2.15, 0.9, 540.0))):
        t = _t(d)
        f0 = 420 + (pico - 420) * np.sin(np.pi * np.minimum(1.0, t / d * 1.15)) + 18 * np.sin(PI2 * 7 * t)
        env = np.minimum(1.0, t / 0.06) * np.minimum(1.0, (d - t) / 0.15) * (0.8 + 0.2 * np.sin(PI2 * 3 * t))
        _poner(ll, _voz_nino(f0, r, ((1100, 1.0), (2900, 0.7), (4400, 0.3))) * env, t0, 1.0 - 0.1 * k)
        tb = _t(0.22)
        _poner(ll, _filtro(r.standard_normal(len(tb)), 600, 3500) * np.sin(np.pi * tb / 0.22) ** 2, t0 + d + 0.02, 0.25)
    S["bebe_llanto"] = _norm(_bordes(np.tanh(ll * 1.2), 10), 0.6)
    r = np.random.default_rng(10051)                             # los balbuceos: «ba», «ga», «aah», cortitos y contentos, con el tono que sube
    ba = np.zeros(int(SR * 1.8))
    for k, (t0, d, fa, fb) in enumerate(((0.05, 0.18, 330, 380), (0.3, 0.16, 360, 410), (0.62, 0.45, 300, 420), (1.2, 0.22, 400, 350))):
        t = _t(d)
        f0 = fa + (fb - fa) * t / d
        env = np.minimum(1.0, t / 0.03) * np.exp(-np.maximum(0.0, t - d * 0.5) / (d * 0.3))
        silaba = _voz_nino(f0, r, ((800 + 200 * (k % 2), 1.0), (2100, 0.5), (3500, 0.2)), aire=0.06) * env
        _poner(ba, _filtro(r.standard_normal(int(SR * 0.012)), 200, 1500) * 0.3, t0, 1.0)      # la consonante: los labios
        _poner(ba, silaba, t0 + 0.01, 0.8)
    S["bebe_balbuceo"] = _norm(_bordes(ba, 8), 0.45)
    r = np.random.default_rng(10052)                             # la risa de un niño: «ja-ja-ja-ja» rápido, que baja, y un suspiro al final
    ri = np.zeros(int(SR * 1.6))
    for k in range(8):
        d = 0.1
        t = _t(d)
        f0 = 420 - 14 * k + 30 * np.sin(np.pi * t / d)
        golpe = _voz_nino(f0, r, ((1200, 1.0), (2800, 0.5)), aire=0.3) * np.sin(np.pi * t / d) ** 1.5
        _poner(ri, golpe, 0.05 + 0.15 * k, 1.0 - 0.06 * k)
    ts = _t(0.4)
    _poner(ri, _filtro(r.standard_normal(len(ts)), 500, 3000) * np.sin(np.pi * ts / 0.4) ** 2, 1.2, 0.3)
    S["nino_risa"] = _norm(_bordes(ri, 8), 0.55)
    r = np.random.default_rng(10053)                             # el timbre del colegio: un timbre eléctrico de campana y luego los niños que entran
    ti = np.zeros(int(SR * 3.4))
    tt = _t(1.4)
    martillo = 0.5 + 0.5 * np.sign(np.sin(PI2 * 26 * tt))
    campana = sum(a * np.sin(PI2 * f * tt) for f, a in ((1850, 1.0), (2380, 0.5), (4100, 0.3), (5300, 0.15)))
    _poner(ti, campana * martillo * np.minimum(1.0, tt / 0.02) * np.minimum(1.0, (1.4 - tt) / 0.05), 0.0, 0.6)
    tg = _t(2.4)
    ninos = _gentio(r, 2.4, n=16, f_lo=260, f_hi=420, brillo=1.4) * np.minimum(1.0, tg / 0.6) * np.minimum(1.0, (2.4 - tg) / 0.9)
    _poner(ti, ninos / max(1e-9, np.max(np.abs(ninos))), 0.9, 0.35)
    S["colegio_timbre"] = _norm(_bordes(ti, 10), 0.6)
    r = np.random.default_rng(10054)                             # el latido en la ecografía: un galope rápido, «fu-fum», sobre el soplo del ecógrafo; se repite sin corte
    paso = 60.0 / 145.0
    d = paso * 6
    la = 0.12 * _filtro(r.standard_normal(int(SR * d)), 200, 1200)
    tn = _t(0.09)
    for k in range(6):
        for off, g in ((0.0, 1.0), (0.11, 0.65)):
            golpe = (_filtro(r.standard_normal(len(tn)), 120, 900) * 0.8 + 0.6 * np.sin(PI2 * 75 * tn)) * np.sin(np.pi * tn / 0.09) ** 2
            i0 = int((k * paso + off) * SR) % len(la)
            fin = min(len(la), i0 + len(tn))
            la[i0:fin] += g * golpe[:fin - i0]
    S["ecografia_latido"] = _norm(la, 0.55)
    r = np.random.default_rng(10055)                             # el sonajero: tres sacudidas de bolitas dentro de un plástico
    so = np.zeros(int(SR * 1.3))
    for k, t0 in enumerate((0.05, 0.42, 0.78)):
        for _ in range(45):
            dd = r.uniform(0.004, 0.012)
            _poner(so, _filtro(r.standard_normal(int(SR * dd)), 2500, 9000) * _decae(dd, dd / 3, 0.0005), t0 + r.uniform(0, 0.16), r.uniform(0.2, 1.0))
        _poner(so, _seno(1900 + 120 * k, 0.12) * 0.3 * _decae(0.12, 0.03), t0, 0.4)
    S["sonajero"] = _norm(_bordes(so, 6), 0.45)
    r = np.random.default_rng(10056)                             # la nana: una cajita de música, púas de metal finas que se apagan, una melodía lenta
    melodia = (784, 659, 784, 659, 587, 659, 523, 0, 587, 659, 698, 659, 587, 523)
    na = np.zeros(int(SR * (0.34 * len(melodia) + 1.2)))
    for k, f in enumerate(melodia):
        if not f:
            continue
        pua = (_seno(f, 1.2) + 0.25 * _seno(f * 2.76, 1.2) + 0.1 * _seno(f * 5.4, 1.2)) * _decae(1.2, 0.35, 0.002)
        _poner(na, pua, 0.34 * k, 0.8)
        if k % 2 == 0:
            _poner(na, _seno(f / 2, 1.2) * _decae(1.2, 0.4, 0.002) * 0.35, 0.34 * k, 0.6)
    na += 0.01 * _filtro(r.standard_normal(len(na)), 3000, 8000)
    S["nana_cajita"] = _norm(_bordes(na, 20), 0.45)
    r = np.random.default_rng(10057)                             # la fiesta de cumpleaños: el matasuegras, el soplido de las velas y unas palmas
    cu = np.zeros(int(SR * 2.8))
    tm = _t(0.6)
    f0 = 340 + 260 * np.minimum(1.0, tm / 0.15)
    mata = (2 * ((np.cumsum(f0) / SR) % 1.0) - 1) * (1 + 0.3 * np.sin(PI2 * 32 * tm))
    _poner(cu, _filtro(mata, 300, 3500) * np.minimum(1.0, tm / 0.02) * np.minimum(1.0, (0.6 - tm) / 0.1), 0.0, 0.5)
    tv = _t(0.7)
    _poner(cu, _filtro(r.standard_normal(len(tv)), 300, 2500) * np.sin(np.pi * tv / 0.7) ** 1.5, 0.85, 0.6)
    ap = _aplausos(r, 1.3, n=70)
    _poner(cu, ap / max(1e-9, np.max(np.abs(ap))), 1.45, 0.5)
    S["cumple_fiesta"] = _norm(_bordes(cu, 8), 0.6)
    r = np.random.default_rng(10058)                             # la página del cuento: el papel que se levanta, pasa y se asienta
    tp = _t(0.55)
    roce = _filtro(r.standard_normal(len(tp)), 900, 7000) * np.sin(np.pi * tp / 0.55) ** 2 * (0.6 + 0.4 * np.abs(np.sin(PI2 * 9 * tp)))
    pa = np.concatenate([roce, np.zeros(int(SR * 0.2))])
    _poner(pa, _filtro(r.standard_normal(int(SR * 0.05)), 300, 3000) * _decae(0.05, 0.012), 0.5, 0.5)
    S["cuento_pagina"] = _norm(_bordes(pa, 6), 0.4)
    r = np.random.default_rng(10059)                             # el primer llanto: un «eh-eh-eeeh» fino y agudo, muy cerca
    rn = np.zeros(int(SR * 2.0))
    for k, (t0, d, pico) in enumerate(((0.05, 0.22, 600.0), (0.35, 0.22, 620.0), (0.68, 0.95, 680.0))):
        t = _t(d)
        f0 = 500 + (pico - 500) * np.sin(np.pi * np.minimum(1.0, t / d * 1.1)) + 25 * np.sin(PI2 * 9 * t)
        env = np.minimum(1.0, t / 0.03) * np.minimum(1.0, (d - t) / 0.08)
        _poner(rn, _voz_nino(f0, r, ((1300, 1.0), (3300, 0.6), (5000, 0.25)), aire=0.18) * env, t0, 0.8 + 0.1 * k)
    S["recien_nacido"] = _norm(_bordes(np.tanh(rn * 1.3), 8), 0.55)


def _sonidos_mascotas(S):
    """Las mascotas perdidas (1.8.3, mascotas.py, issue 82): el gato perdido que maúlla de vez en cuando, el perro que
    ladra y gime, la mascota que se escapa corriendo, cogerla en brazos y devolvérsela a quien la perdió. Todo
    sintetizado aquí. Cada uno con su semilla (10060 a 10064), para no cambiar ningún otro."""
    r = np.random.default_rng(10060)                             # el gato perdido: un «miau» largo y lastimero, y silencio hasta el siguiente (suena en bucle)
    ga = np.zeros(int(SR * 4.2))
    for t0, d, f_a, f_b in ((0.05, 0.62, 620.0, 760.0), (0.85, 0.42, 680.0, 720.0)):
        t = _t(d)
        x = t / d
        f0 = f_a + (f_b - f_a) * np.sin(np.pi * np.minimum(1.0, x * 1.4)) - 180 * np.maximum(0.0, x - 0.6) + 12 * np.sin(PI2 * 6 * t)
        fase = PI2 * np.cumsum(f0) / SR
        tono = sum(np.sin(k * fase) / k for k in range(1, 9))
        abre = np.sin(np.pi * np.minimum(1.0, x * 1.2))          # la boca que se abre: de «mi» a «au», mezclando dos filtros
        voz = (1.0 - abre) * _filtro(tono, 450, 1400) + abre * _filtro(tono, 900, 3200)
        voz += 0.05 * _filtro(r.standard_normal(len(t)), 2000, 6000)
        env = np.minimum(1.0, t / 0.05) * np.minimum(1.0, (d - t) / 0.12)
        _poner(ga, voz * env, t0, 1.0 if d > 0.5 else 0.7)
    S["mascota_gato"] = _norm(_bordes(ga, 8), 0.5)
    r = np.random.default_rng(10061)                             # el perro perdido: dos ladridos secos, un gemido agudo, y silencio (suena en bucle)
    pe = np.zeros(int(SR * 4.6))
    for t0 in (0.05, 0.42):
        d = 0.16
        t = _t(d)
        f0 = 360 - 120 * t / d
        fase = PI2 * np.cumsum(f0) / SR
        voz = sum(np.sin(k * fase) / k for k in range(1, 12)) * 0.6 + r.standard_normal(len(t)) * 0.5
        ladrido = _filtro(voz, 450, 1700) + 0.4 * _filtro(voz, 1800, 3500)
        _poner(pe, np.tanh(ladrido * 2.0) * np.exp(-t / 0.06) * np.minimum(1.0, t / 0.006), t0, 1.0)
    d = 0.7
    t = _t(d)
    f0 = 950 - 260 * t / d + 25 * np.sin(PI2 * 8 * t)
    gemido = np.sin(PI2 * np.cumsum(f0) / SR) + 0.3 * np.sin(2 * PI2 * np.cumsum(f0) / SR)
    _poner(pe, gemido * np.minimum(1.0, t / 0.08) * np.minimum(1.0, (d - t) / 0.2), 1.0, 0.35)
    S["mascota_perro"] = _norm(_bordes(pe, 8), 0.5)
    r = np.random.default_rng(10062)                             # se escapa: patitas que corren sobre la acera y se alejan, cada vez más deprisa y más bajo
    hu = np.zeros(int(SR * 1.4))
    t0, paso = 0.02, 0.13
    for k in range(12):
        clic = _filtro(r.standard_normal(int(SR * 0.012)), 1500, 6000) * _decae(0.012, 0.003)
        _poner(hu, clic, t0, 0.9 * (1.0 - k / 13.0))
        t0 += paso
        paso *= 0.9
    ts = _t(0.5)
    _poner(hu, _filtro(r.standard_normal(len(ts)), 800, 4000) * np.sin(np.pi * ts / 0.5) ** 2, 0.0, 0.15)     # el roce al salir de su escondite
    S["mascota_huye"] = _norm(_bordes(hu, 6), 0.45)
    r = np.random.default_rng(10063)                             # cogerla en brazos: el roce de la ropa y un ronroneo tranquilo
    co = np.zeros(int(SR * 1.6))
    ts = _t(0.35)
    _poner(co, _filtro(r.standard_normal(len(ts)), 600, 5000) * np.sin(np.pi * ts / 0.35) ** 2, 0.0, 0.5)
    tr_ = _t(1.2)
    ron = _filtro(r.standard_normal(len(tr_)), 60, 400) * (0.5 + 0.5 * np.sin(PI2 * 24 * tr_)) * (0.6 + 0.4 * np.sin(PI2 * 0.9 * tr_))
    _poner(co, ron * np.minimum(1.0, tr_ / 0.15) * np.minimum(1.0, (1.2 - tr_) / 0.3), 0.3, 0.9)
    S["mascota_coger"] = _norm(_bordes(co, 8), 0.5)
    r = np.random.default_rng(10064)                             # devolverla: un ladridito o maullido contento y dos notas que suben, lo bueno
    en = np.zeros(int(SR * 1.3))
    d = 0.18
    t = _t(d)
    f0 = 700 + 300 * t / d
    yip = np.sin(PI2 * np.cumsum(f0) / SR) + 0.4 * np.sin(2 * PI2 * np.cumsum(f0) / SR)
    _poner(en, yip * np.sin(np.pi * t / d) ** 1.5, 0.02, 0.5)
    for k, f in enumerate((660.0, 990.0)):
        nota = _seno(f, 0.45) + 0.3 * _seno(2 * f, 0.45) + 0.1 * _seno(3 * f, 0.45)
        _poner(en, nota * _decae(0.45, 0.18), 0.3 + 0.2 * k, 0.6)
    S["mascota_entregar"] = _norm(_bordes(en, 8), 0.5)


def _sonidos_mudanza(S):
    """Mudarte a casa de tu pareja (1.8.3, mudanza.py, issue 83): la mudanza con cajas y cinta de embalar, las llaves que
    te da tu pareja, su enfado cuando incumples una norma de su casa, los gastos de la semana y el irte con la maleta.
    Todo sintetizado aquí. Cada uno con su semilla (18400 a 18404), para no cambiar ningún otro."""
    def golpe_caja(r, d=0.22):                                   # una caja de cartón que se deja en el suelo: un golpe sordo y hueco
        ruido = _filtro(r.standard_normal(int(SR * d)), 90, 900) * _decae(d, 0.045)
        return ruido + 0.6 * _seno(110, d) * _decae(d, 0.05)

    def cinta(r, d):                                             # la cinta de embalar que se despega: un rasgado con dientes que acelera
        t = _t(d)
        dientes = 0.45 + 0.55 * np.abs(np.sin(PI2 * np.cumsum(90 + 160 * t / d) / SR))
        return _filtro(r.standard_normal(len(t)), 1200, 7500) * dientes * np.minimum(1.0, t / 0.03) * np.minimum(1.0, (d - t) / 0.04)

    def tintineo(r, n, d=0.08):                                  # unas llaves que chocan: notas metálicas sueltas, agudas y desafinadas
        out = np.zeros(int(SR * (d + 0.03 * n + 0.4)))
        for k in range(n):
            f = r.uniform(2300, 5600)
            nota = _seno(f, 0.35) + 0.5 * _seno(f * 1.47, 0.35) + 0.3 * _seno(f * 2.09, 0.35)
            _poner(out, nota * _decae(0.35, r.uniform(0.03, 0.08), 0.001), k * r.uniform(0.02, 0.06), r.uniform(0.3, 0.6))
        return out

    r = np.random.default_rng(18400)                             # la mudanza: dos cajas que caen, la cinta que se rasga, una caja arrastrada y otra encima
    mu = np.zeros(int(SR * 3.0))
    _poner(mu, golpe_caja(r), 0.02, 1.0)
    _poner(mu, golpe_caja(r, 0.18), 0.32, 0.8)
    _poner(mu, cinta(r, 0.75), 0.7, 0.55)
    ta = _t(0.7)
    arrastre = _filtro(r.standard_normal(len(ta)), 150, 1400) * (0.7 + 0.3 * np.sin(PI2 * 11 * ta)) * np.sin(np.pi * ta / 0.7) ** 1.5
    _poner(mu, arrastre, 1.6, 0.45)
    _poner(mu, golpe_caja(r, 0.25), 2.45, 0.9)
    S["mudanza_cajas"] = _norm(_bordes(mu, 10), 0.6)
    r = np.random.default_rng(18401)                             # las llaves de su casa: el llavero que tintinea al dártelo y se cierra en tu mano
    ll = np.zeros(int(SR * 1.3))
    _poner(ll, tintineo(r, 7), 0.02, 1.0)
    _poner(ll, tintineo(r, 3), 0.55, 0.6)
    _poner(ll, _filtro(r.standard_normal(int(SR * 0.08)), 400, 2500) * _decae(0.08, 0.02), 0.78, 0.35)     # la mano que lo coge
    S["llaves_pareja"] = _norm(_bordes(ll, 10), 0.5)
    r = np.random.default_rng(18402)                             # su enfado: la puerta de un armario que se cierra con fuerza, un resoplido y dos notas que bajan
    en = np.zeros(int(SR * 1.5))
    _poner(en, _filtro(r.standard_normal(int(SR * 0.25)), 80, 1200) * _decae(0.25, 0.05) + 0.7 * _seno(95, 0.25) * _decae(0.25, 0.06), 0.02, 1.0)
    tr_ = _t(0.35)
    _poner(en, _filtro(r.standard_normal(len(tr_)), 500, 3000) * np.sin(np.pi * tr_ / 0.35) ** 2 * (1 - tr_ / 0.35), 0.4, 0.4)
    for k, f in enumerate((392.0, 311.0)):
        _poner(en, (_seno(f, 0.3) + 0.25 * _seno(2 * f, 0.3)) * _decae(0.3, 0.12), 0.85 + 0.22 * k, 0.35)
    S["casa_pareja_enfado"] = _norm(_bordes(en, 8), 0.55)
    r = np.random.default_rng(18403)                             # los gastos de casa: el recibo que se desdobla, unas monedas sobre la mesa y la caja que se cierra
    ga = np.zeros(int(SR * 1.7))
    tp = _t(0.4)
    papel = _filtro(r.standard_normal(len(tp)), 1500, 8000) * (0.3 + 0.7 * (r.random(len(tp)) > 0.93)) * np.sin(np.pi * tp / 0.4)
    _poner(ga, papel, 0.02, 0.5)
    for k in range(4):
        f = r.uniform(3000, 5200)
        moneda = (_seno(f, 0.3) + 0.4 * _seno(f * 1.33, 0.3)) * _decae(0.3, 0.06, 0.001)
        _poner(ga, moneda, 0.55 + 0.11 * k + r.uniform(0, 0.03), 0.4)
    _poner(ga, _filtro(r.standard_normal(int(SR * 0.06)), 600, 4000) * _decae(0.06, 0.012), 1.2, 0.5)
    S["gastos_casa"] = _norm(_bordes(ga, 8), 0.5)
    r = np.random.default_rng(18404)                             # irte de su casa: una caja que se levanta, las llaves sobre la mesa, la puerta que se cierra suave y la maleta que rueda lejos
    va = np.zeros(int(SR * 3.2))
    _poner(va, golpe_caja(r, 0.18), 0.02, 0.6)
    _poner(va, tintineo(r, 4), 0.45, 0.6)
    _poner(va, _filtro(r.standard_normal(int(SR * 0.3)), 60, 600) * _decae(0.3, 0.07) + 0.5 * _seno(80, 0.3) * _decae(0.3, 0.08), 1.15, 0.7)
    tr2 = _t(1.6)
    ruedas = _filtro(r.standard_normal(len(tr2)), 120, 900) * (0.6 + 0.4 * (np.sin(PI2 * 7 * tr2) > 0.85)) * np.exp(-tr2 / 0.7) * np.minimum(1.0, tr2 / 0.1)
    _poner(va, ruedas, 1.5, 0.5)
    S["mudanza_irse"] = _norm(_bordes(va, 12), 0.55)


def _sonidos_familia_peligro(S):
    """Tu familia en peligro (1.8.3, issue 83, familia_peligro.py): el teléfono que suena con la llamada, la llamada muda, el
    sobre bajo la puerta, el coche que te sigue, alguien rondando tu casa, el aviso de tus informantes, el golpe del
    secuestro, la bolsa del dinero, el reencuentro, tu familiar que llama desde el cuarto aparte en el rescate (en bucle),
    liberarle, alguien que protege la casa, la familia que se va fuera, la vuelta tras el plazo, la voz al teléfono y la
    denuncia en comisaría. Todo sintetizado aquí, cada uno con su semilla (18420 a 18435), para no cambiar ningún otro. Nada
    violento ni morboso: tensión, no miedo de más."""
    def tel(x):                                                  # como se oye por un teléfono: banda estrecha y algo de saturación
        return np.tanh(_filtro(x, 350, 3200) * 1.6)

    r = np.random.default_rng(18420)                             # la llamada: dos timbres de teléfono fijo, insistentes
    x = np.zeros(int(SR * 2.4))
    for t0 in (0.0, 1.2):
        t = _t(0.8)
        timbre = (np.sin(PI2 * 440 * t) + np.sin(PI2 * 480 * t)) * (0.6 + 0.4 * np.sign(np.sin(PI2 * 20 * t)))
        _poner(x, timbre * np.minimum(1.0, t / 0.01) * np.minimum(1.0, (0.8 - t) / 0.03), t0, 0.8)
    S["fp_llamada"] = _norm(_bordes(x, 6), 0.5)
    r = np.random.default_rng(18421)                             # la llamada muda: descuelgas, solo un siseo de línea y una respiración, y cuelgan
    d = 2.2
    t = _t(d)
    x = 0.12 * tel(r.standard_normal(len(t)))
    resp = _filtro(r.standard_normal(int(SR * 0.9)), 300, 1500) * np.sin(np.pi * _t(0.9) / 0.9) ** 2
    _poner(x, tel(resp) * 0.7, 0.5, 1.0)
    clic = _filtro(r.standard_normal(int(SR * 0.02)), 800, 4000) * _decae(0.02, 0.004)
    _poner(x, clic, 0.02, 1.0)
    _poner(x, clic, 1.75, 1.2)
    x[int(SR * 1.78):] *= 0.0
    tono = _seno(425, 0.3) * 0.4
    _poner(x, tono, 1.85, 1.0)
    S["fp_llamada_muda"] = _norm(_bordes(x, 6), 0.45)
    r = np.random.default_rng(18422)                             # el sobre bajo la puerta: papel que roza la madera y se desliza
    d = 0.9
    t = _t(d)
    roce = _filtro(r.standard_normal(len(t)), 2500, 9000) * np.sin(np.pi * t / d) ** 1.5
    x = roce * (0.5 + 0.5 * np.sin(PI2 * 3 * t) ** 2)
    _poner(x, _filtro(r.standard_normal(int(SR * 0.05)), 200, 1200) * _decae(0.05, 0.015), 0.8, 0.6)
    S["fp_sobre"] = _norm(_bordes(x, 8), 0.45)
    r = np.random.default_rng(18423)                             # el coche que te sigue: un motor grave que se acerca despacio y se queda al ralentí
    d = 3.0
    t = _t(d)
    f0 = 38 + 6 * np.sin(PI2 * 0.4 * t)
    fase = PI2 * np.cumsum(f0) / SR
    motor = sum(np.sin(k * fase) / k for k in range(1, 10)) + 0.3 * _filtro(r.standard_normal(len(t)), 80, 600)
    x = _filtro(motor, 30, 900) * np.minimum(1.0, 0.2 + t / 1.6)
    S["fp_coche_sigue"] = _norm(_bordes(x, 20), 0.5)
    r = np.random.default_rng(18424)                             # alguien rondando: pasos lentos sobre grava, se paran, y otros dos (en bucle)
    x = np.zeros(int(SR * 4.0))
    for k, t0 in enumerate((0.1, 0.75, 1.4, 2.05, 3.2, 3.6)):
        paso = _filtro(r.standard_normal(int(SR * 0.09)), 300, 3500) * _decae(0.09, 0.03)
        _poner(x, paso, t0, 0.8 if k % 2 else 0.6)
    S["fp_rondando"] = _norm(_bordes(x, 8), 0.45)
    r = np.random.default_rng(18425)                             # el aviso de tus informantes: dos notas graves, una disonancia que no termina de resolver
    x = np.zeros(int(SR * 1.3))
    for t0, f in ((0.0, 196.0), (0.35, 207.65)):
        t = _t(0.9)
        n = (np.sin(PI2 * f * t) + 0.4 * np.sin(PI2 * 2 * f * t) + 0.2 * np.sin(PI2 * 3 * f * t)) * _decae(0.9, 0.35, 0.01)
        _poner(x, n, t0, 0.8)
    S["fp_aviso"] = _norm(_bordes(x, 8), 0.5)
    r = np.random.default_rng(18426)                             # el secuestro: un portazo de furgoneta, el motor que arranca y se va deprisa
    d = 2.6
    x = np.zeros(int(SR * d))
    golpe = _filtro(r.standard_normal(int(SR * 0.25)), 60, 1500) * _decae(0.25, 0.06, 0.002)
    _poner(x, golpe, 0.05, 1.0)
    t = _t(2.1)
    f0 = 45 + 70 * np.minimum(1.0, t / 1.2)
    fase = PI2 * np.cumsum(f0) / SR
    motor = sum(np.sin(k * fase) / k for k in range(1, 9)) + 0.4 * _filtro(r.standard_normal(len(t)), 100, 1500)
    _poner(x, _filtro(motor, 40, 1500) * np.minimum(1.0, t / 0.2) * np.exp(-np.maximum(0.0, t - 0.9) / 0.5), 0.45, 0.7)
    S["fp_secuestro"] = _norm(_bordes(x, 10), 0.6)
    r = np.random.default_rng(18427)                             # la bolsa del dinero: una bolsa de deporte que cae al suelo y su cremallera
    x = np.zeros(int(SR * 1.2))
    _poner(x, _filtro(r.standard_normal(int(SR * 0.2)), 80, 900) * _decae(0.2, 0.05), 0.0, 1.0)
    t = _t(0.6)
    crem = _filtro(r.standard_normal(len(t)), 2000, 7000) * (0.5 + 0.5 * np.sign(np.sin(PI2 * 60 * t))) * np.sin(np.pi * t / 0.6)
    _poner(x, crem, 0.45, 0.5)
    S["fp_bolsa"] = _norm(_bordes(x, 8), 0.5)
    r = np.random.default_rng(18428)                             # el reencuentro: un acorde cálido que sube y se abre
    d = 2.0
    t = _t(d)
    x = np.zeros(len(t))
    for k, f in enumerate((261.63, 329.63, 392.0, 523.25)):
        _poner(x, np.sin(PI2 * f * _t(d - 0.15 * k)) * _decae(d - 0.15 * k, 0.9, 0.06), 0.15 * k, 0.5)
    S["fp_reencuentro"] = _norm(_bordes(x, 10), 0.5)
    r = np.random.default_rng(18429)                             # tu familiar en el cuarto aparte: una voz ahogada tras la puerta, «¡aquí!», y silencio (en bucle)
    x = np.zeros(int(SR * 3.0))
    for t0, d, fa, fb in ((0.05, 0.28, 300.0, 340.0), (0.45, 0.42, 340.0, 280.0)):
        t = _t(d)
        f0 = fa + (fb - fa) * t / d
        fase = PI2 * np.cumsum(f0) / SR
        voz = sum(np.sin(k * fase) / k for k in range(1, 10)) * (1.0 + 0.3 * np.sin(PI2 * 5 * t))
        voz = _filtro(voz, 150, 900) + 0.08 * _filtro(r.standard_normal(len(t)), 300, 1200)   # tras una puerta: sin agudos
        _poner(x, voz * np.sin(np.pi * t / d) ** 0.7, t0, 1.0)
    for t0 in (1.3, 1.5):                                        # y golpea la puerta dos veces
        _poner(x, _filtro(r.standard_normal(int(SR * 0.08)), 80, 600) * _decae(0.08, 0.02), t0, 0.8)
    S["fp_rehen"] = _norm(_bordes(x, 8), 0.5)
    r = np.random.default_rng(18430)                             # liberarle: una cuerda que se corta, una puerta que se abre y un respiro
    x = np.zeros(int(SR * 1.6))
    _poner(x, _filtro(r.standard_normal(int(SR * 0.12)), 1500, 6000) * _decae(0.12, 0.03), 0.0, 0.7)
    t = _t(0.6)
    chirrido = np.sin(PI2 * np.cumsum(500 + 300 * t / 0.6 + 40 * np.sin(PI2 * 9 * t)) / SR) * np.sin(np.pi * t / 0.6)
    _poner(x, _filtro(chirrido, 300, 3000), 0.25, 0.35)
    _poner(x, _filtro(r.standard_normal(int(SR * 0.6)), 400, 2500) * np.sin(np.pi * _t(0.6) / 0.6) ** 2, 0.9, 0.4)
    S["fp_liberar"] = _norm(_bordes(x, 8), 0.5)
    r = np.random.default_rng(18431)                             # alguien protege la casa: un coche que aparca, la puerta que se cierra y un silbido grave de «aquí estoy»
    x = np.zeros(int(SR * 1.6))
    _poner(x, _filtro(r.standard_normal(int(SR * 0.15)), 80, 1200) * _decae(0.15, 0.04), 0.1, 0.9)
    t = _t(0.7)
    silbido = np.sin(PI2 * np.cumsum(700 - 150 * t / 0.7) / SR) * np.sin(np.pi * t / 0.7)
    _poner(x, silbido, 0.6, 0.35)
    S["fp_proteger"] = _norm(_bordes(x, 8), 0.5)
    r = np.random.default_rng(18432)                             # la familia se va fuera: maleta con ruedas que se aleja y una puerta que se cierra
    d = 2.2
    t = _t(d)
    ruedas = _filtro(r.standard_normal(len(t)), 300, 2500) * (0.6 + 0.4 * np.sign(np.sin(PI2 * 7 * t))) * np.maximum(0.0, 1.0 - t / 1.8)
    x = ruedas * 0.5
    _poner(x, _filtro(r.standard_normal(int(SR * 0.2)), 60, 900) * _decae(0.2, 0.05), 1.9, 1.0)
    S["fp_fuera"] = _norm(_bordes(x, 8), 0.5)
    r = np.random.default_rng(18433)                             # se acaba el plazo y le sueltan: una furgoneta que frena, una puerta y se va, y unos pasos inseguros
    x = np.zeros(int(SR * 2.4))
    t = _t(1.0)
    f0 = 70 - 25 * t
    motor = sum(np.sin(k * PI2 * np.cumsum(f0) / SR) / k for k in range(1, 8))
    _poner(x, _filtro(motor, 40, 900) * np.sin(np.pi * t / 1.0), 0.0, 0.6)
    _poner(x, _filtro(r.standard_normal(int(SR * 0.15)), 80, 1200) * _decae(0.15, 0.04), 0.8, 0.8)
    for k, t0 in enumerate((1.4, 1.75, 2.15)):
        _poner(x, _filtro(r.standard_normal(int(SR * 0.08)), 300, 2500) * _decae(0.08, 0.025), t0, 0.45)
    S["fp_soltado"] = _norm(_bordes(x, 8), 0.5)
    r = np.random.default_rng(18434)                             # la voz al teléfono: un murmullo corto, distorsionado, como por un aparato que cambia la voz
    d = 1.1
    x = np.zeros(int(SR * d))
    t0 = 0.0
    for k in range(5):
        dd = r.uniform(0.1, 0.2)
        t = _t(dd)
        f0 = r.uniform(110, 160) * (1 + 0.1 * np.sin(PI2 * 4 * t))
        fase = PI2 * np.cumsum(f0) / SR
        sil = sum(np.sin(j * fase) / j for j in range(1, 14))
        _poner(x, _filtro(sil, r.uniform(300, 500), r.uniform(1200, 2200)) * np.sin(np.pi * t / dd), t0, 1.0)
        t0 += dd + r.uniform(0.02, 0.06)
    S["fp_voz"] = _norm(_bordes(tel(x * 1.5), 8), 0.45)
    r = np.random.default_rng(18435)                             # la denuncia: un sello sobre papel en comisaría y una máquina de escribir
    x = np.zeros(int(SR * 1.4))
    _poner(x, _filtro(r.standard_normal(int(SR * 0.1)), 100, 1500) * _decae(0.1, 0.02, 0.001), 0.0, 1.0)
    for k in range(7):
        _poner(x, _filtro(r.standard_normal(int(SR * 0.03)), 1500, 6000) * _decae(0.03, 0.008, 0.001), 0.35 + k * r.uniform(0.09, 0.13), 0.5)
    S["fp_denuncia"] = _norm(_bordes(x, 8), 0.5)


def _sonidos_mente_vida(S):
    """La mente y la vida que sigue (1.8.3, mente.py y vida_sigue.py): la entrada suave de cada voz interior, el pensamiento
    que madura, el latido y la respiración del estrés, la crisis y el alivio, la chispa y el frenazo de los gustos, el aviso
    de un cumpleaños, la lavadora, el vigilante que olisquea, el perfume, la lectura del testamento y la foto de un fan.
    Todo sintetizado aquí, cada uno con su semilla (10300 a 10317), para no cambiar ningún otro. Las voces son susurros
    cortos y bajos, distintos entre sí, para reconocer quién habla antes de la frase."""
    def susurro(r, d, lo, hi):
        t = _t(d)
        return _filtro(r.standard_normal(len(t)), lo, hi) * np.sin(np.pi * t / d) ** 2

    r = np.random.default_rng(10300)                             # la voz de la calle: un soplo grave y una nota de bajo que resbala hacia abajo
    d = 0.6
    t = _t(d)
    x = 0.5 * susurro(r, d, 200, 1500) + 0.6 * np.sin(PI2 * np.cumsum(140 - 40 * t / d) / SR) * np.sin(np.pi * t / d) ** 2
    S["voz_calle"] = _norm(_bordes(x, 8), 0.35)
    r = np.random.default_rng(10301)                             # la del miedo: una inspiración rápida y un tono grave que tiembla
    d = 0.7
    t = _t(d)
    x = 0.6 * susurro(r, 0.25, 1500, 6000)
    x = np.concatenate([x, np.zeros(len(t) - len(x))])
    x += 0.5 * np.sin(PI2 * 98 * t + 3 * np.sin(PI2 * 9 * t)) * np.minimum(1.0, t / 0.2) * np.minimum(1.0, (d - t) / 0.2)
    S["voz_miedo"] = _norm(_bordes(x, 8), 0.35)
    r = np.random.default_rng(10302)                             # la del corazón: dos notas cálidas, como un acorde de piano lejano
    d = 0.9
    x = np.zeros(int(SR * d))
    for k, f in enumerate((392.0, 523.3)):
        _poner(x, _nota(f, 0.7, 0.35, (1, 0.3, 0.1)), 0.08 * k, 0.5)
    x += 0.08 * susurro(r, d, 300, 2000)
    S["voz_corazon"] = _norm(_filtro(_bordes(x, 8), None, 3000), 0.32)
    r = np.random.default_rng(10303)                             # la de la conciencia: una campanilla de cristal, clara y sola
    d = 0.8
    x = (_seno(1318.5, d) + 0.4 * _seno(2637.0, d) + 0.2 * _seno(3951.0, d)) * _decae(d, 0.25)
    x += 0.04 * susurro(r, d, 3000, 8000)
    S["voz_conciencia"] = _norm(_bordes(x, 8), 0.3)
    r = np.random.default_rng(10304)                             # la del pulso: dos golpecitos secos de madera, como un metrónomo
    x = np.zeros(int(SR * 0.5))
    for k in range(2):
        clic = _filtro(r.standard_normal(int(SR * 0.03)), 800, 3000) * _decae(0.03, 0.006) + _seno(1000.0, 0.03) * _decae(0.03, 0.01)
        _poner(x, clic, 0.02 + 0.22 * k, 0.8 if k == 0 else 0.6)
    S["voz_pulso"] = _norm(_bordes(x, 4), 0.35)
    r = np.random.default_rng(10305)                             # el pensamiento que madura: tres notas suaves que suben y se quedan
    x = np.zeros(int(SR * 1.3))
    for k, f in enumerate((440.0, 554.4, 659.3)):
        _poner(x, _nota(f, 0.8, 0.4, (1, 0.25)), 0.15 * k, 0.5)
    x += 0.03 * _filtro(r.standard_normal(len(x)), 2000, 6000) * np.exp(-_t(1.3) / 0.5)
    S["pensamiento_madura"] = _norm(_bordes(x, 8), 0.45)
    r = np.random.default_rng(10306)                             # el latido del estrés: dos golpes graves y apagados, muy suaves
    x = np.zeros(int(SR * 0.7))
    for t0, g in ((0.0, 1.0), (0.22, 0.7)):
        d = 0.12
        t = _t(d)
        golpe = np.sin(PI2 * np.cumsum(70 - 25 * t / d) / SR) * np.exp(-t / 0.035) * np.minimum(1.0, t / 0.004)
        _poner(x, golpe + 0.05 * _filtro(r.standard_normal(len(t)), 40, 200) * np.exp(-t / 0.03), t0, g)
    S["estres_latido"] = _norm(_filtro(x, None, 400), 0.4)
    r = np.random.default_rng(10307)                             # la respiración del estrés: corta, por la nariz, entrecortada
    x = np.zeros(int(SR * 1.2))
    _poner(x, susurro(r, 0.35, 700, 3500), 0.0, 0.8)
    _poner(x, susurro(r, 0.5, 400, 2500), 0.45, 0.6)
    S["estres_respira"] = _norm(_bordes(x, 8), 0.35)
    r = np.random.default_rng(10308)                             # la crisis: un acorde disonante que crece y un pitido que se cierra
    d = 2.0
    t = _t(d)
    x = sum(np.sin(PI2 * f * t) for f in (220.0, 233.1, 311.1)) * (t / d) ** 2
    x += 0.3 * np.sin(PI2 * 3800 * t) * np.minimum(1.0, t / 1.2) * 0.3
    x += 0.15 * _filtro(r.standard_normal(len(t)), 100, 900) * (t / d)
    S["estres_crisis"] = _norm(_bordes(x, 30), 0.5)
    r = np.random.default_rng(10309)                             # el alivio: una exhalación larga y un acorde mayor que se abre
    x = np.zeros(int(SR * 1.6))
    _poner(x, susurro(r, 0.9, 300, 2500), 0.0, 0.7)
    for f in (261.6, 329.6, 392.0):
        _poner(x, _nota(f, 1.0, 0.5, (1, 0.2)), 0.5, 0.3)
    S["estres_alivio"] = _norm(_bordes(x, 10), 0.45)
    r = np.random.default_rng(10310)                             # la chispa: un destello agudo de campanitas que sube, muy breve
    x = np.zeros(int(SR * 0.6))
    for k, f in enumerate((1568.0, 2093.0, 2637.0, 3136.0)):
        _poner(x, _seno(f, 0.2) * _decae(0.2, 0.06), 0.04 * k, 0.4)
    x += 0.02 * _filtro(r.standard_normal(len(x)), 5000, 9000) * np.exp(-_t(0.6) / 0.15)
    S["gusto_chispa"] = _norm(_bordes(x, 4), 0.35)
    r = np.random.default_rng(10311)                             # el frenazo: un tono que cae de golpe y un roce sordo
    d = 0.5
    t = _t(d)
    x = np.sin(PI2 * np.cumsum(500 * np.exp(-t / 0.12) + 90) / SR) * np.exp(-t / 0.2)
    x += 0.2 * _filtro(r.standard_normal(len(t)), 200, 1200) * np.exp(-t / 0.1)
    S["gusto_frenazo"] = _norm(_bordes(x, 4), 0.35)
    r = np.random.default_rng(10312)                             # el cumpleaños: cuatro notas de cajita de música
    x = np.zeros(int(SR * 1.3))
    for k, f in enumerate((784.0, 784.0, 880.0, 784.0)):
        _poner(x, (_seno(f, 0.4) + 0.3 * _seno(2 * f, 0.4)) * _decae(0.4, 0.12), 0.2 * k, 0.5)
    x += 0.01 * r.standard_normal(len(x)) * np.exp(-_t(1.3) / 0.3)
    S["cumple_aviso"] = _norm(_bordes(x, 6), 0.45)
    r = np.random.default_rng(10313)                             # la lavadora: el tambor que gira, el agua que chapotea y el centrifugado
    d = 3.0
    t = _t(d)
    giro = 0.5 + 0.5 * np.sin(PI2 * (0.8 + 2.5 * (t / d) ** 2) * t)
    agua = _filtro(r.standard_normal(len(t)), 200, 1500) * giro * np.minimum(1.0, (d - t) / 1.0)
    motor = np.sin(PI2 * np.cumsum(50 + 120 * (t / d) ** 2) / SR) * 0.4 * (t / d)
    S["lavadora"] = _norm(_bordes(agua + motor, 40), 0.45)
    r = np.random.default_rng(10314)                             # olisquear: tres inspiraciones cortas por la nariz
    x = np.zeros(int(SR * 0.9))
    for k in range(3):
        _poner(x, susurro(r, 0.12, 1200, 5000), 0.05 + 0.2 * k, 0.8)
    S["olisquear"] = _norm(_bordes(x, 4), 0.4)
    r = np.random.default_rng(10315)                             # el perfume: dos pulsaciones de espray
    x = np.zeros(int(SR * 0.8))
    for k in range(2):
        d = 0.22
        t = _t(d)
        _poner(x, _filtro(r.standard_normal(len(t)), 3000, 10000) * np.minimum(1.0, t / 0.01) * np.exp(-t / 0.12), 0.03 + 0.32 * k, 0.8)
    S["perfume"] = _norm(_bordes(x, 4), 0.4)
    r = np.random.default_rng(10316)                             # la lectura del testamento: un acorde grave de órgano, lento y solemne
    d = 3.0
    t = _t(d)
    x = sum((np.sin(PI2 * f * t) + 0.3 * np.sin(PI2 * 2 * f * t)) for f in (110.0, 130.8, 164.8))
    x *= np.minimum(1.0, t / 0.8) * np.minimum(1.0, (d - t) / 1.0)
    x += 0.02 * _filtro(r.standard_normal(len(t)), 100, 800)
    S["testamento_lectura"] = _norm(_bordes(x, 20), 0.45)
    r = np.random.default_rng(10317)                             # la foto de un fan: el obturador del móvil, dos clics y un siseo
    x = np.zeros(int(SR * 0.4))
    for k in range(2):
        _poner(x, _filtro(r.standard_normal(int(SR * 0.02)), 2000, 8000) * _decae(0.02, 0.004), 0.02 + 0.09 * k, 0.9)
    _poner(x, _filtro(r.standard_normal(int(SR * 0.08)), 4000, 9000) * _decae(0.08, 0.03), 0.04, 0.2)
    S["camara_foto"] = _norm(_bordes(x, 3), 0.45)


def _sonidos_poder(S):
    """Secretos y favores de los poderosos y la política municipal (1.8.3, poder.py y politica.py): el secreto que
    descubres, el chantaje, el favor que se cobra, el mazo del pleno y el recuento de las elecciones. Todo sintetizado
    aquí, cada uno con su semilla (10400 a 10404), para no cambiar ningún otro."""
    r = np.random.default_rng(10400)                             # un secreto: un papel que se desliza y dos notas graves, misteriosas, de semitono
    d = 0.9
    x = np.zeros(int(SR * d))
    _poner(x, _filtro(r.standard_normal(int(SR * 0.25)), 1500, 6000) * np.sin(np.pi * _t(0.25) / 0.25), 0.0, 0.25)
    _poner(x, _nota(220.0, 0.6, 0.3, (1, 0.5, 0.2)), 0.18, 0.5)
    _poner(x, _nota(233.1, 0.55, 0.3, (1, 0.5, 0.2)), 0.4, 0.45)
    S["po_secreto"] = _norm(_filtro(_bordes(x, 8), None, 4000), 0.4)
    r = np.random.default_rng(10401)                             # el chantaje: un sobre que se cierra y un acorde grave y tenso que baja
    d = 0.9
    x = np.zeros(int(SR * d))
    _poner(x, _filtro(r.standard_normal(int(SR * 0.08)), 800, 4000) * _decae(0.08, 0.02), 0.0, 0.5)
    t = _t(0.7)
    tenso = sum(np.sin(PI2 * np.cumsum(f * (1 - 0.06 * t / 0.7)) / SR) for f in (146.8, 207.7)) * _decae(0.7, 0.35)
    _poner(x, tenso, 0.1, 0.4)
    S["po_chantaje"] = _norm(_filtro(_bordes(x, 8), None, 3000), 0.42)
    r = np.random.default_rng(10402)                             # un favor que se cobra: un sello de goma sobre papel y una nota que sube
    d = 0.6
    x = np.zeros(int(SR * d))
    golpe = _filtro(r.standard_normal(int(SR * 0.05)), 150, 1500) * _decae(0.05, 0.012) + 0.6 * _seno(110.0, 0.05) * _decae(0.05, 0.015)
    _poner(x, golpe, 0.0, 0.9)
    _poner(x, _nota(523.3, 0.25, 0.08), 0.12, 0.3)
    _poner(x, _nota(784.0, 0.35, 0.12), 0.22, 0.3)
    S["po_favor"] = _norm(_bordes(x, 4), 0.45)
    r = np.random.default_rng(10403)                             # el mazo del pleno: dos golpes secos de madera en una sala que resuena
    d = 1.0
    x = np.zeros(int(SR * d))
    for k in range(2):
        g = _filtro(r.standard_normal(int(SR * 0.06)), 300, 2500) * _decae(0.06, 0.01) + 0.7 * _seno(180.0, 0.06) * _decae(0.06, 0.02)
        _poner(x, g, 0.02 + 0.28 * k, 0.9 if k == 0 else 1.0)
    eco = np.zeros_like(x)
    for k, retraso in enumerate((0.07, 0.15, 0.24)):
        i = int(SR * retraso)
        eco[i:] += x[:len(x) - i] * (0.35 / (k + 1))
    S["po_mazo"] = _norm(_bordes(x + _filtro(eco, None, 2000), 8), 0.5)
    r = np.random.default_rng(10404)                             # el recuento: un murmullo de sala, el roce de papeletas y tres notas que suben
    d = 1.4
    t = _t(d)
    x = 0.12 * _filtro(r.standard_normal(len(t)), 200, 1200) * np.sin(np.pi * t / d)
    for k in range(5):
        _poner(x, _filtro(r.standard_normal(int(SR * 0.03)), 2000, 7000) * _decae(0.03, 0.008), 0.05 + 0.11 * k + 0.03 * r.random(), 0.35)
    for k, f in enumerate((392.0, 493.9, 587.3)):
        _poner(x, _nota(f, 0.5, 0.2), 0.65 + 0.15 * k, 0.4)
    S["po_recuento"] = _norm(_bordes(x, 10), 0.42)


def _sonidos_orientacion_183(S):
    """La orientación, el volante y el combate de oído de la 1.8.3 (orientacion.py, volante.py y amenazas.py): la baliza
    que se afina de frente, los cuatro lados, la exploración, los bordes, el botín en el suelo, las demás balizas, el carril,
    la cuenta atrás, la frenada, el golpe que viene, quién te apunta, esquivar y la mira a mano. Todo sintetizado aquí, cada
    uno con su semilla (10700 a 10719), para no cambiar ningún otro. Las señales son cortas, limpias y distintas entre sí."""
    r = np.random.default_rng(10700)                             # de frente: un tono puro, limpio y agudo, sin armónicos, que se abre suave
    d = 0.22
    t = _t(d)
    fr = _seno(1760.0, d) * np.minimum(1.0, t / 0.015) * np.exp(-np.maximum(0.0, t - 0.03) / 0.07)
    S["baliza_frente"] = _norm(_bordes(fr + 0.0005 * r.standard_normal(len(t)), 3), 0.55)
    r = np.random.default_rng(10701)                             # los cuatro lados: un golpe de marimba, redondo y grave
    d = 0.32
    ma = (_seno(587.0, d) + 0.35 * _seno(587.0 * 3.98, d) * _decae(d, 0.03)) * _decae(d, 0.11, 0.002)
    ma += 0.05 * _filtro(r.standard_normal(int(SR * d)), 1500, 5000) * _decae(d, 0.006, 0.0005)
    S["tono_cuatro_lados"] = _norm(_bordes(ma, 3), 0.6)
    r = np.random.default_rng(10702)                             # una calle nueva: un «tin» diminuto y brillante, muy corto
    d = 0.09
    ti = (_seno(2637.0, d) + 0.3 * _seno(3951.0, d)) * _decae(d, 0.022, 0.001)
    S["tono_tramo_nuevo"] = _norm(_bordes(ti + 0.002 * r.standard_normal(len(ti)), 2), 0.4)
    r = np.random.default_rng(10703)                             # un barrio entero: un arpegio de campanillas que sube, do, mi, sol y do
    ex = np.zeros(int(SR * 1.6))
    for k, f in enumerate((523.3, 659.3, 784.0, 1046.5)):
        cam = sum(g * _seno(f * m, 0.9, r.uniform(0, 6)) * _decae(0.9, tau, 0.002) for m, g, tau in ((1.0, 1.0, 0.35), (2.76, 0.4, 0.12), (5.4, 0.2, 0.05)))
        _poner(ex, cam, 0.02 + 0.13 * k, 0.7 + 0.1 * k)
    _poner(ex, _nota(1046.5, 0.7, 0.3, (1, 0.5, 0.25)) + _nota(1318.5, 0.7, 0.3, (1, 0.4)), 0.62, 0.5)
    S["explorado_barrio"] = _norm(_bordes(ex, 8), 0.6)
    r = np.random.default_rng(10704)                             # el borde del agua: una ola que rompe contra la piedra y dos notas que bajan
    d = 0.9
    t = _t(d)
    ola = _filtro(r.standard_normal(len(t)), 250, 1400) * np.sin(np.pi * np.minimum(1.0, t / 0.55)) ** 2 * (0.6 + 0.4 * np.sin(PI2 * 7 * t))
    ag = 0.55 * ola
    _poner(ag, _nota(587.0, 0.22, 0.1, (1, 0.3)), 0.12, 0.6)
    _poner(ag, _nota(440.0, 0.3, 0.12, (1, 0.3)), 0.34, 0.6)
    S["tono_borde_agua"] = _norm(_bordes(ag, 8), 0.6)
    r = np.random.default_rng(10705)                             # la vía: el «tin» del raíl de acero golpeado, dos veces, inarmónico
    vi = np.zeros(int(SR * 0.7))
    for k in range(2):
        rail = sum(g * _seno(f, 0.4, r.uniform(0, 6)) * _decae(0.4, tau, 0.0008) for f, g, tau in ((1840.0, 1.0, 0.12), (2710.0, 0.6, 0.07), (4430.0, 0.3, 0.04)))
        _poner(vi, rail, 0.02 + 0.22 * k, 1.0 - 0.3 * k)
    S["tono_borde_via"] = _norm(_bordes(vi, 4), 0.55)
    r = np.random.default_rng(10706)                             # el dinero en el suelo: unas monedas que tintinean de vez en cuando (en bucle)
    di = np.zeros(int(SR * 1.8))
    for t0 in (0.05, 0.14, 0.2, 0.33):
        mon = sum(g * _seno(f * r.uniform(0.97, 1.03), 0.15, r.uniform(0, 6)) * _decae(0.15, tau, 0.0005) for f, g, tau in ((3150.0, 1.0, 0.05), (4720.0, 0.6, 0.03), (6900.0, 0.3, 0.02)))
        _poner(di, mon, t0, r.uniform(0.5, 1.0))
    S["loc_botin_dinero"] = _norm(_bordes(di, 6), 0.45)
    r = np.random.default_rng(10707)                             # un arma en el suelo: un golpe de metal pesado y apagado (en bucle)
    ar = np.zeros(int(SR * 2.0))
    _poner(ar, _filtro(_metal(420.0, 0.35, 0.09, r), 150, 3500), 0.05, 1.0)
    _poner(ar, _filtro(r.standard_normal(int(SR * 0.04)), 200, 2000) * _decae(0.04, 0.01, 0.0005), 0.05, 0.6)
    S["loc_botin_arma"] = _norm(_bordes(ar, 6), 0.45)
    r = np.random.default_rng(10708)                             # munición en el suelo: tres casquillos de latón que ruedan y chocan (en bucle)
    mu = np.zeros(int(SR * 1.7))
    for k, t0 in enumerate((0.05, 0.11, 0.19)):
        cas = sum(g * _seno(f * (1 + 0.04 * k), 0.12, r.uniform(0, 6)) * _decae(0.12, tau, 0.0005) for f, g, tau in ((5200.0, 1.0, 0.02), (7600.0, 0.5, 0.012)))
        _poner(mu, cas, t0, 0.9 - 0.15 * k)
    S["loc_botin_municion"] = _norm(_bordes(mu, 6), 0.4)
    r = np.random.default_rng(10709)                             # la baliza de casa: dos notas cálidas que bajan, sol y do, como un timbre de puerta
    ca = np.zeros(int(SR * 0.6))
    _poner(ca, _nota(784.0, 0.3, 0.16, (1, 0.3, 0.1)), 0.0, 0.8)
    _poner(ca, _nota(523.3, 0.35, 0.2, (1, 0.3, 0.1)), 0.17, 0.8)
    S["baliza_casa"] = _norm(_bordes(ca + 0.0005 * r.standard_normal(len(ca)), 4), 0.55)
    r = np.random.default_rng(10710)                             # la baliza del marcador: una cuerda punteada, aguda y con un leve vibrato
    d = 0.3
    t = _t(d)
    fase = PI2 * np.cumsum(990.0 * (1 + 0.006 * np.sin(PI2 * 7 * t))) / SR
    cu = (np.sin(fase) + 0.5 * np.sin(2 * fase) + 0.25 * np.sin(3 * fase)) * _decae(d, 0.08, 0.001)
    S["baliza_marcador"] = _norm(_bordes(cu + 0.0005 * r.standard_normal(len(t)), 3), 0.5)
    r = np.random.default_rng(10711)                             # la baliza de quien va contigo: un silbido de dos notas que suben, como quien te llama
    co = np.zeros(int(SR * 0.45))
    for k, (f0, f1) in enumerate(((1200.0, 1500.0), (1500.0, 1900.0))):
        d = 0.14
        t = _t(d)
        sil = _barrido(f0, f1, d) * np.sin(np.pi * t / d) ** 1.5 + 0.08 * _filtro(r.standard_normal(len(t)), 1500, 5000) * np.sin(np.pi * t / d)
        _poner(co, sil, 0.02 + 0.18 * k, 0.8)
    S["baliza_companero"] = _norm(_bordes(co, 4), 0.5)
    r = np.random.default_rng(10712)                             # el carril: el zumbido corto de una banda rugosa, como pisar la línea
    d = 0.09
    t = _t(d)
    zu = np.sign(np.sin(PI2 * 170 * t)) * (0.5 + 0.5 * np.sign(np.sin(PI2 * 28 * t))) * np.sin(np.pi * t / d)
    S["tono_carril"] = _norm(_filtro(zu + 0.2 * r.standard_normal(len(t)), 80, 2200), 0.5)
    r = np.random.default_rng(10713)                             # la cuenta atrás: un pitido limpio de un décimo de segundo
    d = 0.1
    t = _t(d)
    pi_ = (_seno(1000.0, d) + 0.15 * _seno(2000.0, d)) * np.minimum(1.0, np.minimum(t / 0.004, (d - t) / 0.02))
    S["tono_cuenta_giro"] = _norm(pi_ + 0.0005 * r.standard_normal(len(t)), 0.55)
    r = np.random.default_rng(10714)                             # la frenada: un «bip» triangular y suave, que el juego sube de tono
    d = 0.08
    t = _t(d)
    tri = 2 * np.abs(2 * ((620.0 * t) % 1.0) - 1) - 1
    S["tono_frenada"] = _norm(tri * np.sin(np.pi * t / d) + 0.0005 * r.standard_normal(len(t)), 0.5)
    r = np.random.default_rng(10715)                             # el golpe que viene: un silbido de aire que sube deprisa, un brazo que se lanza
    d = 0.3
    t = _t(d)
    go = np.zeros(len(t))
    for k in range(6):
        lo = 300 + 350 * k
        tramo = _filtro(r.standard_normal(len(t)), lo, lo * 1.8) * np.exp(-((t - 0.04 * k - 0.05) / 0.045) ** 2)
        go += tramo
    S["tono_golpe"] = _norm(_bordes(go, 4), 0.6)
    r = np.random.default_rng(10716)                             # te apuntan: el clic seco de un seguro y un chirrido agudo que sube, de mira láser
    ap = np.zeros(int(SR * 0.32))
    _poner(ap, _filtro(r.standard_normal(int(SR * 0.012)), 2500, 9000) * _decae(0.012, 0.003, 0.0003), 0.0, 1.0)
    d = 0.2
    t = _t(d)
    _poner(ap, _barrido(2400.0, 3400.0, d) * np.sin(np.pi * t / d) ** 2, 0.06, 0.5)
    S["tono_te_apuntan"] = _norm(_bordes(ap, 3), 0.55)
    r = np.random.default_rng(10717)                             # esquivar: un roce de ropa y aire que baja, el cuerpo que se agacha a tiempo
    d = 0.38
    t = _t(d)
    es = np.zeros(len(t))
    for k in range(5):
        lo = 2200 - 380 * k
        es += _filtro(r.standard_normal(len(t)), lo, lo * 1.7) * np.exp(-((t - 0.05 * k - 0.06) / 0.05) ** 2)
    es += 0.3 * _filtro(r.standard_normal(len(t)), 600, 4000) * np.sin(np.pi * t / d) ** 3
    S["esquiva"] = _norm(_bordes(es, 4), 0.55)
    r = np.random.default_rng(10718)                             # la mira a mano: un clic diminuto, de relojería, que el juego sube de tono
    d = 0.025
    cl = _filtro(r.standard_normal(int(SR * d)), 1800, 7000) * _decae(d, 0.004, 0.0003) + 0.4 * _seno(2200.0, d) * _decae(d, 0.006, 0.0005)
    S["tono_mira"] = _norm(cl, 0.45)
    r = np.random.default_rng(10719)                             # en el blanco: el doble clic más agudo y una nota corta encima
    bl = np.zeros(int(SR * 0.16))
    for t0 in (0.0, 0.05):
        _poner(bl, _filtro(r.standard_normal(int(SR * 0.02)), 2500, 9000) * _decae(0.02, 0.004, 0.0003), t0, 0.8)
    _poner(bl, _seno(2960.0, 0.08) * _decae(0.08, 0.025, 0.001), 0.05, 0.4)
    S["tono_mira_blanco"] = _norm(_bordes(bl, 2), 0.5)


def _sonidos_aliento_motos(S):
    """La 1.8.3, a pie y en moto: la respiración agitada al cansarte de correr, la caída de la moto, el cierre del casco
    y los motores de la custom (dos cilindros que retumban) y de la moto eléctrica (un zumbido que sube). Cada uno con su
    semilla (9900 a 9904), para no cambiar ningún otro."""
    r = np.random.default_rng(9900)                              # la respiración agitada: dos inspiraciones y espiraciones rápidas, con la voz rota del esfuerzo
    re_ = np.zeros(int(SR * 1.5))
    for k in range(2):
        t0 = 0.05 + 0.7 * k
        ti = _t(0.24)
        dentro = _filtro(r.standard_normal(len(ti)), 900, 4200) * np.sin(np.pi * ti / 0.24) ** 1.5
        _poner(re_, dentro, t0, 0.45)
        te = _t(0.34)
        fuera = _filtro(r.standard_normal(len(te)), 350, 2600) * np.sin(np.pi * te / 0.34) ** 1.2
        fuera += 0.18 * _seno(150 + 10 * k, 0.34) * np.sin(np.pi * te / 0.34) ** 2
        _poner(re_, fuera, t0 + 0.27, 0.7)
    S["respiracion_agitada"] = _norm(_bordes(re_, 10), 0.5)
    r = np.random.default_rng(9901)                              # la caída: el golpe del cuerpo, la chapa y el plástico que arrastran por el asfalto y un cristal
    cm = np.zeros(int(SR * 2.0))
    _poner(cm, _filtro(r.standard_normal(int(SR * 0.25)), 40, 500) * _decae(0.25, 0.06, 0.001), 0.0, 1.0)
    _poner(cm, _metal(310, 0.6, 0.12, r), 0.08, 0.6)
    ta = _t(1.2)
    arrastre = _filtro(r.standard_normal(len(ta)), 1500, 7000) * (0.6 + 0.4 * np.abs(np.sin(PI2 * 23 * ta))) * np.exp(-ta / 0.5)
    _poner(cm, arrastre, 0.2, 0.55)
    _poner(cm, _filtro(r.standard_normal(int(SR * 0.15)), 3000, 9000) * _decae(0.15, 0.03), 0.35, 0.3)
    _poner(cm, _filtro(r.standard_normal(int(SR * 0.2)), 60, 700) * _decae(0.2, 0.05), 0.95, 0.45)
    S["caida_moto"] = _norm(_bordes(cm, 10), 0.85)
    r = np.random.default_rng(9902)                              # el casco: el roce del acolchado al encajarlo y el clic de la hebilla
    cs = np.zeros(int(SR * 0.8))
    tc = _t(0.3)
    _poner(cs, _filtro(r.standard_normal(len(tc)), 500, 3000) * np.sin(np.pi * tc / 0.3) ** 2, 0.0, 0.4)
    _poner(cs, (_seno(2600, 0.04) + _filtro(r.standard_normal(int(SR * 0.04)), 2000, 8000)) * _decae(0.04, 0.006), 0.45, 0.7)
    _poner(cs, (_seno(3100, 0.03) + _filtro(r.standard_normal(int(SR * 0.03)), 2500, 9000)) * _decae(0.03, 0.005), 0.52, 0.5)
    S["casco_moto"] = _norm(_bordes(cs, 6), 0.5)
    r = np.random.default_rng(9903)                              # la custom: dos cilindros en V, golpes graves desiguales que retumban; se repite sin corte
    d = 1.0
    tt = _t(d)
    ch = np.zeros_like(tt)
    for t0 in np.arange(0.0, d, 0.125):
        for off, g in ((0.0, 1.0), (0.045, 0.7)):
            n = int(SR * 0.07)
            i0 = int((t0 + off) * SR) % len(ch)
            golpe = (_seno(52.0, 0.07) + 0.5 * _seno(104.0, 0.07)) * _decae(0.07, 0.025, 0.002) + 0.25 * _filtro(r.standard_normal(n), 60, 900) * _decae(0.07, 0.02)
            fin = min(len(ch), i0 + n)
            ch[i0:fin] += g * golpe[:fin - i0]
    ch += 0.15 * _filtro(r.standard_normal(len(tt)), 80, 600)
    S["motor_chopper"] = _norm(np.tanh(ch * 1.5), 0.55)
    r = np.random.default_rng(9904)                              # la eléctrica: un zumbido limpio del motor y el silbido suave del inversor; se repite sin corte
    el = 0.6 * _seno(220.0, d) + 0.25 * _seno(440.0, d) + 0.12 * _seno(1320.0, d) + 0.05 * _seno(3960.0, d)
    el *= 1.0 + 0.05 * np.sin(PI2 * 4.0 * tt)
    el += 0.05 * _filtro(r.standard_normal(len(tt)), 2000, 6000)
    S["motor_electrico"] = _norm(el, 0.35)


def _sonidos_foro_183c(S):
    """La 1.8.3, tercera tanda del foro (foro_183c.py): la camilla de la ambulancia que se despliega y se recoge, y la orden
    a los tuyos en el vehículo. Cada uno con su semilla (10000 a 10002), para no cambiar ningún otro."""
    r = np.random.default_rng(10000)                             # la camilla se despliega: el pestillo, las patas de aluminio que bajan y encajan, y las ruedas
    de = np.zeros(int(SR * 1.3))
    _poner(de, (_seno(2300, 0.03) + _filtro(r.standard_normal(int(SR * 0.03)), 2000, 8000)) * _decae(0.03, 0.006), 0.0, 0.6)
    tb = _t(0.45)
    deslizar = _filtro(r.standard_normal(len(tb)), 700, 4500) * np.sin(np.pi * tb / 0.45) ** 1.5
    _poner(de, deslizar, 0.06, 0.35)
    _poner(de, _metal(520, 0.35, 0.08, r), 0.5, 0.65)
    _poner(de, _metal(610, 0.3, 0.07, r), 0.58, 0.5)
    tr_ = _t(0.55)
    ruedas = _filtro(r.standard_normal(len(tr_)), 150, 1400) * (0.5 + 0.5 * np.abs(np.sin(PI2 * 9 * tr_))) * np.sin(np.pi * tr_ / 0.55)
    _poner(de, ruedas, 0.72, 0.4)
    S["camilla_desplegar"] = _norm(_bordes(de, 8), 0.7)
    r = np.random.default_rng(10001)                             # la camilla se recoge: las ruedas, las patas que se pliegan y el golpe seco al encajar en la ambulancia
    rc = np.zeros(int(SR * 1.3))
    tr_ = _t(0.45)
    _poner(rc, _filtro(r.standard_normal(len(tr_)), 150, 1400) * (0.5 + 0.5 * np.abs(np.sin(PI2 * 11 * tr_))) * np.sin(np.pi * tr_ / 0.45), 0.0, 0.4)
    _poner(rc, _metal(480, 0.3, 0.07, r), 0.45, 0.55)
    tb = _t(0.3)
    _poner(rc, _filtro(r.standard_normal(len(tb)), 600, 4000) * np.sin(np.pi * tb / 0.3) ** 1.5, 0.55, 0.3)
    _poner(rc, _filtro(r.standard_normal(int(SR * 0.18)), 50, 600) * _decae(0.18, 0.04, 0.001), 0.9, 0.9)
    _poner(rc, _metal(300, 0.25, 0.06, r), 0.9, 0.4)
    S["camilla_recoger"] = _norm(_bordes(rc, 8), 0.75)
    r = np.random.default_rng(10002)                             # la orden a los tuyos: dos golpes de nudillos en la chapa y un silbido corto que sube
    oa = np.zeros(int(SR * 0.7))
    for k, t0 in enumerate((0.0, 0.12)):
        golpe = (_seno(180 - 20 * k, 0.08) + 0.4 * _filtro(r.standard_normal(int(SR * 0.08)), 300, 2500)) * _decae(0.08, 0.02, 0.001)
        _poner(oa, golpe, t0, 0.8)
    _poner(oa, _barrido(1400, 2100, 0.22) * np.sin(np.pi * _t(0.22) / 0.22), 0.32, 0.35)
    S["orden_acompanantes"] = _norm(_bordes(oa, 6), 0.6)


def _sonidos_foro_183(S):
    """Las mejoras del foro de la 1.8.3: la puerta del calabozo y el furgón del traslado (sacar a los tuyos), el coche
    fúnebre y la tierra (la funeraria), el astillero (el varadero, la lijadora, la hélice, la ecosonda, el foco y la
    escotilla de la bodega) y el teatro y los conciertos (el público, el telón, los aplausos, las risas, la orquesta que
    afina, el rock, el pop, el flamenco, la música clásica y la ópera). Todo sintetizado aquí, sin grabaciones de nadie.
    Cada uno con su semilla (9850 a 9869), para no cambiar ningún otro."""
    r = np.random.default_rng(9850)                              # la puerta del calabozo: el cerrojo que corre, la reja que se abre y el golpe contra el tope
    ca = np.zeros(int(SR * 2.4))
    tt = _t(0.35)
    _poner(ca, _filtro(r.standard_normal(len(tt)), 800, 5000) * (0.5 + 0.5 * np.sign(np.sin(PI2 * 40 * tt))) * np.sin(np.pi * tt / 0.35), 0.05, 0.5)
    _poner(ca, _metal(420, 0.5, 0.15, r), 0.45, 0.6)
    tt = _t(0.9)
    _poner(ca, _filtro(_barrido(180, 140, 0.9, "sierra"), 200, 2500) * np.sin(np.pi * tt / 0.9) * 0.35, 0.7, 0.6)
    _poner(ca, _metal(260, 0.9, 0.3, r), 1.55, 0.9)
    S["calabozo_puerta"] = _norm(_galeria(ca, r, 1.2, 0.4)[: int(SR * 3.0)], 0.6)
    r = np.random.default_rng(9851)                              # el furgón del traslado: un diésel grueso que pasa y las rejas de dentro que traquetean
    d = 4.0
    tt = _t(d)
    rpm = 30 + 8 * np.sin(PI2 * 0.25 * tt)
    fase = PI2 * np.cumsum(rpm) / SR
    motor = sum((0.7 ** k) * np.sin(fase * k) for k in range(1, 9)) + 0.4 * _filtro(r.standard_normal(len(tt)), 60, 600)
    paso = np.exp(-((tt - d / 2) / 1.1) ** 2)
    rejas = np.zeros(len(tt))
    for _ in range(26):
        _poner(rejas, _metal(r.uniform(700, 1300), 0.12, 0.03, r), r.uniform(0.4, d - 0.4), r.uniform(0.1, 0.25))
    S["furgon_traslado"] = _norm(_bordes(_filtro(motor, 30, 1800) * (0.25 + paso) + rejas * paso, 40), 0.6)
    r = np.random.default_rng(9852)                              # el coche fúnebre: un motor grande al ralentí, la grava bajo las ruedas, despacio, y la puerta de atrás
    d = 4.5
    tt = _t(d)
    fase = PI2 * np.cumsum(24 + 2 * np.sin(PI2 * 0.3 * tt)) / SR
    motor = sum((0.6 ** k) * np.sin(fase * k) for k in range(1, 8))
    grava = _filtro(r.standard_normal(len(tt)), 900, 6000) * (0.5 + 0.5 * np.abs(np.sin(PI2 * 1.7 * tt))) * 0.35
    cf = (_filtro(motor, 30, 900) * 0.6 + grava) * np.minimum(1.0, tt / 1.0) * np.clip((3.4 - tt) / 0.8, 0, 1)
    cf = np.concatenate([cf, np.zeros(int(SR * 0.8))])
    _poner(cf, _filtro(r.standard_normal(int(SR * 0.25)), 60, 900) * _decae(0.25, 0.06) + 0.5 * _seno(90, 0.25) * _decae(0.25, 0.08), 3.9, 0.9)
    S["coche_funebre"] = _norm(_bordes(cf, 30), 0.55)
    r = np.random.default_rng(9853)                              # la tierra: tres paladas que caen sobre la madera, cada vez más sordas
    ti = np.zeros(int(SR * 3.6))
    for k in range(3):
        _poner(ti, _filtro(r.standard_normal(int(SR * 0.18)), 1500, 6000) * _decae(0.18, 0.05), 0.1 + 1.15 * k, 0.4)
        golpe = _filtro(r.standard_normal(int(SR * 0.6)), 50, 1400 - 350 * k) * _decae(0.6, 0.12) + (0.7 - 0.2 * k) * _seno(110, 0.6) * _decae(0.6, 0.09)
        _poner(ti, golpe, 0.35 + 1.15 * k, 1.0 - 0.15 * k)
        for _ in range(30):
            _poner(ti, _filtro(r.standard_normal(int(SR * 0.01)), 2000, 8000) * _decae(0.01, 0.003), 0.4 + 1.15 * k + r.uniform(0, 0.6), r.uniform(0.05, 0.2))
    S["tierra_pala"] = _norm(_bordes(ti, 10), 0.6)
    r = np.random.default_rng(9854)                              # el astillero: agua contra el varadero, gaviotas, martillazos y una radial lejos
    d = 9.0
    tt = _t(d)
    agua = _filtro(r.standard_normal(len(tt)), 80, 900) * (0.6 + 0.4 * np.sin(PI2 * 0.18 * tt)) * 0.5
    ast = agua.copy()
    for t0 in (1.0, 1.45, 1.9, 5.2, 5.6):
        _poner(ast, _metal(r.uniform(500, 800), 0.25, 0.06, r), t0, 0.25)
    for t0 in (2.8, 7.1):
        g = _t(0.5)
        _poner(ast, np.sin(PI2 * np.cumsum(1900 + 700 * np.sin(PI2 * 3 * g) * np.exp(-g * 4)) / SR) * _decae(0.5, 0.2, 0.02), t0, 0.12)
    rad = _t(1.6)
    _poner(ast, _filtro(r.standard_normal(len(rad)) + 0.5 * _seno(3200, 1.6), 2000, 7000) * np.sin(np.pi * rad / 1.6) ** 2, 3.6, 0.12)
    S["astillero_ambiente"] = _norm(_bucle(ast, 200), 0.4)
    r = np.random.default_rng(9855)                              # la lijadora sobre el casco: un zumbido que vibra y raspa la fibra, a pasadas
    d = 2.6
    tt = _t(d)
    lij = (_filtro(r.standard_normal(len(tt)), 1200, 8000) * (0.6 + 0.4 * np.sin(PI2 * 2.2 * tt)) + 0.35 * _sierra(160, d) + 0.2 * _seno(320, d))
    S["casco_lijado"] = _norm(_bordes(lij * np.minimum(1.0, tt / 0.15) * np.minimum(1.0, (d - tt) / 0.25), 10), 0.5)
    r = np.random.default_rng(9856)                              # la hélice: la llave que aprieta la tuerca, el metal y el motor que arranca a la primera
    he = np.zeros(int(SR * 3.0))
    for k in range(4):
        _poner(he, (_filtro(r.standard_normal(int(SR * 0.05)), 1500, 6000) + 0.5 * _seno(2100 + 200 * k, 0.05)) * _decae(0.05, 0.012), 0.1 + 0.16 * k, 0.5)
    _poner(he, _metal(900, 0.6, 0.2, r), 0.85, 0.5)
    m = _t(1.6)
    fase = PI2 * np.cumsum(20 + 55 * np.minimum(1.0, m / 0.5)) / SR
    _poner(he, _filtro(sum((0.65 ** k) * np.sin(fase * k) for k in range(1, 8)), 30, 2200) * np.minimum(1.0, m / 0.1) * np.minimum(1.0, (1.6 - m) / 0.5), 1.3, 0.7)
    S["helice_montar"] = _norm(_bordes(he, 10), 0.55)
    r = np.random.default_rng(9857)                              # la ecosonda: un pitido que sale, su eco del fondo, y el pitido corto de que hay peces
    ec = np.zeros(int(SR * 1.8))
    _poner(ec, _seno(1450, 0.12) * _decae(0.12, 0.05, 0.002), 0.0, 0.6)
    _poner(ec, _filtro(_seno(1450, 0.3) * _decae(0.3, 0.1, 0.02), 900, 2000), 0.45, 0.25)
    for k in range(2):
        _poner(ec, (_seno(2300, 0.07) + 0.3 * _seno(4600, 0.07)) * _decae(0.07, 0.03, 0.001), 1.1 + 0.13 * k, 0.5)
    S["ecosonda"] = _norm(_bordes(ec, 6), 0.5)
    r = np.random.default_rng(9858)                              # el foco: un interruptor grueso, el zumbido de la lámpara que se calienta
    fo = np.zeros(int(SR * 1.5))
    _poner(fo, _filtro(r.standard_normal(int(SR * 0.03)), 600, 5000) * _decae(0.03, 0.006) + 0.5 * _seno(1800, 0.03) * _decae(0.03, 0.008), 0.0, 0.8)
    z = _t(1.2)
    _poner(fo, (_seno(100, 1.2) * 0.5 + _seno(200, 1.2) * 0.3 + 0.1 * _filtro(r.standard_normal(len(z)), 3000, 8000)) * np.minimum(1.0, z / 0.4) * np.minimum(1.0, (1.2 - z) / 0.3), 0.1, 0.35)
    S["foco_barco"] = _norm(_bordes(fo, 8), 0.45)
    r = np.random.default_rng(9859)                              # la bodega: el hielo que cae en la nevera y la escotilla que se cierra con su goma
    bo = np.zeros(int(SR * 1.9))
    for _ in range(40):
        _poner(bo, (_seno(r.uniform(2500, 5000), 0.04) + 0.5 * _filtro(r.standard_normal(int(SR * 0.04)), 2000, 8000)) * _decae(0.04, 0.01, 0.0005), r.uniform(0.0, 0.8), r.uniform(0.1, 0.35))
    _poner(bo, _filtro(r.standard_normal(int(SR * 0.3)), 60, 700) * _decae(0.3, 0.07) + 0.6 * _seno(85, 0.3) * _decae(0.3, 0.08), 1.2, 1.0)
    _poner(bo, _metal(1100, 0.2, 0.05, r), 1.22, 0.25)
    S["bodega_cierre"] = _norm(_bordes(bo, 8), 0.55)
    r = np.random.default_rng(9860)                              # el público en la sala: un murmullo de butacas, toses y algún programa que se abre
    d = 8.0
    pu = _murmullo(d, r, 10, 120, 280) * 0.6
    for t0 in r.uniform(0.3, d - 0.5, 6):
        _poner(pu, _filtro(r.standard_normal(int(SR * 0.12)), 200, 2500) * _decae(0.12, 0.03), t0, 0.35)
    for t0 in r.uniform(0.3, d - 0.5, 4):
        _poner(pu, _filtro(r.standard_normal(int(SR * 0.2)), 1500, 6000) * np.sin(np.pi * _t(0.2) / 0.2), t0, 0.15)
    S["publico_sala"] = _norm(_bucle(_filtro(pu, 80, 3000), 200), 0.35)
    r = np.random.default_rng(9861)                              # el telón: la tela pesada que roza, las cuerdas que corren por la polea y el golpe contra el suelo
    tl = np.zeros(int(SR * 3.0))
    tt = _t(2.2)
    _poner(tl, _filtro(r.standard_normal(len(tt)), 200, 2200) * np.sin(np.pi * tt / 2.2) ** 1.5 * 0.7, 0.0, 0.7)
    for k in range(14):
        _poner(tl, _filtro(r.standard_normal(int(SR * 0.04)), 1000, 4000) * _decae(0.04, 0.01), 0.1 + 0.14 * k, 0.25)
    _poner(tl, _filtro(r.standard_normal(int(SR * 0.3)), 40, 500) * _decae(0.3, 0.08), 2.25, 0.8)
    S["telon"] = _norm(_bordes(tl, 10), 0.5)
    r = np.random.default_rng(9862)                              # los aplausos del teatro: una sala entera que aplaude, con algún «bravo» sin palabras
    ap = _aplausos(r, 4.0)
    for t0 in (1.0, 2.2):
        g = _t(0.5)
        _poner(ap, _filtro(_sierra(180 + 20 * t0, 0.5) * np.sin(np.pi * g / 0.5), 300, 2000), t0, 0.12)
    S["aplausos_teatro"] = _norm(ap, 0.6)
    r = np.random.default_rng(9863)                              # las risas del público: carcajadas sin palabras, que suben, se contagian y se apagan
    d = 3.5
    ri = np.zeros(int(SR * d))
    for _ in range(18):
        f0 = r.uniform(150, 340)
        dd = r.uniform(0.9, 2.0)
        g = _t(dd)
        ja = (0.5 + 0.5 * np.sin(PI2 * r.uniform(4.5, 7.0) * g)) ** 3
        voz = _filtro(_sierra(f0 * (1 + 0.08 * np.sin(PI2 * 2 * g)), dd) + 0.5 * r.standard_normal(len(g)), 250, 2600) * ja * np.sin(np.pi * g / dd)
        _poner(ri, voz, r.uniform(0, d - dd), r.uniform(0.3, 0.8))
    S["risas_publico"] = _norm(_bordes(ri, 40), 0.55)
    r = np.random.default_rng(9864)                              # la orquesta que afina: el la del oboe y luego todos encima, cada uno a lo suyo
    d = 4.5
    tt = _t(d)
    af = sum((0.6 ** k) * _seno(440 * (k + 1), d) for k in range(6)) * np.minimum(1.0, tt / 0.2) * 0.5
    for _ in range(12):
        f = 440 * r.choice((0.5, 1.0, 1.5, 2.0, 0.75)) * (1 + r.uniform(-0.01, 0.01))
        t0 = r.uniform(0.8, 2.5)
        dd = d - t0
        g = _t(dd)
        vib = np.sin(PI2 * np.cumsum(f * (1 + 0.004 * np.sin(PI2 * 5.5 * g))) / SR)
        _poner(af, sum((0.5 ** k) * vib ** (k % 2 * 2 + 1) for k in range(3)) * np.minimum(1.0, g / 0.3) * 0.25, t0)
    af *= np.minimum(1.0, (d - tt) / 0.6)
    S["afinar_orquesta"] = _norm(_filtro(af, 120, 5000), 0.5)
    r = np.random.default_rng(9865)                              # el rock: una batería, un bajo y una guitarra distorsionada con un riff de cuatro tiempos
    d = 4.0
    ro = np.zeros(int(SR * d))
    pulso = 0.25
    for k in range(int(d / pulso)):
        t0 = k * pulso
        if k % 4 in (0, 2):
            _poner(ro, _seno(55, 0.2) * _decae(0.2, 0.05) + 0.4 * _filtro(r.standard_normal(int(SR * 0.2)), 40, 300) * _decae(0.2, 0.03), t0, 0.9)
        else:
            _poner(ro, _filtro(r.standard_normal(int(SR * 0.18)), 300, 5000) * _decae(0.18, 0.05), t0, 0.7)
        _poner(ro, _filtro(r.standard_normal(int(SR * 0.05)), 6000, 12000) * _decae(0.05, 0.01), t0 + pulso / 2, 0.25)
    riff = (82.4, 82.4, 98.0, 110.0, 82.4, 82.4, 123.5, 110.0)
    for k in range(int(d / (pulso / 2))):
        f = riff[k % len(riff)]
        nota = np.tanh(6 * (_sierra(f, pulso / 2) + _sierra(f * 1.5, pulso / 2))) * _decae(pulso / 2, 0.2, 0.002)
        _poner(ro, _filtro(nota, 80, 4000), k * pulso / 2, 0.35)
        _poner(ro, _seno(f / 2, pulso / 2) * _decae(pulso / 2, 0.15), k * pulso / 2, 0.4)
    S["concierto_rock"] = _norm(_bordes(ro, 30), 0.6)
    r = np.random.default_rng(9866)                              # el pop: un ritmo de baile, acordes de teclado y una melodía que se pega
    d = 4.0
    po = np.zeros(int(SR * d))
    pulso = 0.5
    for k in range(int(d / pulso)):
        _poner(po, _seno(60, 0.25) * _decae(0.25, 0.06), k * pulso, 0.8)
        if k % 2:
            _poner(po, _filtro(r.standard_normal(int(SR * 0.12)), 1500, 8000) * _decae(0.12, 0.04), k * pulso, 0.4)
        _poner(po, _filtro(r.standard_normal(int(SR * 0.03)), 7000, 12000) * _decae(0.03, 0.008), k * pulso + pulso / 2, 0.2)
    for k, ac in enumerate(((261.6, 329.6, 392.0), (220.0, 261.6, 329.6), (174.6, 220.0, 261.6), (196.0, 246.9, 293.7))):
        x = sum(_nota(f, 1.0, 0.6, (1, 0.5, 0.25, 0.1)) for f in ac)
        _poner(po, x, k * 1.0, 0.25)
    for k, f in enumerate((523.3, 587.3, 659.3, 659.3, 587.3, 523.3, 440.0, 523.3)):
        _poner(po, _nota(f, 0.5, 0.25, (1, 0.2, 0.1)), k * 0.5, 0.3)
    S["concierto_pop"] = _norm(_bordes(po, 30), 0.6)
    r = np.random.default_rng(9867)                              # el flamenco: rasgueos de guitarra en frigio, palmas a compás y un golpe de cajón
    d = 4.2
    fl = np.zeros(int(SR * d))
    acordes = ((164.8, 220.0, 293.7, 392.0, 493.9, 659.3), (174.6, 220.0, 261.6, 349.2, 440.0, 698.5),
               (196.0, 246.9, 293.7, 392.0, 493.9, 587.3), (164.8, 207.7, 246.9, 329.6, 415.3, 659.3))
    for k, ac in enumerate(acordes):
        _poner(fl, _rasgueo(ac, 1.0, r), k * 1.0, 0.5)
        _poner(fl, _rasgueo(ac, 0.5, r), k * 1.0 + 0.5, 0.35)
    for k in range(int(d / 0.25)):
        if k % 12 in (2, 5, 7, 9, 11) or k % 3 == 0:
            _poner(fl, _filtro(r.standard_normal(int(SR * 0.03)), 900, 6000) * _decae(0.03, 0.007, 0.0005), k * 0.25, 0.55)
    for t0 in (0.0, 1.5, 3.0):
        _poner(fl, _seno(90, 0.15) * _decae(0.15, 0.04) + 0.3 * _filtro(r.standard_normal(int(SR * 0.15)), 200, 2000) * _decae(0.15, 0.02), t0, 0.6)
    S["flamenco_palmas"] = _norm(_bordes(fl, 30), 0.6)
    r = np.random.default_rng(9868)                              # la música clásica: cuerdas que tocan una frase en un salón con su eco
    d = 4.5
    cl = np.zeros(int(SR * d))
    frase = ((392.0, 0.5), (440.0, 0.5), (493.9, 0.5), (523.3, 1.0), (493.9, 0.5), (440.0, 0.5), (392.0, 1.0))
    t0 = 0.0
    for f, dd in frase:
        g = _t(dd + 0.15)
        fase = PI2 * np.cumsum(f * (1 + 0.005 * np.sin(PI2 * 5.5 * g))) / SR
        cuerda = sum((0.75 ** k) * np.sin(fase * (k + 1)) for k in range(10)) * np.minimum(1.0, g / 0.08) * np.minimum(1.0, (dd + 0.15 - g) / 0.12)
        _poner(cl, _filtro(cuerda, 200, 5000), t0, 0.5)
        _poner(cl, _filtro(sum((0.7 ** k) * np.sin(fase * (k + 1) / 2) for k in range(6)), 100, 2500) * np.minimum(1.0, g / 0.1) * np.minimum(1.0, (dd + 0.15 - g) / 0.12), t0, 0.25)
        t0 += dd
    S["musica_clasica"] = _norm(_eco_nave(cl, r, 1.6, 0.3)[: int(SR * 5.5)], 0.55)
    r = np.random.default_rng(9869)                              # la ópera: una voz de soprano que sostiene una nota con vibrato, sobre la orquesta, con eco de teatro
    d = 4.5
    tt = _t(d)
    fase = PI2 * np.cumsum(659.3 * (1 + 0.018 * np.sin(PI2 * 5.8 * tt)) * np.where(tt < 1.5, 1.0, np.where(tt < 3.0, 1.122, 1.0))) / SR
    voz = sum(g * np.sin(fase * k) for k, g in ((1, 1.0), (2, 0.5), (3, 0.3), (4, 0.15), (5, 0.08)))
    voz = (_filtro(voz, 400, 3500) + 0.6 * _filtro(voz, 900, 1300)) * np.minimum(1.0, tt / 0.3) * np.minimum(1.0, (d - tt) / 0.5)
    orq = sum(_seno(f, d) * 0.15 for f in (261.6, 329.6, 392.0)) * np.minimum(1.0, tt / 0.6) * np.minimum(1.0, (d - tt) / 0.5)
    S["opera_aria"] = _norm(_eco_nave(voz + orq + 0.02 * r.standard_normal(len(tt)), r, 1.4, 0.3)[: int(SR * 5.5)], 0.55)


def _sonidos_granja_movil(S):
    """La vaca de la granja (mundo_vida.py) y el móvil en vibración (movil_vivo.py), 1.8.6. Semillas 19701 y 19702."""
    r = np.random.default_rng(19701)                             # la vaca: un «mmmuuu» grave, con la boca que se abre y el aire del hocico
    d = 1.7
    t = _t(d)
    x = t / d
    f0 = 118 + 32 * np.sin(np.pi * np.minimum(1.0, x * 1.3)) - 25 * np.maximum(0.0, x - 0.7) + 2.5 * np.sin(PI2 * 5.5 * t)
    fase = PI2 * np.cumsum(f0) / SR
    tono = sum(np.sin(k * fase) / k ** 0.9 for k in range(1, 16))
    abre = np.sin(np.pi * np.minimum(1.0, x * 1.15)) ** 0.7       # de la «m» con la boca cerrada a la «u» abierta
    voz = (1.0 - abre) * _filtro(tono, 80, 450) + abre * (_filtro(tono, 180, 900) + 0.45 * _filtro(tono, 1000, 2000))
    voz += 0.06 * _filtro(r.standard_normal(len(t)), 300, 2500) * abre
    env = np.minimum(1.0, t / 0.12) * np.minimum(1.0, (d - t) / 0.35)
    v = np.zeros(int(SR * 2.0))
    _poner(v, voz * env, 0.03, 1.0)
    S["vaca"] = _norm(_bordes(v, 8), 0.6)

    r = np.random.default_rng(19702)                             # el móvil vibra: dos zumbidos cortos del motorcito, que hace temblar la mesa
    v = np.zeros(int(SR * 1.0))
    for t0 in (0.02, 0.5):
        dz = 0.32
        tz = _t(dz)
        fz = 165 + 8 * np.sin(PI2 * 3.0 * tz)
        fase = PI2 * np.cumsum(fz) / SR
        zumbido = np.sin(fase) + 0.5 * np.sin(2 * fase) + 0.35 * np.sign(np.sin(3 * fase)) * 0.4
        traqueteo = _filtro(r.standard_normal(len(tz)), 600, 3500) * (0.5 + 0.5 * np.sin(fase)) ** 4
        env = np.minimum(1.0, tz / 0.02) * np.minimum(1.0, (dz - tz) / 0.03)
        _poner(v, (_filtro(zumbido, 90, 1800) + 0.35 * traqueteo) * env, t0, 1.0)
    S["movil_vibra"] = _norm(_bordes(v, 4), 0.5)
