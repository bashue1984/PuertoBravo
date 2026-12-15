"""El GPS compartido en vehículos convertidos en aeronaves: mandos, combustible y rutas reales."""
import math

import pygame
import pytest

from juego import trucos_mundo as TM, vuelo as V
from pruebas.test_182_trucos import _partida, _poner
from pruebas.test_171_calle import _al_descubierto


BARCOS = ("lancha", "moto_agua", "pesquero", "lancha_rapida", "velero", "yate", "remolcador", "catamaran")


def _vuela(robot, modelo):
    p = _partida(robot, piloto_gps=True, vuelo_real=True, vuelo_combustible=True, sin_policia=True)
    robot.app.vuelo_en_pruebas = True
    _al_descubierto(p)
    v = p.crear_vehiculo(modelo, p.j.x, p.j.y, 0, None)
    p._subir(v, False, callar=True)
    if not v.modelo.get("vuela"):
        _poner(p, "volar_con_cualquiera")
    robot.frames(1)
    robot.tecla(pygame.K_d)  # This pilot fixture starts off-runway; direct D supplies real lift.
    for _ in range(600):
        robot.frames(1, mantener=(pygame.K_UP,))
        if v.fase == "vuelo":
            break
    assert v.fase == "vuelo" and v.alt >= V.AJ("alt_despegue")
    v.vel = 0.0
    return p, v


@pytest.mark.parametrize("modelo", ("sedan", "autobus", "camion", "moto", "bici") + BARCOS)
def test_piloto_compartido_lleva_cada_clase_y_todos_los_barcos_convertidos(robot, modelo):
    p, v = _vuela(robot, modelo)
    assert not p.truco("piloto_aviones") and not p.truco("piloto_barcos")
    original = v._truco_modelo
    assert p.modelos[modelo] is original and not original.get("vuela")
    # Ya lanzado en vuelo: el primer fotograma no lo recorta al antiguo 70 %.
    v.x, v.y = p.mundo.ancho * .25, p.mundo.alto * .5
    v.vel = float(v.modelo["vel_max"])
    p.fijar_gps(p.mundo.ancho * .75, v.y, "Tramo largo", radio=3, callar=True)
    xy = v.x, v.y
    robot.frames(1)
    assert v.vel == pytest.approx(v.modelo["vel_max"]) and (v.x, v.y) != xy
    v.vel = 0.0
    meta = (v.x + 32, v.y + 24)
    p.fijar_gps(*meta, "Destino aéreo de prueba", radio=3, callar=True)
    alt, combustible = v.alt, v.queroseno
    puntos = []
    for _ in range(600):
        robot.frames(1)
        puntos.append((v.x, v.y))
        if math.hypot(v.x - meta[0], v.y - meta[1]) <= 3:
            break
    assert math.hypot(v.x - meta[0], v.y - meta[1]) <= 3, (modelo, v.x, v.y, meta)
    assert len(set(puntos)) > 20 and v.alt == alt and v.queroseno < combustible
    robot.frames(15)
    assert abs(v.vel) < .01 and p.j.veh is v and v.fase == "vuelo"
    assert p.modelos[modelo] is original and not original.get("vuela")


def test_la_matriz_incluye_todos_los_tipos_de_barco_de_serie(app):
    from juego import mundo, rutas
    import os
    d = mundo._leer_json(os.path.join(rutas.base(), "data", "datos", "vehiculos.json"))
    assert {m["id"] for m in d["vehiculos"] if m.get("barco")} == set(BARCOS)


def test_piloto_convertido_altura_manual_cede_mandos_y_se_queda_sin_motor(robot):
    p, v = _vuela(robot, "sedan")
    p.fijar_gps(v.x + 160, v.y + 40, "Destino", radio=3, callar=True)
    antes = v.alt
    robot.frames(12, mantener=(pygame.K_d,))
    assert v.alt > antes and v.vel > 0
    rumbo = v.rumbo
    robot.frames(12, mantener=(pygame.K_LEFT,))
    assert v.rumbo != rumbo
    robot.tecla(pygame.K_y)
    assert not p.cfg["piloto_gps"]
    robot.frames(2)
    assert not v._truco_pilota
    robot.tecla(pygame.K_y)
    assert p.cfg["piloto_gps"] and "dirige el vehículo" in robot.dicho()
    v.queroseno = 0.00001
    robot.frames(1)
    assert v.fase == "sin_motor" and v.queroseno == 0
    xy, alt = (v.x, v.y), v.alt
    robot.frames(5)
    assert v.alt < alt and not TM.pilotar(p, v, .05, frozenset())


@pytest.mark.parametrize("modelo", ["helicoptero", "avioneta"])
def test_piloto_aeronave_nativa_conserva_su_opcion_separada(robot, modelo):
    p, v = _vuela(robot, modelo)
    p.cfg["piloto_todos"] = False      # desactivar la opción de serie de 1.8.7 para aislar el truco
    p.fijar_gps(v.x + 70, v.y + 20, "Campo", radio=4, callar=True)
    xy = v.x, v.y
    robot.frames(20)
    assert (v.x, v.y) == xy and TM.piloto_tipo(p, v) is None
    _poner(p, "piloto_aviones")
    robot.frames(30)
    assert (v.x, v.y) != xy and TM.piloto_tipo(p, v) == "aire"
    assert not p.truco("volar_con_cualquiera")


def test_piloto_convertido_respeta_destino_local_de_ruta_a_otro_mapa(robot):
    p, v = _vuela(robot, "autobus")
    origen = p.mundo.id
    lugar = next(l for l in p.lugares.values() if l.mapa != origen and p.mapas[l.mapa].tipo == "ciudad" and p.conexion_hacia(l.mapa))
    p.gps_a_lugar(lugar, callar=True)
    g = p.gps
    assert g["final"] == lugar.id and g["mapa"] == origen
    d0 = math.hypot(v.x - g["dest"][0], v.y - g["dest"][1])
    robot.frames(60)
    assert p.mundo.id == origen and p.gps["final"] == lugar.id
    assert math.hypot(v.x - g["dest"][0], v.y - g["dest"][1]) < d0
    xy = v.x, v.y
    g["mapa"] = lugar.mapa
    assert not TM.pilotar(p, v, .05, frozenset()) and (v.x, v.y) == xy


def test_piloto_apagado_y_coche_normal_siguen_las_reglas_de_tierra(robot):
    p = _partida(robot, conduccion="asistida", piloto_gps=True, sin_policia=True)
    _al_descubierto(p)
    v = p.crear_vehiculo("sedan", p.j.x, p.j.y, 1, None)
    p._subir(v, False, callar=True)
    p.fijar_gps(v.x + 70, v.y, "La calle", callar=True)
    assert TM.piloto_tipo(p, v) is None and p.piloto_completo()
    antes = v.x, v.y
    robot.frames(30)
    assert (v.x, v.y) != antes and not v.modelo.get("vuela")


def test_piloto_convertido_no_sale_de_los_limites_del_mapa(robot):
    p, v = _vuela(robot, "sedan")
    v.x, v.y = p.mundo.ancho - .1, p.mundo.alto / 2
    v.rumbo, v.vel = 90.0, v.modelo["vel_max"]
    p.fijar_gps(p.mundo.ancho + 100, v.y, "Fuera", callar=True)
    TM.pilotar(p, v, 2.0, frozenset())
    assert v.x <= p.mundo.ancho and v.y <= p.mundo.alto
