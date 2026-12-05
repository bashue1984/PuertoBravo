"""Equipos modestos (1.8.4, foro): elegir pack con las flechas sin esperar segundos en cada pulsación, cuántos sonidos a
la vez con prioridad para lo importante, el sonido de SDL que nadie usaba, las copias de OpenAL que no se soltaban, y el
modelo de IA local que arrancaba solo en un ordenador de 3,8 gigas sin AVX."""
import os

import numpy as np
import pygame
import pytest

from juego import audio, ia, menus_juego, packs, procesador, rutas, sintesis
from juego.menus import Menu


# ============================================================================ elegir pack
@pytest.fixture
def dos_packs():
    hechos = []
    for nombre in ("_modesto_a", "_modesto_b"):
        c = os.path.join(packs.carpeta_packs(), nombre)
        os.makedirs(c, exist_ok=True)
        for s in ("puerta_coche", "claxon", "menu_ok"):
            sintesis.escribir_wav(os.path.join(c, s + ".wav"), (np.random.RandomState(len(nombre)).randn(4000) * 0.2).astype(np.float32))
        hechos.append(c)
    yield [os.path.basename(c) for c in hechos]
    import shutil
    for c in hechos:
        shutil.rmtree(c, ignore_errors=True)


def _opcion_pack(robot):
    app = robot.app
    menus_juego.opciones(app)
    raiz = app.pila[-1]
    raiz.i = next(k for k, o in enumerate(raiz.opciones) if o.texto.startswith("Sonido y música"))
    robot.tecla(pygame.K_RETURN)
    m = app.pila[-1]
    m.i = next(k for k, o in enumerate(m.opciones) if o.texto.startswith("Pack de sonidos"))
    return m


def test_recorrer_los_packs_no_los_carga_y_se_carga_al_pararse(robot, dos_packs, monkeypatch):
    app = robot.app
    cargas = []
    original = packs.cargar
    monkeypatch.setattr(packs, "cargar", lambda mez, cfg: cargas.append(cfg["pack_sonidos"]) or original(mez, cfg))
    _opcion_pack(robot)
    for _ in range(4):
        robot.tecla(pygame.K_RIGHT)
    assert cargas == []                                          # antes: un pack entero cargado en cada pulsación
    assert any(c.nombre == menus_juego.MUESTRA_PACK for c in app.mez.canales)       # pero suena su muestra
    robot.frames(40)
    assert cargas == [app.cfg["pack_sonidos"]] and app.info_sonidos["pack"] == app.cfg["pack_sonidos"]
    assert "Pack de sonidos cargado" in robot.dicho()


def test_con_la_opcion_al_momento_como_antes(robot, dos_packs, monkeypatch):
    app = robot.app
    app.cfg["pack_cambio"] = "al_momento"
    cargas = []
    original = packs.cargar
    monkeypatch.setattr(packs, "cargar", lambda mez, cfg: cargas.append(cfg["pack_sonidos"]) or original(mez, cfg))
    _opcion_pack(robot)
    robot.tecla(pygame.K_RIGHT)
    robot.tecla(pygame.K_RIGHT)
    assert len(cargas) == 2


def test_lo_que_el_pack_sustituye_no_se_lee_de_serie(robot, dos_packs, monkeypatch):
    app = robot.app
    leidos = []
    original = sintesis.leer_audio
    monkeypatch.setattr(sintesis, "leer_audio", lambda ruta, *a, **k: leidos.append(os.path.normcase(str(ruta))) or original(ruta, *a, **k))
    app.cfg["pack_sonidos"] = dos_packs[0]
    app.recargar_sonidos()
    de_serie = os.path.normcase(packs.carpeta_defecto())
    leidos_serie = {os.path.splitext(os.path.basename(r))[0] for r in leidos if r.startswith(de_serie + os.sep)}
    assert "claxon" not in leidos_serie and "puerta_coche" not in leidos_serie and "disparo_pistola" in leidos_serie
    assert app.info_sonidos["del_pack"] == 3 and "claxon" in app.mez.sonidos and "disparo_pistola" in app.mez.sonidos
    app.cfg["pack_sonidos"] = ""
    app.recargar_sonidos()                                       # y al volver a los de serie, están todos
    assert "claxon" in app.mez.sonidos and app.info_sonidos["pack"] == ""


# ============================================================================ sonidos a la vez
def _mez(grado):
    m = audio.Mezclador(dispositivo=False)
    m.registrar("tic", np.zeros(SR_1, np.float32) + 0.1)
    m.registrar("disparo_pistola", np.zeros(SR_1, np.float32) + 0.1)
    m.registrar("baliza", np.zeros(SR_1, np.float32) + 0.1)
    m.poner_limite(grado)
    return m


SR_1 = audio.SR


def test_el_grado_minimo_limita_y_da_prioridad_a_lo_importante():
    m = _mez("minimo")
    for k in range(40):
        m.sonar("tic", xy=(5.0 + k, 0.0))
    activos = [c for c in m.canales if not c.fin]
    assert len(activos) == audio.LIMITES["minimo"][0]
    c = m.sonar("disparo_pistola", xy=(1.0, 0.0))                # un disparo cerca se oye aunque esté lleno
    assert not c.fin
    c = m.sonar("baliza", xy=(3.0, 0.0), cat="interfaz")         # y la orientación, siempre
    assert not c.fin
    normal = _mez("normal")
    for k in range(40):
        normal.sonar("tic", xy=(5.0 + k, 0.0))
    assert sum(not c.fin for c in normal.canales) == 40          # con normal, como antes


def test_el_motor_clasico_solo_mezcla_los_mas_fuertes():
    m = _mez("reducido")
    for k in range(40):
        m.sonar("tic", xy=(2.0 + k, 0.0), maxd=200)
    b = m.sonar("baliza", xy=(150.0, 0.0), maxd=200)            # una señal lejana y floja: aun así no se calla
    m.actualizar()
    callados = m._sobran(m.canales)
    assert len(callados) == len([c for c in m.canales if not c.fin]) - audio.LIMITES["reducido"][3]
    assert b not in callados
    mas_flojo = min((c for c in m.canales if c is not b), key=lambda c: max(c.gl_obj, c.gr_obj))
    assert mas_flojo in callados
    m.render(256)                                                # y mezclar con callados no rompe nada
    assert m._sobran([c for c in m.canales][:5]) == ()


def test_la_opcion_de_sonidos_a_la_vez_se_aplica_al_momento(robot):
    app = robot.app
    app.cfg["sonidos_a_la_vez"] = "reducido"
    app.aplicar_volumenes()
    assert app.mez.limites == audio.LIMITES["reducido"]


# ============================================================================ el fallo grave en un hilo nativo
def test_el_sonido_de_sdl_no_se_queda_abierto(app):
    """pygame.init() abría el sonido de SDL, con su hilo y su salida de Windows, que el juego no usa."""
    assert pygame.mixer.get_init() is None


def test_la_biblioteca_oficial_no_pide_avx():
    """Sin AVX, la oficial es la buena: solo pide hasta SSE4.2 (x86-64-v2); AVX2 lo usa solo si lo hay."""
    sin_avx = {"SSE3": True, "CX16": True, "SSSE3": True, "SSE4.1": True, "SSE4.2": True, "AVX": False, "AVX2": False}
    assert procesador.moderno({k: v for k, v in sin_avx.items()} | {n: True for n in procesador.NECESARIAS})
    try:
        from numpy._core._multiarray_umath import __cpu_baseline__
    except ImportError:
        pytest.skip("otra numpy")
    assert not any("AVX" in b for b in __cpu_baseline__)


def test_memoria_del_equipo():
    total, libre = procesador.memoria()
    if os.name == "nt":
        assert total and total > 0.5 and libre is not None and 0 <= libre <= total


# ============================================================================ la IA local en un equipo justo
def test_equipo_justo():
    avx = {"AVX": True}
    assert ia.equipo_justo((16.0, 8.0), avx) == []
    m = ia.equipo_justo((3.8, 1.3), {"AVX": False})
    assert len(m) == 2 and "3,8 gigas" in m[0] and "AVX" in m[1]
    assert "1,3 gigas" in ia.equipo_justo((8.0, 1.3), avx)[0]


class _AppFalsa:
    def __init__(self, **cfg):
        from juego.config import POR_DEFECTO
        self.cfg = dict(POR_DEFECTO, ia_activa=True, ia_servicio="auto", **cfg)
        self.dicho = []

    def decir(self, t, interrumpir=False):
        self.dicho.append(t)


@pytest.fixture
def local_falso(monkeypatch):
    arrancados = []
    monkeypatch.setattr(ia, "local_instalado", lambda: True)
    monkeypatch.setattr(ia, "arrancar_local", lambda *a, **k: arrancados.append(1) or True)
    monkeypatch.setattr(ia, "parar_local", lambda: None)
    return arrancados


def test_en_un_equipo_justo_no_arranca_solo_y_dice_por_que(local_falso, monkeypatch):
    monkeypatch.setattr(procesador, "memoria", lambda: (3.8, 1.3))
    monkeypatch.setattr(procesador, "instrucciones", lambda: {"AVX": False})
    monkeypatch.setitem(procesador.estado, "instrucciones", {})
    a = _AppFalsa()
    assert ia.al_abrir_el_juego(a) == "al_usar" and local_falso == []
    assert "no se ha arrancado solo" in a.dicho[0] and "3,8 gigas" in a.dicho[0] and "AVX" in a.dicho[0]
    a = _AppFalsa(ia_local_arranque="siempre")                    # con siempre, como antes
    assert ia.al_abrir_el_juego(a) == "arrancado" and local_falso == [1] and a.dicho == []


def test_en_un_equipo_holgado_arranca_y_con_al_usar_nunca(local_falso, monkeypatch):
    monkeypatch.setattr(procesador, "memoria", lambda: (16.0, 9.0))
    monkeypatch.setattr(procesador, "instrucciones", lambda: {"AVX": True})
    monkeypatch.setitem(procesador.estado, "instrucciones", {})
    assert ia.al_abrir_el_juego(_AppFalsa()) == "arrancado" and local_falso == [1]
    a = _AppFalsa(ia_local_arranque="al_usar")
    assert ia.al_abrir_el_juego(a) == "al_usar" and local_falso == [1] and a.dicho == []


# ============================================================================ las opciones
def test_las_opciones_nuevas_con_su_ayuda(robot):
    from juego.config import OPCIONES, POR_DEFECTO
    for k, serie, valores in (("pack_cambio", "al_pararse", ["al_pararse", "al_momento"]),
                              ("sonidos_a_la_vez", "normal", ["normal", "reducido", "minimo"]),
                              ("ia_local_arranque", "normal", ["normal", "siempre", "al_usar"]),
                              ("atascos_salida", "normal", ["normal", "rapido", "paciente", "no"])):
        assert POR_DEFECTO[k] == serie and OPCIONES[k] == valores
    app = robot.app
    menus_juego.opciones(app)
    todas = []

    def recoger(m):
        for o in m.opciones:
            todas.append(o)
            todas.extend(getattr(o, "hijas", None) or [])
    recoger(app.pila[-1])
    textos = {o.texto: o.ayuda for o in todas if o.texto}
    for empieza in ("Al elegir pack con las flechas, se carga", "Sonidos a la vez", "Salir de los atascos"):
        t = next((t for t in textos if t.startswith(empieza)), None)
        assert t and textos[t] and len(textos[t]) > 120, empieza
    from juego import menus_charla
    menus_charla.opciones_ia(app)
    m = app.pila[-1]
    assert isinstance(m, Menu)
    o = next(o for o in m.opciones if o.texto.startswith("El modelo local al abrir el juego"))
    assert len(o.ayuda) > 120
    antes = app.cfg["ia_local_arranque"]
    m.i = m.opciones.index(o)
    robot.tecla(pygame.K_RIGHT)
    assert app.cfg["ia_local_arranque"] != antes
