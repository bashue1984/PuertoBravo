"""El tren que pasa por la calle y el ambiente de dentro de cada clase de sitio (issue 342), y tus disparos en estéreo (1.8.11).

- El tren suena con su propio sonido, fuerte, y se le oye llegar, frenar, quedarse al ralentí y marcharse.
- Cada clase de sitio con interior tiene su ambiente, también las estaciones y el aeropuerto, con una opción con grados.
- Lo que disparas tú suena en estéreo si se pide y el archivo lo es; lo de los demás, colocado; y el eco, siempre en mono.
"""
import json
import math
import os

import numpy as np
import pytest

from juego import ambiente_interiores as AI, audio, config, disparos_estereo as DE, menus_juego, packs, rutas, sintesis, sintesis_interiores, tipos_lugar, transporte
from juego.config import POR_DEFECTO
from juego.menus import Menu
from ayudas import partida
from ayudas.menus import cambiar_opcion

AL_AIRE = {"monumento", "salida", "muelle", "embarcadero", "pesca", "tesoro", "helipuerto", "carrera", "taxi", "tranvia", "coto"}
CON_SUYO = {"estadio", "universidad", "biblioteca"}              # los de ciudad_viva.py
POR_SENAL = {"negocio", "escondite", "ring"}                     # según lo que sean, o con su propia pantalla


def _datos():
    with open(os.path.join(rutas.DATOS, "acustica.json"), encoding="utf-8") as f:
        return json.load(f)


def _db(x):
    return 20 * math.log10(packs.nivel(x) + 1e-9)


def _lugar(p, tipo, mapa=None):
    return next(l for m in p.mapas.values() for l in m.lugares.values() if l.tipo == tipo and (mapa is None or m.id == mapa) and not getattr(m, "epoca", None))


# ====================================================================== el tren
def test_el_tren_de_la_calle_se_oye_de_verdad():
    lee = lambda n: sintesis.leer_audio(os.path.join(rutas.carpeta_sonidos(), n + ".flac"))
    assert _db(lee("tren_pasa")) > -14 and _db(lee("tren_ralenti")) > -16 and _db(lee("tren")) > -19
    assert all(sintesis.es_bucle(n) for n in ("tren", "tren_pasa", "tren_ralenti"))


def test_el_tren_llega_frenando_se_queda_al_ralenti_y_se_va(robot):
    p = partida(robot)
    mapa = next(m for m in p.mapas.values() if getattr(m, "tren_largo", 0) > 0)
    if mapa is not p.mundo:
        p.cambiar_mapa(mapa.id, *next((l.x, l.y) for l in mapa.lugares.values()))
    sonados, original = [], p.mez.sonar
    p.mez.sonar = lambda n, **k: sonados.append(n) or original(n, **k)
    t = transporte.lanzar_tren(p, 1)
    t["s"] = mapa.tren_parada - 150.0
    x, y = mapa.tren_punto(mapa.tren_parada)
    y += 12.0
    vistos = []
    for _ in range(2000):
        transporte._paso_tren(p, 0.05, x, y)
        if p.tren is None:
            break
        vistos.append((t["parado"], t["marcha"], t["canal"].vol if t["canal"] else None, t["motor"].vol if t["motor"] else None))
    assert p.tren is None and t["canal"] is None and t["motor"] is None
    assert {"tren_pasa", "tren_ralenti", "freno_tren", "tren_silbato"} <= set(sonados) and "tren" not in sonados
    k = next(n for n, v in enumerate(vistos) if v[0])
    assert vistos[0][1] == 1.0 and vistos[0][2] == 1.0 and vistos[0][3] < 0.05         # viene a toda marcha: solo la marcha
    assert vistos[k - 2][1] < 0.3 and vistos[k - 2][2] < vistos[0][2]                  # entra en el andén despacio y más bajo
    assert vistos[k][2] == 0.0 and vistos[k][3] > 0.7                                  # parado: solo la locomotora
    assert max(v[1] for v in vistos[k:]) == 1.0                                        # y al irse vuelve a coger velocidad


# ====================================================================== dentro de cada sitio
def test_cada_tipo_de_sitio_con_interior_tiene_su_ambiente():
    con = {t for x in _datos()["ambientes_interior"] for t in x.get("tipos", [])}
    faltan = set(tipos_lugar.TIPOS_DE_SERIE) - con - AL_AIRE - CON_SUYO - POR_SENAL
    assert not faltan, sorted(faltan)


def test_los_ambientes_estan_son_bucles_y_ninguno_sobra():
    usados = {x["sonido"] for x in _datos()["ambientes_interior"]}
    assert set(sintesis_interiores.INTERIORES) <= usados
    for n in usados:
        assert sintesis.es_bucle(n), n
        d = sintesis.leer_audio(os.path.join(rutas.carpeta_sonidos(), n + ".flac"))
        assert len(d) > 44100 * 2 and _db(d) > -26, (n, _db(d))


def test_al_entrar_suena_lo_suyo_y_al_salir_calla(robot):
    p = partida(robot)
    for tipo, sonido in (("comisaria", "amb_dentro_comisaria"), ("armeria", "amb_dentro_armeria"), ("bar", "amb_dentro_bar"), ("tienda", "amb_dentro_tienda")):
        l = _lugar(p, tipo)
        p.entrar_interior(l)
        canal = p.interior
        assert canal.nombre == sonido and canal.bucle and canal.grupo == "ambiente" and canal.vol > 0.3, tipo
        p.salir_interior()
        assert p.interior is None and (canal.fin or canal.parando)


def test_los_grados_de_la_opcion(robot):
    p = partida(robot)
    bar = _lugar(p, "bar")
    vol = {}
    for modo in config.OPCIONES["ambiente_interiores"]:
        p.cfg["ambiente_interiores"] = modo
        p.entrar_interior(bar)
        vol[modo] = (p.interior.nombre, p.interior.vol)
        p.salir_interior(silencio=True)
    assert vol["suave"][1] < vol["normal"][1] < vol["fuerte"][1]
    assert vol["antes"] == (bar.sonido, 0.22) and vol["no"][1] == 0.0
    assert POR_DEFECTO["ambiente_interiores"] == "normal"


def test_la_estacion_suena_por_dentro_mientras_miras_su_menu(robot):
    p = partida(robot)
    for tipo, sonido in (("estacion", "amb_dentro_autobuses"), ("tren", "amb_dentro_tren"), ("aeropuerto", "amb_dentro_terminal")):
        l = _lugar(p, tipo)
        for modo in ("normal", "antes"):
            p.cfg["ambiente_interiores"] = modo
            p.teletransportar(l.x, l.y) if l.mapa == p.mundo.id else p.cambiar_mapa(l.mapa, l.x, l.y)
            menus_juego.lugar(p, l)
            m = robot.app.pila[-1]
            assert isinstance(m, Menu), tipo
            assert (p.interior.nombre if p.interior else None) == (sonido if modo == "normal" else None), (tipo, modo)
            robot.app.cerrar(m)
            assert robot.app.pila[-1] is p and p.interior is None


def test_otra_epoca_el_lugar_manda_y_un_mod_se_pone_encima(robot):
    p = partida(robot)
    tienda, bar = _lugar(p, "tienda"), _lugar(p, "bar")
    assert AI.de_lugar(tienda)["sonido"] == "amb_dentro_tienda" and AI.de_lugar(tienda, 1929) is None      # en 1929 no pita la caja
    assert AI.de_lugar(bar, 1929)["sonido"] == "amb_dentro_bar"
    datos = _datos()
    try:
        AI.configurar({"ambientes_interior": datos["ambientes_interior"] + [{"id": "mio", "sonido": "amb_noche", "tipos": ["bar"]}, {"id": "solo", "sonido": "amb_mar", "lugares": [tienda.id]}, {"id": "mal"}]})
        assert AI.de_lugar(bar)["sonido"] == "amb_noche" and AI.de_lugar(tienda)["sonido"] == "amb_mar"
    finally:
        AI.configurar(datos)


# ====================================================================== tus disparos
def _mezclador(tmp_path):
    t = np.arange(4410) / 44100
    d = np.stack([np.sin(900 * t), 0.4 * np.sin(1500 * t)], axis=1).astype(np.float32)
    ruta = str(tmp_path / "disparo_pistola.flac")
    sintesis.escribir_wav(ruta, d)
    m = audio.Mezclador.__new__(audio.Mezclador)
    m.sonidos, m.datos_tomas, m._var, m.tomas, m.ultima_toma = {}, {}, {}, {}, {}
    return m, {"disparo_pistola": ruta}, {"disparo_pistola": sintesis.a_mono(d)}


def test_las_copias_en_estereo_solo_se_cargan_si_se_piden(tmp_path):
    m, archivos, S = _mezclador(tmp_path)
    base = dict(POR_DEFECTO, sonido_interfaz_estereo=False)
    assert POR_DEFECTO["disparos_estereo"] == "no"
    assert packs._cargar_estereo(m, base, S, {}, archivos) == 0 and not m.disparos_estereo
    for modo in ("si", "sin_eco"):
        assert packs._cargar_estereo(m, dict(base, disparos_estereo=modo), S, {}, archivos) == 1 and m.disparos_estereo
        assert m.sonidos["disparo_pistola@estereo"].ndim == 2


def test_lo_que_disparas_tu_va_en_estereo_y_lo_de_los_demas_no(robot):
    p = partida(robot)
    mez, mono = p.mez, p.mez.sonidos["disparo_pistola"]
    ancho = np.stack([mono, 0.5 * mono], axis=1)
    toma = ("disparo_pistola", "b")
    mez.registrar("disparo_pistola@estereo", ancho)
    mez.registrar(toma, mono)
    mez.registrar(DE.copia(toma), ancho)
    mez.tomas["disparo_pistola"] = ["disparo_pistola", toma]
    p.cfg["eco_lugares"] = True
    mez.entorno = "montana"
    for modo, estereo, ecos in (("no", False, 1), ("si", True, 1), ("sin_eco", True, 0)):
        p.cfg["disparos_estereo"], mez.disparos_estereo = modo, modo != "no"
        for _ in range(4):                                       # cada toma, con su copia
            p.reflejos.clear()
            c = p.son("disparo_pistola", vol=0.7)
            assert c.estereo is estereo and len(p.reflejos) == ecos, modo
            assert c.toma in mez.tomas["disparo_pistola"]        # el eco repite la misma, en mono y en su sitio
            assert not ecos or p.reflejos[0][6] == c.toma
        p.reflejos.clear()
        x, y = p.pos()
        assert p.son("disparo_pistola", xy=(x + 6, y)).estereo is False and len(p.reflejos) == 1      # el de otro, colocado y con su eco
    mez.tomas.pop("disparo_pistola")


def test_las_opciones_estan_en_el_menu(robot):
    partida(robot)
    for clave in ("ambiente_interiores", "disparos_estereo"):
        cambiar_opcion(robot, clave)


def _packs():
    """Las carpetas de los packs que lleven este juego: los de data y los componentes, si están en el repositorio."""
    extra = os.path.join(rutas.base(), "componentes_extra")
    todas = [os.path.join(rutas.PACKS, p) for p in ("realista", "alternativo", "retro", "envolvente")]
    todas += [os.path.join(extra, c, "pack") for c in ("sonidos_genny", "sonidos_modelado_fisico", "sonidos_alquimia")]
    return [c for c in todas if os.path.isdir(c)]


def test_los_packs_traen_los_interiores_en_estereo_y_el_tren_de_la_calle():
    import soundfile as sf
    assert len(_packs()) >= 4
    for carpeta in _packs():
        for nombre in sintesis_interiores.INTERIORES:
            d, sr = sf.read(os.path.join(carpeta, nombre + sintesis.FORMATO), always_2d=True)
            assert d.shape[1] == 2 and abs(d[:, 0] - d[:, 1]).max() > 0.01, (carpeta, nombre)
            assert abs(len(d) / sr - sf.info(os.path.join(rutas.PACKS, "por_defecto", nombre + sintesis.FORMATO)).duration) < 1, (carpeta, nombre)        # genny acorta la vuelta lo que funde en la costura
        for nombre in ("tren_pasa", "tren_ralenti"):
            assert sf.info(os.path.join(carpeta, nombre + sintesis.FORMATO)).duration > 7, (carpeta, nombre)


def test_los_disparos_de_modelado_fisico_tienen_cuerpo_y_van_en_estereo():
    """Sonaban a palomitas: casi todo por encima de 1500 Hz. Ahora el golpe grave pesa, hay cola y cada arma es distinta."""
    import numpy as np
    import soundfile as sf
    carpeta = os.path.join(rutas.base(), "componentes_extra", "sonidos_modelado_fisico", "pack")
    if not os.path.isdir(carpeta):
        pytest.skip("el componente no está en esta copia")
    centros = {}
    for archivo in sorted(os.listdir(carpeta)):
        arma = os.path.splitext(archivo)[0]
        if not arma.startswith("disparo_") or arma.endswith(("_lejos", "_interior")):
            continue
        d, sr = sf.read(os.path.join(carpeta, archivo), always_2d=True)
        assert d.shape[1] == 2 and abs(d[:, 0] - d[:, 1]).max() > 0.01, arma
        m = d.mean(axis=1)
        esp, f = np.abs(np.fft.rfft(m)) ** 2, np.fft.rfftfreq(len(m), 1 / sr)
        assert esp[f < 400].sum() / esp.sum() > 0.35, arma                 # antes, entre el 0 y el 47 por ciento
        assert esp[f > 1500].sum() / esp.sum() < 0.30, arma                # antes, hasta el 98
        assert len(d) / sr > 0.3, arma
        centros[arma] = (round(float((esp * f).sum() / esp.sum())), len(d))
    assert len(centros) >= 12 and len(set(centros.values())) == len(centros)
