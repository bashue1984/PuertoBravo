"""Controles cardinales en vehículos reales, por teclado y fotogramas."""
import math
import os
from pathlib import Path
import subprocess
import sys

import pygame
import pytest

from juego import agua_libre, conduccion_cardinal as CC, config, i18n, menus_juego
from juego.menus import Menu
from pruebas.ayudas.menus import _camino, _ir_a
from pruebas.test_171_calle import _al_descubierto
from pruebas.test_182_trucos import _partida
from pruebas.test_vuelo_libre import _hasta, _preparar


DIRECCIONES = [
    pytest.param(pygame.K_UP, 0., 0, 1, id="norte"),
    pytest.param(pygame.K_DOWN, 180., 0, -1, id="sur"),
    pytest.param(pygame.K_LEFT, 270., -1, 0, id="oeste"),
    pytest.param(pygame.K_RIGHT, 90., 1, 0, id="este"),
]


def _escenario(robot, medio="tierra", **ajustes):
    if medio == "aire":
        p, v = _preparar(robot, "helicoptero", **ajustes)
        robot.tecla(pygame.K_d)
        _hasta(robot, lambda: v.fase == "vuelo")
    elif medio == "agua":
        p, v = _preparar(robot, "lancha", **ajustes)
        p.cambiar_mapa("mar", 900, 900)
        assert agua_libre.al_posarse(p, v)
    else:
        opciones = dict(conduccion="asistida", sin_policia=True, piloto_gps=False)
        opciones.update(ajustes)
        p = _partida(robot, **opciones)
        _al_descubierto(p)
        v = p.crear_vehiculo("sedan", p.j.x, p.j.y, 0, None)
        p._subir(v, False, callar=True)
    for clave in ("movimiento_vehiculo", "movimiento_agua", "movimiento_aire"):
        p.cfg[clave] = "brujula"
    v.motor_apagado, v.arranque_hasta, v.vel = False, None, 0.
    return p, v


@pytest.mark.parametrize("medio", ["tierra", "agua", "aire"])
@pytest.mark.parametrize("tecla,rumbo,dx,dy", DIRECCIONES)
def test_flechas_cardinales_mueven_por_fisica_nativa(robot, medio, tecla, rumbo, dx, dy):
    p, v = _escenario(robot, medio)
    xy, alt = (v.x, v.y), getattr(v, "alt", 0.)
    robot.tecla(tecla)
    robot.frames(12, mantener=(tecla,), dt=.05)
    ex, ey = v.x - xy[0], v.y - xy[1]
    assert ex * dx + ey * dy > 0 and v.vel > 0
    assert abs(ex * dy - ey * dx) < 1e-6
    assert v.rumbo == pytest.approx(rumbo) and v.giro == 0
    assert getattr(v, "alt", 0.) == alt and p.j.veh is v
    assert v.vel <= p.velocidad_maxima(v)
    if medio == "agua":
        assert agua_libre.en_agua(p, v)
    if medio != "aire":
        assert not p.en_el_aire()


def test_simultaneas_tienen_desempate_cardinal_y_espacio_frena(robot):
    p, v = _escenario(robot)
    xy = v.x, v.y
    robot.frames(10, mantener=(pygame.K_UP, pygame.K_RIGHT), dt=.05)
    assert v.rumbo == 90.
    assert v.x > xy[0] and v.y == pytest.approx(xy[1])
    velocidad = v.vel
    robot.frames(1, mantener=(pygame.K_SPACE,), dt=.1)
    assert 0 <= v.vel < velocidad
    assert math.hypot(v.x - xy[0], v.y - xy[1]) < p.velocidad_maxima(v)


@pytest.mark.parametrize("conduccion", ["asistida", "libre"])
def test_giros_predeterminados_y_movimiento_a_pie_son_independientes(robot, conduccion):
    p, v = _escenario(robot, conduccion=conduccion)
    assert config.POR_DEFECTO["movimiento_vehiculo"] == "giro"
    p.cfg["movimiento_vehiculo"] = "giro"
    p.cfg["movimiento"] = "brujula"
    robot.frames(30)  # La conducción asistida termina su centrado nativo del carril.
    xy, rumbo = (v.x, v.y), v.rumbo
    robot.tecla(pygame.K_LEFT)
    robot.frames(5, mantener=(pygame.K_LEFT,))
    assert (v.x, v.y) == xy and v.rumbo == rumbo
    assert v.giro == (-1 if conduccion == "asistida" else 0)
    p.cfg["movimiento"] = "giro"
    p.cfg["movimiento_vehiculo"] = "brujula"
    robot.tecla(pygame.K_RIGHT)
    robot.frames(5, mantener=(pygame.K_RIGHT,))
    assert v.x > xy[0] and p.cfg["movimiento"] == "giro"


@pytest.mark.parametrize("causa", ["apagado", "sin_combustible"])
def test_no_mueve_con_motor_apagado_o_sin_combustible(robot, causa):
    p, v = _escenario(robot, combustible=True)
    if causa == "apagado":
        v.motor_apagado = True
    else:
        v.litros = 0.
    xy = v.x, v.y
    robot.frames(10, mantener=(pygame.K_LEFT,))
    assert (v.x, v.y) == xy and v.vel == 0


def test_desplazamiento_gasta_combustible_y_respeta_limite_real_del_mapa(robot):
    p, v = _escenario(robot, combustible=True)
    antes = p.litros(v)
    robot.frames(20, mantener=(pygame.K_RIGHT,), dt=.05)
    assert p.litros(v) < antes
    fuera = next(float(x) for x in range(0, -200, -1) if p.mundo.superficie(x, 90.) == "fuera")
    v.x, v.y, v.vel, v.rumbo = fuera + 1., 90., 8., 270.
    assert p.mundo.superficie(v.x, v.y) != "fuera"
    x, salud = v.x, v.salud
    robot.frames(1, mantener=(pygame.K_LEFT,), dt=.1)
    assert v.x == x and v.salud < salud and v.vel <= 0


def test_choque_real_no_se_salta_al_desplazarse_al_oeste(robot):
    p, v = _escenario(robot)
    otro = p.crear_vehiculo("sedan", v.x - 2, v.y, 0, None)
    v.rumbo, v.vel = 270., 10.  # Ya viaja al oeste: no es una orden de invertir la marcha.
    salud = v.salud, otro.salud
    robot.frames(1, mantener=(pygame.K_LEFT,), dt=.05)
    assert v.salud < salud[0] and otro.salud < salud[1]


def test_piloto_nativo_retoma_la_ruta_al_soltar_las_flechas(robot):
    p, v = _escenario(robot, piloto_gps=True)
    p.fijar_gps(v.x, v.y + 70, "La calle", callar=True)
    assert p.piloto_completo()
    xy = v.x, v.y
    robot.frames(20)
    assert (v.x, v.y) != xy and p.piloto_completo()
    robot.frames(1, mantener=(pygame.K_LEFT,))
    assert v.rumbo == 270.
    robot.frames(1)
    assert p.piloto_completo()


def test_el_pasajero_no_cambia_el_rumbo_del_chofer(robot):
    from pruebas.test_responsabilidad_chofer import _preparar as con_chofer
    p, v, _ = con_chofer(robot)
    p.cfg["movimiento_vehiculo"] = "brujula"
    assert p.chofer_conduce() and not CC.activo(p)
    rumbo = v.rumbo
    robot.tecla(pygame.K_LEFT)
    robot.frames(1, mantener=(pygame.K_LEFT,))
    assert p.chofer_conduce() and v.rumbo == rumbo


def test_configuracion_cardinal_se_guarda_sin_cambiar_el_modo_a_pie(tmp_path):
    ruta = tmp_path / "opciones.json"
    cfg = config.Config(str(ruta))
    cfg["movimiento_vehiculo"] = "brujula"
    cfg["movimiento"] = "giro"
    cfg.guardar()
    nueva = config.Config(str(ruta))
    assert nueva["movimiento_vehiculo"] == "brujula" and nueva["movimiento"] == "giro"


def test_f1_opcion_nativa_explica_y_cambia_solo_el_control_del_vehiculo(robot):
    app = robot.app
    bloques = menus_juego.opciones(app, abrir=False, construir=True)
    opcion = _camino(bloques, "movimiento_vehiculo")[-1]
    menu = Menu(app, "Vehicle movement", [opcion])
    app.abrir(menu)
    _ir_a(robot, menu, opcion, opcion.texto)
    pie = app.cfg["movimiento"]
    robot.tecla(pygame.K_F1)
    dicho = robot.dicho()
    if i18n.actual() == "en":
        assert "Vehicle movement" in opcion.texto and "Up drives north" in dicho
    else:
        assert "Movimiento en vehículos" in opcion.texto and "arriba conduce al norte" in dicho
    assert app.cfg["movimiento_vehiculo"] == "giro"
    robot.tecla(pygame.K_RIGHT)
    assert app.cfg["movimiento_vehiculo"] == "brujula" and app.cfg["movimiento"] == pie


def test_catalogo_ingles_usa_opcion_y_f1_reales():
    resultado = subprocess.run(
        [sys.executable, "-m", "pytest", __file__, "-q", "-k", "test_f1_opcion_nativa"],
        cwd=Path(__file__).resolve().parents[1],
        env=dict(os.environ, PUERTOBRAVO_IDIOMA="en", PYTHONIOENCODING="utf-8"),
        capture_output=True, text=True, encoding="utf-8", timeout=120)
    assert resultado.returncode == 0, resultado.stdout + resultado.stderr
    assert "1 passed" in resultado.stdout
