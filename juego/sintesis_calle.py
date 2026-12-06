"""Los sonidos de la calle y del crimen: el taller y el mecánico, el mercado negro, la banda, los vehículos de la calle, la policía, las investigaciones, la memoria del crimen, el caos y la protección de las bandas.

Sale de juego/sintesis.py (issue 102, 1.8.5): cada grupo de sonidos en su módulo, con los ayudantes en sintesis_base."""

import numpy as np

from .sintesis_base import *  # noqa: F401,F403


def _sonidos_taller(S):
    """El oficio de mecánico y tu taller (issue 72, 1.8.1): el motor sano y cada avería que se encuentra de oído (bielas,
    turbo, encendido, correa, pastillas, rodamiento, caja de cambios y suspensión), el elevador, la llave de impacto, la
    carraca, el gato, el compresor, el aceite que cae, la máquina de diagnosis, la pistola de pintura, la grúa con su
    cabrestante, la radio y el ambiente del taller, el martillo de chapista y el teléfono del taller. Cada uno con su
    semilla (8601 a 8622), para no cambiar ningún otro; la radio y el ambiente se repiten sin corte."""
    r = np.random.default_rng(8601)                              # bielas: el motor que sube de vueltas y un golpe metálico seco a cada vuelta
    d = 3.2
    mo = _motor_taller(d, r, 900, 2200)
    tt = _t(d)
    fv = (900 + 1300 * tt / d) / 60.0
    fase = np.cumsum(fv) / SR
    toc = np.zeros(int(SR * d))
    clac = _filtro(r.standard_normal(int(SR * 0.025)), 900, 4000) * _decae(0.025, 0.005, 0.0003) + 0.6 * _seno(1400, 0.025) * _decae(0.025, 0.006, 0.0003)
    for i in np.nonzero(np.diff(np.floor(fase)) > 0)[0]:
        _poner(toc, clac, i / SR, 0.5 + 0.5 * i / len(toc))
    S["averia_bielas"] = _norm(mo / (np.max(np.abs(mo)) or 1) * 0.6 + toc * 0.9, 0.7)
    r = np.random.default_rng(8602)                              # turbo: aceleras y un silbido agudo que sube como una tetera, y un soplido al soltar
    d = 3.4
    mo = _motor_taller(d, r, 1000, 3200)
    tv = _t(d)
    fs = 2600 + 3200 * np.clip(tv / 2.6, 0, 1) ** 1.5
    silbido = np.sin(PI2 * np.cumsum(fs) / SR) * np.clip(tv / 2.6, 0, 1) * np.minimum(1.0, (d - tv) / 0.5)
    soplido = np.zeros(len(tv))
    _poner(soplido, _filtro(r.standard_normal(int(SR * 0.4)), 1500, 7000) * _decae(0.4, 0.12), 2.9, 0.6)
    S["averia_turbo"] = _norm(mo / (np.max(np.abs(mo)) or 1) * 0.5 + silbido * 0.35 + soplido, 0.65)
    r = np.random.default_rng(8603)                              # fallo de encendido: el ralentí que tose y se salta explosiones, temblando
    mo = _motor_taller(3.0, r, 780, 760, fallos=0.28, irregular=0.6)
    S["averia_encendido"] = _norm(mo * (0.85 + 0.15 * _seno(2.3, 3.0)), 0.65)
    r = np.random.default_rng(8604)                              # correa: al arrancar, un chirrido agudo que vibra y se va apagando con el ralentí
    d = 3.0
    mo = _motor_taller(d, r, 1100, 850)
    tv = _t(d)
    fch = 2300 + 120 * np.sin(PI2 * 7 * tv)
    fase_ch = PI2 * np.cumsum(fch) / SR
    chirrido = (np.sin(fase_ch) + 0.4 * np.sin(2 * fase_ch)) * np.exp(-tv / 1.4) * np.minimum(1.0, tv / 0.05)
    S["averia_correa"] = _norm(mo / (np.max(np.abs(mo)) or 1) * 0.5 + chirrido * 0.45, 0.65)
    r = np.random.default_rng(8605)                              # pastillas: el coche rodando y, al frenar, un chirrido de metal contra metal
    d = 3.6
    ro = _filtro(r.standard_normal(int(SR * d)), 80, 700) * 0.25
    for t0 in (0.5, 2.0):
        tv = _t(1.1)
        fr = 3900 + 300 * np.sin(PI2 * 11 * tv)
        ch = (np.sin(PI2 * np.cumsum(fr) / SR) * 0.6 + _filtro(r.standard_normal(len(tv)), 2500, 7000) * 0.5) * np.sin(np.pi * tv / 1.1)
        _poner(ro, ch, t0, 0.5)
    S["averia_pastillas"] = _norm(ro, 0.6)
    r = np.random.default_rng(8606)                              # rodamiento: el ruido de la rueda y un zumbido que sube con la velocidad, como un avión
    d = 3.6
    tv = _t(d)
    fz = 110 + 170 * tv / d
    fase_z = PI2 * np.cumsum(fz) / SR
    zum = (np.sin(fase_z) + 0.5 * np.sin(2 * fase_z)) * (0.7 + 0.3 * np.sin(PI2 * (2 + 3 * tv / d) * tv)) * (0.3 + 0.7 * tv / d)
    ro = _filtro(r.standard_normal(len(tv)), 100, 900) * 0.3
    S["averia_rodamiento"] = _norm(ro + _filtro(zum, 60, 900) * 0.6, 0.6)
    r = np.random.default_rng(8607)                              # caja de cambios: el motor sube, se mete la marcha y rasca con un crujido de dientes
    d = 3.0
    mo = _motor_taller(d, r, 1500, 2600)
    ra = np.zeros(int(SR * d))
    for t0 in (0.9, 2.0):
        tv = _t(0.45)
        _poner(ra, _filtro(r.standard_normal(len(tv)), 800, 4000) * (0.5 + 0.5 * np.sign(np.sin(PI2 * 55 * tv))) * np.sin(np.pi * tv / 0.45), t0, 0.8)
    S["averia_caja"] = _norm(mo / (np.max(np.abs(mo)) or 1) * 0.5 + ra * 0.7, 0.65)
    r = np.random.default_rng(8608)                              # suspensión: en cada bache, un golpe seco y grave y algo suelto que tintinea
    d = 3.4
    su = _filtro(r.standard_normal(int(SR * d)), 80, 600) * 0.2
    for t0 in (0.4, 1.3, 2.2, 2.9):
        _poner(su, _filtro(r.standard_normal(int(SR * 0.25)), 30, 200) * _decae(0.25, 0.06) + 0.7 * _seno(70, 0.25) * _decae(0.25, 0.08), t0, 1.0)
        _poner(su, _metal(620.0, 0.3, 0.08, r) * 0.25, t0 + 0.03, 0.6)
    S["averia_suspension"] = _norm(su, 0.6)
    r = np.random.default_rng(8609)                              # el motor sano: un ralentí redondo y regular, con el capó abierto
    S["ralenti_sano"] = _norm(_motor_taller(2.6, r, 820, 820), 0.55)
    r = np.random.default_rng(8610)                              # el elevador: el motor hidráulico que zumba, sube de tono y para con un clac
    d = 3.0
    tv = _t(d)
    fe = 95 + 25 * tv / d
    fase_e = PI2 * np.cumsum(fe) / SR
    el = (np.sin(fase_e) + 0.6 * np.sin(3 * fase_e)) * np.minimum(1.0, tv / 0.2) * np.minimum(1.0, (2.6 - tv).clip(0) / 0.1)
    el = _filtro(el + 0.3 * _filtro(r.standard_normal(len(tv)), 400, 2000), 60, 3000)
    _poner(el, _metal(300.0, 0.4, 0.1, r) * 0.6, 2.62, 1.0)
    S["elevador_taller"] = _norm(el, 0.6)
    r = np.random.default_rng(8611)                              # la llave de impacto: dos ráfagas de martilleo neumático con su silbido de aire
    li = np.zeros(int(SR * 1.8))
    for t0, dur in ((0.0, 0.6), (0.9, 0.7)):
        tv = _t(dur)
        golpes = (0.5 + 0.5 * np.sign(np.sin(PI2 * 28 * tv))) * _filtro(r.standard_normal(len(tv)), 700, 6000)
        _poner(li, golpes * 0.8 + _filtro(r.standard_normal(len(tv)), 3000, 9000) * 0.3, t0, 1.0)
        _poner(li, _metal(900.0, 0.2, 0.05, r) * 0.4, t0 + dur - 0.05, 0.5)
    S["llave_impacto"] = _norm(li, 0.65)
    r = np.random.default_rng(8612)                              # la carraca: el trinquete que clica rápido, ida y vuelta
    ca = np.zeros(int(SR * 1.3))
    for k in range(16):
        t0 = 0.03 + k * 0.075 + (0.12 if k >= 8 else 0.0)
        _poner(ca, _filtro(r.standard_normal(int(SR * 0.012)), 2500, 9000) * _decae(0.012, 0.002, 0.0002) + 0.4 * _seno(3300, 0.012) * _decae(0.012, 0.003, 0.0002), t0, 0.8)
    S["carraca"] = _norm(ca, 0.5)
    r = np.random.default_rng(8613)                              # el gato hidráulico: cuatro bombeos con su crujido y el siseo del aceite
    ga = np.zeros(int(SR * 2.6))
    for k in range(4):
        tv = _t(0.45)
        _poner(ga, _filtro(r.standard_normal(len(tv)), 300, 1500) * np.sin(np.pi * tv / 0.45) * 0.6 + _filtro(_barrido(180, 260, 0.45, "sierra"), 150, 900) * np.sin(np.pi * tv / 0.45) * 0.3, k * 0.6, 0.9)
        _poner(ga, _metal(420.0, 0.15, 0.04, r) * 0.3, k * 0.6 + 0.42, 0.6)
    S["gato_hidraulico"] = _norm(ga, 0.55)
    r = np.random.default_rng(8614)                              # el compresor: arranca su motor, el aire que entra con fuerza y un soplido al cortar
    d = 3.0
    tv = _t(d)
    co = _filtro(_sierra(48, d) + 0.5 * _sierra(96, d), 40, 400) * 0.5 * np.minimum(1.0, tv / 0.15) * np.minimum(1.0, (2.5 - tv).clip(0) / 0.1)
    co += _filtro(r.standard_normal(len(tv)), 1500, 6000) * 0.25 * np.minimum(1.0, tv / 0.3) * np.minimum(1.0, (2.5 - tv).clip(0) / 0.1)
    _poner(co, _filtro(r.standard_normal(int(SR * 0.45)), 2000, 8000) * _decae(0.45, 0.12), 2.5, 0.7)
    S["compresor"] = _norm(co, 0.55)
    r = np.random.default_rng(8615)                              # el aceite que cae: un chorro espeso a la bandeja, con borboteos
    d = 3.0
    tv = _t(d)
    ac = _filtro(r.standard_normal(len(tv)), 200, 1400) * 0.4 * np.minimum(1.0, tv / 0.2) * np.minimum(1.0, (d - tv) / 0.6)
    for t0 in r.uniform(0.2, 2.6, 18):
        f0 = r.uniform(180, 420)
        _poner(ac, _barrido(f0, f0 * 1.5, 0.06) * _decae(0.06, 0.02), t0, r.uniform(0.2, 0.45))
    S["aceite_cae"] = _norm(ac, 0.5)
    r = np.random.default_rng(8616)                              # la máquina de diagnosis: tres pitidos electrónicos, el último largo
    di = np.zeros(int(SR * 1.3))
    for t0, dur, f0 in ((0.0, 0.09, 2100), (0.18, 0.09, 2100), (0.36, 0.45, 2600)):
        tv = _t(dur)
        _poner(di, (_cuadrada(f0, dur) * 0.4 + _seno(f0, dur) * 0.6) * np.minimum(1.0, tv / 0.004) * np.minimum(1.0, (dur - tv) / 0.01), t0, 0.7)
    S["diagnosis_pitido"] = _norm(_filtro(di, 300, 6000) + 0.002 * r.standard_normal(len(di)), 0.45)
    r = np.random.default_rng(8617)                              # la pistola de pintura: el siseo fino del espray, con los pulsos del gatillo
    d = 2.6
    tv = _t(d)
    pi = _filtro(r.standard_normal(len(tv)), 3000, 11000) * (0.6 + 0.4 * (np.sin(PI2 * 0.9 * tv) > -0.6)) * np.minimum(1.0, tv / 0.05) * np.minimum(1.0, (d - tv) / 0.2)
    S["pistola_pintura"] = _norm(pi + 0.1 * _filtro(r.standard_normal(len(tv)), 400, 1500), 0.45)
    r = np.random.default_rng(8618)                              # la grúa: el motor del cabrestante que tira y el cable y la cadena que golpean
    d = 3.2
    tv = _t(d)
    fg = 150 + 40 * np.sin(PI2 * 0.4 * tv)
    fase_g = PI2 * np.cumsum(fg) / SR
    gr = (np.sin(fase_g) + 0.5 * np.sign(np.sin(2 * fase_g))) * 0.35 * np.minimum(1.0, tv / 0.2) * np.minimum(1.0, (d - tv) / 0.2)
    gr = _filtro(gr, 80, 2000)
    for t0 in (0.5, 1.1, 1.8, 2.5):
        _poner(gr, _metal(r.uniform(500, 700), 0.35, 0.08, r) * 0.35, t0, 0.8)
    S["grua_cabrestante"] = _norm(gr, 0.6)
    r = np.random.default_rng(8619)                              # la radio del taller: una canción alegre por un altavoz pequeño y viejo, con su ruido
    pulso = 60.0 / 112
    ra = np.zeros(int(SR * pulso * 16))
    acordes = ((196.0, 246.9, 293.7), (220.0, 261.6, 329.6), (174.6, 220.0, 261.6), (196.0, 246.9, 293.7))
    melodia = (392.0, 440.0, 493.9, 440.0, 392.0, 329.6, 349.2, 392.0, 440.0, 392.0, 349.2, 329.6, 293.7, 329.6, 392.0, 392.0)
    for k in range(16):
        a = acordes[(k // 4) % 4]
        _poner(ra, sum(_nota(f0, pulso * 0.8, 0.12, (1, 0.3)) for f0 in a) * 0.35, k * pulso, 0.8)
        _poner(ra, _nota(melodia[k], pulso * 0.7, 0.2, (1, 0.5, 0.25)), k * pulso + pulso * 0.1, 0.7)
        if k % 2 == 0:
            _poner(ra, _filtro(r.standard_normal(int(SR * 0.05)), 3000, 8000) * _decae(0.05, 0.01), k * pulso, 0.3)
    ra = _filtro(ra, 500, 2800, 6) + 0.04 * _filtro(r.standard_normal(len(ra)), 1000, 6000)
    S["radio_taller"] = _norm(_bucle(ra, 120), 0.35)
    r = np.random.default_rng(8620)                              # el ambiente del taller: herramientas a lo lejos, una llave que cae, el compresor y voces
    d = 9.0
    am = _filtro(r.standard_normal(int(SR * d)), 60, 500) * 0.15
    for t0 in (0.8, 4.6, 7.4):
        tv = _t(0.5)
        _poner(am, (0.5 + 0.5 * np.sign(np.sin(PI2 * 28 * tv))) * _filtro(r.standard_normal(len(tv)), 700, 5000) * np.sin(np.pi * tv / 0.5), t0, 0.25)
    for t0 in (2.1, 5.9):
        _poner(am, _metal(r.uniform(700, 1100), 0.6, 0.12, r) * 0.25, t0, 0.5)
    _poner(am, _murmullo(d, r, 3, 110, 220) * 0.12, 0.0)
    tv = _t(2.0)
    _poner(am, _filtro(_sierra(48, 2.0), 40, 300) * np.sin(np.pi * tv / 2.0) * 0.25, 3.0, 0.6)
    S["taller_ambiente"] = _norm(_bucle(_filtro(am, hi=6000), 250), 0.35)
    r = np.random.default_rng(8621)                              # el martillo de chapista: golpes contra la chapa, que resuena
    ch = np.zeros(int(SR * 2.4))
    for k in range(5):
        golpe = _metal(r.uniform(560, 760), 0.4, 0.07, r) + 0.6 * _filtro(r.standard_normal(int(SR * 0.4)), 200, 1500) * _decae(0.4, 0.02)
        _poner(ch, golpe, 0.05 + k * 0.42, 0.9 if k % 2 else 1.0)
    S["chapa_martillo"] = _norm(ch, 0.6)
    r = np.random.default_rng(8622)                              # el teléfono del taller: un timbre de campanilla antiguo, dos veces
    te = np.zeros(int(SR * 2.4))
    for t0 in (0.0, 1.2):
        tv = _t(0.8)
        timbre = (_seno(1050, 0.8) + 0.7 * _seno(1310, 0.8) + 0.3 * _seno(2650, 0.8)) * (0.5 + 0.5 * np.sign(np.sin(PI2 * 20 * tv))) * np.minimum(1.0, (0.8 - tv) / 0.05)
        _poner(te, timbre + 0.001 * r.standard_normal(len(tv)), t0, 0.8)
    S["telefono_taller"] = _norm(_filtro(te, 300, 6000), 0.5)
    for n in ("averia_bielas", "averia_turbo", "averia_encendido", "averia_correa", "averia_pastillas", "averia_rodamiento", "averia_caja",
              "averia_suspension", "ralenti_sano", "elevador_taller", "llave_impacto", "carraca", "gato_hidraulico", "compresor", "aceite_cae",
              "diagnosis_pitido", "pistola_pintura", "grua_cabrestante", "chapa_martillo", "telefono_taller"):
        S[n] = _bordes(S[n], 25)                     # sin chasquido al empezar ni al acabar


def _sonidos_mecanico_mas(S):
    """Más formas de trabajar de mecánico (1.8.4, issue 89): colgar una herramienta en su sitio, dejarla en el banco, una
    herramienta suelta que traquetea dentro del motor, las pinzas de arranque que muerden el borne, una batería sin fuerza
    (el relé que clica y no arranca) y un motor de arranque que gira en vacío. Semillas 18901 a 18906."""
    r = np.random.default_rng(18901)                             # colgar la herramienta en el panel: un tintineo metálico y el roce al encajar
    d = 0.7
    x = np.zeros(int(SR * d))
    _poner(x, _filtro(r.standard_normal(int(SR * 0.08)), 2500, 8000) * _decae(0.08, 0.025), 0.0, 0.25)
    _poner(x, _metal(1650, 0.5, 0.09, r), 0.07, 0.7)
    _poner(x, _metal(2300, 0.35, 0.05, r), 0.16, 0.35)
    S["herramienta_guardar"] = _bordes(_norm(x, 0.5), 8)
    r = np.random.default_rng(18902)                             # dejarla en el banco: un golpe sordo sobre la madera y un clic de metal
    d = 0.5
    x = np.zeros(int(SR * d))
    _poner(x, _filtro(r.standard_normal(int(SR * 0.12)), 80, 700) * _decae(0.12, 0.03, 0.001) + 0.6 * _seno(140, 0.12) * _decae(0.12, 0.035, 0.001), 0.0, 1.0)
    _poner(x, _metal(1200, 0.3, 0.04, r), 0.02, 0.35)
    S["herramienta_banco"] = _bordes(_norm(x, 0.55), 6)
    r = np.random.default_rng(18903)                             # una herramienta suelta en el vano del motor: el ralentí y un traqueteo metálico irregular
    d = 2.6
    mo = _motor_taller(d, r, 820, 860)
    tr_ = np.zeros(int(SR * d))
    tt = 0.15
    while tt < d - 0.1:
        _poner(tr_, _metal(r.uniform(900, 1500), 0.08, 0.02, r), tt, r.uniform(0.4, 1.0))
        tt += r.uniform(0.05, 0.18)
    S["herramienta_suelta"] = _bordes(_norm(mo / (np.max(np.abs(mo)) or 1) * 0.5 + tr_ * 0.45, 0.65), 25)
    r = np.random.default_rng(18904)                             # las pinzas de arranque: el muelle que se abre, el mordisco al borne y una chispa
    d = 0.9
    x = np.zeros(int(SR * d))
    _poner(x, _filtro(r.standard_normal(int(SR * 0.05)), 1500, 6000) * _decae(0.05, 0.012), 0.0, 0.3)
    _poner(x, _metal(950, 0.25, 0.03, r), 0.18, 0.9)
    chispa = _filtro(r.standard_normal(int(SR * 0.18)), 3000, 11000) * _decae(0.18, 0.04, 0.001) * (r.random(int(SR * 0.18)) < 0.35)
    _poner(x, chispa, 0.22, 0.7)
    S["pinzas_bateria"] = _bordes(_norm(x, 0.55), 6)
    r = np.random.default_rng(18905)                             # batería sin fuerza: giras la llave y el relé clica rápido, sin que el motor se mueva
    d = 1.8
    x = np.zeros(int(SR * d))
    _poner(x, _metal(700, 0.15, 0.02, r), 0.05, 0.4)             # la llave
    tt = 0.35
    while tt < 1.5:
        _poner(x, _filtro(r.standard_normal(int(SR * 0.02)), 600, 3500) * _decae(0.02, 0.004, 0.0003) + 0.4 * _seno(420, 0.02) * _decae(0.02, 0.005, 0.0003), tt, r.uniform(0.7, 1.0))
        tt += r.uniform(0.07, 0.1)
    zumbido = _seno(95, d) * 0.04 * np.clip((_t(d) - 0.35) / 0.1, 0, 1) * np.clip((1.55 - _t(d)) / 0.1, 0, 1)
    S["averia_bateria"] = _bordes(_norm(x + zumbido, 0.6), 20)
    r = np.random.default_rng(18906)                             # el motor de arranque: un golpe seco y el giro agudo del piñón que no engrana
    d = 1.9
    x = np.zeros(int(SR * d))
    _poner(x, _metal(520, 0.3, 0.05, r), 0.05, 0.8)
    tv = _t(1.4)
    fgiro = 180 + 700 * np.clip(tv / 0.3, 0, 1)
    giro = (np.sign(np.sin(PI2 * np.cumsum(fgiro) / SR)) * 0.4 + _filtro(r.standard_normal(len(tv)), 800, 5000) * 0.6) * np.minimum(1.0, (1.4 - tv) / 0.2)
    _poner(x, _filtro(giro, 150, 6000), 0.2, 0.45)
    S["averia_arranque"] = _bordes(_norm(x, 0.6), 20)


def _sonidos_tactica(S):
    """Información táctica y mercado negro (1.8.1): el aviso de la información táctica, mirar por la ventanilla, la llamada
    del receptador, apuntar un encargo de suministro, entregarlo, producirlo y el motor de los superdeportivos. Cada uno
    con su semilla (9101 a 9107), para no cambiar ningún otro; el motor se repite sin corte."""
    r = np.random.default_rng(9101)                              # información táctica: el chasquido de una radio y dos pitidos cortos que suben
    it = np.zeros(int(SR * 0.36))
    _poner(it, _filtro(r.standard_normal(int(SR * 0.035)), 1200, 5000) * _decae(0.035, 0.01, 0.001), 0.0, 0.5)
    for k, f in enumerate((1320.0, 1760.0)):
        tono = (_seno(f, 0.07) + 0.25 * _seno(f * 2, 0.07)) * np.sin(np.pi * _t(0.07) / 0.07) ** 0.6
        _poner(it, tono, 0.06 + 0.11 * k, 0.8)
    S["info_tactica"] = _norm(it, 0.42)
    r = np.random.default_rng(9102)                              # mirar por la ventanilla: dos toques de nudillo en el cristal y las manos que se apoyan
    ve = np.zeros(int(SR * 0.7))
    for t0, g in ((0.0, 1.0), (0.16, 0.8)):
        f = r.uniform(2500, 2900)
        golpe = (_seno(f, 0.09) + 0.6 * _seno(f * 1.47, 0.09) + 0.3 * _seno(f * 2.9, 0.09)) * _decae(0.09, 0.014, 0.0005)
        _poner(ve, golpe + 0.4 * _filtro(r.standard_normal(int(SR * 0.09)), 2000, 7000) * _decae(0.09, 0.004, 0.0005), t0, g)
    _poner(ve, _filtro(r.standard_normal(int(SR * 0.3)), 200, 1500) * np.sin(np.pi * _t(0.3) / 0.3) ** 2, 0.34, 0.25)
    S["ventanilla"] = _norm(ve, 0.45)
    r = np.random.default_rng(9103)                              # el receptador: el móvil que vibra dos veces y dos notas graves que suben, de trato hecho
    re_ = np.zeros(int(SR * 1.1))
    tv = _t(0.22)
    vib = _filtro(_cuadrada(170, 0.22), hi=900) * (0.6 + 0.4 * np.sin(PI2 * 28 * tv)) * np.sin(np.pi * tv / 0.22) ** 0.5
    _poner(re_, vib, 0.0, 0.55)
    _poner(re_, vib, 0.3, 0.55)
    for k, f in enumerate((293.7, 440.0)):
        _poner(re_, _nota(f, 0.45, 0.16, (1, 0.5, 0.25, 0.1)), 0.62 + 0.14 * k, 0.8)
    S["receptador"] = _norm(re_, 0.45)
    r = np.random.default_rng(9104)                              # apuntar un encargo: un bolígrafo que rasca en una libreta y la libreta que se cierra
    en = np.zeros(int(SR * 0.95))
    t0 = 0.0
    while t0 < 0.55:
        dd = r.uniform(0.03, 0.09)
        trazo = _filtro(r.standard_normal(int(SR * dd)), 2500, 8000) * np.sin(np.pi * _t(dd) / dd)
        _poner(en, trazo, t0, r.uniform(0.25, 0.5))
        t0 += dd + r.uniform(0.01, 0.04)
    _poner(en, _filtro(r.standard_normal(int(SR * 0.12)), 120, 1500) * _decae(0.12, 0.025), 0.7, 1.0)
    S["suministro_encargo"] = _norm(en, 0.45)
    r = np.random.default_rng(9105)                              # entregar la mercancía: dos cajas de cartón que se dejan en el suelo y tres notas que suben
    sm = np.zeros(int(SR * 1.2))
    for t0 in (0.0, 0.22):
        _poner(sm, _filtro(r.standard_normal(int(SR * 0.16)), 70, 900) * _decae(0.16, 0.035), t0, 1.0)
        _poner(sm, _filtro(r.standard_normal(int(SR * 0.08)), 900, 4000) * _decae(0.08, 0.015), t0 + 0.01, 0.35)
    for k, f in enumerate((392.0, 493.9, 587.3)):
        _poner(sm, _nota(f, 0.35, 0.12, (1, 0.35, 0.1)), 0.5 + 0.11 * k, 0.6)
    S["suministro_entrega"] = _norm(sm, 0.5)
    r = np.random.default_rng(9106)                              # producir: una máquina que golpea a compás, con su silbido de aire, mientras pasan las horas
    pr = np.zeros(int(SR * 1.6))
    for k in range(5):
        tk = 0.05 + 0.28 * k
        f = 160.0 + r.uniform(-8, 8)
        golpe = (_seno(f, 0.2) + 0.5 * _seno(f * 2.76, 0.2) + 0.3 * _seno(f * 5.4, 0.2)) * _decae(0.2, 0.04, 0.001)
        _poner(pr, golpe + 0.5 * _filtro(r.standard_normal(int(SR * 0.2)), 60, 600) * _decae(0.2, 0.03), tk, 0.9)
        _poner(pr, _filtro(r.standard_normal(int(SR * 0.12)), 3000, 9000) * np.sin(np.pi * _t(0.12) / 0.12) ** 2, tk + 0.12, 0.18)
    S["suministro_producir"] = _norm(_bordes(pr, 20), 0.5)
    r = np.random.default_rng(9107)                              # el motor de un superdeportivo: doce cilindros finos, agudo y redondo; se repite sin corte
    d = 1.0
    tt = _t(d)
    f0 = 96.0
    x = np.zeros_like(tt)
    for k in range(1, 21):
        x += np.sin(PI2 * f0 * k * tt + r.uniform(0, PI2)) / (k ** 0.62)
    x *= 1.0 + 0.22 * np.sin(PI2 * 48.0 * tt) + 0.1 * np.sin(PI2 * 24.0 * tt)
    ruido = _filtro(r.standard_normal(len(tt)), 300, 2400)
    x += 0.12 * ruido / (np.max(np.abs(ruido)) or 1.0) * np.max(np.abs(x))
    S["motor_superdeportivo"] = _norm(np.tanh(x * 0.9 / (np.max(np.abs(x)) or 1.0) * 2.2), 0.55)


def _sonidos_banda(S):
    """Tu banda como organización (issue 73, 1.8.1): disolverla, un ascenso, la caja de la banda, alguien que pide entrar,
    una sede nueva y el final de la calma, cuando las bandas te olvidan. Cada uno con su semilla (8801 a 8806), para no
    cambiar ningún otro, y sin parecerse a las señales de orientación ni a los de los territorios."""
    r = np.random.default_rng(8801)                              # disolverla: una puerta metálica que se cierra, pasos que se alejan y tres notas graves que se apagan
    d = 2.6
    di = np.zeros(int(SR * d))
    _poner(di, _filtro(r.standard_normal(int(SR * 0.5)), 80, 1400) * _decae(0.5, 0.12, 0.002), 0.0, 0.9)
    _poner(di, (_seno(110, 0.6) + 0.5 * _seno(167, 0.6)) * _decae(0.6, 0.2), 0.0, 0.6)
    for k in range(5):
        paso = _filtro(r.standard_normal(int(SR * 0.06)), 120, 1800) * _decae(0.06, 0.015)
        _poner(di, paso, 0.6 + 0.3 * k, 0.55 * (1 - k / 6.0))
    for k, f0 in enumerate((220.0, 196.0, 164.8)):
        _poner(di, _nota(f0, 0.9, 0.35, (1, 0.4, 0.2)), 1.2 + 0.35 * k, 0.5 - 0.1 * k)
    S["banda_disuelta"] = _norm(di, 0.6)
    r = np.random.default_rng(8802)                              # un ascenso: dos palmadas en la espalda y tres notas firmes que suben
    asc = np.zeros(int(SR * 1.1))
    for t0 in (0.0, 0.16):
        _poner(asc, _filtro(r.standard_normal(int(SR * 0.05)), 300, 2500) * _decae(0.05, 0.012), t0, 0.8)
    for k, f0 in enumerate((293.7, 370.0, 440.0)):
        _poner(asc, _nota(f0, 0.45, 0.18, (1, 0.6, 0.3, 0.15)), 0.35 + 0.14 * k, 0.7)
    S["banda_ascenso"] = _norm(asc, 0.55)
    r = np.random.default_rng(8803)                              # la caja de la banda: billetes que se cuentan y una caja de metal que se cierra con llave
    ca = np.zeros(int(SR * 1.0))
    for k in range(6):
        _poner(ca, _filtro(r.standard_normal(int(SR * 0.04)), 1500, 7000) * _decae(0.04, 0.01), 0.07 * k, 0.4)
    _poner(ca, _filtro(r.standard_normal(int(SR * 0.08)), 200, 2500) * _decae(0.08, 0.02), 0.5, 0.9)
    _poner(ca, (_seno(1800, 0.06) + 0.5 * _seno(2700, 0.06)) * _decae(0.06, 0.01), 0.7, 0.5)
    _poner(ca, (_seno(2200, 0.05) + 0.4 * _seno(3300, 0.05)) * _decae(0.05, 0.008), 0.78, 0.45)
    S["banda_caja"] = _norm(ca, 0.5)
    r = np.random.default_rng(8804)                              # alguien pide entrar: tres golpes en una puerta de madera y un silbido corto
    ca2 = np.zeros(int(SR * 1.1))
    for k in range(3):
        _poner(ca2, (_filtro(r.standard_normal(int(SR * 0.05)), 90, 900) + 0.5 * _seno(140, 0.05)) * _decae(0.05, 0.012), 0.14 * k, 0.8)
    _poner(ca2, _barrido(1400, 2100, 0.25) * np.sin(np.pi * _t(0.25) / 0.25) * 0.4, 0.65)
    S["banda_candidato"] = _norm(ca2, 0.5)
    r = np.random.default_rng(8805)                              # una sede nueva: un manojo de llaves, una persiana que sube y un acorde abierto
    se = np.zeros(int(SR * 1.8))
    for k in range(5):
        _poner(se, (_seno(3000 + 400 * r.random(), 0.05) + 0.5 * _seno(4700 + 500 * r.random(), 0.05)) * _decae(0.05, 0.01), 0.04 * k + 0.01 * r.random(), 0.35)
    tp = _t(0.7)
    _poner(se, _filtro(r.standard_normal(len(tp)), 300, 3000) * (0.5 + 0.5 * np.sign(np.sin(PI2 * 18 * tp))) * np.sin(np.pi * tp / 0.7), 0.3, 0.45)
    _poner(se, _nota(261.6, 0.8, 0.35) + _nota(392.0, 0.8, 0.35) + 0.7 * _nota(523.3, 0.8, 0.35), 1.0, 0.6)
    S["banda_sede"] = _norm(se, 0.55)
    r = np.random.default_rng(8806)                              # la calma: el rumor de la calle que se aleja y dos notas suaves que bajan y se resuelven
    ma = np.zeros(int(SR * 2.0))
    tr2 = _t(1.4)
    _poner(ma, _filtro(r.standard_normal(len(tr2)), 200, 1200) * np.exp(-tr2 / 0.6) * 0.3, 0.0)
    _poner(ma, _nota(392.0, 0.9, 0.4, (1, 0.3)), 0.5, 0.5)
    _poner(ma, _nota(329.6, 0.9, 0.45, (1, 0.3)) + 0.6 * _nota(261.6, 0.9, 0.45, (1, 0.3)), 0.95, 0.5)
    S["banda_calma"] = _norm(ma, 0.45)
    for n in ("banda_disuelta", "banda_ascenso", "banda_caja", "banda_candidato", "banda_sede", "banda_calma"):
        S[n] = _bordes(S[n], 25)                     # sin chasquido al empezar ni al acabar


def _sonidos_vehiculos_calle(S):
    """Los vehículos en la calle (1.8.1, vehiculos_calle.py): el atropello de algo pesado, un hueso que se rompe, el golpe contra
    la chapa de un coche parado y el aviso de que tienes uno delante, la sirena de los bomberos, la manguera, el fuego que se
    apaga, los restos que arden, las cadenas de la grúa, un chorro de agua que empapa a alguien y el pie que se arrastra.
    Cada uno con su propia semilla (9001 a 9011), para no cambiar ningún otro, y el aviso del coche distinto de las señales
    de orientación (la pared del escáner es un seno de 440 Hz; el sonar, uno de 1500)."""
    r = np.random.default_rng(9001)                              # el atropello de algo pesado: un golpe sordo enorme, chapa que retumba y cristales
    ap = np.zeros(int(SR * 1.4))
    _poner(ap, _filtro(r.standard_normal(int(SR * 0.6)), 25, 220) * _decae(0.6, 0.16, 0.002) + 0.8 * _seno(48, 0.6) * _decae(0.6, 0.2), 0.0, 1.0)
    _poner(ap, _metal(r.uniform(140, 190), 1.0, 0.25, r) * 0.45, 0.01, 0.7)
    _poner(ap, _filtro(r.standard_normal(int(SR * 0.5)), 2500, 9000) * _decae(0.5, 0.09, 0.001), 0.05, 0.25)
    S["atropello_pesado"] = _norm(_bordes(_filtro(ap, hi=7000), 10), 0.8)
    r = np.random.default_rng(9002)                              # un hueso que se rompe: un chasquido seco y astillado, como una rama verde
    hu = np.zeros(int(SR * 0.45))
    for k in range(5):
        _poner(hu, _filtro(r.standard_normal(int(SR * 0.025)), 900, 6000) * _decae(0.025, 0.004, 0.0003), 0.0 + k * r.uniform(0.006, 0.014), r.uniform(0.5, 1.0))
    _poner(hu, _filtro(r.standard_normal(int(SR * 0.12)), 150, 900) * _decae(0.12, 0.025), 0.01, 0.6)
    S["hueso_roto"] = _norm(_bordes(hu, 3), 0.6)
    r = np.random.default_rng(9003)                              # andar contra un coche parado: el golpe hueco contra la chapa de la puerta, que vibra
    gc = np.zeros(int(SR * 0.55))
    _poner(gc, _filtro(r.standard_normal(int(SR * 0.08)), 120, 900) * _decae(0.08, 0.02), 0.0, 0.8)
    for f, g in ((310.0, 1.0), (523.0, 0.6), (871.0, 0.35), (1290.0, 0.2)):
        _poner(gc, _seno(f, 0.5, r.uniform(0, 6)) * _decae(0.5, 0.09, 0.001), 0.0, g * 0.5)
    S["golpe_chapa"] = _norm(_bordes(_filtro(gc, hi=4000), 4), 0.6)
    r = np.random.default_rng(9004)                              # el aviso de un coche parado delante: dos toques suaves de nudillo en una chapa hueca
    av = np.zeros(int(SR * 0.3))
    for t0, g in ((0.0, 1.0), (0.12, 0.7)):
        toque = (_seno(760, 0.12) + 0.45 * _seno(1180, 0.12) + 0.2 * _seno(1930, 0.12)) * _decae(0.12, 0.03, 0.0008)
        _poner(av, toque + 0.15 * _filtro(r.standard_normal(int(SR * 0.12)), 1500, 5000) * _decae(0.12, 0.006, 0.0003), t0, g)
    S["aviso_coche"] = _norm(_bordes(av, 3), 0.45)
    r = np.random.default_rng(9005)                              # la sirena de los bomberos: un aullido grave que sube y baja despacio, con su bocina
    d = 3.0
    tv = _t(d)
    fs = 420 + 380 * (0.5 - 0.5 * np.cos(PI2 * tv / d))
    fase_s = PI2 * np.cumsum(fs) / SR
    si = np.sin(fase_s) + 0.35 * np.sin(2 * fase_s) + 0.15 * np.sign(np.sin(fase_s))
    _poner(si, (_sierra(233, 0.35) + _sierra(277, 0.35)) * np.minimum(1.0, _t(0.35) / 0.02) * np.minimum(1.0, (0.35 - _t(0.35)) / 0.05) * 0.5, 2.4, 1.0)
    S["sirena_bomberos"] = _norm(_bucle(_filtro(si + 0.01 * r.standard_normal(len(si)), 150, 3200)), 0.5)
    r = np.random.default_rng(9006)                              # la manguera: el chorro de agua a presión, un siseo ancho con el golpeteo del agua al caer
    d = 3.0
    tv = _t(d)
    ma = _filtro(r.standard_normal(len(tv)), 1200, 7000) * (0.8 + 0.2 * _filtro(r.standard_normal(len(tv)), hi=8)) * 0.6
    ma += _filtro(r.standard_normal(len(tv)), 150, 900) * (0.6 + 0.4 * np.sin(PI2 * 3.1 * tv)) * 0.4
    S["manguera"] = _norm(_bucle(ma, 120), 0.5)
    r = np.random.default_rng(9007)                              # el fuego que se apaga: el siseo del vapor que se va y unas gotas
    fa = np.zeros(int(SR * 1.6))
    tv = _t(1.3)
    _poner(fa, _filtro(r.standard_normal(len(tv)), 2500, 10000) * np.exp(-tv / 0.45) * np.minimum(1.0, tv / 0.03), 0.0, 1.0)
    for k in range(6):
        f0 = r.uniform(900, 1700)
        _poner(fa, _barrido(f0, f0 * 1.6, 0.03) * _decae(0.03, 0.01, 0.001), 0.6 + k * r.uniform(0.08, 0.15), 0.25)
    S["fuego_apagado"] = _norm(_bordes(fa, 10), 0.5)
    r = np.random.default_rng(9008)                              # los restos que arden: chisporroteo de plástico y goma, más grave que una hoguera, y chapa que cruje
    d = 4.0
    tv = _t(d)
    ra = _filtro(r.standard_normal(len(tv)), 120, 1800) * (0.55 + 0.45 * _filtro(r.standard_normal(len(tv)), hi=6)) * 0.6
    for t0 in r.uniform(0.1, 3.8, 40):
        _poner(ra, _filtro(r.standard_normal(int(SR * 0.02)), 1500, 7000) * _decae(0.02, 0.004, 0.0003), t0, r.uniform(0.2, 0.6))
    for t0 in (1.1, 2.9):
        _poner(ra, _metal(r.uniform(300, 420), 0.4, 0.1, r) * 0.15, t0, 0.5)
    S["restos_ardiendo"] = _norm(_bucle(ra, 150), 0.5)
    r = np.random.default_rng(9009)                              # las cadenas de la grúa: eslabones que golpean y se arrastran, y el gancho que encaja
    ca = np.zeros(int(SR * 1.3))
    for k in range(10):
        f0 = r.uniform(1800, 3200)
        _poner(ca, (_seno(f0, 0.12) + 0.5 * _seno(f0 * 1.37, 0.12)) * _decae(0.12, 0.025, 0.0005), 0.04 + k * r.uniform(0.06, 0.1), r.uniform(0.3, 0.7))
    _poner(ca, _metal(r.uniform(420, 520), 0.4, 0.09, r) * 0.6, 1.0, 1.0)
    S["cadenas_grua"] = _norm(_bordes(ca, 5), 0.55)
    r = np.random.default_rng(9010)                              # un chorro que empapa a alguien: el golpe de agua contra la ropa y lo que chorrea
    sp = np.zeros(int(SR * 0.9))
    _poner(sp, _filtro(r.standard_normal(int(SR * 0.3)), 600, 6000) * _decae(0.3, 0.08, 0.004), 0.0, 1.0)
    _poner(sp, _filtro(r.standard_normal(int(SR * 0.15)), 100, 600) * _decae(0.15, 0.04), 0.0, 0.5)
    for k in range(7):
        f0 = r.uniform(1000, 2000)
        _poner(sp, _barrido(f0, f0 * 1.5, 0.02) * _decae(0.02, 0.008, 0.001), 0.3 + k * r.uniform(0.05, 0.08), 0.2)
    S["salpicon"] = _norm(sp, 0.5)
    r = np.random.default_rng(9011)                              # el pie que se arrastra: la suela que roza el suelo, un roce corto y áspero
    tv = _t(0.35)
    pa = _filtro(r.standard_normal(len(tv)), 400, 3000) * np.sin(np.pi * tv / 0.35) ** 1.5 * (0.7 + 0.3 * np.sin(PI2 * 22 * tv))
    S["pie_arrastra"] = _norm(_bordes(pa, 6), 0.35)


def _sonidos_foro_183_policia(S):
    """La 1.8.3, policía y cazarrecompensas: el rastro de lo que buscas (un ping corto que sube, como un localizador,
    que suena desde el coche que sigues de servicio o desde el escondite de quien buscas por una recompensa) y la pista
    de un vecino (la libreta que se abre, el lápiz que apunta y dos notas que suben). Semillas 9950 y 9951."""
    r = np.random.default_rng(9950)                              # el rastro: dos pips que suben, limpios y cortos, distintos del sensor de proximidad
    ra = np.zeros(int(SR * 0.26))
    for k, (f0, f1) in enumerate(((1180.0, 1420.0), (1520.0, 1760.0))):
        d = 0.075
        pip = (_barrido(f0, f1, d) + 0.25 * _barrido(f0 * 2, f1 * 2, d)) * _decae(d, 0.03, 0.002)
        _poner(ra, pip, 0.0 + 0.1 * k, 0.9 - 0.2 * k)
    ra += 0.02 * _filtro(r.standard_normal(len(ra)), 2000, 6000) * _decae(len(ra) / SR, 0.05)
    S["rastro_objetivo"] = _norm(_bordes(ra, 4), 0.5)
    r = np.random.default_rng(9951)                              # la pista: la hoja de la libreta, el lápiz que raspa y dos notas que suben
    pi = np.zeros(int(SR * 0.9))
    th = _t(0.18)
    _poner(pi, _filtro(r.standard_normal(len(th)), 1500, 7000) * np.sin(np.pi * th / 0.18) ** 2, 0.0, 0.35)
    tl = _t(0.3)
    lapiz = _filtro(r.standard_normal(len(tl)), 2500, 9000) * (0.5 + 0.5 * np.abs(np.sin(PI2 * 11 * tl))) * np.sin(np.pi * tl / 0.3)
    _poner(pi, lapiz, 0.2, 0.25)
    _poner(pi, _nota(784.0, 0.3, 0.12), 0.52, 0.45)
    _poner(pi, _nota(1046.5, 0.35, 0.15), 0.64, 0.5)
    S["caza_pista"] = _norm(_bordes(pi, 6), 0.55)


def _sonidos_investigacion_b(S):
    """La 1.8.3, para orientarse y no mantener teclas: el aviso de la agenda, el marcador en el radar, pasar un marcador a
    otro jugador y la velocidad fija que se pone y se quita. Cada uno con su semilla (10150 a 10154), para no cambiar ningún otro."""
    r = np.random.default_rng(10150)                             # la agenda: tres notas de campanilla que suben, como la alarma de un móvil
    ag = np.zeros(int(SR * 1.0))
    for k, f in enumerate((784.0, 988.0, 1319.0)):
        nota = (_seno(f, 0.45) + 0.35 * _seno(f * 2.0, 0.45) + 0.12 * _seno(f * 3.01, 0.45)) * _decae(0.45, 0.16)
        _poner(ag, nota, 0.02 + 0.16 * k, 0.6 + 0.1 * k)
    ag += 0.01 * _filtro(r.standard_normal(len(ag)), 3000, 8000) * np.exp(-_t(1.0) / 0.2)
    S["agenda_aviso"] = _norm(_bordes(ag, 6), 0.55)
    r = np.random.default_rng(10151)                             # el marcador: un doble toque de madera hueca, cálido, distinto del radar
    mr = np.zeros(int(SR * 0.45))
    for k, f in enumerate((660.0, 990.0)):
        toque = (_seno(f, 0.18) + 0.5 * _seno(f * 2.76, 0.18)) * _decae(0.18, 0.045, 0.001)
        toque += 0.15 * _filtro(r.standard_normal(int(SR * 0.18)), 800, 4000) * _decae(0.18, 0.01, 0.001)
        _poner(mr, toque, 0.01 + 0.12 * k, 0.8)
    S["marcador_radar"] = _norm(_bordes(mr, 4), 0.6)
    r = np.random.default_rng(10152)                             # pasar un marcador: un barrido corto hacia arriba, como un mensaje que se va
    ms = np.zeros(int(SR * 0.6))
    tb = _t(0.35)
    barrido = np.sin(PI2 * np.cumsum(500.0 + 1700.0 * (tb / 0.35) ** 1.5) / SR) * np.sin(np.pi * tb / 0.35) ** 2
    _poner(ms, barrido, 0.0, 0.6)
    _poner(ms, _filtro(r.standard_normal(len(tb)), 2000, 7000) * np.sin(np.pi * tb / 0.35) ** 2, 0.0, 0.12)
    _poner(ms, _seno(2200.0, 0.12) * _decae(0.12, 0.04), 0.36, 0.4)
    S["marcador_enviar"] = _norm(_bordes(ms, 5), 0.5)
    r = np.random.default_rng(10153)                             # la velocidad fija puesta: un clic del mando del volante y dos pitidos que suben
    cf = np.zeros(int(SR * 0.5))
    _poner(cf, _filtro(r.standard_normal(int(SR * 0.02)), 1500, 8000) * _decae(0.02, 0.004, 0.0005), 0.0, 0.5)
    _poner(cf, _seno(1046.0, 0.09) * _decae(0.09, 0.05), 0.05, 0.5)
    _poner(cf, _seno(1568.0, 0.14) * _decae(0.14, 0.07), 0.17, 0.55)
    S["crucero_fijar"] = _norm(_bordes(cf, 4), 0.5)
    r = np.random.default_rng(10154)                             # la velocidad fija quitada: el mismo clic y dos pitidos que bajan
    cq = np.zeros(int(SR * 0.5))
    _poner(cq, _filtro(r.standard_normal(int(SR * 0.02)), 1500, 8000) * _decae(0.02, 0.004, 0.0005), 0.0, 0.5)
    _poner(cq, _seno(1568.0, 0.09) * _decae(0.09, 0.05), 0.05, 0.5)
    _poner(cq, _seno(1046.0, 0.14) * _decae(0.14, 0.07), 0.17, 0.55)
    S["crucero_soltar"] = _norm(_bordes(cq, 4), 0.5)


def _sonidos_investigacion_a(S):
    """La 1.8.3, accesibilidad: el tono de la prueba de auriculares (un golpe seco con brillo, de banda ancha, que se
    localiza bien a izquierda, derecha, delante y detrás), la entrada y salida del modo para aprender las teclas (dos notas
    suaves de tecla de piano que suben) y el informe del fallo preparado (la cremallera de un archivo comprimido y una
    nota). Semillas 10100 a 10102."""
    r = np.random.default_rng(10100)                             # la prueba de auriculares: tres golpes secos de madera con un chasquido brillante
    au = np.zeros(int(SR * 0.62))
    for k in range(3):
        d = 0.11
        golpe = _filtro(r.standard_normal(int(SR * d)), 600, 9000) * _decae(d, 0.018, 0.001)
        golpe += 0.6 * (_seno(1250.0, d) + 0.5 * _seno(2480.0, d)) * _decae(d, 0.03, 0.001)
        _poner(au, golpe, 0.02 + 0.2 * k, 0.9 - 0.1 * k)
    S["tono_auriculares"] = _norm(_bordes(au, 4), 0.6)
    r = np.random.default_rng(10101)                             # aprender las teclas: el clic de una tecla y dos notas suaves que suben
    at = np.zeros(int(SR * 0.55))
    _poner(at, _filtro(r.standard_normal(int(SR * 0.025)), 1500, 7000) * _decae(0.025, 0.006, 0.0005), 0.0, 0.45)
    _poner(at, _nota(659.3, 0.25, 0.12), 0.05, 0.5)
    _poner(at, _nota(987.8, 0.3, 0.14), 0.2, 0.5)
    S["aprender_teclas"] = _norm(_bordes(at, 6), 0.45)
    r = np.random.default_rng(10102)                             # el informe: una cremallera rápida que se cierra y una nota que confirma
    inf = np.zeros(int(SR * 0.9))
    tz = _t(0.35)
    dientes = np.abs(np.sin(np.pi * (40.0 * tz + 30.0 * tz * tz))) ** 8
    zip_ = _filtro(r.standard_normal(len(tz)), 1800, 8000) * (0.2 + 0.8 * dientes) * np.sin(np.pi * tz / 0.35) ** 0.7
    _poner(inf, zip_, 0.02, 0.4)
    _poner(inf, _nota(880.0, 0.35, 0.16), 0.42, 0.45)
    _poner(inf, _nota(1318.5, 0.4, 0.18), 0.52, 0.35)
    S["informe_fallo"] = _norm(_bordes(inf, 6), 0.5)


def _sonidos_crimen_memoria(S):
    """El crimen tiene memoria (1.8.3, crimen_memoria.py y sus módulos): alcanzar al testigo que corre, la denuncia que
    llega a la policía, la sintonía de tu rival, los casquillos que recoges, el coche que quemas, la pista de lo que trama
    una banda, el motor al ralentí del coche camuflado y los tiros lejanos de
    una guerra de sucesión. Cada uno con su semilla (10100 a 10108, sin la 10106), para no cambiar ningún otro. La sirena lejana de la vigilancia de
    fondo es la de siempre («sirena_lejana»)."""
    r = np.random.default_rng(10100)                             # alcanzas al testigo: un frenazo de suelas en la acera y un jadeo asustado
    al = np.zeros(int(SR * 1.2))
    ts = _t(0.22)
    _poner(al, _filtro(r.standard_normal(len(ts)), 900, 5000) * np.exp(-ts / 0.08) * np.minimum(1.0, ts / 0.004), 0.0, 0.8)
    _poner(al, _filtro(r.standard_normal(len(ts)), 700, 4000) * np.exp(-ts / 0.06) * np.minimum(1.0, ts / 0.004), 0.12, 0.6)
    for k in range(2):                                           # dos bocanadas de aire, entrecortadas
        tj = _t(0.28)
        jadeo = _filtro(r.standard_normal(len(tj)), 600, 3500) * np.sin(np.pi * tj / 0.28) ** 1.4
        jadeo += 0.15 * _seno(320 - 30 * k, 0.28) * np.sin(np.pi * tj / 0.28) ** 2
        _poner(al, jadeo, 0.35 + 0.38 * k, 0.7 - 0.2 * k)
    S["testigo_alcanzado"] = _norm(_bordes(al, 6), 0.5)
    r = np.random.default_rng(10101)                             # la denuncia: el chasquido de una emisora y dos tonos que bajan, algo que ya no tiene arreglo
    de = np.zeros(int(SR * 1.3))
    tc = _t(0.12)
    _poner(de, _filtro(r.standard_normal(len(tc)), 1200, 6000) * np.exp(-tc / 0.03), 0.0, 0.6)
    for k, f in enumerate((880.0, 660.0)):
        tono = _seno(f, 0.32) + 0.25 * _seno(2 * f, 0.32) + 0.1 * _cuadrada(f, 0.32)
        _poner(de, _filtro(tono, 300, 3500) * _decae(0.32, 0.25, 0.01), 0.15 + 0.36 * k, 0.55)
    tc2 = _t(0.1)
    _poner(de, _filtro(r.standard_normal(len(tc2)), 1500, 6000) * np.exp(-tc2 / 0.025), 1.0, 0.45)
    S["testigo_denuncia"] = _norm(_bordes(de, 6), 0.5)
    r = np.random.default_rng(10102)                             # la sintonía del rival: un bordón grave que crece y tres notas menores que caen, con un temblor
    d = 3.0
    si = np.zeros(int(SR * d))
    tb = _t(d)
    bordon = (_seno(41.2, d) + 0.5 * _seno(82.4, d) + 0.2 * _sierra(41.2, d)) * np.minimum(1.0, tb / 1.2) * np.minimum(1.0, (d - tb) / 0.6)
    _poner(si, _filtro(bordon, 30, 400), 0.0, 0.55)
    for k, f in enumerate((329.6, 311.1, 246.9)):                # mi, re sostenido, si: tres pasos que bajan
        dn = 0.9 if k < 2 else 1.4
        tn = _t(dn)
        nota = (_seno(f, dn) + 0.4 * _seno(2 * f, dn) + 0.15 * _seno(3 * f, dn)) * (0.75 + 0.25 * np.sin(PI2 * 6.5 * tn))
        _poner(si, nota * _decae(dn, 0.55 if k < 2 else 0.9, 0.02), 0.35 + 0.75 * k, 0.4)
    _poner(si, _filtro(r.standard_normal(int(SR * 0.6)), 2000, 7000) * _decae(0.6, 0.2, 0.002), 0.33, 0.12)     # un roce metálico al empezar
    S["rival_sintonia"] = _norm(_bordes(si, 10), 0.55)
    r = np.random.default_rng(10103)                             # los casquillos: latón que tintinea y rebota en el suelo, y la mano que los barre
    ca = np.zeros(int(SR * 1.3))
    t0 = 0.05
    for k in range(7):
        f = r.uniform(3800, 6200)
        dp = 0.09
        ping = (_seno(f, dp) + 0.5 * _seno(f * 1.53, dp) + 0.3 * _seno(f * 2.41, dp)) * _decae(dp, 0.025, 0.0005)
        _poner(ca, ping, t0, 0.55 * (1.0 - k / 9.0))
        t0 += r.uniform(0.06, 0.16)
    tr_ = _t(0.35)
    _poner(ca, _filtro(r.standard_normal(len(tr_)), 1500, 6000) * np.sin(np.pi * tr_ / 0.35) ** 2, 0.85, 0.25)
    S["casquillos"] = _norm(_bordes(ca, 6), 0.5)
    r = np.random.default_rng(10104)                             # quemar el coche: la gasolina que gorgotea al salir del bidón y la llamarada que prende de golpe
    qu = np.zeros(int(SR * 3.2))
    tg = _t(1.6)
    glu = _filtro(r.standard_normal(len(tg)), 250, 1800) * (0.5 + 0.5 * np.abs(np.sin(PI2 * 7.5 * tg))) * np.minimum(1.0, tg / 0.1) * np.minimum(1.0, (1.6 - tg) / 0.2)
    _poner(qu, glu, 0.0, 0.55)
    _poner(qu, _filtro(r.standard_normal(int(SR * 0.05)), 2000, 8000) * _decae(0.05, 0.01), 1.75, 0.6)     # la cerilla
    tl = _t(1.4)
    llama = _filtro(r.standard_normal(len(tl)), 80, 2500) * np.minimum(1.0, tl / 0.12) * np.exp(-np.maximum(0.0, tl - 0.3) / 0.6)
    crepita = _filtro(r.standard_normal(len(tl)), 3000, 9000) * (r.random(len(tl)) < 0.004) * 6.0
    _poner(qu, llama + crepita * np.exp(-tl / 0.8), 1.8, 0.9)
    S["coche_quemar"] = _norm(_bordes(qu, 8), 0.6)
    r = np.random.default_rng(10105)                             # una pista de lo que trama una banda: un latido grave doble y un susurro
    pi = np.zeros(int(SR * 1.6))
    for k in range(2):
        tp = _t(0.25)
        latido = _seno(55.0, 0.25) * np.exp(-tp / 0.07) * np.minimum(1.0, tp / 0.005)
        _poner(pi, latido, 0.05 + 0.28 * k, 1.0 - 0.3 * k)
    tw = _t(0.7)
    susurro = _filtro(r.standard_normal(len(tw)), 2500, 7000) * np.sin(np.pi * tw / 0.7) ** 2 * (0.6 + 0.4 * np.sin(PI2 * 9 * tw))
    _poner(pi, susurro, 0.75, 0.35)
    S["conspiracion_pista"] = _norm(_bordes(pi, 6), 0.5)
    r = np.random.default_rng(10107)                             # el motor al ralentí del coche camuflado: un runrún grave y regular (suena en bucle)
    d = 2.06
    tm = _t(d)
    golpes = np.zeros(len(tm))
    paso = 1.0 / 24.0                                            # explosiones a ritmo de ralentí
    k = 0
    while k * paso < d:
        i = int(k * paso * SR)
        n = min(int(SR * 0.03), len(golpes) - i)
        golpes[i:i + n] += np.exp(-np.arange(n) / (SR * 0.008)) * (0.8 + 0.2 * r.random())
        k += 1
    motor = _filtro(golpes, 20, 220) + 0.1 * _filtro(r.standard_normal(len(tm)), 60, 500)
    motor += 0.25 * _seno(48.0, d) * (0.8 + 0.2 * np.sin(PI2 * 1.3 * tm))
    S["motor_ralenti"] = _norm(_bucle(motor, 80), 0.5)
    r = np.random.default_rng(10108)                             # tiros lejanos: ráfagas sordas que rebotan entre los edificios
    ti = np.zeros(int(SR * 2.6))
    t0 = 0.05
    for k in range(int(r.integers(4, 7))):
        tt = _t(0.25)
        pum = _filtro(r.standard_normal(len(tt)), 60, 900) * np.exp(-tt / 0.04) * np.minimum(1.0, tt / 0.002)
        _poner(ti, pum, t0, r.uniform(0.6, 1.0))
        _poner(ti, pum * 0.3, t0 + 0.18, 1.0)                    # el rebote en las fachadas
        t0 += r.uniform(0.12, 0.45)
    S["tiros_lejanos"] = _norm(_bordes(ti, 8), 0.5)


def _sonidos_foro_banda(S):
    """Tu banda y tu placa (1.8.3, foro_banda.py y sus módulos): el murmullo de queja de un barrio, la persiana que baja de
    un negocio que cierra, la revuelta, el vehículo prestado que sale y el que vuelve, el control de policía del viaje, las
    casillas de la lista de tareas, la visita al antiguo dueño, el aviso de un encargo de la reserva y la placa nueva.
    Todo sintetizado aquí. Cada uno con su semilla (18500 a 18510), para no cambiar ningún otro."""
    r = np.random.default_rng(18500)                             # la queja: un murmullo de vecinos que sube y un «¡bah!» grave
    qu = np.zeros(int(SR * 1.6))
    qu += _gentio(r, 1.6, n=10, f_lo=120, f_hi=230) * np.sin(np.pi * _t(1.6) / 1.6) ** 1.5 * 0.7
    t = _t(0.35)
    _poner(qu, _filtro(np.sin(PI2 * np.cumsum(180 - 60 * t / 0.35) / SR), 80, 1200) * _decae(0.35, 0.12, 0.02), 0.9, 0.6)
    S["prot_queja"] = _norm(_bordes(qu, 10), 0.45)
    r = np.random.default_rng(18501)                             # el cierre: una persiana metálica que baja traqueteando y un golpe al suelo
    ci = np.zeros(int(SR * 1.5))
    for k in range(18):
        d = 0.04
        tt = _t(d)
        clac = _filtro(r.standard_normal(len(tt)), 700, 5000) * np.exp(-tt / 0.01) + 0.3 * np.sin(PI2 * r.uniform(900, 1300) * tt) * np.exp(-tt / 0.008)
        _poner(ci, clac, 0.02 + 0.055 * k * (1 - 0.012 * k), 0.55)
    tt = _t(0.4)
    golpe = _filtro(r.standard_normal(len(tt)), 60, 1800) * np.exp(-tt / 0.06) + 0.5 * _seno(95, 0.4) * np.exp(-tt / 0.1)
    _poner(ci, golpe, 1.0, 1.0)
    S["prot_cierre"] = _norm(_bordes(ci, 6), 0.55)
    r = np.random.default_rng(18502)                             # la revuelta: un gentío que se enfada, golpes sobre metal y un silbido
    rv = np.zeros(int(SR * 2.4))
    tv = _t(2.4)
    rv += _gentio(r, 2.4, n=24, f_lo=140, f_hi=320, brillo=1.3) * np.minimum(1.0, tv / 0.8) * 0.8
    for k in range(7):
        tt = _t(0.08)
        _poner(rv, _filtro(r.standard_normal(len(tt)), 300, 3500) * np.exp(-tt / 0.02), 0.3 + 0.27 * k + r.uniform(0, 0.06), 0.9)
    _poner(rv, _barrido(1800, 2600, 0.5) * _decae(0.5, 0.3, 0.05), 1.6, 0.25)
    S["prot_revuelta"] = _norm(_bordes(rv, 12), 0.5)
    r = np.random.default_rng(18503)                             # sale el vehículo prestado: dos portazos, un motor que arranca y se aleja
    sa = np.zeros(int(SR * 2.2))
    for t0 in (0.0, 0.25):
        tt = _t(0.12)
        _poner(sa, _filtro(r.standard_normal(len(tt)), 80, 1500) * np.exp(-tt / 0.03), t0, 0.8)
    tm = _t(1.6)
    rpm = 30 + 25 * np.minimum(1.0, tm / 0.6)
    motor = _filtro(np.sign(np.sin(PI2 * np.cumsum(rpm) / SR)) + 0.3 * r.standard_normal(len(tm)), 40, 900)
    _poner(sa, motor * np.minimum(1.0, tm / 0.1) * np.exp(-np.maximum(0, tm - 0.5) / 0.45), 0.5, 0.6)
    S["prestamo_sale"] = _norm(_bordes(sa, 10), 0.5)
    r = np.random.default_rng(18504)                             # vuelve: un motor que se acerca y se para, y un fajo de billetes
    vu = np.zeros(int(SR * 2.2))
    tm = _t(1.3)
    motor = _filtro(np.sign(np.sin(PI2 * np.cumsum(50 - 22 * tm / 1.3) / SR)) + 0.3 * r.standard_normal(len(tm)), 40, 900)
    _poner(vu, motor * np.minimum(1.0, tm / 0.7) * np.exp(-np.maximum(0, tm - 1.0) / 0.1), 0.0, 0.55)
    for k in range(6):
        tt = _t(0.05)
        _poner(vu, _filtro(r.standard_normal(len(tt)), 1500, 7000) * np.exp(-tt / 0.012), 1.5 + 0.07 * k, 0.45)
    S["prestamo_vuelve"] = _norm(_bordes(vu, 10), 0.5)
    r = np.random.default_rng(18505)                             # el control: la sirena corta de un coche patrulla y un silbato
    co = np.zeros(int(SR * 1.6))
    for k in range(2):
        _poner(co, _barrido(650, 1300, 0.3) * 0.6 + 0.2 * _barrido(1300, 2600, 0.3), 0.05 + 0.32 * k, 0.5)
    tt = _t(0.45)
    silbato = np.sin(PI2 * 2900 * tt + 3 * np.sin(PI2 * 35 * tt)) * _decae(0.45, 0.3, 0.01) + 0.1 * _filtro(r.standard_normal(len(tt)), 2000, 6000)
    _poner(co, silbato, 0.9, 0.45)
    S["prestamo_control"] = _norm(_bordes(co, 8), 0.5)
    r = np.random.default_rng(18506)                             # marcar una casilla: un clic con un tono que sube
    ma = np.zeros(int(SR * 0.16))
    tt = _t(0.012)
    _poner(ma, _filtro(r.standard_normal(len(tt)), 2000, 8000) * np.exp(-tt / 0.003), 0.0, 0.6)
    _poner(ma, _barrido(880, 1320, 0.12) * _decae(0.12, 0.05), 0.01, 0.5)
    S["tarea_marca"] = _norm(_bordes(ma, 3), 0.45)
    r = np.random.default_rng(18507)                             # desmarcarla: el mismo clic, más apagado, con un tono que baja
    de = np.zeros(int(SR * 0.16))
    tt = _t(0.012)
    _poner(de, _filtro(r.standard_normal(len(tt)), 1200, 5000) * np.exp(-tt / 0.003), 0.0, 0.5)
    _poner(de, _barrido(990, 620, 0.12) * _decae(0.12, 0.05), 0.01, 0.45)
    S["tarea_desmarca"] = _norm(_bordes(de, 3), 0.4)
    r = np.random.default_rng(18508)                             # la visita al antiguo dueño: tres golpes secos en una puerta y una campanilla de tienda
    vi = np.zeros(int(SR * 1.5))
    for k in range(3):
        tt = _t(0.12)
        golpe = _filtro(r.standard_normal(len(tt)), 90, 1400) * np.exp(-tt / 0.025) + 0.4 * _seno(140, 0.12) * np.exp(-tt / 0.03)
        _poner(vi, golpe, 0.02 + 0.2 * k, 0.9)
    _poner(vi, _campana(2350, 0.8, 0.25, 0.6), 0.75, 0.35)
    S["dueno_visita"] = _norm(_bordes(vi, 6), 0.5)
    r = np.random.default_rng(18509)                             # un encargo de la reserva: el pitido doble de una radio cifrada y un chasquido
    en = np.zeros(int(SR * 1.1))
    for k, f in enumerate((1480.0, 1760.0, 1480.0)):
        _poner(en, (_seno(f, 0.09) + 0.2 * _cuadrada(f / 2, 0.09)) * _decae(0.09, 0.05, 0.004), 0.05 + 0.13 * k, 0.4)
    tt = _t(0.5)
    _poner(en, _filtro(r.standard_normal(len(tt)), 1500, 6000) * np.exp(-tt / 0.03), 0.5, 0.35)
    S["reserva_encargo"] = _norm(_bordes(en, 6), 0.45)
    r = np.random.default_rng(18510)                             # una placa nueva: el clic de un estuche y tres notas que suben
    pl = np.zeros(int(SR * 1.6))
    tt = _t(0.06)
    _poner(pl, _filtro(r.standard_normal(len(tt)), 600, 4500) * np.exp(-tt / 0.015), 0.0, 0.6)
    for k, f in enumerate((523.0, 659.0, 784.0)):
        _poner(pl, _nota(f, 0.8, 0.35), 0.2 + 0.17 * k, 0.5)
    S["reserva_placa"] = _norm(_bordes(pl, 8), 0.5)


def _sonidos_caos(S):
    """El arte de crear caos (1.8.4, issue 92): el humo de un motor destrozado."""
    r = np.random.default_rng(92092)                             # humo del motor: un siseo de vapor que respira, burbujeo del radiador y el tic del metal caliente
    d = 3.0
    t = _t(d)
    resp = np.abs(_filtro(r.standard_normal(len(t)), hi=3))
    siseo = _filtro(r.standard_normal(len(t)), 1800, 9000) * (0.55 + 0.45 * resp / (np.max(resp) or 1))
    burbujas = np.zeros(len(t))
    for _ in range(26):
        b = _seno(r.uniform(180, 420), 0.05) * _decae(0.05, 0.012)
        _poner(burbujas, b, r.uniform(0, d - 0.1), r.uniform(0.15, 0.35))
    tics = np.zeros(len(t))
    for _ in range(7):
        k = _filtro(r.standard_normal(int(SR * 0.02)), 2500, 8000) * _decae(0.02, 0.004)
        _poner(tics, k, r.uniform(0, d - 0.05), r.uniform(0.3, 0.6))
    S["humo_motor"] = _norm(_bucle(0.6 * siseo / (np.max(np.abs(siseo)) or 1) + burbujas + tics, 80), 0.45)


def _sonidos_policia_golpes(S):
    """La policía en los golpes (1.8.4, issue 90): el táser (un chasquido seco y el zumbido eléctrico que restalla), la
    pelota de goma (un disparo sordo y grave, sin el estallido de una bala, y el golpe blando al dar) y el cerco
    (sirenas que se cortan, portazos y el chasquido de una emisora). Semillas 19040, 19041 y 19042."""
    r = np.random.default_rng(19040)                             # el táser: el clic del disparo y un crepitar eléctrico de un segundo
    ta = np.zeros(int(SR * 1.3))
    _poner(ta, _filtro(r.standard_normal(int(SR * 0.03)), 1500, 8000) * _decae(0.03, 0.006), 0.0, 0.8)
    tz = _t(1.0)
    pulsos = (np.sin(PI2 * 19 * tz) > 0.2).astype(float)
    zumbido = (_cuadrada(110.0, 1.0) * 0.35 + _filtro(r.standard_normal(len(tz)), 2500, 9000)) * pulsos * (0.6 + 0.4 * r.random(len(tz)))
    _poner(ta, zumbido * np.sin(np.pi * tz / 1.0) ** 0.3, 0.06, 0.55)
    S["pd_taser"] = _norm(_bordes(ta, 6), 0.6)
    r = np.random.default_rng(19041)                             # la pelota de goma: un disparo sordo, grave y corto, y el golpe blando
    pg = np.zeros(int(SR * 0.7))
    tiro = _filtro(r.standard_normal(int(SR * 0.12)), 60, 1400) * _decae(0.12, 0.03, 0.001) + 0.8 * _seno(70, 0.12) * _decae(0.12, 0.04)
    _poner(pg, tiro, 0.0, 0.9)
    _poner(pg, _filtro(r.standard_normal(int(SR * 0.08)), 200, 2500) * _decae(0.08, 0.02), 0.05, 0.25)       # el mecanismo
    golpe = _filtro(r.standard_normal(int(SR * 0.1)), 80, 700) * _decae(0.1, 0.025) + 0.5 * _seno(110, 0.1) * _decae(0.1, 0.03)
    _poner(pg, golpe, 0.32, 0.55)
    S["pd_pelota_goma"] = _norm(_bordes(pg, 5), 0.6)
    r = np.random.default_rng(19042)                             # el cerco: dos sirenas que se cortan, tres portazos y la emisora
    ce = np.zeros(int(SR * 3.0))
    for k, f0 in enumerate((640.0, 760.0)):
        ts = _t(1.0)
        f = f0 + 180 * np.sin(PI2 * (1.6 + 0.3 * k) * ts)
        sir = np.sin(PI2 * np.cumsum(f) / SR) * (1 - ts / 1.0) ** 1.5
        _poner(ce, sir, 0.0 + 0.15 * k, 0.28)
    for k in range(3):
        pz = _filtro(r.standard_normal(int(SR * 0.15)), 70, 900) * _decae(0.15, 0.035) + 0.5 * _seno(95, 0.15) * _decae(0.15, 0.04)
        _poner(ce, pz, 1.1 + 0.33 * k + r.uniform(0, 0.08), 0.6)
    for k in range(5):
        paso = _filtro(r.standard_normal(int(SR * 0.05)), 100, 1500) * _decae(0.05, 0.012)
        _poner(ce, paso, 1.9 + 0.12 * k, 0.35)
    te = _t(0.5)
    radio = _filtro(r.standard_normal(len(te)), 1200, 3500) * (0.4 + 0.6 * (r.random(len(te)) > 0.55)) * np.sin(np.pi * te / 0.5)
    _poner(ce, radio, 2.4, 0.3)
    S["pd_cerco"] = _norm(_bordes(ce, 10), 0.55)


def _sonidos_ventanillas(S):
    """Las ventanillas y desarmar (1.8.5, foro 976): el motor eléctrico del elevalunas con el roce del cristal en la goma, que
    baja o sube y acaba en su tope; y el forcejeo al quitarle a alguien el arma, con el golpe en la muñeca y el arma que
    cambia de manos. Semillas 19501, 19502 y 19503."""
    for nombre, semilla, sube in (("ventanilla_baja", 19501, False), ("ventanilla_sube", 19502, True)):
        r = np.random.default_rng(semilla)
        d = 1.5
        t = _t(d)
        f = (150.0 + 35.0 * t / d) if sube else (185.0 - 35.0 * t / d)          # el motor se esfuerza más al subir
        fase = PI2 * np.cumsum(f) / SR
        motor = np.tanh(1.6 * (np.sin(fase) + 0.5 * np.sin(2 * fase) + 0.3 * np.sin(3 * fase + 0.7)))
        roce = _filtro(r.standard_normal(len(t)), 1400, 5200) * (0.6 + 0.4 * np.sin(PI2 * 7.0 * t + r.uniform(0, PI2)))
        env = np.minimum(1.0, t / 0.06) * np.minimum(1.0, (d - t) / 0.05)
        v = np.zeros(int(SR * (d + 0.35)))
        _poner(v, (0.55 * motor + 0.3 * roce / (np.max(np.abs(roce)) or 1.0)) * env, 0.0, 0.8)
        tope = _filtro(r.standard_normal(int(SR * 0.12)), 90, 900) * _decae(0.12, 0.025) + 0.6 * _seno(110 if sube else 85, 0.12) * _decae(0.12, 0.03)
        _poner(v, tope, d - 0.02, 0.9 if sube else 0.6)
        if sube:                                                 # la goma que sella, un chirrido corto
            _poner(v, _seno(2300, 0.06) * _decae(0.06, 0.02), d + 0.02, 0.15)
        S[nombre] = _norm(_bordes(v, 8), 0.5)
    r = np.random.default_rng(19503)                             # desarmar: ropa que roza, dos golpes secos, un quejido de esfuerzo y el arma que suena al cogerla
    de = np.zeros(int(SR * 1.2))
    for k in range(3):
        ropa = _filtro(r.standard_normal(int(SR * 0.16)), 300, 3200) * np.sin(np.pi * _t(0.16) / 0.16)
        _poner(de, ropa, 0.05 + 0.13 * k, 0.45)
    for k, cuando in enumerate((0.3, 0.52)):
        g = _filtro(r.standard_normal(int(SR * 0.07)), 120, 1800) * _decae(0.07, 0.015) + 0.5 * _seno(130 - 20 * k, 0.07) * _decae(0.07, 0.02)
        _poner(de, g, cuando, 0.8)
    tq = _t(0.22)
    quejido = _filtro(r.standard_normal(len(tq)), 250, 1200) * np.sin(np.pi * tq / 0.22) * (0.6 + 0.4 * np.sin(PI2 * 120 * tq))
    _poner(de, quejido, 0.55, 0.3)
    metal = (_seno(2480, 0.4) + 0.6 * _seno(3720, 0.4) + 0.3 * _seno(5150, 0.4)) * _decae(0.4, 0.07)
    _poner(de, metal, 0.68, 0.35)
    _poner(de, _filtro(r.standard_normal(int(SR * 0.05)), 1500, 7000) * _decae(0.05, 0.01), 0.68, 0.4)
    S["desarme"] = _norm(_bordes(de, 6), 0.6)


def _sonidos_votar_bano(S):
    """Ir al baño y votar (1.8.5, issue 114): la cisterna (el pulsador, el chorro que baja con su remolino y la cisterna que
    se vuelve a llenar con un siseo) y el voto (el sobre que roza la ranura de la urna y cae sobre los demás). Semillas
    19504 y 19505."""
    r = np.random.default_rng(19504)
    v = np.zeros(int(SR * 3.4))
    _poner(v, _filtro(r.standard_normal(int(SR * 0.04)), 800, 4000) * _decae(0.04, 0.008), 0.0, 0.5)          # el pulsador
    tc = _t(1.6)
    chorro = _filtro(r.standard_normal(len(tc)), 180, 2600) * np.minimum(1.0, tc / 0.08) * np.exp(-tc / 0.9)
    remolino = _filtro(r.standard_normal(len(tc)), 300, 1100) * (0.5 + 0.5 * np.sin(PI2 * (3.0 + 2.0 * tc) * tc)) * np.exp(-tc / 0.7)
    _poner(v, chorro / (np.max(np.abs(chorro)) or 1.0), 0.05, 0.75)
    _poner(v, remolino / (np.max(np.abs(remolino)) or 1.0), 0.15, 0.35)
    tg = _t(1.5)
    llenado = _filtro(r.standard_normal(len(tg)), 2500, 7000) * np.minimum(1.0, tg / 0.3) * np.minimum(1.0, (1.5 - tg) / 0.4)
    _poner(v, llenado / (np.max(np.abs(llenado)) or 1.0), 1.7, 0.2)
    S["cisterna"] = _norm(_bordes(v, 8), 0.5)
    r = np.random.default_rng(19505)
    u = np.zeros(int(SR * 0.9))
    tr_ = _t(0.25)
    roce = _filtro(r.standard_normal(len(tr_)), 1800, 6500) * np.sin(np.pi * tr_ / 0.25)
    _poner(u, roce / (np.max(np.abs(roce)) or 1.0), 0.0, 0.35)
    caida = _filtro(r.standard_normal(int(SR * 0.12)), 400, 3000) * _decae(0.12, 0.03) + 0.4 * _seno(180, 0.12) * _decae(0.12, 0.04)
    _poner(u, caida, 0.3, 0.6)
    _poner(u, _filtro(r.standard_normal(int(SR * 0.3)), 120, 600) * _decae(0.3, 0.08), 0.31, 0.25)         # el hueco de la urna
    S["urna"] = _norm(_bordes(u, 6), 0.5)

def _sonidos_esquiva(S):
    """La persona que no se deja conquistar (esquiva.py, 1.8.5, foro 999 a 1001): dos pasos firmes sobre piedra y una frase
    corta de caja de música en menor (mi, do, si, y un sol sostenido que se queda en el aire). Semilla 19506."""
    r = np.random.default_rng(19506)
    v = np.zeros(int(SR * 2.3))
    for k, t0 in enumerate((0.0, 0.32)):                         # los pasos: el tacón, seco, y su cola en la piedra
        golpe = _filtro(r.standard_normal(int(SR * 0.06)), 900, 6000) * _decae(0.06, 0.008) + 0.5 * _seno(230 - 20 * k, 0.06) * _decae(0.06, 0.012)
        _poner(v, golpe, t0, 0.55 - 0.1 * k)
    for f, t0, d in ((659.3, 0.62, 0.7), (523.3, 0.86, 0.7), (493.9, 1.1, 0.7), (415.3, 1.34, 0.95)):
        nota = _seno(f, d) * _decae(d, 0.28) + 0.35 * _seno(f * 2.01, d) * _decae(d, 0.12) + 0.12 * _seno(f * 3.98, d) * _decae(d, 0.05)
        _poner(v, nota, t0, 0.32)
    S["esquiva_aparece"] = _norm(_bordes(v, 8), 0.5)


def _sonidos_foro_1012(S):
    """Lo nuevo de la 1.8.5 que salió del foro (mensajes 1012, 1013 y 1021) y del estudio de otros juegos accesibles: ponerse y
    quitarse una joya, el banco del taller de armas y su «listo», el aviso de a tiro (entra y sale), el apagón, la puerta de
    una sede de la banda y el motor que se avería. Semillas 19507 a 19515."""
    r = np.random.default_rng(19507)
    v = np.zeros(int(SR * 0.6))                                   # ponerse una joya: el cierre que encaja y un brillo que sube
    _poner(v, _filtro(r.standard_normal(int(SR * 0.02)), 2500, 9000) * _decae(0.02, 0.004), 0.0, 0.6)
    for k, f in enumerate((2637.0, 3136.0, 3951.0)):
        _poner(v, _seno(f, 0.35) * _decae(0.35, 0.09), 0.05 + 0.05 * k, 0.18)
    S["joya_poner"] = _norm(_bordes(v, 4), 0.45)
    r = np.random.default_rng(19508)
    v = np.zeros(int(SR * 0.6))                                   # quitársela: el brillo que baja y el cierre que se abre
    for k, f in enumerate((3951.0, 3136.0, 2637.0)):
        _poner(v, _seno(f, 0.3) * _decae(0.3, 0.08), 0.05 * k, 0.16)
    _poner(v, _filtro(r.standard_normal(int(SR * 0.025)), 1800, 7000) * _decae(0.025, 0.005), 0.22, 0.55)
    S["joya_quitar"] = _norm(_bordes(v, 4), 0.45)
    r = np.random.default_rng(19509)
    v = np.zeros(int(SR * 0.9))                                   # el banco del taller: dos martillazos sobre acero, con su eco metálico
    for t0, g in ((0.0, 0.9), (0.42, 0.75)):
        golpe = _filtro(r.standard_normal(int(SR * 0.04)), 600, 8000) * _decae(0.04, 0.006)
        anillo = sum(_seno(f, 0.4) * _decae(0.4, 0.12) * a for f, a in ((1830.0, 0.4), (2960.0, 0.25), (4410.0, 0.12)))
        _poner(v, golpe, t0, g)
        _poner(v, anillo, t0, g * 0.5)
    S["taller_golpe"] = _norm(_bordes(v, 4), 0.6)
    v = np.zeros(int(SR * 1.0))                                   # listo: dos campanitas de taller, la segunda más alta
    for f, t0 in ((1046.5, 0.0), (1568.0, 0.2)):
        _poner(v, (_seno(f, 0.75) + 0.3 * _seno(f * 2.76, 0.75)) * _decae(0.75, 0.22), t0, 0.35)
    S["taller_armas_listo"] = _norm(_bordes(v, 6), 0.5)
    v = np.zeros(int(SR * 0.16))                                  # a tiro: un tono corto que sube
    t = np.arange(len(v)) / SR
    v += np.sin(2 * np.pi * (700 * t + 1400 * t * t)) * _decae(len(v) / SR, 0.08)
    S["a_tiro_entra"] = _norm(_bordes(v, 6), 0.4)
    v = np.zeros(int(SR * 0.16))                                  # fuera de tiro: el mismo, bajando
    v += np.sin(2 * np.pi * (1100 * t - 1400 * t * t)) * _decae(len(v) / SR, 0.08)
    S["a_tiro_sale"] = _norm(_bordes(v, 6), 0.35)
    r = np.random.default_rng(19512)
    d = 1.6                                                       # el apagón: el zumbido de la red que se cae y un chasquido
    t = np.arange(int(SR * d)) / SR
    f = 100 * np.exp(-t * 1.6)
    zumbido = np.sin(2 * np.pi * np.cumsum(f) / SR) + 0.4 * np.sin(2 * np.pi * np.cumsum(2 * f) / SR)
    v = zumbido * np.exp(-t * 1.4) * 0.5
    _poner(v, _filtro(r.standard_normal(int(SR * 0.03)), 1500, 9000) * _decae(0.03, 0.006), 0.05, 0.6)
    S["apagon"] = _norm(_bordes(v, 8), 0.5)
    r = np.random.default_rng(19513)
    v = np.zeros(int(SR * 1.1))                                   # la puerta de la sede: dos golpes en una puerta gruesa, el pestillo
    for t0 in (0.0, 0.22):
        _poner(v, _filtro(r.standard_normal(int(SR * 0.12)), 60, 700) * _decae(0.12, 0.02) + 0.6 * _seno(95, 0.12) * _decae(0.12, 0.03), t0, 0.8)
    _poner(v, _filtro(r.standard_normal(int(SR * 0.05)), 900, 6000) * _decae(0.05, 0.01), 0.7, 0.5)
    _poner(v, _filtro(r.standard_normal(int(SR * 0.03)), 1200, 7000) * _decae(0.03, 0.006), 0.82, 0.45)
    S["sede_puerta"] = _norm(_bordes(v, 6), 0.6)
    r = np.random.default_rng(19515)
    v = np.zeros(int(SR * 1.5))                                   # el motor que se avería: unas explosiones que fallan y se ahogan
    for k, t0 in enumerate((0.0, 0.13, 0.22, 0.5, 0.58, 0.95)):
        _poner(v, _filtro(r.standard_normal(int(SR * 0.07)), 50, 900) * _decae(0.07, 0.02), t0, 0.8 - 0.09 * k)
    _poner(v, _filtro(r.standard_normal(int(SR * 0.4)), 200, 2500) * _decae(0.4, 0.15), 1.05, 0.25)
    S["averia"] = _norm(_bordes(v, 8), 0.6)
