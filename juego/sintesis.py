"""Todos los efectos de sonido del juego, sintetizados con numpy.

No hay ni un archivo de audio: cada sonido se genera al arrancar (y se guarda
en caché). Para sustituir uno por una grabación propia basta con dejar un WAV
con el mismo nombre en la carpeta mods/sonidos.
"""
import math
import os
from .rutas_audio import abrir as _abrir_audio

import numpy as np

SR = 44100
VERSION_CACHE = 61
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


def generar(semilla=7):
    rng = np.random.default_rng(semilla)
    S = {}

    def ruido(d):
        return rng.standard_normal(int(SR * d))

    # ------------------------------------------------------------ interfaz
    S["menu_mover"] = _norm(_seno(1100, 0.03) * _decae(0.03, 0.01), 0.35)
    S["menu_ok"] = _norm(_sec([880, 1320], 0.06, 0.15, 0.06), 0.5)
    S["menu_atras"] = _norm(_sec([660, 440], 0.06, 0.15, 0.06), 0.5)
    S["menu_borde"] = _norm(_seno(180, 0.08) * _decae(0.08, 0.03), 0.5)
    S["menu_ajuste"] = _norm(_seno(1500, 0.03) * _decae(0.03, 0.012), 0.35)
    S["error"] = _norm(_filtro(_cuadrada(140, 0.22), hi=1200) * _decae(0.22, 0.12), 0.5)
    S["notificacion"] = _norm(_sec([988, 1319, 1568], 0.08, 0.3, 0.12), 0.5)
    S["mision_ok"] = _norm(_sec([523, 659, 784, 1047, 784, 1047], 0.11, 0.7, 0.3, (1, 0.5, 0.3, 0.2)), 0.7)
    S["mision_fallo"] = _norm(_sec([392, 370, 330, 262], 0.2, 0.8, 0.4, (1, 0.6, 0.4)), 0.7)
    S["dinero"] = _norm(_sec([2093, 2637, 0, 2093, 3136], 0.05, 0.3, 0.08, (1, 0.3)), 0.5)
    S["guardado"] = _norm(_sec([659, 784, 1047], 0.09, 0.4, 0.15), 0.5)
    S["movil"] = _norm(_sec([1319, 1760], 0.05, 0.12, 0.04), 0.4)
    S["dialogo"] = _norm(_seno(700, 0.05) * _decae(0.05, 0.02), 0.3)
    S["pasan_horas"] = _norm(_sec([440, 554, 659, 554, 440], 0.25, 0.6, 0.3), 0.4)

    # --------------------------------------------------------------- pasos
    def paso(lo, hi, d, tau, g):
        return _norm(_filtro(ruido(d), lo, hi) * _decae(d, tau, 0.002), g)

    for k in range(2):
        S[f"paso_acera{k}"] = paso(700, 3200, 0.09, 0.02, 0.45)
        S[f"paso_calzada{k}"] = paso(250, 1300, 0.1, 0.03, 0.5)
        S[f"paso_hierba{k}"] = paso(2000, 7000, 0.16, 0.05, 0.3)
        S[f"paso_arena{k}"] = paso(500, 3000, 0.2, 0.07, 0.35)
        S[f"paso_plaza{k}"] = paso(1200, 4500, 0.08, 0.018, 0.45)
        S[f"paso_muelle{k}"] = _norm(_filtro(ruido(0.14), 90, 600) * _decae(0.14, 0.04), 0.6)
    S["paso_npc"] = paso(500, 2200, 0.08, 0.02, 0.3)
    S["choque_pared"] = _norm(_filtro(ruido(0.12), 80, 500) * _decae(0.12, 0.04), 0.6)

    # ------------------------------------------------------------- personas
    def vocal(f0, f1, d, formantes, tau):
        x = _barrido(f0, f1, d, "sierra")
        y = sum(_filtro(x, fo * 0.8, fo * 1.25, 6) for fo in formantes)
        return y * _decae(d, tau, 0.02)

    S["dolor"] = _norm(vocal(150, 95, 0.3, (650, 1100), 0.15), 0.6)
    S["dolor_npc"] = _norm(vocal(190, 120, 0.28, (700, 1250), 0.14), 0.6)
    S["muerte_npc"] = _norm(vocal(170, 70, 0.7, (600, 1000), 0.35), 0.6)
    S["grito"] = _norm(np.concatenate([vocal(450, 760, 0.25, (900, 1900), 0.4),
                                       vocal(760, 380, 0.5, (900, 1900), 0.3)]), 0.55)
    S["murmullo"] = _norm(vocal(130, 115, 0.35, (500, 1400), 0.3) + 0.6 * np.roll(vocal(160, 140, 0.35, (450, 1500), 0.3), 4000), 0.3)
    S["golpe"] = _norm(_filtro(ruido(0.1), 60, 900) * _decae(0.1, 0.03) + _seno(90, 0.1) * _decae(0.1, 0.04), 0.8)
    S["golpe_aire"] = _norm(_filtro(ruido(0.15), 800, 4000) * np.sin(np.pi * _t(0.15) / 0.15) ** 2, 0.3)
    lat = _seno(55, 0.16) * _decae(0.16, 0.05)
    lz = np.zeros(SR)
    _poner(lz, lat, 0.0)
    _poner(lz, lat, 0.28, 0.7)
    S["latido"] = _norm(lz, 0.8)
    cr = np.zeros(int(SR * 0.6))
    for k in range(4):
        _poner(cr, _filtro(ruido(0.07), 1500, 6000) * _decae(0.07, 0.02), 0.14 * k)
    S["comer"] = _norm(cr, 0.4)
    S["curar"] = _norm(_sec([523, 659, 784, 1047], 0.07, 0.5, 0.25), 0.5)

    # ---------------------------------------------------------------- armas
    def disparo(lo, hi, d, tau, grave):
        x = _filtro(ruido(d), lo, hi) * _decae(d, tau, 0.0008)
        x += grave * _barrido(160, 50, d) * _decae(d, tau * 0.8, 0.001)
        return _norm(np.tanh(x * 3), 0.95)

    S["disparo_pistola"] = disparo(300, 5000, 0.35, 0.05, 0.6)
    S["disparo_revolver"] = disparo(200, 3500, 0.5, 0.08, 1.0)
    S["disparo_subfusil"] = disparo(500, 6000, 0.2, 0.03, 0.4)
    S["disparo_escopeta"] = disparo(120, 3000, 0.7, 0.12, 1.2)
    S["disparo_rifle"] = disparo(250, 7000, 0.8, 0.1, 0.8)
    S["sin_balas"] = _norm(_filtro(ruido(0.04), 2000, 8000) * _decae(0.04, 0.008), 0.4)
    rc = np.zeros(int(SR * 0.7))
    _poner(rc, _filtro(ruido(0.06), 1500, 6000) * _decae(0.06, 0.015), 0.0)
    _poner(rc, _filtro(ruido(0.08), 800, 4000) * _decae(0.08, 0.02), 0.3)
    _poner(rc, _filtro(ruido(0.06), 2000, 7000) * _decae(0.06, 0.012), 0.5)
    S["recarga"] = _norm(rc, 0.5)
    S["amartillar"] = _norm(rc[int(SR * 0.28): int(SR * 0.6)], 0.45)
    S["bala_impacto"] = _norm(_filtro(ruido(0.12), 1500, 7000) * _decae(0.12, 0.02) + 0.5 * _barrido(3000, 1200, 0.12) * _decae(0.12, 0.04), 0.5)
    S["bala_silbido"] = _norm(_barrido(4200, 1500, 0.18) * np.sin(np.pi * _t(0.18) / 0.18) ** 2, 0.5)
    ex = _filtro(ruido(1.8), 30, 1800) * _decae(1.8, 0.45, 0.002) + 1.5 * _barrido(90, 30, 1.8) * _decae(1.8, 0.3)
    S["explosion"] = _norm(np.tanh(ex * 2.5), 0.98)
    S["navaja"] = _norm(_filtro(ruido(0.12), 2500, 9000) * np.sin(np.pi * _t(0.12) / 0.12) ** 3, 0.4)

    # ------------------------------------------------------------ vehículos
    def motor(f0, n_arm, brillo, rugoso):
        d = 1.0
        t = _t(d)
        x = np.zeros_like(t)
        for k in range(1, n_arm + 1):
            x += np.sin(PI2 * f0 * k * t + rng.uniform(0, PI2)) / (k ** brillo)
        x *= 1.0 + 0.35 * np.sin(PI2 * (f0 / 2) * t) + 0.15 * np.sin(PI2 * (f0 / 4) * t)
        x += rugoso * _filtro(ruido(d), 100, 1200)
        return _norm(np.tanh(x * 1.2), 0.55)

    S["motor_coche"] = motor(56, 12, 1.0, 0.25)
    S["motor_deportivo"] = motor(80, 16, 0.7, 0.2)
    S["motor_moto"] = motor(96, 14, 0.5, 0.35)
    S["motor_camion"] = motor(40, 10, 1.1, 0.5)
    S["motor_furgoneta"] = motor(48, 10, 1.0, 0.4)
    rod = _filtro(ruido(1.5), 300, 2500)
    S["rodadura"] = _norm(_bucle(rod), 0.4)
    S["claxon"] = _norm(_bordes(_filtro(_cuadrada(420, 0.45) + _cuadrada(530, 0.45), hi=2500), 10), 0.6)
    S["claxon_camion"] = _norm(_bordes(_filtro(_cuadrada(170, 0.7) + _cuadrada(215, 0.7), hi=1500), 15), 0.7)
    fr = _filtro(ruido(0.9), 900, 2600, 6) + 0.5 * _barrido(1100, 850, 0.9, "sierra")
    S["frenazo"] = _norm(_bordes(fr * (1 - 0.6 * _t(0.9) / 0.9), 20), 0.5)
    ch = _filtro(ruido(0.6), 80, 2500) * _decae(0.6, 0.12, 0.001)
    for f in (310, 470, 830, 1240):
        ch += 0.25 * _seno(f, 0.6) * _decae(0.6, 0.1)
    S["choque"] = _norm(np.tanh(ch * 2), 0.9)
    S["choque_leve"] = _norm(ch[: int(SR * 0.3)] * _decae(0.3, 0.06), 0.6)
    pu = _seno(110, 0.18) * _decae(0.18, 0.04) + 0.5 * _filtro(ruido(0.18), 1000, 4000) * _decae(0.18, 0.012)
    S["puerta_coche"] = _norm(pu, 0.7)
    al = np.concatenate([_cuadrada(900, 0.25), _cuadrada(1250, 0.25)])
    S["alarma"] = _norm(_filtro(np.tile(al, 2), hi=4000), 0.5)
    arr = _filtro(_sierra(38, 0.9) * (0.6 + 0.4 * np.sin(PI2 * 9 * _t(0.9))), hi=900)
    S["arranque"] = _norm(_bordes(arr, 20), 0.6)
    # el motor que se para al girar la llave: baja de vueltas, tiembla y se calla, con el clic de la llave al final (issue 48)
    tap = _t(1.2)
    fap = 52 * (1 - 0.62 * tap / 1.2)
    fase = np.cumsum(fap) / SR
    ap = (2 * (fase % 1) - 1) * (0.55 + 0.45 * np.sin(PI2 * 7 * tap)) * (1 - tap / 1.2) ** 1.6
    ap = _filtro(ap, hi=850)
    clic = _filtro(np.random.default_rng(48).standard_normal(int(SR * 0.04)), 1500, 5000) * _decae(0.04, 0.008)      # semilla propia: no cambia los sonidos que vienen después
    S["motor_apagar"] = _norm(_bordes(np.concatenate([ap, np.zeros(int(SR * 0.05)), 0.5 * clic]), 15), 0.55)
    tw = _t(2.0)
    fw = 650 + 650 * (0.5 - 0.5 * np.cos(PI2 * tw / 2.0))
    S["sirena"] = _norm(_filtro(np.sign(np.sin(PI2 * np.cumsum(fw) / SR)), hi=3500), 0.5)
    S["sirena_lejana"] = _norm(_filtro(S["sirena"].astype(np.float64), hi=800), 0.25)
    cris = _filtro(ruido(0.7), 3000, 12000) * _decae(0.7, 0.1, 0.001)
    for _ in range(14):
        _poner(cris, _seno(rng.uniform(3000, 9000), 0.3) * _decae(0.3, rng.uniform(0.02, 0.1)), rng.uniform(0, 0.3), 0.2)
    S["cristal"] = _norm(cris, 0.6)
    gz = np.zeros(SR)
    for k in range(9):
        _poner(gz, _seno(rng.uniform(2500, 5000), 0.03) * _decae(0.03, 0.006), k * 0.11 + rng.uniform(0, 0.03), rng.uniform(0.4, 1))
    S["ganzua"] = _norm(gz, 0.4)
    it = np.zeros(int(SR * 0.8))
    _poner(it, _seno(1800, 0.02) * _decae(0.02, 0.005), 0.0)
    _poner(it, _seno(1300, 0.02) * _decae(0.02, 0.005), 0.4)
    S["intermitente"] = _norm(it, 0.35)
    S["radio_cambio"] = _norm(_bordes(_filtro(ruido(0.3), 1000, 6000), 20), 0.3)
    S["reparar"] = _norm(np.concatenate([_filtro(_sierra(180, 0.25) * (0.5 + 0.5 * np.sign(np.sin(PI2 * 30 * _t(0.25)))), hi=3000)] * 3), 0.5)
    S["pintura"] = _norm(_bordes(_filtro(ruido(1.2), 3000, 10000), 80), 0.4)
    S["fuego"] = _norm(_bucle(_filtro(ruido(2.0), 200, 3000) * (0.6 + 0.4 * _filtro(ruido(2.0), hi=12))), 0.5)

    # --------------------------------------------------- ayudas de orientación
    S["baliza"] = _norm(_nota(880, 0.35, 0.1, (1, 0.5, 0.25)) + _nota(1320, 0.35, 0.12, (0.6, 0.2)), 0.6)
    S["baliza_destino"] = _norm(_sec([1047, 1568], 0.09, 0.35, 0.12, (1, 0.4, 0.2)), 0.6)
    S["sonar"] = _norm(_bordes(_seno(1500, 0.05), 3), 0.45)
    S["tono_objetivo"] = _norm(_bordes(_seno(660, 0.07) + 0.4 * _seno(1980, 0.07), 6), 0.45)
    S["tono_apuntado"] = _norm(_bordes(_seno(1320, 0.04), 4), 0.4)
    S["tono_pared"] = _norm(_bordes(_seno(440, 0.15), 10), 0.4)
    S["tono_libre"] = _norm(_bordes(_seno(880, 0.08), 8), 0.3)
    S["bordillo"] = _norm(_bordes(_filtro(_cuadrada(85, 0.12), hi=500), 8), 0.6)
    S["cruce"] = _norm(_sec([784, 988], 0.07, 0.25, 0.09), 0.4)
    S["llegada"] = _norm(_sec([784, 988, 1175, 1568], 0.08, 0.5, 0.2), 0.6)
    S["radar"] = _norm(_bordes(_seno(1000, 0.06) * (1 + 0.5 * _seno(2000, 0.06)), 5), 0.45)
    S["estrella_sube"] = _norm(_filtro(_barrido(300, 900, 0.4, "sierra"), hi=3000) * _decae(0.4, 0.5, 0.01), 0.6)
    S["estrella_baja"] = _norm(_sec([880, 659, 523], 0.1, 0.4, 0.2), 0.45)
    S["policia_perdida"] = _norm(_sec([523, 659, 784, 1047], 0.12, 0.9, 0.5, (1, 0.5, 0.3)), 0.6)
    S["buscando"] = _norm(_seno(70, 0.12) * _decae(0.12, 0.04), 0.6)
    S["reloj"] = _norm(_seno(2000, 0.03) * _decae(0.03, 0.008), 0.4)
    S["semaforo_pio"] = _norm(_barrido(2900, 1900, 0.09) * _decae(0.09, 0.05, 0.005), 0.4)
    S["semaforo_tic"] = _norm(_seno(1000, 0.03) * _decae(0.03, 0.01), 0.4)
    # al volante (versión 1.7.3): el semáforo del próximo cruce. Rojo, dos notas graves que bajan; verde, dos agudas que suben
    S["semaforo_rojo"] = _norm(_sec([494, 370], 0.11, 0.3, 0.12, (1, 0.5, 0.25)), 0.45)
    S["semaforo_verde"] = _norm(_sec([880, 1319], 0.08, 0.25, 0.1, (1, 0.3)), 0.4)
    S["recoger"] = _norm(_barrido(600, 1800, 0.18) * _decae(0.18, 0.2, 0.01), 0.5)
    S["esposas"] = _norm(np.concatenate([S["ganzua"][: int(SR * 0.35)], _filtro(ruido(0.1), 1500, 6000) * _decae(0.1, 0.02)]), 0.5)

    # --------------------------------------------- localizadores (en bucle)
    ob = np.zeros(int(SR * 1.2))
    _poner(ob, _nota(1568, 0.2, 0.05, (1, 0.3)), 0.0)
    _poner(ob, _nota(2093, 0.2, 0.05, (1, 0.3)), 0.12)
    S["loc_objeto"] = _norm(ob, 0.5)
    cs = np.zeros(int(SR * 1.6))
    for k, f in enumerate([1319, 1568, 1976, 2637, 1976, 1568]):
        _poner(cs, _nota(f, 0.3, 0.1, (1, 0.2)), k * 0.12)
    S["loc_casete"] = _norm(cs, 0.45)
    mi = np.zeros(int(SR * 1.5))
    _poner(mi, (_seno(392, 0.9) + _seno(587, 0.9) + 0.5 * _seno(784, 0.9)) * np.sin(np.pi * _t(0.9) / 0.9) ** 2, 0.1)
    S["loc_mision"] = _norm(mi, 0.5)
    lu = np.zeros(int(SR * 2.0))
    _poner(lu, _nota(523, 0.4, 0.15, (1, 0.5, 0.2)), 0.0)
    S["loc_lugar"] = _norm(lu, 0.4)
    vp = np.zeros(int(SR * 1.8))
    _poner(vp, _filtro(ruido(0.05), 2500, 7000) * _decae(0.05, 0.012), 0.0)
    _poner(vp, _filtro(ruido(0.05), 2500, 7000) * _decae(0.05, 0.012), 0.2)
    S["loc_vehiculo"] = _norm(vp, 0.3)

    # ---------------------------------------------------- firmas de lugares
    def bucle_eventos(d, eventos):
        out = np.zeros(int(SR * d))
        for x, t0, g in eventos:
            _poner(out, x, t0, g)
        return out

    S["lugar_armeria"] = _norm(bucle_eventos(2.6, [(S["amartillar"].astype(np.float64), 0.2, 1), (S["sin_balas"].astype(np.float64), 1.4, 0.8)]), 0.45)
    fri = _filtro(ruido(2.0), 3500, 11000) * (0.5 + 0.5 * np.abs(_filtro(ruido(2.0), hi=25)) * 6)
    S["lugar_comida"] = _norm(_bucle(fri), 0.3)
    S["lugar_hospital"] = _norm(bucle_eventos(1.0, [(_bordes(_seno(1000, 0.09), 4), 0.0, 1)]), 0.4)
    com = np.zeros(int(SR * 3.0))
    for t0, dd in ((0.1, 0.5), (0.9, 0.3), (1.6, 0.7)):
        _poner(com, _bordes(_filtro(ruido(dd), 700, 2600, 6) * (0.4 + np.abs(_filtro(ruido(dd), hi=14)) * 5), 8), t0)
    _poner(com, _bordes(_seno(1700, 0.06), 4), 2.4, 0.5)
    S["lugar_comisaria"] = _norm(com, 0.4)
    ta = np.zeros(int(SR * 3.0))
    for t0 in (0.2, 0.7, 1.9):
        _poner(ta, _bordes(_filtro(_sierra(170, 0.35) * (0.5 + 0.5 * np.sign(np.sin(PI2 * 28 * _t(0.35)))), hi=2800), 6), t0)
    S["lugar_taller"] = _norm(ta, 0.45)
    cam = np.zeros(int(SR * 4.0))
    for _ in range(9):
        _poner(cam, _nota(rng.choice([1047, 1175, 1319, 1568, 1760, 2093]), 0.9, 0.4, (1, 0.3, 0.1)), rng.uniform(0, 3.0), rng.uniform(0.3, 1))
    S["lugar_casa"] = _norm(cam, 0.4)
    bar = np.zeros(int(SR * 2.0))
    for k in range(4):
        _poner(bar, _barrido(120, 45, 0.25) * _decae(0.25, 0.08), k * 0.5)
        _poner(bar, _filtro(_sierra([55, 55, 65.4, 49][k], 0.22), hi=300) * _decae(0.22, 0.2), k * 0.5 + 0.25, 0.6)
    S["lugar_bar"] = _norm(_filtro(bar, hi=500), 0.6)
    cas = np.zeros(int(SR * 2.4))
    for k in range(16):
        _poner(cas, _nota([1047, 1319, 1568, 2093][k % 4] * (1 + (k // 8) * 0.122), 0.12, 0.04, (1, 0.5)), k * 0.09)
    _poner(cas, S["dinero"].astype(np.float64), 1.6, 0.8)
    S["lugar_casino"] = _norm(cas, 0.4)
    S["lugar_tienda"] = _norm(bucle_eventos(3.2, [(_nota(1319, 0.7, 0.3, (1, 0.3)), 0.1, 1), (_nota(1047, 0.9, 0.4, (1, 0.3)), 0.55, 1)]), 0.4)
    S["lugar_banco"] = _norm(bucle_eventos(2.4, [(_bordes(_seno(1400, 0.05), 3), 0.1 + 0.16 * k, 1) for k in range(4)] + [(_bordes(_seno(1900, 0.2), 5), 1.1, 0.8)]), 0.35)
    camp = sum(a * _seno(f, 3.5) * _decae(3.5, tau) for f, a, tau in ((220, 1, 1.4), (440.5, 0.6, 1.0), (594, 0.45, 0.8), (880, 0.3, 0.5), (1175, 0.2, 0.3)))
    S["lugar_iglesia"] = _norm(camp, 0.5)
    ag = _filtro(ruido(3.0), 900, 6000) * (0.6 + 0.4 * np.abs(_filtro(ruido(3.0), hi=18)) * 5)
    S["lugar_fuente"] = _norm(_bucle(ag), 0.35)
    S["lugar_contacto"] = S["loc_mision"]
    S["lugar_generico"] = S["loc_lugar"]
    tx = np.zeros(int(SR * 2.5))
    _poner(tx, S["claxon"].astype(np.float64)[: int(SR * 0.12)], 0.1, 0.5)
    _poner(tx, S["claxon"].astype(np.float64)[: int(SR * 0.12)], 0.3, 0.5)
    S["lugar_taxi"] = _norm(tx, 0.3)
    S["lugar_periodico"] = _norm(bucle_eventos(2.0, [(_filtro(ruido(0.03), 1500, 5000) * _decae(0.03, 0.006), t0, g) for t0, g in zip(np.sort(rng.uniform(0, 1.9, 14)), rng.uniform(0.4, 1, 14))]), 0.35)

    # ------------------------------------------------------------- ambiente
    def olas(d):
        n = ruido(d)
        t = _t(d)
        env = (0.5 - 0.5 * np.cos(PI2 * t / (d / 2))) ** 1.5
        return _filtro(n, 150, 2500) * (0.25 + env) + 0.4 * _filtro(n, 2000, 7000) * env ** 3

    S["amb_playa"] = _norm(_bucle(olas(9.0), 300), 0.5)

    def gaviota():
        d = 0.45
        t = _t(d)
        f = 1500 - 500 * t / d + 60 * np.sin(PI2 * 25 * t)
        x = np.sin(PI2 * np.cumsum(f) / SR)
        x = x + 0.5 * np.sin(2 * PI2 * np.cumsum(f) / SR)
        return x * np.sin(np.pi * t / d)

    gv = np.zeros(int(SR * 2.0))
    for k in range(3):
        _poner(gv, gaviota(), 0.1 + 0.5 * k, 1 - 0.2 * k)
    S["gaviota"] = _norm(gv, 0.5)
    pu_ = olas(9.0) * 0.7
    _poner(pu_, _seno(98, 2.0) * np.sin(np.pi * _t(2.0) / 2.0) ** 2, 3.0, 0.5)   # sirena de barco lejana
    S["amb_puerto"] = _norm(_bucle(pu_, 300), 0.5)
    ciu = _filtro(ruido(8.0), 40, 350) + 0.3 * _filtro(ruido(8.0), 300, 1500) * (0.5 + 0.5 * _filtro(ruido(8.0), hi=0.7) * 20).clip(0, 2)
    S["amb_ciudad"] = _norm(_bucle(ciu, 300), 0.45)
    ind = _filtro(ruido(6.0), 40, 500) + 0.5 * _seno(50, 6.0) + 0.25 * _seno(100, 6.0) + 0.15 * _seno(150, 6.0)
    for t0 in (0.8, 2.9, 4.4):
        _poner(ind, sum(_seno(f, 0.5) * _decae(0.5, 0.08) for f in (520, 833, 1370)), t0, 0.35)
    S["amb_industrial"] = _norm(_bucle(ind, 300), 0.45)

    def pajaro():
        n = rng.integers(2, 6)
        out = np.zeros(int(SR * 0.9))
        f = rng.uniform(2800, 5200)
        for k in range(n):
            _poner(out, _barrido(f, f * rng.uniform(0.7, 1.4), 0.07) * np.sin(np.pi * _t(0.07) / 0.07), k * 0.13)
        return out

    par = 0.35 * _filtro(ruido(10.0), 300, 3000) * (0.6 + 0.4 * _filtro(ruido(10.0), hi=0.5) * 25).clip(0, 2)
    for _ in range(14):
        _poner(par, pajaro(), rng.uniform(0, 9.0), rng.uniform(0.2, 0.7))
    S["amb_parque"] = _norm(_bucle(par, 300), 0.45)
    S["pajaro"] = _norm(pajaro(), 0.4)
    res = 0.5 * _filtro(ruido(8.0), 40, 300)
    for _ in range(4):
        _poner(res, pajaro(), rng.uniform(0, 7.0), 0.25)
    S["amb_residencial"] = _norm(_bucle(res, 300), 0.35)
    tg = _t(6.0)
    gr = _seno(4400, 6.0) * (np.sin(PI2 * 32 * tg) > 0.3) * (np.sin(PI2 * 1.6 * tg) > -0.2)
    S["amb_noche"] = _norm(_bucle(gr + 0.3 * _filtro(ruido(6.0), 40, 250), 200), 0.3)
    S["lluvia"] = _norm(_bucle(_filtro(ruido(5.0), 1200, 9000) + 0.5 * _filtro(ruido(5.0), 200, 900), 300), 0.4)
    trab = _filtro(ruido(3.5), 25, 180) * _decae(3.5, 0.9, 0.05) * (1 + 0.5 * _filtro(ruido(3.5), hi=6) * 8)
    S["trueno"] = _norm(trab, 0.9)
    lad = np.zeros(int(SR * 1.0))
    for k in range(3):
        _poner(lad, vocal(520, 300, 0.12, (800, 1600), 0.08), k * 0.28)
    S["ladrido"] = _norm(lad, 0.5)
    mart = np.zeros(int(SR * 1.2))
    for k in range(4):
        _poner(mart, (sum(_seno(f, 0.2) for f in (640, 1130, 2210)) + _filtro(ruido(0.2), 800, 4000)) * _decae(0.2, 0.03), k * 0.28)
    S["martillo"] = _norm(mart, 0.5)
    S["claxon_lejano"] = _norm(_filtro(S["claxon"].astype(np.float64), hi=900), 0.25)
    mu = _filtro(ruido(6.0), 250, 1300) * (0.4 + np.abs(_filtro(ruido(6.0), hi=5)) * 7)
    S["multitud"] = _norm(_bucle(mu, 300), 0.35)
    # el pabellón de los combates: público murmurando bajo un techo alto, con su reverberación y algún grito suelto.
    # Con su propia semilla, para no cambiar los sonidos que vienen después.
    rp = np.random.default_rng(77)
    dp = 8.0
    mp = _filtro(rp.standard_normal(int(SR * dp)), 220, 1500) * (0.45 + np.abs(_filtro(rp.standard_normal(int(SR * dp)), hi=4)) * 6)
    for t0 in (1.3, 4.6, 6.2):                                   # «¡dale!» lejano: un golpe de voces que sube y baja
        grito = _filtro(rp.standard_normal(int(SR * 0.6)), 400, 2200) * np.sin(np.pi * np.linspace(0, 1, int(SR * 0.6))) ** 2
        _poner(mp, grito, t0, 1.6)
    ir = rp.standard_normal(int(SR * 1.4)) * np.exp(-np.linspace(0, 1.4, int(SR * 1.4)) / 0.45)      # la sala: casi un segundo y medio de cola
    ir[0] = 6.0
    sala = np.fft.irfft(np.fft.rfft(mp, len(mp) + len(ir)) * np.fft.rfft(ir, len(mp) + len(ir)))[:len(mp)]
    S["amb_pabellon"] = _norm(_bucle(_filtro(sala, 120, 4200), 400), 0.3)
    S["viento_playa"] = S["amb_playa"]

    # ------------------------------------------------- ampliación: mar y más
    mar = olas(10.0) * 0.8 + 0.5 * _filtro(ruido(10.0), 60, 400) * (0.6 + 0.4 * np.sin(PI2 * _t(10.0) / 5.0))
    S["amb_mar"] = _norm(_bucle(mar, 300), 0.5)
    campo = 0.3 * _filtro(ruido(10.0), 200, 1500) * (0.5 + 0.5 * _filtro(ruido(10.0), hi=0.4) * 25).clip(0, 2)
    for _ in range(8):
        _poner(campo, pajaro(), rng.uniform(0, 9.0), rng.uniform(0.2, 0.6))
    for t0 in (2.0, 6.5):
        _poner(campo, _nota(660, 0.5, 0.2, (1, 0.6, 0.5, 0.3)), t0, 0.25)      # cencerro lejano
    S["amb_campo"] = _norm(_bucle(campo, 300), 0.4)
    t1 = _t(1.0)
    lan = sum(np.sin(PI2 * 110 * k * t1 + rng.uniform(0, PI2)) / k ** 0.6 for k in range(1, 14))
    lan = lan * (1 + 0.4 * np.sin(PI2 * 55 * t1)) + 1.2 * _filtro(ruido(1.0), 800, 5000)
    S["motor_lancha"] = _norm(np.tanh(lan * 0.8), 0.5)
    bar_ = sum(np.sin(PI2 * 32 * k * t1 + rng.uniform(0, PI2)) / k for k in range(1, 10))
    bar_ = bar_ * (1 + 0.7 * np.sign(np.sin(PI2 * 8 * t1))) + 0.8 * _filtro(ruido(1.0), 200, 2000)
    S["motor_barco"] = _norm(np.tanh(bar_), 0.55)
    S["motor_tractor"] = _norm(np.tanh(bar_ * 1.5 + 0.5 * _filtro(ruido(1.0), 100, 900)), 0.55)
    sal = _filtro(ruido(0.9), 600, 7000) * _decae(0.9, 0.25, 0.02)
    S["salpicadura"] = _norm(sal, 0.5)
    S["pesca_lanzar"] = _norm(np.concatenate([_filtro(ruido(0.35), 2500, 9000) * np.sin(np.pi * _t(0.35) / 0.35) ** 2, np.zeros(int(SR * 0.4)), sal[: int(SR * 0.4)] * 0.5]), 0.45)
    pica = np.zeros(int(SR * 0.6))
    for k in range(5):
        _poner(pica, _nota(1760, 0.08, 0.02, (1, 0.5)), k * 0.09)
    _poner(pica, sal[: int(SR * 0.3)], 0.1, 0.4)
    S["pez_pica"] = _norm(pica, 0.6)
    car = np.zeros(int(SR * 0.9))
    for k in range(22):
        _poner(car, _filtro(ruido(0.012), 2500, 8000) * _decae(0.012, 0.004), k * 0.04)
    S["carrete"] = _norm(car, 0.4)
    boya = np.zeros(int(SR * 3.5))
    _poner(boya, sum(a * _seno(f, 2.5) * _decae(2.5, tau) for f, a, tau in ((520, 1, 0.9), (1043, 0.5, 0.5), (1570, 0.3, 0.3))), 0.2)
    _poner(boya, sal * 0.25, 2.0)
    S["lugar_boya"] = _norm(boya, 0.5)
    emb = _filtro(ruido(4.0), 300, 2500) * (0.3 + 0.7 * (0.5 - 0.5 * np.cos(PI2 * _t(4.0) / 2.0)) ** 2)
    for t0 in (0.9, 2.8):
        _poner(emb, _barrido(180, 240, 0.5, "sierra") * np.sin(np.pi * _t(0.5) / 0.5) * 0.25, t0)     # crujido de amarras
    S["lugar_embarcadero"] = _norm(_bucle(_filtro(emb, hi=3500), 200), 0.45)
    gim = np.zeros(int(SR * 3.0))
    for t0 in (0.2, 1.6):
        _poner(gim, (sum(_seno(f, 0.4) for f in (310, 742, 1190, 2030)) + _filtro(ruido(0.4), 500, 3000)) * _decae(0.4, 0.07), t0)
        _poner(gim, _filtro(ruido(0.5), 300, 1500) * np.sin(np.pi * _t(0.5) / 0.5) ** 2 * 0.3, t0 + 0.6)
    S["lugar_gimnasio"] = _norm(gim, 0.45)
    cine = _filtro(ruido(2.0), 1500, 6000) * (0.5 + 0.5 * np.sign(np.sin(PI2 * 24 * _t(2.0)))) * 0.5
    _poner(cine, _sec([523, 659, 784], 0.15, 0.5, 0.25), 0.3, 0.6)
    S["lugar_cine"] = _norm(_bucle(cine, 80), 0.35)
    est = np.zeros(int(SR * 4.0))
    _poner(est, _bordes(_filtro(ruido(0.8), 1500, 9000) * np.linspace(1, 0.1, int(SR * 0.8)), 10), 0.2)       # frenos de aire
    _poner(est, _sec([659, 523], 0.3, 0.6, 0.3), 1.6, 0.6)                                                    # megafonía
    S["lugar_estacion"] = _norm(est, 0.4)
    sal_ = np.zeros(int(SR * 3.0))
    for k in range(3):
        _poner(sal_, _bordes(_filtro(ruido(0.7), 150, 1200) * np.sin(np.pi * _t(0.7) / 0.7) ** 2, 20), 0.2 + k * 0.9, 1 - k * 0.2)   # coches pasando
    S["lugar_salida"] = _norm(sal_, 0.4)
    S["disparo_fusil"] = disparo(350, 6500, 0.3, 0.045, 0.7)
    S["disparo_silenciado"] = _norm(_filtro(ruido(0.12), 900, 3500) * _decae(0.12, 0.02, 0.001), 0.35)
    S["lanzar"] = _norm(_filtro(ruido(0.3), 700, 3500) * np.sin(np.pi * _t(0.3) / 0.3) ** 2, 0.4)
    coh = _filtro(ruido(1.0), 300, 5000) * np.linspace(1, 0.2, SR) + 0.6 * _barrido(900, 250, 1.0, "sierra") * np.linspace(1, 0, SR)
    S["cohete"] = _norm(_bordes(coh, 15), 0.7)
    ta = _t(1.6)
    S["sirena_ambulancia"] = _norm(_filtro(np.where((ta % 0.8) < 0.4, np.sign(np.sin(PI2 * 960 * ta)), np.sign(np.sin(PI2 * 770 * ta))), hi=3500), 0.5)
    dad = np.zeros(int(SR * 0.8))
    for k in range(7):
        _poner(dad, _filtro(ruido(0.03), 1200, 5000) * _decae(0.03, 0.008), 0.05 + k * 0.09 + rng.uniform(0, 0.03), rng.uniform(0.5, 1))
    S["dados"] = _norm(dad, 0.5)
    S["caja"] = _norm(np.concatenate([_nota(1568, 0.12, 0.04, (1, 0.4)), S["dinero"].astype(np.float64)]), 0.5)
    S["sirena_barco"] = _norm(_bordes(_filtro(_sierra(98, 1.8) + _sierra(147, 1.8), hi=900), 80), 0.6)

    # ----------------------------------------------- segunda ampliación
    th = _t(1.0)
    pala = (0.5 + 0.5 * np.sign(np.sin(PI2 * 12 * th))) * np.exp(-((th * 12) % 1.0) * 4)
    heli = _filtro(ruido(1.0), 60, 900) * pala * 2.5 + 0.5 * sum(np.sin(PI2 * 180 * k * th + rng.uniform(0, PI2)) / k for k in range(1, 8))
    S["motor_helicoptero"] = _norm(np.tanh(heli), 0.6)
    bici = np.zeros(SR)
    for k in range(10):
        _poner(bici, _filtro(ruido(0.02), 3000, 9000) * _decae(0.02, 0.005), k * 0.1, 0.8)
    bici += 0.25 * _filtro(ruido(1.0), 500, 2500)
    S["motor_bici"] = _norm(bici, 0.3)
    S["claxon_bici"] = _norm(_sec([2637, 2637], 0.12, 0.3, 0.15, (1, 0.5, 0.3)), 0.5)
    S["claxon_helados"] = _norm(_sec([784, 988, 1175, 988, 784, 988, 1175, 1568], 0.14, 0.35, 0.18, (1, 0.6, 0.2)), 0.5)
    S["diana"] = _norm(_nota(1175, 0.25, 0.08, (1, 0.5, 0.3)), 0.7)
    dok = _nota(1760, 0.2, 0.06)
    _poner(dok, _filtro(ruido(0.08), 1500, 6000) * _decae(0.08, 0.02), 0.0)
    S["diana_ok"] = _norm(dok, 0.6)
    rul = np.zeros(int(SR * 2.4))
    tt = 0.05
    pos = 0.0
    while pos < 2.2:
        _poner(rul, _filtro(ruido(0.015), 2000, 7000) * _decae(0.015, 0.004), pos)
        pos += tt
        tt *= 1.12
    S["ruleta"] = _norm(rul, 0.5)
    # jugar con amigos
    S["amigo_entra"] = _norm(_sec([523, 784, 1047], 0.09, 0.5, 0.25, (1, 0.4)), 0.5)
    S["amigo_sale"] = _norm(_sec([1047, 784, 523], 0.09, 0.5, 0.25, (1, 0.4)), 0.45)
    S["chat"] = _norm(_sec([1568, 2093], 0.045, 0.2, 0.09, (1, 0.6)), 0.45)
    S["logro"] = _norm(_sec([784, 1047, 1319, 1568, 2093], 0.09, 0.6, 0.3, (1, 0.5, 0.25)), 0.6)
    S["nivel"] = _norm(_sec([659, 880, 1319], 0.1, 0.5, 0.25, (1, 0.4)), 0.5)
    S["campana_ring"] = _norm(sum(a * _seno(f, 1.2) * _decae(1.2, tau) for f, a, tau in ((1320, 1, 0.4), (2650, 0.5, 0.25), (3990, 0.3, 0.15))), 0.6)
    # combustible
    gor = _filtro(np.random.default_rng(31).standard_normal(int(SR * 1.6)), lo=180, hi=1400)
    S["repostar"] = _norm(_bordes(gor * (0.55 + 0.45 * np.sin(PI2 * 7 * _t(1.6))) * (0.7 + 0.3 * np.sin(PI2 * 1.3 * _t(1.6))), 40), 0.5)
    S["reserva"] = _norm(_sec([392, 392, 330], 0.16, 0.14, 0.09, (1, 0.5)), 0.5)
    tos = np.concatenate([_filtro(_sierra(70 - 9 * k, 0.16) * _decae(0.16, 0.07), hi=900) for k in range(4)] + [np.zeros(int(SR * 0.05))])
    S["motor_seco"] = _norm(tos, 0.55)
    # averías y multas
    aire = _filtro(np.random.default_rng(47).standard_normal(int(SR * 1.3)), lo=1500, hi=7000) * _decae(1.3, 0.45)
    pum = _filtro(np.random.default_rng(48).standard_normal(int(SR * 0.12)), hi=900) * _decae(0.12, 0.03)
    pin = np.zeros(int(SR * 1.3))
    _poner(pin, pum, 0.0, 1.0)
    _poner(pin, aire[:len(pin) - int(SR * 0.05)], 0.05, 0.6)
    S["pinchazo"] = _norm(pin, 0.6)
    pito = _seno(2350, 0.32) * (0.6 + 0.4 * np.sign(np.sin(PI2 * 38 * _t(0.32)))) * _decae(0.32, 0.5)
    S["multa"] = _norm(np.concatenate([_bordes(pito, 8), np.zeros(int(SR * 0.12)), _bordes(pito, 8)]), 0.5)
    trago = np.concatenate([_barrido(260 + 40 * k, 520 + 60 * k, 0.11) * _decae(0.11, 0.05) for k in range(3)])
    S["beber"] = _norm(_filtro(trago, hi=1800), 0.45)
    S["evento"] = _norm(_sec([988, 784, 988, 784], 0.11, 0.3, 0.12), 0.55)
    S["cursor_mapa"] = _norm(_seno(900, 0.04) * _decae(0.04, 0.015), 0.4)
    for k, f in enumerate((784, 587, 392, 494)):          # arriba, derecha, abajo, izquierda
        S[f"simon_{k}"] = _norm(_nota(f, 0.45, 0.18, (1, 0.5, 0.25, 0.12)), 0.7)
    prot = np.zeros(int(SR * 4.0))
    _poner(prot, S["ladrido"].astype(np.float64), 0.2, 1.0)
    _poner(prot, np.interp(np.arange(0, len(S["ladrido"]), 1.35), np.arange(len(S["ladrido"])), S["ladrido"].astype(np.float64)), 2.1, 0.7)
    S["lugar_protectora"] = _norm(prot, 0.4)

    # ------------------------------------------- vida social, sustancias y negocios
    club = np.zeros(int(SR * 2.0))
    for k in range(4):
        _poner(club, _barrido(110, 42, 0.22) * _decae(0.22, 0.07), k * 0.5)
        _poner(club, _filtro(ruido(0.05), 5000, 11000) * _decae(0.05, 0.012), k * 0.5 + 0.25, 0.3)
    club = _filtro(club, hi=700) + 0.25 * _filtro(ruido(2.0), 400, 1800) * (0.5 + np.abs(_filtro(ruido(2.0), hi=4)) * 6)
    _poner(club, _nota(2350, 0.25, 0.05, (1, 0.6)), 1.3, 0.25)          # copas que chocan
    S["lugar_club"] = _norm(_bucle(club, 40), 0.5)
    prov = np.zeros(int(SR * 3.5))
    for k in range(2):                                                    # «pst, pst»
        _poner(prov, _filtro(ruido(0.16), 3500, 9000) * np.sin(np.pi * _t(0.16) / 0.16) ** 2, 0.2 + k * 0.32, 0.8)
    _poner(prov, (sum(_seno(f, 0.5) for f in (190, 430, 910)) + _filtro(ruido(0.5), 300, 2500)) * _decae(0.5, 0.1), 1.6, 0.5)   # persiana metálica
    S["lugar_proveedor"] = _norm(prov, 0.4)
    S["afinidad_sube"] = _norm(_sec([523, 659, 784], 0.13, 0.7, 0.35, (1, 0.6, 0.3, 0.15)), 0.5)
    S["afinidad_baja"] = _norm(_sec([440, 415, 349], 0.2, 0.8, 0.4, (1, 0.5, 0.25)), 0.5)
    cor = np.zeros(int(SR * 1.6))
    for k, t0 in enumerate((0.0, 0.22, 0.75, 0.97)):
        _poner(cor, _seno(62, 0.16) * _decae(0.16, 0.05), t0, 1.0 if k % 2 == 0 else 0.7)
    _poner(cor, _sec([784, 988, 1175, 1568], 0.1, 0.6, 0.3, (1, 0.4)), 0.3, 0.35)
    S["pareja"] = _norm(cor, 0.6)
    S["ruptura"] = _norm(_sec([392, 370, 311, 262, 196], 0.28, 1.2, 0.6, (1, 0.6, 0.3)), 0.55)
    S["noche_juntos"] = _norm(_sec([392, 494, 587, 784, 587, 784, 988], 0.22, 1.4, 0.8, (1, 0.5, 0.25)), 0.45)
    S["animo_sube"] = _norm(_sec([659, 880], 0.09, 0.3, 0.14, (1, 0.3)), 0.4)
    S["animo_baja"] = _norm(_sec([440, 330], 0.11, 0.35, 0.16, (1, 0.5)), 0.4)
    S["fama"] = _norm(_sec([330, 440, 554, 659], 0.07, 0.4, 0.2, (1, 0.7, 0.5, 0.3)), 0.5)
    copa = np.zeros(int(SR * 1.3))
    _poner(copa, _filtro(ruido(0.6), 1500, 6000) * np.linspace(0.2, 1, int(SR * 0.6)) * (0.6 + 0.4 * np.sin(PI2 * 14 * _t(0.6))), 0.0, 0.6)   # servir
    _poner(copa, _nota(2100, 0.4, 0.12, (1, 0.5, 0.2)) + _nota(2790, 0.4, 0.1, (0.6, 0.2)), 0.75)                                            # brindis
    S["tomar_copa"] = _norm(copa, 0.5)
    hum = np.zeros(int(SR * 1.6))
    _poner(hum, _filtro(ruido(0.05), 2500, 9000) * _decae(0.05, 0.01), 0.0)                                       # mechero
    _poner(hum, _filtro(ruido(0.7), 700, 3000) * np.sin(np.pi * _t(0.7) / 0.7) ** 2, 0.25, 0.7)                   # calada
    _poner(hum, _filtro(ruido(0.5), 300, 1500) * np.sin(np.pi * _t(0.5) / 0.5) ** 2, 1.05, 0.5)                   # soltar el humo
    S["tomar_hierba"] = _norm(hum, 0.45)
    past = np.zeros(int(SR * 0.9))
    _poner(past, _filtro(ruido(0.04), 3000, 9000) * _decae(0.04, 0.008), 0.0)                                     # blíster
    _poner(past, _filtro(ruido(0.04), 3000, 9000) * _decae(0.04, 0.008), 0.12, 0.7)
    _poner(past, _barrido(260, 150, 0.18) * _decae(0.18, 0.06), 0.5, 0.9)                                         # tragar
    S["tomar_pastillas"] = _norm(past, 0.5)
    esn = np.zeros(int(SR * 1.0))
    for k in range(3):
        _poner(esn, _filtro(ruido(0.02), 2000, 7000) * _decae(0.02, 0.005), k * 0.09, 0.6)                        # picar con una tarjeta
    _poner(esn, _filtro(ruido(0.4), 1800, 8000) * np.linspace(0.3, 1, int(SR * 0.4)) ** 2, 0.45)                 # inspirar
    S["tomar_polvo"] = _norm(esn, 0.45)
    cri = np.zeros(int(SR * 1.5))
    _poner(cri, _filtro(ruido(0.05), 2500, 9000) * _decae(0.05, 0.01), 0.0)
    _poner(cri, _filtro(ruido(0.8), 2500, 9000) * (0.4 + 0.6 * np.abs(_filtro(ruido(0.8), hi=30)) * 4), 0.15, 0.5)   # crepitar
    _poner(cri, _filtro(ruido(0.4), 500, 2500) * np.sin(np.pi * _t(0.4) / 0.4) ** 2, 1.0, 0.6)
    S["tomar_cristal"] = _norm(cri, 0.45)
    # --------------------------- las sustancias de los arquetipos (issue 51), cada una con su propia semilla
    rt = np.random.default_rng(5101)                             # tranquilizantes: el bote que se agita, la tapa y un trago
    tra = np.zeros(int(SR * 1.2))
    for k in range(6):
        _poner(tra, _filtro(rt.standard_normal(int(SR * 0.025)), 1800, 6000) * _decae(0.025, 0.006), 0.05 * k + rt.uniform(0, 0.015), 0.5 + 0.1 * (k % 2))
    _poner(tra, (_seno(1700, 0.04) + 0.4 * _seno(2600, 0.04)) * _decae(0.04, 0.008, 0.0005), 0.42, 0.6)
    _poner(tra, _barrido(240, 140, 0.2) * _decae(0.2, 0.07), 0.8, 0.9)
    S["tomar_tranquilizantes"] = _norm(tra, 0.5)
    rs = np.random.default_rng(5102)                             # setas: la bolsa de papel y unos bocados, y el mundo que empieza a ondular
    set_ = np.zeros(int(SR * 1.8))
    tb = _t(0.35)
    _poner(set_, _filtro(rs.standard_normal(len(tb)), 1200, 5000) * (0.5 + 0.5 * np.abs(np.sin(PI2 * 9 * tb))) * np.sin(np.pi * tb / 0.35), 0.0, 0.5)
    for k in range(3):
        _poner(set_, _filtro(rs.standard_normal(int(SR * 0.06)), 250, 1200) * _decae(0.06, 0.02), 0.45 + 0.22 * k, 0.7)
    to = _t(0.8)
    _poner(set_, _seno(520, 0.8) * (1 + 0.0 * to) * np.sin(PI2 * 3 * to) ** 2 * np.sin(np.pi * to / 0.8) * 0.3, 1.0)
    S["tomar_setas"] = _norm(set_, 0.45)
    rk = np.random.default_rng(5103)                             # keta: un tapón que salta y un vacío hueco que se aleja
    ket = np.zeros(int(SR * 1.6))
    _poner(ket, (_seno(2400, 0.03) + 0.5 * _seno(3700, 0.03)) * _decae(0.03, 0.006, 0.0003), 0.0, 0.6)
    _poner(ket, _filtro(rk.standard_normal(int(SR * 0.25)), 2200, 7000) * np.linspace(1, 0.2, int(SR * 0.25)), 0.12, 0.45)
    th = _t(1.1)
    _poner(ket, _filtro(_barrido(300, 110, 1.1), hi=700) * np.sin(np.pi * th / 1.1) * 0.6 + _filtro(rk.standard_normal(len(th)), 150, 600) * np.sin(np.pi * th / 1.1) * 0.25, 0.4)
    S["tomar_keta"] = _norm(ket, 0.45)
    rc = np.random.default_rng(5104)                             # caballo: una calma grave que envuelve y un pulso que se va frenando
    cab = np.zeros(int(SR * 2.2))
    tw = _t(1.8)
    _poner(cab, (_seno(110, 1.8) + 0.5 * _seno(165, 1.8) + 0.25 * _seno(220, 1.8)) * np.sin(np.pi * tw / 1.8) ** 2 * 0.45, 0.0)
    _poner(cab, _filtro(rc.standard_normal(len(tw)), 80, 400) * np.sin(np.pi * tw / 1.8) ** 2 * 0.2, 0.0)
    for k, t0 in enumerate((0.3, 0.95, 1.7)):
        _poner(cab, _seno(62, 0.16) * _decae(0.16, 0.05), t0, 0.8 - 0.15 * k)
    S["tomar_caballo"] = _norm(cab, 0.5)
    S["bajon"] = _norm(_filtro(_barrido(330, 90, 1.6, "sierra"), hi=900) * np.sin(np.pi * _t(1.6) / 1.6), 0.5)
    tem = _seno(140, 1.2) * (0.5 + 0.5 * np.sign(np.sin(PI2 * 11 * _t(1.2)))) * np.sin(np.pi * _t(1.2) / 1.2)
    S["abstinencia"] = _norm(tem + 0.3 * _filtro(ruido(1.2), 200, 900), 0.5)
    sob = np.zeros(int(SR * 3.2))
    for k, t0 in enumerate((0.0, 0.5, 1.15, 1.95)):
        _poner(sob, _seno(58, 0.18) * _decae(0.18, 0.06), t0, 1.0 - 0.15 * k)
    _poner(sob, _bordes(_seno(1000, 1.0), 20), 2.2, 0.35)                                                         # pitido continuo de monitor
    S["sobredosis"] = _norm(sob, 0.7)
    trato = np.zeros(int(SR * 0.9))
    for k in range(5):
        _poner(trato, _filtro(ruido(0.05), 1500, 6000) * _decae(0.05, 0.015), k * 0.09, 0.7)                      # contar billetes
    _poner(trato, _filtro(ruido(0.12), 400, 2000) * _decae(0.12, 0.04), 0.55, 0.8)                                # el paquete cambia de manos
    S["trato"] = _norm(trato, 0.5)
    S["rechazo"] = _norm(vocal(170, 120, 0.22, (500, 1300), 0.12), 0.4)
    plc = np.zeros(int(SR * 1.1))
    _poner(plc, _bordes(_filtro(ruido(0.25), 700, 2600, 6), 8), 0.0)                                             # emisora
    _poner(plc, _bordes(_seno(1700, 0.08), 4), 0.3, 0.6)
    _poner(plc, S["esposas"].astype(np.float64), 0.45, 0.7)
    S["paisano"] = _norm(plc, 0.5)
    S["precio_ganga"] = _norm(_sec([1319, 1047, 784], 0.07, 0.3, 0.12, (1, 0.3)), 0.4)
    S["precio_escasez"] = _norm(_sec([784, 1047, 1319], 0.07, 0.3, 0.12, (1, 0.3)), 0.4)
    S["perro_olfatea"] = _norm(np.concatenate([_filtro(ruido(0.09), 1500, 6000) * np.sin(np.pi * _t(0.09) / 0.09) for _ in range(4)]), 0.4)
    S["bolsa"] = _norm(_sec([988, 988, 1319], 0.08, 0.25, 0.08, (1, 0.5)), 0.4)
    S["territorio"] = _norm(_sec([196, 247, 294, 392, 494, 587], 0.11, 0.9, 0.5, (1, 0.8, 0.6, 0.4)), 0.65)
    S["cita"] = _norm(_sec([587, 740, 880, 740, 1175], 0.14, 0.6, 0.3, (1, 0.4, 0.2)), 0.45)
    S["regalo"] = _norm(_filtro(ruido(0.3), 2500, 9000) * np.sin(np.pi * _t(0.3) / 0.3) * 0.5, 0.35)

    # ------------------------------------------- puertas, horas del día y vida honrada
    pt = np.zeros(int(SR * 1.1))
    _poner(pt, _filtro(ruido(0.25), 150, 1200) * np.sin(np.pi * _t(0.25) / 0.25), 0.0, 0.7)            # la puerta se abre
    _poner(pt, _nota(1976, 0.5, 0.2, (1, 0.4)), 0.2, 0.8)                                              # campanilla
    _poner(pt, _nota(2349, 0.5, 0.2, (1, 0.4)), 0.33, 0.6)
    S["puerta_entrar"] = _norm(pt, 0.5)
    ps = np.zeros(int(SR * 0.7))
    _poner(ps, _nota(2349, 0.3, 0.1, (1, 0.4)), 0.0, 0.5)
    _poner(ps, _seno(105, 0.2) * _decae(0.2, 0.05) + 0.6 * _filtro(ruido(0.2), 300, 2000) * _decae(0.2, 0.03), 0.3)   # se cierra
    S["puerta_salir"] = _norm(ps, 0.5)
    cam2 = np.zeros(int(SR * 4.2))
    for k in range(3):
        _poner(cam2, sum(a * _seno(f, 2.2) * _decae(2.2, tau) for f, a, tau in ((262, 1, 0.9), (525, 0.6, 0.6), (790, 0.4, 0.4), (1050, 0.25, 0.25))), k * 1.0)
    S["campanadas"] = _norm(cam2, 0.45)
    ga = np.concatenate([vocal(600, 900, 0.18, (1100, 2200), 0.3), vocal(900, 950, 0.12, (1200, 2400), 0.3), vocal(950, 1100, 0.3, (1300, 2600), 0.4), vocal(1100, 500, 0.5, (1100, 2200), 0.3)])
    S["gallo"] = _norm(ga, 0.4)
    bu = np.zeros(int(SR * 1.6))
    for t0, d_ in ((0.0, 0.25), (0.4, 0.2), (0.7, 0.5)):
        _poner(bu, _seno(330, d_) * np.sin(np.pi * _t(d_) / d_) * (1 + 0.3 * _seno(6, d_)), t0)
    S["buho"] = _norm(bu, 0.35)
    S["agacharse"] = _norm(_filtro(ruido(0.25), 300, 2500) * np.linspace(1, 0.1, int(SR * 0.25)), 0.3)
    S["levantarse"] = _norm(_filtro(ruido(0.25), 300, 2500) * np.linspace(0.1, 1, int(SR * 0.25)), 0.3)
    hd = np.zeros(int(SR * 2.6))
    for k in range(3):
        _poner(hd, _bordes(_seno(1000, 0.09), 4), 0.2 + k * 0.8, 0.8)
    _poner(hd, _filtro(ruido(0.8), 300, 1500) * np.sin(np.pi * _t(0.8) / 0.8) ** 2 * 0.4, 1.4)        # una respiración
    S["hospital_despertar"] = _norm(hd, 0.45)
    ce = (sum(_seno(f, 0.9) for f in (160, 370, 910, 1730)) + 1.5 * _filtro(ruido(0.9), 150, 2500)) * _decae(0.9, 0.16, 0.001)
    S["celda"] = _norm(np.tanh(ce), 0.7)
    S["ascenso"] = _norm(_sec([392, 523, 659, 784, 1047], 0.12, 0.8, 0.45, (1, 0.7, 0.4, 0.2)), 0.6)
    S["diploma"] = _norm(_sec([523, 659, 784, 659, 784, 1047], 0.13, 0.6, 0.3, (1, 0.4, 0.2)), 0.5)
    don = np.zeros(int(SR * 0.9))
    for k in range(4):
        _poner(don, _nota(float(rng.uniform(2800, 4200)), 0.2, 0.05, (1, 0.5)), 0.05 + k * 0.13 + float(rng.uniform(0, 0.03)), 0.8)   # monedas
    S["donativo"] = _norm(don, 0.45)
    S["prestigio"] = _norm(_sec([659, 784, 988], 0.11, 0.5, 0.25, (1, 0.5, 0.25)), 0.45)
    S["jornada"] = _norm(np.concatenate([_filtro(_cuadrada(520, 0.5), hi=2500) * _decae(0.5, 0.6, 0.02), np.zeros(int(SR * 0.15)), S["pasan_horas"].astype(np.float64)]), 0.45)   # sirena de fábrica y pasan las horas
    of = np.zeros(int(SR * 3.0))
    for t0, g in zip(np.sort(rng.uniform(0, 2.2, 10)), rng.uniform(0.4, 1, 10)):
        _poner(of, _filtro(ruido(0.03), 1500, 5000) * _decae(0.03, 0.006), float(t0), float(g))        # teclado
    _poner(of, _bordes(_seno(880, 0.12), 5) + _bordes(_seno(1100, 0.12), 5), 2.5, 0.5)                 # turno siguiente
    S["lugar_empleo"] = _norm(of, 0.4)
    ac = np.zeros(int(SR * 3.5))
    _poner(ac, sum(a * _seno(f, 1.2) * _decae(1.2, 0.4) for f, a in ((1568, 1), (3140, 0.4))), 0.1)    # timbre de clase
    _poner(ac, _filtro(ruido(1.2), 300, 1400) * (0.4 + np.abs(_filtro(ruido(1.2), hi=6)) * 6) * 0.5, 1.6)   # murmullo
    S["lugar_academia"] = _norm(ac, 0.4)
    ong = np.zeros(int(SR * 3.0))
    for k in range(4):
        _poner(ong, _nota(float(rng.uniform(1500, 2600)), 0.25, 0.06, (1, 0.5)), 0.2 + k * 0.45, 0.7)   # platos y cubiertos
    _poner(ong, _filtro(ruido(1.5), 300, 1200) * 0.25, 1.2)
    S["lugar_ong"] = _norm(ong, 0.4)
    hp = np.zeros(int(SR * 3.0))
    _poner(hp, _filtro(ruido(1.6), 80, 700) * (0.5 + 0.5 * np.sign(np.sin(PI2 * 11 * _t(1.6)))) * np.sin(np.pi * _t(1.6) / 1.6) ** 2, 0.2)
    _poner(hp, _bordes(_seno(1100, 0.12), 6), 2.2, 0.5)
    S["lugar_helipuerto"] = _norm(hp, 0.45)
    pris = np.zeros(int(SR * 4.0))
    _poner(pris, (sum(_seno(f, 0.6) for f in (240, 610, 1390)) + _filtro(ruido(0.6), 300, 2500)) * _decae(0.6, 0.12), 0.3)      # reja
    _poner(pris, S["sirena_lejana"].astype(np.float64)[: int(SR * 1.2)], 2.2, 1.5)
    S["lugar_prision"] = _norm(pris, 0.45)
    mina = np.zeros(int(SR * 3.0))
    for t0 in (0.2, 0.9, 1.6):
        _poner(mina, (sum(_seno(f, 0.25) for f in (830, 1670, 2900)) + _filtro(ruido(0.25), 1000, 5000)) * _decae(0.25, 0.04), t0)   # pico
    _poner(mina, _filtro(ruido(0.8), 60, 500) * _decae(0.8, 0.3), 2.1, 0.8)                                                           # derrumbe
    S["lugar_mina"] = _norm(mina, 0.45)
    rio = _filtro(ruido(4.0), 500, 5000) * (0.7 + 0.3 * np.abs(_filtro(ruido(4.0), hi=10)) * 5)
    S["lugar_rio"] = _norm(_bucle(rio, 200), 0.4)
    mont = 0.5 * _filtro(ruido(10.0), 100, 900) * (0.4 + 0.6 * (0.5 - 0.5 * np.cos(PI2 * _t(10.0) / 5.0)))
    for _ in range(3):
        _poner(mont, pajaro(), rng.uniform(0, 9.0), 0.25)
    S["amb_montana"] = _norm(_bucle(mont, 300), 0.4)
    # ----------------------------------------------- tren, tranvía, avioneta y agua (versión 1.6.2)
    tt = _t(2.0)
    tren = _filtro(ruido(2.0), 30, 420) * (0.75 + 0.25 * np.sin(PI2 * 0.5 * tt))             # el rodar grave del vagón
    for t0 in (0.0, 0.16, 1.0, 1.16):                                                        # el traqueteo doble de las juntas del raíl
        _poner(tren, _filtro(ruido(0.07), 300, 2600) * _decae(0.07, 0.018), t0, 3.2)
    S["tren"] = _norm(tren, 0.5)
    ts = _t(1.6)
    silbato = sum(np.sin(PI2 * f * ts * (1.0 - 0.012 * np.exp(-ts * 5))) for f in (370.0, 466.0, 554.0)) + 0.25 * _filtro(ruido(1.6), 800, 5000)
    S["tren_silbato"] = _norm(silbato * np.minimum(1.0, ts / 0.06) * np.minimum(1.0, (1.6 - ts) / 0.35), 0.45)
    tv = _t(2.0)
    tranvia = 0.5 * np.sin(PI2 * 110 * tv) * (1 + 0.3 * np.sin(PI2 * 220 * tv)) + 0.8 * _filtro(ruido(2.0), 120, 1500) * (0.8 + 0.2 * np.sin(PI2 * 1.0 * tv))
    for t0 in (0.5, 1.5):
        _poner(tranvia, _filtro(ruido(0.05), 500, 3500) * _decae(0.05, 0.012), t0, 2.0)
    S["tranvia"] = _norm(tranvia, 0.45)
    camp = np.zeros(int(SR * 0.9))
    for t0 in (0.0, 0.32):
        _poner(camp, sum(np.sin(PI2 * f * _t(0.5)) * a for f, a in ((1568.0, 1.0), (2093.0, 0.5), (3136.0, 0.25))) * _decae(0.5, 0.16), t0)
    S["tranvia_campana"] = _norm(camp, 0.45)
    ta = _t(1.0)
    helice = np.tanh(2.2 * sum(np.sin(PI2 * 92 * k * ta + rng.uniform(0, PI2)) / k for k in range(1, 10))) * (0.75 + 0.25 * np.sin(PI2 * 46 * ta))
    S["motor_avioneta"] = _norm(helice + 0.35 * _filtro(ruido(1.0), 400, 3000), 0.55)
    tb = _t(3.0)
    fondo_agua = _filtro(ruido(3.0), 20, 260) * (0.7 + 0.3 * np.sin(PI2 * (1 / 3.0) * tb))    # el rumor sordo de estar bajo el agua
    for t0 in rng.uniform(0.1, 2.7, 9):                                                      # burbujas que suben
        d_ = float(rng.uniform(0.05, 0.12))
        _poner(fondo_agua, _barrido(float(rng.uniform(350, 700)), float(rng.uniform(900, 1600)), d_) * _decae(d_, d_ / 3), float(t0), 0.5)
    S["bajo_agua"] = _norm(fondo_agua, 0.5)
    braz = _filtro(ruido(0.45), 250, 5000) * np.sin(np.pi * _t(0.45) / 0.45) ** 2 + 0.5 * _filtro(ruido(0.45), 80, 500) * _decae(0.45, 0.12)
    S["brazada"] = _norm(braz, 0.45)
    # ----------------------------------------------- paradas, estaciones y aeropuerto (versión 1.6.2)
    par = np.zeros(int(SR * 2.4))                                # parada de tranvía: dos toques de campana y silencio
    for t0 in (0.0, 0.28):
        _poner(par, sum(np.sin(PI2 * f * _t(0.45)) * a for f, a in ((1319.0, 1.0), (1976.0, 0.4))) * _decae(0.45, 0.14), t0)
    S["lugar_tranvia"] = _norm(par, 0.35)
    est = np.zeros(int(SR * 2.4))                                # estación de tren: cuatro resoplidos de locomotora
    for k in range(4):
        _poner(est, _filtro(ruido(0.22), 150, 1800) * _decae(0.22, 0.07, 0.02), 0.1 + 0.3 * k, 1.0 - 0.12 * k)
    S["lugar_tren"] = _norm(est, 0.35)
    aer = np.zeros(int(SR * 3.0))                                # aeropuerto: el aviso de megafonía, tres notas que bajan
    for k, f in enumerate((880.0, 698.5, 587.3)):
        _poner(aer, (np.sin(PI2 * f * _t(0.6)) + 0.3 * np.sin(PI2 * 2 * f * _t(0.6))) * _decae(0.6, 0.25), 0.1 + 0.42 * k)
    S["lugar_aeropuerto"] = _norm(aer, 0.35)
    tc = _t(3.0)
    cabina = _filtro(ruido(3.0), 60, 900) * (0.85 + 0.15 * np.sin(PI2 * (1 / 3.0) * tc)) + 0.25 * np.sin(PI2 * 120 * tc) + 0.15 * np.sin(PI2 * 240 * tc)
    S["avion"] = _norm(cabina, 0.5)
    td = _t(4.0)
    subida = td / 4.0
    desp = _filtro(ruido(4.0), 80, 3500) * (0.25 + 0.75 * subida) + 0.5 * np.sin(PI2 * np.cumsum(90 + 260 * subida) / SR) * subida
    S["avion_despegue"] = _norm(desp * np.minimum(1.0, td / 0.3) * np.minimum(1.0, (4.0 - td) / 0.5), 0.55)
    for pie, f0 in ((0, 2300.0), (1, 2050.0)):                   # pisar las vías: el raíl suena a metal, y debajo cruje la grava
        tp = _t(0.2)
        rail = (np.sin(PI2 * f0 * tp) + 0.5 * np.sin(PI2 * f0 * 1.52 * tp)) * _decae(0.2, 0.035, 0.001)
        S[f"paso_via{pie}"] = _norm(rail + 0.8 * _filtro(ruido(0.2), 900, 5000) * _decae(0.2, 0.05), 0.4)
    # ----------------------------------------------- armas nuevas (versión 1.7.1): cada una, su sonido
    S["disparo_rafaga"] = disparo(450, 5600, 0.16, 0.024, 0.45)               # pistola de ráfagas: seco y muy corto, para que se repita deprisa
    caza = np.zeros(int(SR * 1.1))                                            # escopeta de corredera: un estampido grave y, detrás, la corredera: atrás y adelante
    _poner(caza, disparo(90, 2400, 0.6, 0.13, 1.4), 0.0)
    _poner(caza, _filtro(ruido(0.09), 700, 3800) * _decae(0.09, 0.03), 0.66, 0.4)
    _poner(caza, _filtro(ruido(0.08), 1000, 5200) * _decae(0.08, 0.022), 0.86, 0.45)
    S["disparo_corredera"] = _norm(caza, 0.95)
    pal = np.zeros(int(SR * 1.0))                                             # rifle de palanca: el disparo y, detrás, la palanca: dos chasquidos de metal
    _poner(pal, disparo(220, 5200, 0.5, 0.085, 0.9), 0.0)
    _poner(pal, _filtro(ruido(0.05), 1800, 7000) * _decae(0.05, 0.012), 0.55, 0.35)
    _poner(pal, _filtro(ruido(0.06), 1200, 5000) * _decae(0.06, 0.015), 0.72, 0.4)
    S["disparo_palanca"] = _norm(pal, 0.95)
    S["disparo_semiautomatico"] = disparo(280, 6800, 0.42, 0.06, 0.75)        # fusil semiautomático: entre la carabina y el fusil de asalto
    ha = np.zeros(int(SR * 0.42))                                             # hacha: el silbido del arco y el golpe sordo del filo
    _poner(ha, _filtro(ruido(0.16), 500, 2600) * np.sin(np.pi * _t(0.16) / 0.16) ** 2, 0.0, 0.5)
    _poner(ha, _filtro(ruido(0.2), 50, 650) * _decae(0.2, 0.05) + _seno(70, 0.2) * _decae(0.2, 0.06), 0.15)
    _poner(ha, _filtro(ruido(0.05), 2500, 8000) * _decae(0.05, 0.01), 0.15, 0.4)
    S["hacha"] = _norm(ha, 0.8)
    lg = np.zeros(int(SR * 0.6))                                              # lanzagranadas: un «pum» hueco, de tubo, y el siseo de la granada al salir
    _poner(lg, (_barrido(280, 80, 0.22) + 0.6 * _filtro(ruido(0.22), 150, 1500)) * _decae(0.22, 0.05, 0.002), 0.0)
    _poner(lg, _filtro(ruido(0.4), 1500, 6000) * _decae(0.4, 0.12, 0.03), 0.08, 0.25)
    S["lanzagranadas"] = _norm(np.tanh(lg * 2.0), 0.9)
    # ----------------------------------------------- la calle (versión 1.7.1): voces de hombre y de mujer, botín y helicóptero
    S["grito_hombre"] = _norm(np.concatenate([vocal(210, 330, 0.18, (700, 1300), 0.4), vocal(330, 170, 0.45, (700, 1300), 0.28)]), 0.55)      # un grito grave, de susto
    S["grito_mujer"] = _norm(np.concatenate([vocal(520, 900, 0.22, (1000, 2300), 0.4), vocal(900, 560, 0.5, (1000, 2300), 0.3)]), 0.55)      # el mismo susto, agudo
    S["dolor_mujer"] = _norm(vocal(330, 230, 0.3, (950, 1900), 0.15), 0.6)
    # el pánico en la calle (versión 1.7.3): varios gritos de hombres y mujeres a destiempo, sobre un tropel de pasos y voces
    pa = np.zeros(int(SR * 2.2))
    _poner(pa, _filtro(ruido(2.2), 250, 2200) * (0.25 + 0.2 * np.abs(_seno(5.5, 2.2))) * np.minimum(1.0, _t(2.2) / 0.2) * _decae(2.2, 1.6, 0.05), 0.0, 0.5)
    for t0, f0, f1, f2, form, g in ((0.0, 520, 950, 600, (1000, 2300), 0.9), (0.18, 230, 340, 180, (700, 1300), 0.8),
                                    (0.45, 640, 1050, 700, (1100, 2500), 0.7), (0.7, 280, 380, 200, (750, 1400), 0.6),
                                    (1.0, 580, 900, 520, (1000, 2300), 0.5), (1.3, 250, 320, 190, (700, 1300), 0.4)):
        _poner(pa, np.concatenate([vocal(f0, f1, 0.18, form, 0.4), vocal(f1, f2, 0.4, form, 0.28)]), t0, g)
    S["panico"] = _norm(pa, 0.6)                                                               # la queja de una mujer al recibir un golpe
    rm = np.zeros(int(SR * 0.5))                                 # recoger munición: el cargador que entra y el cerrojo, dos golpes de metal
    _poner(rm, _filtro(ruido(0.07), 900, 4500) * _decae(0.07, 0.02), 0.0, 0.8)
    _poner(rm, (_seno(1900, 0.05) + _filtro(ruido(0.05), 2500, 8000)) * _decae(0.05, 0.012), 0.16)
    _poner(rm, _filtro(ruido(0.09), 500, 3000) * _decae(0.09, 0.025), 0.3, 0.9)
    S["recoger_municion"] = _norm(rm, 0.5)
    tp = _t(2.0)                                                 # helicóptero de la policía: más grande que el civil; palas lentas y graves, y la turbina silbando encima
    pala = (0.5 + 0.5 * np.sign(np.sin(PI2 * 9 * tp))) * np.exp(-((tp * 9) % 1.0) * 3.2)
    helip = _filtro(ruido(2.0), 40, 600) * pala * 3.0 + 0.35 * sum(np.sin(PI2 * 117 * k * tp + rng.uniform(0, PI2)) / k for k in range(1, 6)) \
        + 0.12 * _filtro(ruido(2.0), 2600, 5200)
    S["helicoptero_policia"] = _norm(np.tanh(helip), 0.6)
    mg = np.zeros(int(SR * 1.1))                                 # megáfono: el acople al abrirse y dos sílabas de voz metálica, sin palabras: lo que dice lo dice el lector
    _poner(mg, _barrido(2400, 3100, 0.16) * _decae(0.16, 0.07, 0.02), 0.0, 0.5)
    for t0, f0, f1 in ((0.24, 190, 150), (0.62, 170, 120)):
        _poner(mg, _filtro(np.tanh(3.0 * vocal(f0, f1, 0.32, (800, 1700), 0.2)), 500, 2800), t0)
    S["megafono"] = _norm(mg, 0.55)
    # ----------------------------------------------- en casa y de servicio (versión 1.7.1): el timbre y la emisora de la policía
    tb = np.zeros(int(SR * 1.3))                                 # timbre de casa: «din, don», dos notas con su cola
    for t0, f in ((0.0, 659.3), (0.42, 523.3)):
        tt = _t(0.85)
        _poner(tb, (np.sin(PI2 * f * tt) + 0.35 * np.sin(PI2 * 2 * f * tt) + 0.12 * np.sin(PI2 * 3.01 * f * tt)) * _decae(0.85, 0.28), t0)
    S["timbre"] = _norm(tb, 0.5)
    em = np.zeros(int(SR * 0.75))                                # emisora de la policía: el chasquido al abrirse el canal, dos pitidos y el soplido de fondo
    _poner(em, _filtro(ruido(0.09), 400, 3200) * _decae(0.09, 0.03), 0.0, 0.9)
    _poner(em, _seno(1250, 0.09) * np.sin(np.pi * _t(0.09) / 0.09), 0.14, 0.7)
    _poner(em, _seno(930, 0.11) * np.sin(np.pi * _t(0.11) / 0.11), 0.27, 0.7)
    _poner(em, _filtro(ruido(0.3), 600, 2600) * _decae(0.3, 0.12, 0.02), 0.4, 0.3)
    S["emisora"] = _norm(em, 0.45)
    # ----------------------------------------------- la compra y la cocina (versión 1.7.1): la cesta, la nevera, picar, freír, hervir y el plato en la mesa
    ce = np.zeros(int(SR * 0.4))                                 # un producto que cae en la cesta: el golpe sordo y el alambre que tiembla
    _poner(ce, _filtro(ruido(0.09), 120, 900) * _decae(0.09, 0.03), 0.0)
    for t0, f0 in ((0.03, 2300), (0.07, 3100), (0.12, 2700)):
        _poner(ce, _seno(f0, 0.14) * _decae(0.14, 0.035), t0, 0.22)
    S["cesta"] = _norm(ce, 0.45)
    nv = np.zeros(int(SR * 1.0))                                 # la nevera: la goma de la puerta que se despega, y el zumbido del motor mientras está abierta
    _poner(nv, _filtro(ruido(0.07), 200, 1800) * _decae(0.07, 0.02), 0.0, 0.9)
    _poner(nv, _filtro(ruido(0.12), 60, 400) * _decae(0.12, 0.05), 0.05, 0.7)
    tn = _t(0.8)
    _poner(nv, (np.sin(PI2 * 100 * tn) + 0.5 * np.sin(PI2 * 200 * tn) + 0.2 * np.sin(PI2 * 300 * tn)) * np.minimum(1.0, tn / 0.1) * np.minimum(1.0, (0.8 - tn) / 0.3), 0.15, 0.35)
    S["nevera"] = _norm(nv, 0.45)
    ct = np.zeros(int(SR * 1.5))                                 # picar en la tabla: seis golpes de cuchillo, cada vez más seguidos
    for k, t0 in enumerate((0.0, 0.3, 0.56, 0.78, 0.97, 1.14)):
        _poner(ct, _filtro(ruido(0.05), 900, 6000) * _decae(0.05, 0.008), t0, 0.7)             # el filo
        _poner(ct, _seno(190 + 12 * (k % 2), 0.12) * _decae(0.12, 0.03), t0 + 0.004)           # la madera
    S["cocina_cortar"] = _norm(ct, 0.5)
    fr = _filtro(ruido(2.4), 2500, 9000) * 0.5                   # freír: el aceite chisporroteando, con sus saltos
    tf = _t(2.4)
    fr = fr * (0.55 + 0.45 * np.abs(_filtro(ruido(2.4), hi=14))) * np.minimum(1.0, tf / 0.15) * np.minimum(1.0, (2.4 - tf) / 0.5)
    for _ in range(26):
        _poner(fr, _filtro(ruido(0.012), 3000, 10000) * _decae(0.012, 0.003), float(rng.uniform(0.1, 2.1)), float(rng.uniform(0.6, 1.6)))
    S["cocina_freir"] = _norm(fr, 0.45)
    hv = np.zeros(int(SR * 2.4))                                 # hervir: la olla borboteando, burbujas graves que suben y revientan
    for _ in range(34):
        f0 = float(rng.uniform(140, 420))
        d = float(rng.uniform(0.05, 0.11))
        _poner(hv, _barrido(f0, f0 * 1.9, d) * np.sin(np.pi * _t(d) / d), float(rng.uniform(0.0, 2.2)), float(rng.uniform(0.5, 1.0)))
    th = _t(2.4)
    hv = (hv + 0.12 * _filtro(ruido(2.4), 500, 3000)) * np.minimum(1.0, th / 0.2) * np.minimum(1.0, (2.4 - th) / 0.5)
    S["cocina_hervir"] = _norm(hv, 0.45)
    pl = np.zeros(int(SR * 0.9))                                 # el plato en la mesa: la loza que se posa y el tintineo de los cubiertos
    _poner(pl, _filtro(ruido(0.05), 150, 1200) * _decae(0.05, 0.015), 0.0, 0.8)
    for f0, a in ((1650, 1.0), (2480, 0.5), (3900, 0.25)):
        _poner(pl, _seno(f0, 0.5) * _decae(0.5, 0.11), 0.01, 0.35 * a)
    for t0, f0 in ((0.34, 4200), (0.43, 5100)):
        _poner(pl, (_seno(f0, 0.3) + 0.4 * _seno(f0 * 1.51, 0.3)) * _decae(0.3, 0.07), t0, 0.3)
    S["plato_servido"] = _norm(pl, 0.5)
    # ----------------------------------------------- canales de rol de los servidores (versión 1.7.1): cada canal, su aviso
    S["chat_personaje"] = _norm(_sec([392, 523], 0.11, 0.42, 0.2, (1, 0.5, 0.25)), 0.45)        # en personaje: dos notas graves y cálidas, como una voz cercana
    fp = np.zeros(int(SR * 0.3))                                 # fuera de personaje: dos toques secos de madera, como abrir y cerrar un paréntesis
    for t0, f0 in ((0.0, 880), (0.13, 880)):
        _poner(fp, _seno(f0, 0.07) * _decae(0.07, 0.016), t0)
        _poner(fp, _filtro(ruido(0.02), 1500, 5000) * _decae(0.02, 0.006), t0, 0.35)
    S["chat_fuera"] = _norm(fp, 0.42)
    ac = np.zeros(int(SR * 0.45))                                # una acción: el roce de un movimiento y una nota que lo remata
    ta = _t(0.22)
    _poner(ac, _filtro(ruido(0.22), 500, 3500) * np.sin(np.pi * ta / 0.22) ** 2, 0.0, 0.6)
    _poner(ac, (_seno(659, 0.22) + 0.3 * _seno(1318, 0.22)) * _decae(0.22, 0.07), 0.18)
    S["chat_accion"] = _norm(ac, 0.45)
    # ----------------------------------------------- la espera a que vuelva un servidor: dos notas lentas y flojas, como una llamada que da tono
    S["espera_servidor"] = _norm(_sec([330, 247], 0.42, 0.8, 0.38, (1, 0.3, 0.1)), 0.3)
    # ----------------------------------------------- la reconquista de barrios (versión 1.7.1): la amenaza, el barrio perdido y el barrio defendido
    am = np.zeros(int(SR * 1.15))                                # amenaza: tres golpes de tambor grave, cada vez más seguidos, y dos notas tensas, casi juntas
    for t0 in (0.0, 0.3, 0.52):
        _poner(am, _barrido(120, 62, 0.22) * _decae(0.22, 0.07), t0)
        _poner(am, _filtro(ruido(0.04), 300, 1800) * _decae(0.04, 0.012), t0, 0.35)
    _poner(am, (_nota(311.1, 0.45, 0.2, (1, 0.5, 0.3)) + _nota(329.6, 0.45, 0.2, (1, 0.5, 0.3))) * 0.5, 0.68, 0.7)
    S["amenaza_barrio"] = _norm(am, 0.5)
    bp = np.zeros(int(SR * 1.6))                                 # barrio perdido: una campana grave y cuatro notas que bajan, cada una más apagada, y la persiana que cae
    _poner(bp, (_seno(98, 1.2) + 0.5 * _seno(196.5, 1.2) + 0.3 * _seno(247, 1.2)) * _decae(1.2, 0.45), 0.0, 0.8)
    for k, f0 in enumerate((392.0, 349.2, 311.1, 261.6)):
        _poner(bp, _nota(f0, 0.5, 0.2, (1, 0.35, 0.15)), 0.12 + 0.24 * k, 0.75 - 0.12 * k)
    _poner(bp, _filtro(ruido(0.3), 200, 2400) * _decae(0.3, 0.1, 0.02), 1.15, 0.5)
    S["barrio_perdido"] = _norm(bp, 0.5)
    bd = np.zeros(int(SR * 1.25))                                # barrio defendido: redoble corto y tres notas que suben, la última sostenida con su quinta
    for k in range(5):
        _poner(bd, _filtro(ruido(0.035), 400, 3000) * _decae(0.035, 0.01), 0.045 * k, 0.4 + 0.1 * k)
    for k, f0 in enumerate((392.0, 493.9, 587.3)):
        _poner(bd, _nota(f0, 0.3, 0.14, (1, 0.5, 0.25)), 0.26 + 0.14 * k, 0.8)
    _poner(bd, _nota(784.0, 0.6, 0.28, (1, 0.5, 0.25)) + 0.6 * _nota(587.3, 0.6, 0.28, (1, 0.4, 0.2)), 0.66)
    S["barrio_defendido"] = _norm(bd, 0.5)
    # ----------------------------------------------- la vida honrada y sus consecuencias (versión 1.7.1): despido, inspección, factura y título
    de = np.zeros(int(SR * 1.2))                                 # despido: un portazo seco y tres notas que bajan, la última más larga
    _poner(de, _barrido(160, 55, 0.16) * _decae(0.16, 0.045), 0.0)
    _poner(de, _filtro(ruido(0.09), 150, 2200) * _decae(0.09, 0.02), 0.0, 0.7)
    for k, f0 in enumerate((440.0, 370.0, 277.2)):
        _poner(de, _nota(f0, 0.5 if k == 2 else 0.24, 0.22 if k == 2 else 0.1, (1, 0.3, 0.12)), 0.26 + 0.2 * k, 0.75)
    S["despido"] = _norm(de, 0.5)
    ins = np.zeros(int(SR * 1.15))                               # inspección: tres golpes de nudillos en la puerta, un roce de papeles y el sello
    for t0 in (0.0, 0.16, 0.32):
        _poner(ins, _barrido(420, 260, 0.05) * _decae(0.05, 0.014), t0, 0.9)
        _poner(ins, _filtro(ruido(0.03), 800, 3000) * _decae(0.03, 0.008), t0, 0.3)
    tp = _t(0.28)
    _poner(ins, _filtro(ruido(0.28), 2500, 7000) * np.sin(np.pi * tp / 0.28) ** 2, 0.5, 0.35)
    _poner(ins, _barrido(140, 70, 0.14) * _decae(0.14, 0.04), 0.86)
    _poner(ins, _filtro(ruido(0.05), 300, 1500) * _decae(0.05, 0.015), 0.86, 0.5)
    S["inspeccion"] = _norm(ins, 0.5)
    fa = np.zeros(int(SR * 0.95))                                # factura: la impresora de tiques, seis rayas cortas, el papel que se corta y una nota grave
    for k in range(6):
        _poner(fa, _filtro(ruido(0.045), 1800, 5200) * _decae(0.045, 0.02, 0.004), 0.06 * k, 0.5)
    _poner(fa, _filtro(ruido(0.08), 3000, 8000) * _decae(0.08, 0.02), 0.42, 0.6)
    _poner(fa, _nota(196.0, 0.42, 0.18, (1, 0.45, 0.2)), 0.52, 0.8)
    S["factura"] = _norm(fa, 0.45)
    ti = np.zeros(int(SR * 1.5))                                 # título: cuatro notas de fanfarria y un acorde largo con su octava
    for k, f0 in enumerate((392.0, 392.0, 523.3, 659.3)):
        _poner(ti, _nota(f0, 0.2, 0.09, (1, 0.6, 0.35, 0.15)), (0.0, 0.14, 0.24, 0.4)[k], 0.8)
    _poner(ti, (_nota(523.3, 0.9, 0.42, (1, 0.5, 0.25)) + _nota(659.3, 0.9, 0.42, (1, 0.4, 0.2)) + _nota(784.0, 0.9, 0.42, (1, 0.4, 0.2)) + 0.5 * _nota(1046.5, 0.9, 0.35, (1, 0.2))) * 0.4, 0.58)
    S["titulo"] = _norm(ti, 0.5)
    # ----------------------------------------------- volar de verdad (versión 1.7.1): tonos de altitud y de alineación, turbulencia, alarma de cabina y aterrizaje
    S["tono_altitud"] = _norm((_seno(660, 0.13) + 0.25 * _seno(1320, 0.13)) * np.sin(np.pi * _t(0.13) / 0.13) ** 0.6, 0.4)      # una nota limpia: el juego la sube y la baja con la altitud
    ta = np.zeros(int(SR * 0.11))                                # alineación: dos chasquidos secos muy seguidos, fáciles de situar a un lado o a otro
    for t0 in (0.0, 0.055):
        _poner(ta, _seno(1250, 0.04) * _decae(0.04, 0.009), t0)
        _poner(ta, _filtro(ruido(0.012), 2500, 7000) * _decae(0.012, 0.004), t0, 0.35)
    S["tono_alineacion"] = _norm(ta, 0.4)
    tt = _t(1.3)                                                 # turbulencia: un zarandeo grave que tiembla, con golpes de aire
    tu = _filtro(ruido(1.3), 35, 240) * (0.55 + 0.45 * np.sin(2 * np.pi * 7.5 * tt)) * np.sin(np.pi * tt / 1.3) ** 0.5
    for t0 in (0.12, 0.47, 0.83):
        _poner(tu, _barrido(95, 45, 0.14) * _decae(0.14, 0.05), t0, 0.8)
        _poner(tu, _filtro(ruido(0.1), 300, 1800) * _decae(0.1, 0.03), t0, 0.25)
    S["turbulencia"] = _norm(np.tanh(1.6 * tu), 0.6)
    al = np.zeros(int(SR * 0.62))                                # alarma de cabina: cuatro pitidos apremiantes, alto y bajo
    for k in range(4):
        f0 = 980.0 if k % 2 == 0 else 740.0
        _poner(al, (_seno(f0, 0.11) + 0.35 * _seno(f0 * 2, 0.11) + 0.15 * _seno(f0 * 3, 0.11)) * np.sin(np.pi * _t(0.11) / 0.11) ** 0.4, 0.15 * k)
    S["alarma_cabina"] = _norm(al, 0.5)
    at = np.zeros(int(SR * 1.25))                                # aterrizaje: el golpe del tren en el suelo, el chirrido de las ruedas y la rodadura que se apaga
    _poner(at, _barrido(110, 48, 0.2) * _decae(0.2, 0.06), 0.0)
    _poner(at, _filtro(ruido(0.08), 200, 1500) * _decae(0.08, 0.025), 0.0, 0.6)
    tc = _t(0.3)
    _poner(at, (_barrido(1900, 1350, 0.3) * 0.5 + _filtro(ruido(0.3), 1500, 4500) * 0.6) * np.sin(np.pi * tc / 0.3) ** 1.5, 0.05, 0.45)
    tr2 = _t(0.95)
    _poner(at, _filtro(ruido(0.95), 60, 700) * np.exp(-tr2 / 0.35) * (0.8 + 0.2 * np.sin(2 * np.pi * 11 * tr2)), 0.28, 0.7)
    S["aterrizaje"] = _norm(at, 0.55)
    # ----------------------------------------------- las noches en pareja (issue 53), cada uno con su propia semilla
    rs = np.random.default_rng(5301)                             # susurro: aire filtrado en sílabas que suben y bajan, muy cerca
    ds = 1.1
    su = _filtro(rs.standard_normal(int(SR * ds)), 1400, 6500)
    ts = _t(ds)
    silabas = np.zeros(len(ts))
    for t0, largo in ((0.05, 0.16), (0.25, 0.12), (0.42, 0.2), (0.7, 0.14), (0.88, 0.16)):
        dentro = (ts >= t0) & (ts < t0 + largo)
        silabas[dentro] = np.sin(np.pi * (ts[dentro] - t0) / largo) ** 2 * rs.uniform(0.6, 1.0)
    S["susurro"] = _norm(su * silabas * (0.85 + 0.15 * np.sin(PI2 * 5.0 * ts)), 0.35)
    rpa = np.random.default_rng(5302)                            # parar: dos notas suaves que bajan y un suspiro
    pa = np.zeros(int(SR * 1.0))
    _poner(pa, _nota(659.3, 0.35, 0.16, (1, 0.3, 0.1)), 0.0, 0.7)
    _poner(pa, _nota(493.9, 0.5, 0.22, (1, 0.3, 0.1)), 0.22, 0.7)
    _poner(pa, _filtro(rpa.standard_normal(int(SR * 0.5)), 300, 2500) * np.sin(np.pi * _t(0.5) / 0.5) ** 2, 0.45, 0.25)
    S["noche_para"] = _norm(pa, 0.45)
    # ----------------------------------------------- los negocios del crimen (versión 1.8.0): guardacostas, carga de cajas, sabotaje y redada.
    # Cada uno con su propia semilla: no cambian los sonidos de antes.
    rg = np.random.default_rng(5901)                             # guardacostas: el motor grave de una patrullera y una sirena de dos tonos, en bucle
    tg = _t(2.4)
    motor = _sierra(62.5, 2.4) * 0.5 + _sierra(125.0, 2.4) * 0.25 + _filtro(rg.standard_normal(len(tg)), 40, 380) * 0.6
    motor *= 0.8 + 0.2 * np.sin(PI2 * 12.5 * tg)                 # el traqueteo del motor, con un número entero de vueltas en el bucle
    tono = np.where((tg * 2.5) % 1.0 < 0.5, 760.0, 1010.0)       # dos tonos, cinco cambios en el bucle
    sir = np.sin(PI2 * np.cumsum(tono) / SR)
    sir = _filtro(sir + 0.3 * np.sign(sir), hi=3200) * 0.35
    S["guardacostas"] = _norm(_bucle(np.tanh(1.4 * _filtro(motor, hi=1800)) + sir, 80), 0.6)
    rc = np.random.default_rng(5902)                             # carga de cajas: tres golpes de madera sobre una cubierta y un arrastre
    cj = np.zeros(int(SR * 1.3))
    for t0, g in ((0.0, 1.0), (0.34, 0.85), (0.7, 0.95)):
        _poner(cj, _barrido(150, 62, 0.16) * _decae(0.16, 0.05), t0, g)
        _poner(cj, _filtro(rc.standard_normal(int(SR * 0.09)), 220, 1600) * _decae(0.09, 0.022), t0, 0.7 * g)
        _poner(cj, _filtro(rc.standard_normal(int(SR * 0.03)), 1500, 4500) * _decae(0.03, 0.008), t0 + 0.005, 0.25 * g)
    ta = _t(0.3)
    _poner(cj, _filtro(rc.standard_normal(len(ta)), 500, 2600) * np.sin(np.pi * ta / 0.3) ** 2 * (0.6 + 0.4 * np.sin(PI2 * 23 * ta)), 0.95, 0.35)
    S["carga_cajas"] = _norm(cj, 0.55)
    rs = np.random.default_rng(5903)                             # sabotaje: dos tijeretazos en metal, el silbido del líquido de frenos y un goteo
    sb = np.zeros(int(SR * 1.35))
    for t0 in (0.0, 0.2):
        _poner(sb, _filtro(rs.standard_normal(int(SR * 0.025)), 3000, 9000) * _decae(0.025, 0.006), t0, 0.9)
        _poner(sb, _seno(2400, 0.06) * _decae(0.06, 0.015), t0, 0.35)
    th = _t(0.6)
    _poner(sb, _filtro(rs.standard_normal(len(th)), 2200, 8000) * np.exp(-th / 0.25) * np.minimum(1.0, th / 0.02), 0.36, 0.6)
    for t0 in (0.95, 1.15):
        _poner(sb, _barrido(1300, 700, 0.05) * _decae(0.05, 0.012), t0, 0.4)
    S["sabotaje"] = _norm(sb, 0.5)
    rr = np.random.default_rng(5904)                             # redada: tres golpes de ariete contra una puerta, la madera que salta y un aullido de sirena
    rd = np.zeros(int(SR * 1.9))
    for k, t0 in enumerate((0.0, 0.38, 0.76)):
        _poner(rd, _barrido(95, 38, 0.24) * _decae(0.24, 0.07), t0, 1.0)
        _poner(rd, _filtro(rr.standard_normal(int(SR * 0.14)), 120, 1300) * _decae(0.14, 0.035), t0, 0.8)
        if k == 2:
            _poner(rd, _filtro(rr.standard_normal(int(SR * 0.22)), 900, 5000) * _decae(0.22, 0.06), t0 + 0.02, 0.6)
    _poner(rd, _filtro(_barrido(600, 1350, 0.6, "cuadrada"), hi=3000) * np.sin(np.pi * _t(0.6) / 0.6) ** 0.7, 1.15, 0.3)
    S["redada"] = _norm(rd, 0.55)
    # ----------------------------------------------- persecuciones más listas (versión 1.8.0, issue 56): el control de carretera,
    # los pinchos y el mordisco del perro policía. Cada uno con su propia semilla, para no cambiar los sonidos que vienen antes.
    rc = np.random.default_rng(5602)                             # el control de carretera: motores al ralentí, un intermitente de emergencia y la emisora de fondo
    dc = 3.0
    tc_ = _t(dc)
    ral = (_sierra(31.0, dc) * 0.5 + _sierra(46.5, dc) * 0.3) * (0.8 + 0.2 * np.sin(PI2 * 5.0 * tc_))
    ral = _filtro(ral + 0.4 * _filtro(rc.standard_normal(int(SR * dc)), 60, 400), 40, 900)
    ctl = ral * 0.5
    for t0 in np.arange(0.0, dc, 0.5):                           # el aviso luminoso: un pitido doble cada medio segundo
        _poner(ctl, (_seno(980.0, 0.06) + 0.4 * _seno(1960.0, 0.06)) * np.sin(np.pi * _t(0.06) / 0.06), float(t0), 0.22)
    for t0 in (0.7, 2.1):                                        # retazos de la emisora de la patrulla
        _poner(ctl, _filtro(rc.standard_normal(int(SR * 0.35)), 700, 3000) * np.sin(np.pi * _t(0.35) / 0.35) ** 2, t0, 0.18)
    S["control_policia"] = _norm(_bucle(ctl, 120), 0.45)
    rpi = np.random.default_rng(5603)                            # la banda de pinchos: cadenas y púas de metal que se despliegan por el asfalto
    pi_ = np.zeros(int(SR * 0.9))
    for k in range(14):
        t0 = 0.05 * k + rpi.uniform(0, 0.02)
        f0 = rpi.uniform(2600, 4200)
        _poner(pi_, (_seno(f0, 0.05) + 0.5 * _seno(f0 * 1.47, 0.05)) * _decae(0.05, 0.012), t0, 0.5 * (1 - k / 18))
        _poner(pi_, _filtro(rpi.standard_normal(int(SR * 0.03)), 1800, 7000) * _decae(0.03, 0.008), t0, 0.4)
    _poner(pi_, _filtro(rpi.standard_normal(int(SR * 0.2)), 200, 1500) * _decae(0.2, 0.06), 0.72, 0.5)      # cae y queda tendida
    S["pinchos"] = _norm(pi_, 0.55)
    rmo = np.random.default_rng(5604)                            # el mordisco del perro policía: un gruñido grave y el chasquido de los dientes
    dmo = 0.7
    gr = _filtro(rmo.standard_normal(int(SR * dmo)), 90, 700) * (0.6 + 0.4 * np.sin(PI2 * 27.0 * _t(dmo))) * np.sin(np.pi * _t(dmo) / dmo) ** 0.7
    mo_ = gr * 0.8
    _poner(mo_, _filtro(rmo.standard_normal(int(SR * 0.03)), 1200, 6000) * _decae(0.03, 0.006), 0.32, 1.4)
    _poner(mo_, _barrido(220, 90, 0.12) * _decae(0.12, 0.04), 0.33, 0.6)
    S["mordisco"] = _norm(np.tanh(1.8 * mo_), 0.6)
    # ----------------------------------------------- conducir el tren y el tranvía (versión 1.8.0): locomotora, frenos, puertas, megafonía, silbato, señal y paso a nivel.
    # Cada uno con su propia semilla: no cambian los sonidos de antes.
    rl = np.random.default_rng(5401)                             # locomotora diésel: un motor grande a golpes, con su rumor; empalma solo (2 s, ciclos enteros)
    tl = _t(2.0)
    cuerpo = np.tanh(1.8 * sum(np.sin(PI2 * 38.0 * k * tl + rl.uniform(0, PI2)) / k for k in range(1, 9)))
    golpes = 0.6 + 0.4 * (0.5 + 0.5 * np.sin(PI2 * 9.5 * tl)) ** 2
    rumor = _filtro(rl.standard_normal(len(tl)), 40, 600) * (0.7 + 0.3 * np.sin(PI2 * 9.5 * tl + 1.0))
    S["motor_locomotora"] = _norm(cuerpo * golpes + 0.5 * rumor / (np.max(np.abs(rumor)) or 1.0), 0.55)
    rf = np.random.default_rng(5402)                             # frenos del tren: el chirrido de las zapatas y el soplido del aire; bucle de 1,5 s
    tf = _t(1.5)
    chirrido = np.sin(PI2 * 2400.0 * tf + 3.0 * np.sin(PI2 * 2.0 * tf)) + 0.6 * np.sin(PI2 * 3150.0 * tf + 2.0 * np.sin(PI2 * 2.0 * tf + 1.3))
    aire = _filtro(rf.standard_normal(len(tf)), 2000, 9000)
    roce = _filtro(rf.standard_normal(len(tf)), 60, 400)
    S["freno_tren"] = _norm(0.35 * chirrido * (0.7 + 0.3 * np.sin(PI2 * (2 / 1.5) * tf)) + 0.5 * aire / (np.max(np.abs(aire)) or 1.0) + 0.6 * roce / (np.max(np.abs(roce)) or 1.0), 0.45)
    rp = np.random.default_rng(5403)                             # puertas que se abren: dos notas que suben, el soplido del aire, la hoja que corre y el tope
    pa = np.zeros(int(SR * 1.4))
    _poner(pa, _nota(660.0, 0.14, 0.06, (1, 0.3)), 0.0, 0.5)
    _poner(pa, _nota(880.0, 0.2, 0.09, (1, 0.3)), 0.13, 0.5)
    _poner(pa, _filtro(rp.standard_normal(int(SR * 0.5)), 2000, 6500) * _decae(0.5, 0.18, 0.01), 0.3, 0.7)
    td = _t(0.7)
    _poner(pa, _filtro(rp.standard_normal(len(td)), 150, 900) * np.sin(np.pi * td / 0.7) ** 2, 0.4, 0.8)
    _poner(pa, _barrido(120, 60, 0.12) * _decae(0.12, 0.035), 1.1, 0.6)
    S["puertas_abrir"] = _norm(pa, 0.5)
    rc = np.random.default_rng(5404)                             # puertas que se cierran: cuatro pitidos de aviso, el aire, la hoja y un golpe firme
    pc = np.zeros(int(SR * 2.2))
    for k in range(4):
        _poner(pc, _seno(1000.0, 0.12) * np.sin(np.pi * _t(0.12) / 0.12) ** 0.5, 0.25 * k, 0.45)
    _poner(pc, _filtro(rc.standard_normal(int(SR * 0.45)), 2000, 6500) * _decae(0.45, 0.15, 0.01), 1.05, 0.6)
    td = _t(0.6)
    _poner(pc, _filtro(rc.standard_normal(len(td)), 150, 900) * np.sin(np.pi * td / 0.6) ** 2, 1.1, 0.8)
    _poner(pc, _barrido(140, 55, 0.16) * _decae(0.16, 0.04), 1.7, 1.0)
    _poner(pc, _filtro(rc.standard_normal(int(SR * 0.08)), 200, 2000) * _decae(0.08, 0.02), 1.7, 0.5)
    S["puertas_cerrar"] = _norm(pc, 0.5)
    mg = np.zeros(int(SR * 1.9))                                 # megafonía del tren: tres notas de campana que suben, antes de un aviso
    for k, f0 in enumerate((523.3, 659.3, 784.0)):
        _poner(mg, _nota(f0, 0.9, 0.38, (1, 0.5, 0.25, 0.1)), 0.33 * k, 0.8)
    S["megafonia_tren"] = _norm(mg, 0.4)
    rs = np.random.default_rng(5406)                             # silbato del jefe de estación: un toque corto y uno largo, con el trino de la bolita
    sb = np.zeros(int(SR * 1.3))
    for t0, d_ in ((0.0, 0.22), (0.38, 0.75)):
        ts_ = _t(d_)
        trino = np.sin(PI2 * 2900.0 * ts_ + 0.8 * np.sin(PI2 * 28.0 * ts_)) * (0.65 + 0.35 * np.sin(PI2 * 28.0 * ts_))
        soplo = _filtro(rs.standard_normal(len(ts_)), 2000, 7000) * 0.25
        _poner(sb, (trino + soplo) * np.minimum(1.0, ts_ / 0.02) * np.minimum(1.0, (d_ - ts_) / 0.05), t0)
    S["silbato_anden"] = _norm(sb, 0.45)
    sn = np.zeros(int(SR * 0.34))                                # aviso de señal en la cabina: dos tonos limpios; el juego lo sube o lo baja según el color
    _poner(sn, _seno(1200.0, 0.12) * np.sin(np.pi * _t(0.12) / 0.12) ** 0.5, 0.0, 0.8)
    _poner(sn, _seno(1500.0, 0.16) * np.sin(np.pi * _t(0.16) / 0.16) ** 0.5, 0.15, 0.8)
    S["aviso_senal"] = _norm(sn, 0.4)
    n_pn = int(SR * 1.2)                                         # paso a nivel: dos campanas electrónicas que se alternan; la cola se dobla al principio para que empalme
    pn = np.zeros(2 * n_pn)
    for t0, f0 in ((0.0, 880.0), (0.6, 740.0)):
        _poner(pn, _nota(f0, 1.2, 0.22, (1, 0.45, 0.2, 0.08)), t0)
    S["paso_nivel"] = _norm(pn[:n_pn] + pn[n_pn:], 0.4)
    S.update(_ocio())
    return S


def _ocio():
    """El tiempo libre (versión 1.8.0): la puntería por tono, el billar, los dardos, los bolos, el golf, el tenis, los pulsos,
    las cartas y las fichas, los caballos, la caza y el silbato de las carreras. Cada sonido con su propia semilla, para no
    cambiar ninguno de los demás."""
    S = {}

    def rui(r, d):
        return r.standard_normal(int(SR * d))
    # la puntería: una nota corta y limpia, que el juego sube y baja, y el toque doble de cuando apuntas bien
    S["punteria_tono"] = _norm((_seno(880, 0.07) + 0.15 * _seno(1760, 0.07)) * np.sin(np.pi * _t(0.07) / 0.07) ** 0.7, 0.45)
    pc = np.zeros(int(SR * 0.14))
    for t0, f0 in ((0.0, 1320.0), (0.07, 1760.0)):
        _poner(pc, (_seno(f0, 0.05) + 0.3 * _seno(f0 * 2, 0.05)) * _decae(0.05, 0.015), t0)
    S["punteria_centro"] = _norm(pc, 0.5)
    r = np.random.default_rng(5701)                              # billar: la punta del taco y el choque seco de las bolas
    bt = np.zeros(int(SR * 0.3))
    _poner(bt, _filtro(rui(r, 0.02), 1500, 6000) * _decae(0.02, 0.004), 0.0, 0.6)
    for t0, g in ((0.06, 1.0), (0.2, 0.5)):
        _poner(bt, (_seno(2600, 0.03) + 0.5 * _seno(4100, 0.03)) * _decae(0.03, 0.006), t0, g)
        _poner(bt, _filtro(rui(r, 0.015), 2000, 8000) * _decae(0.015, 0.003), t0, 0.4 * g)
    S["billar_tacada"] = _norm(bt, 0.6)
    r = np.random.default_rng(5702)                              # la bola rueda, cae en la tronera y baja por el canal
    tb = np.zeros(int(SR * 0.75))
    tt = _t(0.3)
    _poner(tb, _filtro(rui(r, 0.3), 200, 900) * (0.6 + 0.4 * np.sin(PI2 * 22 * tt)) * np.sin(np.pi * tt / 0.3), 0.0, 0.5)
    _poner(tb, _barrido(150, 90, 0.18) * _decae(0.18, 0.05), 0.3, 0.9)
    for k in range(4):
        _poner(tb, _seno(1900 - 200 * k, 0.02) * _decae(0.02, 0.005), 0.42 + 0.06 * k, 0.35 - 0.06 * k)
    S["billar_tronera"] = _norm(tb, 0.6)
    r = np.random.default_rng(5703)                              # dardos: el silbido en el aire y el golpe en el corcho
    da = np.zeros(int(SR * 0.32))
    td = _t(0.16)
    _poner(da, _filtro(rui(r, 0.16), 1800, 6000) * np.sin(np.pi * td / 0.16) ** 2, 0.0, 0.35)
    _poner(da, _barrido(380, 260, 0.08) * _decae(0.08, 0.02), 0.16, 1.0)
    _poner(da, _filtro(rui(r, 0.02), 1200, 5000) * _decae(0.02, 0.004), 0.16, 0.6)
    S["dardo"] = _norm(da, 0.6)
    r = np.random.default_rng(5704)                              # bolos: la bola que rueda por la pista de madera
    tr_ = _t(1.3)
    ro = _filtro(rui(r, 1.3), 40, 420) * np.minimum(1.0, tr_ / 0.15) * (0.7 + 0.3 * tr_ / 1.3) * (0.85 + 0.15 * np.sin(PI2 * 9 * tr_))
    S["bolos_rodar"] = _norm(_bordes(ro, 30), 0.6)
    r = np.random.default_rng(5705)                              # el estruendo de los bolos al caer
    bp = np.zeros(int(SR * 0.9))
    _poner(bp, _filtro(rui(r, 0.25), 300, 3000) * _decae(0.25, 0.07), 0.0, 0.7)
    for k in range(10):
        f0 = r.uniform(650, 1400)
        _poner(bp, (_seno(f0, 0.07) + 0.4 * _seno(f0 * 2.7, 0.07)) * _decae(0.07, 0.018), r.uniform(0.0, 0.55), r.uniform(0.4, 0.9))
    S["bolos_pleno"] = _norm(bp, 0.7)
    r = np.random.default_rng(5706)                              # golf: el palo cortando el aire y el golpe seco a la bola
    gg = np.zeros(int(SR * 0.4))
    tg = _t(0.22)
    _poner(gg, _filtro(rui(r, 0.22), 900, 4500) * (tg / 0.22) ** 2, 0.0, 0.5)
    _poner(gg, (_seno(3100, 0.03) + 0.4 * _seno(5200, 0.03)) * _decae(0.03, 0.005), 0.22, 1.0)
    _poner(gg, _filtro(rui(r, 0.012), 3000, 9000) * _decae(0.012, 0.003), 0.22, 0.7)
    S["golf_golpe"] = _norm(gg, 0.6)
    gh = np.zeros(int(SR * 0.6))                                 # la bola que entra en el hoyo y da vueltas en el fondo
    for k, t0 in enumerate((0.0, 0.12, 0.21, 0.27, 0.31)):
        _poner(gh, (_seno(1500 + 120 * k, 0.03) + 0.3 * _seno(3300, 0.03)) * _decae(0.03, 0.007), t0, 0.9 - 0.12 * k)
    _poner(gh, _barrido(200, 120, 0.12) * _decae(0.12, 0.035), 0.36, 0.7)
    S["golf_hoyo"] = _norm(gh, 0.55)
    r = np.random.default_rng(5707)                              # tenis: el golpe de la raqueta y el bote en la pista
    tg2 = np.zeros(int(SR * 0.12))
    _poner(tg2, _filtro(rui(r, 0.03), 700, 3200) * _decae(0.03, 0.008), 0.0, 0.8)
    _poner(tg2, (_seno(540, 0.06) + 0.5 * _seno(1080, 0.06)) * _decae(0.06, 0.014), 0.0, 1.0)
    S["tenis_golpe"] = _norm(tg2, 0.6)
    tbo = np.zeros(int(SR * 0.12))
    _poner(tbo, _barrido(190, 120, 0.07) * _decae(0.07, 0.02), 0.0, 1.0)
    _poner(tbo, _filtro(rui(r, 0.03), 200, 1500) * _decae(0.03, 0.008), 0.0, 0.5)
    S["tenis_bote"] = _norm(tbo, 0.55)
    r = np.random.default_rng(5708)                              # pulsos: el golpe del ritmo en la mesa y el brazo que cae contra ella
    pr_ = np.zeros(int(SR * 0.14))
    _poner(pr_, _barrido(230, 170, 0.1) * _decae(0.1, 0.025), 0.0, 1.0)
    _poner(pr_, _filtro(rui(r, 0.02), 300, 1600) * _decae(0.02, 0.005), 0.0, 0.5)
    S["pulso_ritmo"] = _norm(pr_, 0.55)
    pm = np.zeros(int(SR * 0.9))
    _poner(pm, _barrido(95, 45, 0.35) * _decae(0.35, 0.09), 0.0, 1.0)
    _poner(pm, _filtro(rui(r, 0.12), 150, 2500) * _decae(0.12, 0.03), 0.0, 0.8)
    for k in range(5):
        f0 = r.uniform(2400, 4200)
        _poner(pm, _seno(f0, 0.08) * _decae(0.08, 0.02), 0.08 + r.uniform(0, 0.35), 0.25)
    S["pulso_mesa"] = _norm(np.tanh(1.5 * pm), 0.65)
    r = np.random.default_rng(5709)                              # póquer: las cartas que se reparten y las fichas que se apilan
    ca = np.zeros(int(SR * 0.4))
    for t0 in (0.0, 0.12, 0.24):
        tt2 = _t(0.05)
        _poner(ca, _filtro(rui(r, 0.05), 2500, 9000) * np.sin(np.pi * tt2 / 0.05) ** 2, t0, 0.8)
        _poner(ca, _filtro(rui(r, 0.01), 800, 3000) * _decae(0.01, 0.003), t0 + 0.05, 0.4)
    S["cartas"] = _norm(ca, 0.45)
    fi = np.zeros(int(SR * 0.35))
    for k in range(5):
        f0 = r.uniform(3000, 4600)
        _poner(fi, (_seno(f0, 0.025) + 0.5 * _seno(f0 * 1.5, 0.025)) * _decae(0.025, 0.005), 0.05 * k + r.uniform(0, 0.02), 0.9 - 0.1 * k)
    S["fichas"] = _norm(fi, 0.45)
    r = np.random.default_rng(5710)                              # caballos: el galope en bucle, cuatro tiempos y un respiro
    gl = np.zeros(int(SR * 1.2))
    for vuelta in (0.0, 0.6):
        for k, t0 in enumerate((0.0, 0.09, 0.18, 0.28)):
            _poner(gl, _filtro(rui(r, 0.06), 60, 700) * _decae(0.06, 0.015), vuelta + t0, 0.9 if k == 3 else 0.7)
            _poner(gl, _barrido(110, 70, 0.05) * _decae(0.05, 0.013), vuelta + t0, 0.6)
    S["caballos_galope"] = _norm(_bucle(gl, 20), 0.6)
    hs = np.zeros(int(SR * 1.0))                                 # la campana de salida del hipódromo
    for k in range(6):
        tt3 = _t(0.16)
        _poner(hs, (_seno(1050, 0.16) + 0.6 * _seno(2730, 0.16) + 0.3 * _seno(5300, 0.16)) * np.exp(-tt3 / 0.06), 0.14 * k, 0.8)
    S["hipodromo_salida"] = _norm(hs, 0.5)
    r = np.random.default_rng(5711)                              # caza: un crujido entre las hojas secas
    tc = _t(0.5)
    cr = _filtro(rui(r, 0.5), 1500, 6500) * (r.random(len(tc)) < 0.02).astype(float) * 1.0
    cr = _filtro(cr, 1200, 7000) * 6 + _filtro(rui(r, 0.5), 1500, 5000) * 0.25 * np.sin(np.pi * tc / 0.5)
    S["caza_crujido"] = _norm(cr, 0.55)
    pa = np.zeros(int(SR * 0.9))                                 # pasos de un animal grande sobre la tierra, con alguna rama que se parte
    for k, t0 in enumerate((0.0, 0.22, 0.47, 0.68)):
        _poner(pa, _filtro(rui(r, 0.07), 80, 900) * _decae(0.07, 0.02), t0, 0.8)
        if k in (1, 3):
            _poner(pa, _filtro(rui(r, 0.015), 1500, 6000) * _decae(0.015, 0.004), t0 + 0.03, 0.6)
    S["caza_pasos"] = _norm(pa, 0.55)
    tr4 = _t(0.7)                                                # el reclamo: dos notas de caña que tiemblan
    f = np.where(tr4 < 0.3, 1150, 1450) + 60 * np.sin(PI2 * 11 * tr4)
    rc = np.sin(PI2 * np.cumsum(f) / SR) * (np.sin(np.pi * np.minimum(tr4, 0.3) / 0.3) * (tr4 < 0.3) + np.sin(np.pi * np.clip(tr4 - 0.33, 0, 0.37) / 0.37) * (tr4 >= 0.33))
    S["caza_reclamo"] = _norm(rc + 0.15 * _filtro(rui(r, 0.7), 1000, 3000) * np.abs(rc), 0.45)
    hu = np.zeros(int(SR * 1.1))                                 # el animal que huye a la carrera entre los matorrales
    for k in range(9):
        _poner(hu, _filtro(rui(r, 0.05), 100, 1200) * _decae(0.05, 0.015), 0.1 * k, 1.0 - 0.1 * k)
    th = _t(1.1)
    _poner(hu, _filtro(rui(r, 1.1), 1500, 6000) * np.exp(-th / 0.5) * 0.5, 0.0)
    S["caza_huye"] = _norm(hu, 0.6)
    r = np.random.default_rng(5712)                              # el silbato de salida de las carreras deportivas
    ts = _t(0.6)
    sl = np.sin(PI2 * np.cumsum(2900 + 140 * np.sign(np.sin(PI2 * 28 * ts))) / SR) * np.minimum(1, ts / 0.02) * np.minimum(1, (0.6 - ts) / 0.05)
    S["silbato"] = _norm(sl + 0.12 * _filtro(rui(r, 0.6), 2000, 6000), 0.45)
    # ----- más para los vehículos (issue 58, versión 1.8.0): tuneo, claxon, saltos, paracaídas y buceo.
    # Cada sonido lleva su propia semilla (5801 a 5821): así no cambia ninguno de los de arriba ni de los que se pongan detrás.
    r = np.random.default_rng(5801)                              # nitro: el golpe de gas a presión y un rugido que sube
    tv = _t(2.0)
    gas = _filtro(r.standard_normal(len(tv)), 1500, 9000) * _decae(2.0, 0.22, 0.004)
    fase_n = PI2 * np.cumsum(70 + 95 * (tv / 2.0) ** 0.7) / SR
    cola = np.minimum(1.0, tv / 0.5) * (1 - (tv / 2.0) ** 6)
    rug = sum(np.sin(k * fase_n) / k for k in range(1, 10)) + 0.5 * _filtro(r.standard_normal(len(tv)), 150, 1600)
    S["nitro"] = _norm(_bordes(1.2 * gas + 0.8 * np.tanh(1.3 * rug) * cola, 10), 0.6)
    r = np.random.default_rng(5802)                              # turbo: el soplido de la válvula de descarga y su silbido que baja
    tv = _t(0.5)
    sop = _filtro(r.standard_normal(len(tv)), 700, 6500) * np.minimum(1.0, tv / 0.01) * np.exp(-tv / 0.13)
    sil = _barrido(5200, 2300, 0.5) * np.minimum(1.0, tv / 0.02) * np.exp(-tv / 0.16)
    S["turbo"] = _norm(_bordes(sop + 0.35 * sil, 6), 0.5)
    r = np.random.default_rng(5803)                              # escape deportivo: un segundo exacto, con frecuencias enteras, para que empalme
    tv = _t(1.0)
    esc = sum(np.sin(PI2 * 62 * k * tv + r.uniform(0, PI2)) / k ** 0.9 for k in range(1, 15))
    pulso = 0.6 + 0.4 * np.sin(PI2 * 31 * tv)
    borb = 1 + 0.25 * np.sin(PI2 * 3 * tv + r.uniform(0, PI2)) + 0.2 * np.sin(PI2 * 7 * tv + r.uniform(0, PI2)) + 0.15 * np.sin(PI2 * 11 * tv + r.uniform(0, PI2))
    ras = _filtro(r.standard_normal(len(tv)), 90, 1100)
    esc = _filtro((esc / np.max(np.abs(esc)) * pulso + 0.6 * ras / np.max(np.abs(ras)) * pulso) * borb, hi=2200)
    S["motor_escape_deportivo"] = _norm(np.tanh(1.6 * esc), 0.55)
    r = np.random.default_rng(5804)                              # petardeo: cuatro estallidos secos y graves del escape
    pe = np.zeros(int(SR * 0.5))
    for t0, g in ((0.0, 1.0), (0.14, 0.75), (0.23, 0.9), (0.37, 0.55)):
        est = _filtro(r.standard_normal(int(SR * 0.09)), 60, 2000) * _decae(0.09, 0.018, 0.0008) + 0.9 * _barrido(130, 45, 0.09) * _decae(0.09, 0.03, 0.001)
        _poner(pe, est, t0 + r.uniform(0, 0.012), g)
    S["petardeo"] = _norm(_bordes(np.tanh(3 * pe), 4), 0.7)
    r = np.random.default_rng(5805)                              # claxon doble: dos tonos a la vez, de coche europeo, más grave que el claxon normal
    cd = _filtro(_cuadrada(370, 0.7) + 0.9 * _cuadrada(466, 0.7) + 0.08 * r.standard_normal(int(SR * 0.7)), 250, 2800)
    S["claxon_doble"] = _norm(_bordes(cd * (1 + 0.06 * np.sin(PI2 * 6 * _t(0.7))), 12), 0.6)
    r = np.random.default_rng(5806)                              # claxon musical: seis notas de trompeta, una melodía inventada

    def trompeta(f0, dn):
        tn = _t(dn)
        x = _filtro(_sierra(f0, dn) + 0.05 * r.standard_normal(len(tn)), 200, 3200)
        return x * np.minimum(1.0, tn / 0.025) * np.clip((dn - tn) / 0.04, 0.0, 1.0) * (1 - 0.3 * tn / dn)
    cm = np.zeros(int(SR * 1.3))
    for f0, t0, dn in ((440.0, 0.0, 0.16), (554.4, 0.17, 0.16), (493.9, 0.34, 0.16), (659.3, 0.51, 0.16), (587.3, 0.68, 0.16), (880.0, 0.85, 0.42)):
        _poner(cm, trompeta(f0, dn), t0)
    S["claxon_musical"] = _norm(cm, 0.55)
    r = np.random.default_rng(5807)                              # claxon de trompeta: la bocina de aire de un camión, tres tonos graves
    tv = _t(1.0)
    ct = np.zeros_like(tv)
    for f0, g in ((138.0, 1.0), (174.0, 0.8), (207.0, 0.6)):
        ff = f0 * (1 - 0.06 * np.exp(-tv / 0.04))               # el aire entra y el tono sube un poco al principio
        ct += g * (2 * ((np.cumsum(ff) / SR) % 1.0) - 1)
    ct = _filtro(ct + 0.15 * _filtro(r.standard_normal(len(tv)), 500, 3000), 90, 2200)
    S["claxon_trompeta"] = _norm(_bordes(np.tanh(0.9 * ct), 40), 0.7)
    r = np.random.default_rng(5808)                              # detector de radares: un pitido doble agudo; el juego lo repite más deprisa cuanto más cerca
    dr = np.zeros(int(SR * 0.2))
    for t0 in (0.0, 0.1):
        _poner(dr, (_seno(2900, 0.07) + 0.3 * _seno(5800, 0.07) + 0.02 * r.standard_normal(int(SR * 0.07))) * np.sin(np.pi * _t(0.07) / 0.07) ** 0.5, t0)
    S["detector_radar"] = _norm(dr, 0.45)
    r = np.random.default_rng(5809)                              # aviso de rampa: un toque metálico hueco, de chapa
    ra = 0.6 * _filtro(r.standard_normal(int(SR * 0.15)), 1500, 6000) * _decae(0.15, 0.004, 0.0005)
    for f0, g, tau in ((410, 1.0, 0.05), (1090, 0.6, 0.035), (1830, 0.4, 0.025), (2710, 0.25, 0.018)):
        ra += g * _seno(f0 * r.uniform(0.99, 1.01), 0.15) * _decae(0.15, tau, 0.001)
    S["rampa_aviso"] = _norm(_bordes(ra, 3), 0.5)
    r = np.random.default_rng(5810)                              # salto: el golpe de la suspensión, el motor que se queda al aire y el viento
    sa = np.zeros(SR)
    _poner(sa, _barrido(95, 40, 0.18) * _decae(0.18, 0.06), 0.0, 0.9)
    _poner(sa, _filtro(r.standard_normal(int(SR * 0.12)), 300, 2500) * _decae(0.12, 0.03), 0.0, 0.5)
    tv = _t(0.9)
    mot = _filtro(2 * ((np.cumsum(85 + 70 * (1 - np.exp(-tv / 0.15))) / SR) % 1.0) - 1, hi=1200) * np.minimum(1.0, tv / 0.03) * np.exp(-tv / 0.5)
    _poner(sa, mot, 0.05, 0.45)
    sa += 0.35 * _filtro(r.standard_normal(SR), 1200, 5500) * np.sin(np.pi * _t(1.0)) ** 1.5
    S["salto"] = _norm(_bordes(sa, 10), 0.6)
    r = np.random.default_rng(5811)                              # el coche cae: golpe sordo de los amortiguadores y un chirrido corto de las ruedas
    sz = np.zeros(int(SR * 0.8))
    _poner(sz, _barrido(85, 35, 0.3) * _decae(0.3, 0.08), 0.0)
    _poner(sz, _filtro(r.standard_normal(int(SR * 0.2)), 40, 450) * _decae(0.2, 0.05), 0.0, 0.8)
    _poner(sz, _filtro(r.standard_normal(int(SR * 0.1)), 700, 3000) * _decae(0.1, 0.02), 0.11, 0.3)
    tv = _t(0.22)
    _poner(sz, (0.5 * _barrido(1750, 1350, 0.22) + 0.6 * _filtro(r.standard_normal(len(tv)), 1500, 4500)) * np.sin(np.pi * tv / 0.22) ** 1.5, 0.12, 0.4)
    S["salto_aterriza"] = _norm(_bordes(sz, 8), 0.6)
    r = np.random.default_rng(5812)                              # viento de caída libre: dos segundos que empalman (el filtro es circular y las ráfagas, ciclos enteros)
    tv = _t(2.0)
    gr = _filtro(r.standard_normal(len(tv)), 60, 900)
    ag = _filtro(r.standard_normal(len(tv)), 900, 5000)
    raf = 0.7 + 0.18 * np.sin(PI2 * 0.5 * tv + r.uniform(0, PI2)) + 0.12 * np.sin(PI2 * 1.5 * tv + r.uniform(0, PI2)) + 0.08 * np.sin(PI2 * 3.5 * tv + r.uniform(0, PI2))
    vc = gr / np.std(gr) * raf + 0.5 * ag / np.std(ag) * (0.8 + 0.3 * np.sin(PI2 * 2.5 * tv + r.uniform(0, PI2)))
    S["viento_caida"] = _norm(np.tanh(0.5 * vc), 0.6)
    r = np.random.default_rng(5813)                              # el paracaídas se abre: siseo de la tela y el tirón seco cuando se llena
    pa = np.zeros(SR)
    tv = _t(0.6)
    _poner(pa, _filtro(r.standard_normal(len(tv)), 1500, 7000) * (tv / 0.6) ** 2 * (0.7 + 0.3 * np.sin(PI2 * 23 * tv)) * np.minimum(1.0, (0.6 - tv) / 0.03), 0.0, 0.6)
    _poner(pa, _barrido(120, 50, 0.22) * _decae(0.22, 0.06), 0.56)
    _poner(pa, _filtro(r.standard_normal(int(SR * 0.12)), 250, 3500) * _decae(0.12, 0.03, 0.001), 0.56, 0.8)
    tv = _t(0.4)
    _poner(pa, _filtro(r.standard_normal(len(tv)), 400, 2500) * np.exp(-tv / 0.12) * (0.6 + 0.4 * np.sin(PI2 * 9 * tv)), 0.6, 0.3)
    S["paracaidas_abrir"] = _norm(_bordes(pa, 10), 0.6)
    r = np.random.default_rng(5814)                              # planeo: la tela que aletea con viento flojo, dos segundos que empalman
    tv = _t(2.0)
    suave = _filtro(r.standard_normal(len(tv)), 150, 1500)
    tela = _filtro(r.standard_normal(len(tv)), 500, 3500)
    alet = (0.5 + 0.5 * np.sin(PI2 * 6 * tv + r.uniform(0, PI2))) ** 4 * (0.55 + 0.3 * np.sin(PI2 * 1 * tv + r.uniform(0, PI2)) + 0.15 * np.sin(PI2 * 2.5 * tv + r.uniform(0, PI2)))
    S["paracaidas_planeo"] = _norm(0.35 * suave / np.std(suave) + 0.8 * tela / np.std(tela) * alet, 0.45)
    r = np.random.default_rng(5815)                              # tomar tierra: unos pasos rápidos y la tela que cae
    pt = np.zeros(SR)
    for t0, g in ((0.0, 1.0), (0.15, 0.8), (0.28, 0.65), (0.4, 0.45)):
        _poner(pt, _filtro(r.standard_normal(int(SR * 0.1)), 200, 2400) * _decae(0.1, 0.025, 0.002), t0 + r.uniform(0, 0.015), g)
    _poner(pt, _seno(70, 0.12) * _decae(0.12, 0.035), 0.0, 0.6)
    tv = _t(0.55)
    _poner(pt, _filtro(r.standard_normal(len(tv)), 700, 5000) * np.sin(np.pi * tv / 0.55) ** 2 * (0.6 + 0.4 * np.sin(PI2 * 13 * tv)), 0.42, 0.45)
    S["paracaidas_toma"] = _norm(_bordes(pt, 8), 0.55)
    r = np.random.default_rng(5816)                              # medalla: tres notas brillantes que suben; el juego le cambia el tono (oro, plata, bronce)
    me = np.zeros(SR)
    for f0, t0, dn, tau in ((784.0, 0.0, 0.2, 0.09), (1046.5, 0.12, 0.2, 0.09), (1318.5, 0.24, 0.76, 0.3)):
        _poner(me, _nota(f0, dn, tau, (1, 0.55, 0.35, 0.2, 0.1)), t0, 0.8)
    _poner(me, 0.4 * _nota(1568.0, 0.7, 0.25, (1, 0.3)), 0.26)
    _poner(me, _filtro(r.standard_normal(int(SR * 0.5)), 5000, 12000) * _decae(0.5, 0.12), 0.24, 0.08)
    S["medalla"] = _norm(_bordes(me, 15), 0.55)
    r = np.random.default_rng(5817)                              # bajo un puente: el aire que crece y se corta de golpe, con su eco
    tv = _t(0.5)
    cierre = np.minimum(1.0, (0.5 - tv) / 0.04)
    zum = _filtro(r.standard_normal(len(tv)), 250, 2600) * (tv / 0.5) ** 2.5 * cierre + 0.5 * _filtro(r.standard_normal(len(tv)), 60, 300) * (tv / 0.5) ** 3 * cierre
    pu_ = np.zeros(SR)
    _poner(pu_, zum, 0.0)
    for k, g in enumerate((0.55, 0.35, 0.22, 0.13), start=1):
        _poner(pu_, _filtro(zum, hi=2000 - 300 * k), 0.11 * k, g)
    S["puente_eco"] = _norm(_bordes(pu_, 10), 0.5)
    r = np.random.default_rng(5818)                              # propulsor de buceo: zumbido eléctrico apagado y burbujas, un segundo que empalma
    tv = _t(1.0)
    hum = sum(g * np.sin(PI2 * 110 * k * tv + r.uniform(0, PI2)) for k, g in ((1, 1.0), (2, 0.5), (3, 0.3), (5, 0.15)))
    hum *= 0.75 + 0.25 * np.sin(PI2 * 22 * tv)                  # las palas de la hélice
    agua = _filtro(r.standard_normal(len(tv)), 40, 500)
    pr = 0.6 * _filtro(hum, hi=700) + 0.25 * agua / np.std(agua)
    for _ in range(14):                                          # burbujas que suben de tono; las que no caben dan la vuelta al principio
        db = r.uniform(0.02, 0.05)
        f0 = r.uniform(500, 1400)
        bur = _barrido(f0, f0 * 1.6, db) * _decae(db, db / 3, 0.002)
        pr[(int(r.uniform(0, 1.0) * SR) + np.arange(len(bur))) % len(pr)] += bur * r.uniform(0.15, 0.4)
    S["propulsor"] = _norm(pr, 0.5)
    r = np.random.default_rng(5819)                              # sonar del pecio: una nota pura con una cola larga y tres ecos
    ps = np.zeros(int(SR * 1.2))
    _poner(ps, _seno(1046.5, 0.5) * _decae(0.5, 0.09, 0.004), 0.0)
    _poner(ps, _seno(1046.5, 1.2) * _decae(1.2, 0.45, 0.03), 0.0, 0.25)
    for k, g in ((1, 0.4), (2, 0.2), (3, 0.1)):
        _poner(ps, _seno(1046.5 * r.uniform(0.996, 1.0), 0.5) * _decae(0.5, 0.11, 0.006), 0.33 * k, g)
    S["pecio_sonar"] = _norm(_bordes(ps, 10), 0.5)
    r = np.random.default_rng(5820)                              # el casco hundido cruje: madera que rechina a golpecitos, metal que gime, todo apagado por el agua
    tv = _t(1.5)
    cru = np.zeros(len(tv))
    t0 = 0.08
    while t0 < 1.42:
        fuerza = np.sin(np.pi * min(1.0, (t0 - 0.08) / 0.6)) if t0 < 0.68 else 0.7 * np.sin(np.pi * min(1.0, max(0.0, (t0 - 0.78) / 0.6)))
        cru[int(t0 * SR)] += fuerza * r.uniform(0.5, 1.0)
        t0 += 1.0 / (40 + 35 * np.sin(PI2 * 1.3 * t0) ** 2 + r.uniform(-5, 5))
    res = (_seno(520, 0.03) + 0.6 * _seno(1150, 0.03) + 0.3 * _seno(2300, 0.03)) * _decae(0.03, 0.006, 0.0005)
    cru = np.convolve(cru, res)[:len(tv)]
    gime = _filtro(_barrido(150, 105, 1.5, "sierra"), hi=600) * np.sin(np.pi * tv / 1.5) ** 2
    fondo_ = _filtro(r.standard_normal(len(tv)), 30, 200)
    pc = cru / (np.max(np.abs(cru)) or 1.0) + 0.35 * gime + 0.25 * fondo_ / np.std(fondo_)
    S["pecio_cruje"] = _norm(_bordes(_filtro(pc, hi=2200), 15), 0.55)
    r = np.random.default_rng(5821)                              # compartimento oculto: el chasquido del panel y su deslizamiento hasta que topa
    co = np.zeros(int(SR * 0.4))
    _poner(co, _filtro(r.standard_normal(int(SR * 0.02)), 2000, 7000) * _decae(0.02, 0.004, 0.0003) + 0.5 * _seno(2400, 0.02) * _decae(0.02, 0.005, 0.0003), 0.0)
    tv = _t(0.26)
    _poner(co, _filtro(r.standard_normal(len(tv)), 800, 4000) * np.sin(np.pi * tv / 0.26) ** 1.5 * (0.8 + 0.2 * np.sin(PI2 * 40 * tv)), 0.04, 0.35)
    _poner(co, _seno(300, 0.06) * _decae(0.06, 0.018) + 0.5 * _filtro(r.standard_normal(int(SR * 0.06)), 500, 2000) * _decae(0.06, 0.012), 0.31, 0.7)
    S["compartimento"] = _norm(_bordes(co, 4), 0.5)
    # ----------------------------------------------- detrás del mostrador y los locales que tomas (issue 55). Cada uno con su semilla
    ct = np.zeros(int(SR * 0.9))                                 # campanilla de la puerta de la tienda: dos golpes de campanita, con sus parciales inarmónicos
    for t0, g in ((0.0, 1.0), (0.16, 0.75)):
        golpe = sum(a * _seno(f, 0.7) * _decae(0.7, tau, 0.001) for f, a, tau in ((1568.0, 1.0, 0.28), (2350.0, 0.55, 0.18), (3720.0, 0.3, 0.1), (5100.0, 0.15, 0.06)))
        _poner(ct, golpe, t0, g)
    _poner(ct, _filtro(np.random.default_rng(5501).standard_normal(int(SR * 0.01)), 4000, 9000) * _decae(0.01, 0.003), 0.0, 0.3)
    S["campanilla_tienda"] = _norm(ct, 0.45)
    S["escaner_caja"] = _norm(_bordes((_seno(2350, 0.085) + 0.2 * _seno(4700, 0.085)) * (0.6 + 0.4 * np.minimum(1.0, _t(0.085) / 0.01)), 3), 0.4)   # el pitido del lector de la caja
    cc = np.zeros(int(SR * 0.55))                                # cliente contento: dos notas de marimba que suben
    _poner(cc, _nota(523.3, 0.3, 0.1, (1, 0.25, 0.05)), 0.0)
    _poner(cc, _nota(784.0, 0.4, 0.14, (1, 0.25, 0.05)), 0.11)
    S["cliente_contento"] = _norm(cc, 0.4)
    te = _t(0.45)                                                # cliente enfadado: un gruñido grave que baja, áspero
    gr = _filtro(_barrido(210, 140, 0.45, "sierra"), 90, 1200) * (0.7 + 0.3 * np.sin(PI2 * 13 * te)) * np.sin(np.pi * te / 0.45) ** 0.7
    gr += 0.25 * _filtro(np.random.default_rng(5502).standard_normal(len(te)), 200, 1500) * np.sin(np.pi * te / 0.45)
    S["cliente_enfadado"] = _norm(np.tanh(1.5 * gr), 0.45)
    rr = np.random.default_rng(5503)                             # reponer: cajas de cartón que se dejan en el estante y unas latas que tintinean
    rp = np.zeros(int(SR * 0.85))
    for t0 in (0.0, 0.24, 0.5):
        _poner(rp, _filtro(rr.standard_normal(int(SR * 0.09)), 80, 900) * _decae(0.09, 0.025), t0, 0.9)
        _poner(rp, _filtro(rr.standard_normal(int(SR * 0.05)), 1200, 3500) * _decae(0.05, 0.012), t0 + 0.005, 0.3)
    for t0, f in ((0.32, 2900.0), (0.37, 3400.0), (0.6, 3100.0)):
        _poner(rp, _seno(f, 0.08) * _decae(0.08, 0.02), t0, 0.25)
    S["reponer"] = _norm(rp, 0.5)
    rl = np.random.default_rng(5504)                             # las llaves de un local que pasa a ser tuyo: un manojo que tintinea y la cerradura que gira
    ll = np.zeros(int(SR * 0.95))
    for k in range(14):
        t0 = 0.02 + rl.uniform(0.0, 0.5)
        f = rl.uniform(3800.0, 7200.0)
        _poner(ll, (_seno(f, 0.06) + 0.4 * _seno(f * 1.47, 0.06)) * _decae(0.06, rl.uniform(0.008, 0.02), 0.0005), t0, rl.uniform(0.2, 0.5))
    _poner(ll, _filtro(rl.standard_normal(int(SR * 0.05)), 300, 2500) * _decae(0.05, 0.012), 0.66, 0.9)
    _poner(ll, _filtro(rl.standard_normal(int(SR * 0.04)), 500, 3000) * _decae(0.04, 0.01), 0.78, 0.8)
    S["llaves_local"] = _norm(ll, 0.5)
    _sonidos_acustica(S)
    # ----------------------------------------------- el cinturón de tu acompañante, cada uno con su propia semilla
    rc = np.random.default_rng(6101)                             # abrocharse: la cinta que se estira, la lengüeta que entra y el clic del cierre
    ca = np.zeros(int(SR * 0.55))
    tc = _t(0.3)
    _poner(ca, _filtro(rc.standard_normal(len(tc)), 900, 5000) * np.sin(np.pi * tc / 0.3) ** 2 * 0.25, 0.0)
    _poner(ca, _filtro(rc.standard_normal(int(SR * 0.03)), 1500, 6000) * _decae(0.03, 0.006, 0.0005), 0.3, 0.5)
    _poner(ca, (_seno(3400, 0.05) + 0.5 * _seno(5150, 0.05)) * _decae(0.05, 0.007, 0.0003), 0.335, 0.9)
    _poner(ca, _filtro(rc.standard_normal(int(SR * 0.04)), 2500, 8000) * _decae(0.04, 0.005, 0.0003), 0.335, 0.6)
    S["cinturon_abrochar"] = _norm(ca, 0.5)
    rq = np.random.default_rng(6102)                             # quitárselo: el botón que suelta, el metal que salta y la cinta que se recoge
    cq = np.zeros(int(SR * 0.85))
    _poner(cq, (_seno(2900, 0.04) + 0.4 * _seno(4600, 0.04)) * _decae(0.04, 0.006, 0.0003), 0.0, 0.8)
    _poner(cq, _filtro(rq.standard_normal(int(SR * 0.03)), 2000, 7000) * _decae(0.03, 0.005, 0.0003), 0.0, 0.5)
    _poner(cq, (_seno(2300, 0.06) + 0.3 * _seno(3900, 0.06)) * _decae(0.06, 0.012, 0.0005), 0.09, 0.45)
    tr3 = _t(0.6)
    _poner(cq, _filtro(rq.standard_normal(len(tr3)), 700, 4000) * np.exp(-tr3 / 0.22) * np.minimum(1.0, tr3 / 0.03) * 0.3, 0.14)
    _poner(cq, _filtro(rq.standard_normal(int(SR * 0.04)), 300, 2500) * _decae(0.04, 0.01), 0.7, 0.35)
    S["cinturon_quitar"] = _norm(cq, 0.5)
    _sonidos_limpieza(S)
    _sonidos_defensa(S)
    _sonidos_iglesia(S)
    _sonidos_ciudad(S)
    _sonidos_trabajos_mundo(S)
    _sonidos_museo(S)
    _sonidos_justicia(S)
    _sonidos_taller(S)
    _sonidos_taller_red(S)
    _sonidos_mecanico_mas(S)
    _sonidos_tactica(S)
    _sonidos_banda(S)
    _sonidos_rocaviva(S)
    _sonidos_new_calder(S)
    _sonidos_vehiculos_calle(S)
    _sonidos_vida_protagonista(S)
    _sonidos_mejoras_foro(S)
    _sonidos_trucos(S)
    _sonidos_igualdad(S)
    _sonidos_foro_183(S)
    _sonidos_aliento_motos(S)
    _sonidos_foro_183_policia(S)
    _sonidos_policia_golpes(S)                                   # la policía en los golpes: táser, pelotas de goma y el cerco (1.8.4, issue 90)
    _sonidos_investigacion_a(S)
    _sonidos_foro_183c(S)
    _sonidos_investigacion_b(S)
    _sonidos_familia(S)
    _sonidos_mascotas(S)
    _sonidos_social_foro(S)
    _sonidos_mudanza(S)
    _sonidos_familia_peligro(S)
    _sonidos_mundo_cuenta(S)
    _sonidos_ocio_mesa(S)
    _sonidos_orientacion_183(S)
    _sonidos_crimen_memoria(S)
    _sonidos_mente_vida(S)
    _sonidos_poder(S)
    _sonidos_golpes_oficios(S)
    _sonidos_servidor_social(S)
    _sonidos_foro_banda(S)
    _sonidos_portatil(S)
    _sonidos_caos(S)                                             # el humo de un motor destrozado (caos.py, 1.8.4, issue 92)
    _sonidos_constructor(S)                                      # la obra, la paleta, la hormigonera y el camión que descarga (constructor.py, 1.8.4, issue 91)
    return S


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


def _gentio(r, d, n=22, f_lo=110, f_hi=260, brillo=1.0):
    """Mucha gente hablando y gritando a la vez, sin palabras: voces de ruido con su ritmo de sílabas."""
    t = _t(d)
    out = np.zeros(len(t))
    for _ in range(n):
        f0 = r.uniform(f_lo, f_hi)
        silabas = 0.5 + 0.5 * np.sin(PI2 * r.uniform(2.5, 5.5) * t + r.uniform(0, 6))
        out += _filtro(_sierra(f0, d) + 0.6 * r.standard_normal(len(t)), 250, 1800 * brillo) * silabas ** 2
    return out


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
def _voz_nino(f0, r, formantes=((1000, 1.0), (2600, 0.6), (4200, 0.25)), aire=0.12):
    """Una voz pequeña sin palabras: un tren de pulsos con su curva de tono (f0, un valor por muestra) y sus formantes."""
    fase = PI2 * np.cumsum(f0) / SR
    pulsos = sum((0.8 ** k) * np.sin(fase * k) for k in range(1, 14))
    out = sum(g * _filtro(pulsos, f * 0.75, f * 1.3) for f, g in formantes)
    return out + aire * _filtro(r.standard_normal(len(f0)), 1500, 6000)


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


# Sonidos que el juego reproduce en bucle: si los sustituyes, el final debe empalmar con el principio.
PREFIJOS_BUCLE = ("amb_", "motor_", "lugar_", "loc_")
BUCLES = {"amb_pabellon", "control_policia", "avion", "tren", "tranvia", "bajo_agua", "rodadura", "alarma", "sirena", "sirena_ambulancia", "fuego", "ganzua", "intermitente", "lluvia", "latido", "multitud", "helicoptero_policia", "guardacostas", "freno_tren", "paso_nivel", "caballos_galope", "viento_caida", "paracaidas_planeo", "propulsor", "lluvia_suelo", "lluvia_charco", "lluvia_cabina", "lluvia_chapa", "musica_local", "charla", "nave_iglesia", "procesion_banda", "estadio_publico", "aula_clase", "biblioteca_sala", "galeria_mina", "perforadora", "alarma_grisu", "surco_tierra", "ferry_motor", "olas_casco", "museo_sala", "planetario", "grupo_visita", "cementerio", "carcel_ambiente", "sala_juicio", "radio_taller", "taller_ambiente", "sirena_bomberos", "manguera", "restos_ardiendo"}
BUCLES |= {"karaoke_base_1", "karaoke_base_2", "karaoke_base_3"}      # las bases del karaoke (1.8.3): ocho pulsos exactos
BUCLES |= {"tiempo_niebla", "tiempo_levante", "tiempo_calor", "tiempo_temporal", "tiempo_gota_fria",      # el tiempo y las fiestas (1.8.3, clima.py y fiestas.py)
           "fiesta_hogueras", "fiesta_barcos", "fiesta_carnaval", "fiesta_feria", "fiesta_verbena"}


def es_bucle(nombre):
    return nombre in BUCLES or nombre.startswith(PREFIJOS_BUCLE)


# Sonidos de fondo: no vienen de ningún punto, así que se dejan en estéreo, tal como se grabaron.
FONDOS = {"lluvia"}
MAX_EFECTO = 60                   # segundos: un efecto de sonido más largo se recorta. Nadie pone un claxon de una hora a propósito
MAX_FONDO = 90                    # segundos: un ambiente más largo se recorta, para no llenar la memoria


def es_fondo(nombre):
    return nombre.startswith("amb_") or nombre in FONDOS


def _remuestrear(d, sr):
    """Cambia la frecuencia de muestreo sin estropear los agudos, en el dominio de la frecuencia.

    Un sonido corto se convierte de una vez. Uno largo, una canción, por tramos que se solapan y se funden: convertir
    de golpe tres minutos de música costaba varios segundos, y era lo que hacía esperar a la música del menú."""
    g = math.gcd(int(sr), SR)
    a, b = int(sr) // g, SR // g                          # cada a muestras de entrada son b de salida, exactas
    if len(d) > 4 * 51200 and a <= 2048:
        return _remuestrear_tramos(d, a, b)
    return _remuestrear_entero(d, sr)


def _remuestrear_tramos(d, a, b):
    m = max(1, round(40960 / a))
    paso_e, paso_s = a * m, b * m                         # lo que avanza cada tramo, en la entrada y en la salida
    sol_e, sol_s = a * max(1, m // 4), b * max(1, m // 4)  # lo que se solapa con el siguiente
    n_e, n_s = paso_e + sol_e, paso_s + sol_s
    canales = d[:, None] if d.ndim == 1 else d
    total = int(math.ceil(len(canales) / paso_e))
    salida = np.zeros((total * paso_s + sol_s, canales.shape[1]), np.float32)
    sube = np.linspace(0.0, 1.0, sol_s, dtype=np.float32)[:, None]
    k = min(n_s // 2 + 1, n_e // 2 + 1)
    for i in range(total):
        trozo = canales[i * paso_e:i * paso_e + n_e]
        if len(trozo) < n_e:
            trozo = np.concatenate([trozo, np.zeros((n_e - len(trozo), canales.shape[1]), trozo.dtype)])
        espectro = np.fft.rfft(trozo, axis=0)
        nuevo = np.zeros((n_s // 2 + 1, canales.shape[1]), espectro.dtype)
        nuevo[:k] = espectro[:k]
        y = (np.fft.irfft(nuevo, n_s, axis=0) * (n_s / n_e)).astype(np.float32)
        if i:
            y[:sol_s] *= sube                             # entra fundiéndose con la cola del anterior
        if i < total - 1:
            y[paso_s:] *= 1.0 - sube
        salida[i * paso_s:i * paso_s + n_s] += y
    salida = salida[:max(2, int(round(len(canales) * b / a)))]
    return salida[:, 0] if d.ndim == 1 else salida


def _remuestrear_entero(d, sr):
    n = max(2, int(round(len(d) * SR / sr)))
    canales = d[:, None] if d.ndim == 1 else d
    salida = np.empty((n, canales.shape[1]), np.float32)
    for c in range(canales.shape[1]):
        espectro = np.fft.rfft(canales[:, c].astype(np.float64))
        m = n // 2 + 1
        nuevo = np.zeros(m, np.complex128)
        k = min(m, len(espectro))
        nuevo[:k] = espectro[:k]
        salida[:, c] = np.fft.irfft(nuevo, n) * (n / len(d))
    return salida[:, 0] if d.ndim == 1 else salida


def _entrada_audio(ruta):
    """Open paths with Python; retain soundfile support for caller-owned streams."""
    return _abrir_audio(ruta, "rb")


def duracion_audio(ruta):
    """Segundos que dura un archivo de audio, sin leerlo. Cero si no se puede saber."""
    import soundfile as sf
    try:
        with _entrada_audio(ruta) as entrada:
            i = sf.info(entrada)
        return i.frames / float(i.samplerate) if i.samplerate else 0.0
    except Exception:
        return 0.0


def a_mono(d):
    """Pasa a mono un sonido de varios canales. Con la media de los canales, una grabación estéreo de verdad (dos
    micrófonos, con los canales algo desfasados) se anula en parte: pierde volumen y suena hueca. Si la media se queda en
    menos de las tres cuartas partes del canal más fuerte, se usa ese canal solo."""
    if d.ndim == 1 or d.shape[1] == 1:
        return d.reshape(-1)
    media = d.mean(axis=1)
    fuerza = np.sqrt(np.mean(np.square(d.astype(np.float64)), axis=0))
    if fuerza.max() > 1e-6 and np.sqrt(np.mean(np.square(media.astype(np.float64)))) < 0.75 * fuerza.max():
        return np.ascontiguousarray(d[:, int(np.argmax(fuerza))])
    return media


def leer_audio(ruta, mono=True, maximo=None, desde=0.0):
    """Lee un archivo de audio y lo adapta al motor: 44100 Hz, y mono o estéreo según se pida.

    Con `maximo` se leen como mucho esos segundos, y con `desde`, a partir de ese segundo. Del disco solo sale lo que
    se pide: un archivo de una hora no se carga entero para quedarse con un minuto.
    """
    import soundfile as sf
    with _entrada_audio(ruta) as entrada, sf.SoundFile(entrada) as f:
        sr = f.samplerate
        if desde > 0:
            f.seek(min(int(desde * sr), f.frames))
        d = f.read(frames=int(maximo * sr) if maximo else -1, dtype="float32", always_2d=True)
    if mono:
        d = a_mono(d)
    elif d.shape[1] == 1:
        d = d[:, 0]                                  # un archivo mono se queda mono: no se gana nada duplicándolo
    else:
        d = d[:, :2]
    if sr != SR and len(d) > 1:
        d = _remuestrear(d, sr)
    return np.ascontiguousarray(d, dtype=np.float32)


def escribir_wav(ruta, datos):
    import soundfile as sf
    with _abrir_audio(ruta, "w+b") as archivo:
        sf.write(archivo, np.clip(datos, -1.0, 1.0), SR, subtype="PCM_16")


# Desde la versión 1.6.2 los sonidos del juego se guardan en FLAC en lugar de WAV. FLAC comprime sin pérdida:
# al leerlo salen exactamente las mismas muestras que del WAV, pero el archivo ocupa menos de la mitad.
# OGG y MP3 ocupan aún menos, pero pierden calidad; por eso solo se usan donde el original ya venía así.
FORMATO = ".flac"
EXT_AUDIO = (".wav", ".ogg", ".flac", ".mp3")


def escribir_audio(ruta_sin_extension, datos):
    """Guarda un sonido en el formato del juego (FLAC, sin pérdida). Devuelve la ruta escrita."""
    ruta = ruta_sin_extension + FORMATO
    escribir_wav(ruta, datos)
    return ruta


def archivos_de(carpeta):
    """{nombre: ruta} de los sonidos de una carpeta. Si un sonido está en dos formatos, manda el que no es FLAC:
    es el que ha puesto el jugador para sustituir al de serie."""
    out = {}
    try:
        nombres = sorted(os.listdir(carpeta))
    except OSError:
        return out
    for f in nombres:
        nombre, ext = os.path.splitext(f)
        ext = ext.lower()
        if ext in EXT_AUDIO and (nombre not in out or (out[nombre].lower().endswith(FORMATO) and ext != FORMATO)):
            out[nombre] = os.path.join(carpeta, f)
    return out


def limpiar_formato_anterior(carpeta):
    """Tras actualizar desde una versión anterior quedan los WAV antiguos junto a los FLAC nuevos. Aquí se borran los
    que son el mismo sonido, para que no ocupen sitio sin usarse. Un WAV distinto del FLAC es un sonido que el jugador
    cambió a mano: ese no se toca, y es el que suena. Devuelve cuántos archivos ha borrado."""
    import soundfile as sf
    try:
        nombres = os.listdir(carpeta)
    except OSError:
        return 0
    flac = {os.path.splitext(f)[0] for f in nombres if f.lower().endswith(FORMATO)}
    borrados = 0
    for f in nombres:
        nombre, ext = os.path.splitext(f)
        if ext.lower() != ".wav" or nombre not in flac:
            continue
        try:
            viejo, sr1 = sf.read(os.path.join(carpeta, f), dtype="int16")
            nuevo, sr2 = sf.read(os.path.join(carpeta, nombre + FORMATO), dtype="int16")
            if sr1 == sr2 and viejo.shape == nuevo.shape and np.array_equal(viejo, nuevo):
                os.remove(os.path.join(carpeta, f))
                borrados += 1
        except Exception:
            continue
    return borrados


def cargar(mezclador, carpeta, saltar=()):
    """Carga todos los sonidos de data/sonidos. Los que falten se generan y se guardan en FLAC.

    Cada sonido es un archivo con su nombre: para cambiar uno basta con poner al lado un archivo con el mismo
    nombre (WAV, OGG, FLAC o MP3). Si se borra un archivo, el juego vuelve a crear el original.

    Los de `saltar` (los que va a poner el pack elegido) no se leen: leerlos para tirarlos al momento era la mitad
    de lo que tardaba cambiar de pack en un equipo modesto (1.8.4, foro). Su archivo sigue ahí, y no se regenera.
    """
    os.makedirs(carpeta, exist_ok=True)
    limpiar_formato_anterior(carpeta)
    saltar = set(saltar)
    S = {}
    for nombre, ruta in archivos_de(carpeta).items():
        if nombre in saltar:
            continue
        try:
            d = leer_audio(ruta, mono=not es_fondo(nombre), maximo=MAX_FONDO if es_fondo(nombre) else MAX_EFECTO)
            if len(d) > 8:
                S[nombre] = d
        except Exception:
            pass
    marca = os.path.join(carpeta, "_version.txt")
    try:
        al_dia = open(marca, encoding="utf-8").read().strip() == str(VERSION_CACHE)
    except OSError:
        al_dia = False
    if not al_dia or not S:
        originales = generar()
        for nombre, d in originales.items():
            if nombre not in S and nombre not in saltar:
                S[nombre] = d
                try:
                    escribir_audio(os.path.join(carpeta, nombre), d)
                except Exception:
                    pass
        try:
            open(marca, "w", encoding="utf-8").write(str(VERSION_CACHE))
        except OSError:
            pass
    else:
        # si el jugador ha borrado algún archivo, se recupera el original
        faltan = None
        for nombre in NOMBRES_BASICOS:
            if nombre not in S and nombre not in saltar:
                faltan = faltan or generar()
                if nombre in faltan:
                    S[nombre] = faltan[nombre]
                    try:
                        escribir_audio(os.path.join(carpeta, nombre), faltan[nombre])
                    except Exception:
                        pass
        if faltan:
            for nombre, d in faltan.items():
                if nombre not in S and nombre not in saltar:
                    S[nombre] = d
                    try:
                        escribir_audio(os.path.join(carpeta, nombre), d)
                    except Exception:
                        pass
    for k, v in S.items():
        mezclador.registrar(k, v)
    return S


# Sonidos sin los que el juego no puede funcionar bien: si falta alguno, se regeneran todos los que falten.
NOMBRES_BASICOS = ("menu_mover", "menu_ok", "baliza", "paso_acera0", "motor_coche", "disparo_pistola", "amb_ciudad", "cruce", "radar", "llegada")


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
