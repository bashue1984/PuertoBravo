"""La H en las aeronaves: la radio con la torre de control (torre.py). En un helicóptero o una avioneta la H abre la radio
en vez de tocar el claxon; con la opción «el claxon, como antes», suena como siempre; en coche y en barco no cambia.
Permiso para despegar junto a un campo y lejos de él, con tráfico y sin él; para aterrizar, que marca el campo en el GPS;
el parte del tiempo, dónde estás y la emergencia, con avería y sin ella."""
import math
import re

import pygame
import pytest

from juego import config, torre
from juego.i18n import tr
from juego.menus import Menu
from ayudas import elegir, partida
from ayudas.menus import cambiar_opcion

AJ = torre.AJ


@pytest.fixture
def sonidos(monkeypatch):
    """Apunta el nombre de cada sonido que hace la partida."""
    oidos = []

    def poner(p):
        original = p.son

        def son(nombre, xy=None, **kw):
            oidos.append(nombre)
            return original(nombre, xy, **kw)
        monkeypatch.setattr(p, "son", son)
        return oidos
    return poner


def _vuelo(robot):
    return partida(robot, vuelo_real=True, vuelo_asistido=True, vuelo_combustible=True)


def _campos(p, tipo=None):
    return [l for l in p.mundo.lugares.values() if l.tipo in ("helipuerto", "aeropuerto") and (tipo is None or l.tipo == tipo)]


def _a_bordo(p, modelo, x, y):
    if p.j.veh:
        p.salir_vehiculo(forzado=True)
    x, y = p.mundo.punto_libre(x, y)
    p.j.x, p.j.y = p.mundo.punto_libre(x + 2, y)
    v = p.crear_vehiculo(modelo, x, y, 0, None)
    v.cerrado = False
    p._subir(v, False, callar=True)
    assert p.j.veh is v
    return v


def _en_campo(p, modelo="helicoptero"):
    campo = next(l for l in _campos(p, None if modelo == "helicoptero" else "aeropuerto"))
    x, y, _ = p.mundo.plaza_junto_a(campo)
    v = _a_bordo(p, modelo, x, y)
    p.vuelo_prep(v)
    assert math.hypot(campo.x - v.x, campo.y - v.y) <= AJ("radio_campo")
    return v, campo


def _lejos(p):
    """Un sitio de la localidad a más de 300 metros de cualquier campo."""
    for l in p.mundo.lugares.values():
        if all(math.hypot(c.x - l.x, c.y - l.y) > 300 for c in _campos(p)):
            return l.x, l.y
    raise AssertionError("no hay ningún sitio lejos de los campos")


def _volando(v, alt=200.0):
    v.fase, v.alt, v.vel = "vuelo", alt, 0.0


def _es(clave, texto):
    """¿Es `texto` una de las frases de `clave`, con sus huecos rellenos?"""
    for f in AJ.lista(clave):
        patron = "".join("(.+)" if re.fullmatch(r"\{\w+\}", t) else re.escape(t) for t in re.split(r"(\{\w+\})", f))
        if re.fullmatch(patron, texto, flags=re.S):
            return True
    return False


def _radio(robot, opcion):
    robot.tecla(pygame.K_h)
    m = robot.app.pila[-1]
    assert isinstance(m, Menu) and m.titulo.startswith(tr("Radio con la torre").split("{")[0]), robot.dicho()
    elegir(robot, opcion)
    assert robot.app.pila[-1] is robot.p
    return robot.p.sis.torre.ultima


# ====================================================================== la tecla
def test_la_h_en_una_aeronave_abre_la_torre_y_no_toca_el_claxon(robot, sonidos):
    p = _vuelo(robot)
    assert config.POR_DEFECTO["torre_h"] == "torre" and config.OPCIONES["torre_h"] == ["torre", "claxon"]
    v, campo = _en_campo(p)
    oidos = sonidos(p)
    robot.tecla(pygame.K_h)
    m = robot.app.pila[-1]
    assert isinstance(m, Menu) and campo.nombre in m.titulo
    assert "claxon" not in oidos and "emisora" in oidos
    textos = [o.texto for o in m.opciones]
    for t in ("Pedir permiso para despegar", "Pedir permiso para aterrizar", "Pedir el parte del tiempo", "Declarar emergencia", "Dónde estoy", "Cerrar la radio"):
        assert tr(t) in textos, textos
    assert all(o.ayuda for o in m.opciones[:-1])
    del oidos[:]
    robot.tecla(pygame.K_ESCAPE)                                # cerrar sin pedir nada: los pitidos de cierre
    assert robot.app.pila[-1] is p and oidos == ["emisora"]
    assert "claxon" not in oidos


def test_con_la_opcion_del_claxon_la_h_suena_como_antes(robot, sonidos):
    p = _vuelo(robot)
    r = cambiar_opcion(robot, "torre_h", deshacer=False)        # en Opciones, Movimiento y conducción, con su ayuda F1
    assert r.antes == "torre" and r.despues == "claxon" and r.ayuda and "claxon" in r.ayuda
    while robot.app.pila[-1] is not p:
        robot.tecla(pygame.K_ESCAPE)
    _en_campo(p)
    oidos = sonidos(p)
    robot.tecla(pygame.K_h)
    assert robot.app.pila[-1] is p and "claxon" in oidos and "emisora" not in oidos


@pytest.mark.parametrize("modelo", ["sedan", "lancha"])
def test_en_coche_y_en_barco_la_h_sigue_siendo_el_claxon(robot, sonidos, modelo):
    p = _vuelo(robot)
    _a_bordo(p, modelo, *p.pos())
    oidos = sonidos(p)
    robot.tecla(pygame.K_h)
    assert robot.app.pila[-1] is p and "claxon" in oidos and "emisora" not in oidos


# ====================================================================== despegar
def test_permiso_para_despegar_junto_a_un_campo(robot, monkeypatch):
    p = _vuelo(robot)
    monkeypatch.setitem(AJ.n, "trafico_pct", 0)
    v, campo = _en_campo(p)
    dicho = _radio(robot, tr("Pedir permiso para despegar"))
    assert _es("frases_despegue", dicho) and campo.nombre in dicho, dicho
    assert p.sis.torre.espera is None


def test_con_trafico_la_torre_te_hace_esperar_y_luego_te_llama(robot, monkeypatch):
    p = _vuelo(robot)
    for k, n in (("trafico_pct", 100), ("espera_min", 1), ("espera_max", 1)):
        monkeypatch.setitem(AJ.n, k, n)
    v, campo = _en_campo(p)
    dicho = _radio(robot, tr("Pedir permiso para despegar"))
    assert _es("frases_espera", dicho) and campo.nombre in dicho, dicho
    assert p.sis.torre.espera == {"t": 1.0, "campo": campo.id}
    dicho = _radio(robot, tr("Pedir permiso para despegar"))       # mientras esperas, sigues esperando
    assert _es("frases_sigue_esperando", dicho), dicho
    robot.frames(60)
    assert p.sis.torre.espera is None
    assert _es("frases_tras_espera", p.sis.torre.ultima) and campo.nombre in p.sis.torre.ultima, p.sis.torre.ultima


def test_lejos_de_un_campo_despegas_bajo_tu_responsabilidad(robot):
    p = _vuelo(robot)
    _a_bordo(p, "helicoptero", *_lejos(p))
    dicho = _radio(robot, tr("Pedir permiso para despegar"))
    assert _es("frases_fuera_zona", dicho), dicho


def test_en_el_aire_no_hace_falta_permiso_para_despegar(robot):
    p = _vuelo(robot)
    v, _ = _en_campo(p)
    _volando(v)
    assert _es("frases_ya_en_aire", _radio(robot, tr("Pedir permiso para despegar")))


# ====================================================================== aterrizar
def test_permiso_para_aterrizar_marca_el_campo_en_el_gps(robot):
    p = _vuelo(robot)
    v = _a_bordo(p, "helicoptero", *_lejos(p))
    p.vuelo_prep(v)
    _volando(v)
    cerca = min(_campos(p), key=lambda l: math.hypot(l.x - v.x, l.y - v.y))
    p.gps = None
    dicho = _radio(robot, tr("Pedir permiso para aterrizar"))
    assert _es("frases_aterrizaje", dicho) and cerca.nombre in dicho, dicho
    assert p.gps is not None and p.gps["nombre"] == cerca.nombre and p.gps["dest"] == (cerca.x, cerca.y)


def test_una_avioneta_solo_va_a_un_campo_con_pista(robot):
    p = _vuelo(robot)
    v = _a_bordo(p, "avioneta", *_lejos(p))
    p.vuelo_prep(v)
    _volando(v)
    p.gps = None
    dicho = _radio(robot, tr("Pedir permiso para aterrizar"))
    pistas = {l.nombre for l in _campos(p, "aeropuerto")}
    assert p.gps is not None and p.gps["nombre"] in pistas, (dicho, p.gps)


def test_en_tierra_no_se_pide_aterrizar(robot):
    p = _vuelo(robot)
    _en_campo(p)
    p.gps = None
    assert _es("frases_aterrizaje_en_tierra", _radio(robot, tr("Pedir permiso para aterrizar")))
    assert p.gps is None


# ====================================================================== emergencia
def test_emergencia_sin_averia_te_llaman_la_atencion(robot):
    p = _vuelo(robot)
    v = _a_bordo(p, "helicoptero", *_lejos(p))
    p.vuelo_prep(v)
    _volando(v)
    v.queroseno, v.salud = 100.0, v.salud_max
    p.gps = None
    dicho = _radio(robot, tr("Declarar emergencia"))
    assert _es("frases_en_vano", dicho), dicho
    assert p.gps is None


@pytest.mark.parametrize("que", ["averia", "combustible", "dano", "sin_motor"])
def test_emergencia_con_averia_te_guian_al_campo(robot, que):
    p = _vuelo(robot)
    v = _a_bordo(p, "helicoptero", *_lejos(p))
    p.vuelo_prep(v)
    _volando(v)
    if que == "averia":
        v.motor_roto = True
    elif que == "combustible":
        v.queroseno = 5.0
    elif que == "dano":
        v.salud = v.salud_max * 0.2
    else:
        v.fase = "sin_motor"
    cerca = min(_campos(p), key=lambda l: math.hypot(l.x - v.x, l.y - v.y))
    p.gps = None
    dicho = _radio(robot, tr("Declarar emergencia"))
    assert _es("frases_emergencia", dicho) and cerca.nombre in dicho, dicho
    assert AJ.lista("motivo_" + que)[0] in dicho
    assert p.gps is not None and p.gps["nombre"] == cerca.nombre


# ====================================================================== el parte y dónde estás
def test_el_parte_del_tiempo_dice_el_viento_y_la_noche(robot):
    p = _vuelo(robot)
    _en_campo(p)
    p.reloj = 23 * 60.0
    p.lluvia = True
    dicho = _radio(robot, tr("Pedir el parte del tiempo"))
    assert _es("frases_parte", dicho), dicho
    assert any(f in dicho for f in AJ.lista("parte_noche")) and any(f in dicho for f in AJ.lista("parte_lluvia")), dicho
    kmh, de = p.sis.torre.viento()
    assert torre.viento_txt(kmh, de) in dicho
    assert p.sis.torre.viento() == (kmh, de)                     # el mismo viento en toda la hora


def test_donde_estoy_dice_rumbo_altura_y_campo(robot):
    p = _vuelo(robot)
    v = _a_bordo(p, "helicoptero", *_lejos(p))
    p.vuelo_prep(v)
    _volando(v, 250.0)
    v.rumbo = 90.0
    dicho = _radio(robot, tr("Dónde estoy"))
    assert "250" in dicho and "090" in dicho, dicho
    cerca = min(_campos(p), key=lambda l: math.hypot(l.x - v.x, l.y - v.y))
    assert cerca.nombre in dicho


def test_repetir_lo_ultimo_que_dijo_la_torre(robot):
    p = _vuelo(robot)
    _en_campo(p)
    primero = _radio(robot, tr("Pedir el parte del tiempo"))
    assert _radio(robot, tr("Repetir lo último que dijo la torre")) == primero


def test_en_un_servidor_no_falla(robot):
    p = _vuelo(robot)
    _en_campo(p)
    p.en_servidor = True
    try:
        for op in ("Pedir el parte del tiempo", "Pedir permiso para despegar", "Dónde estoy"):
            assert _radio(robot, tr(op))
    finally:
        p.en_servidor = False
