"""Actual F/D and save/load paths for exact-position landings on native geometry."""
import copy
import json
import math

import pygame
import pytest

from juego import agua_libre as A, vuelo_libre as VL
from pruebas.test_182_trucos import _poner
from pruebas.test_vuelo_libre import _preparar, _hasta


def _patio(p, v):
    # The city represents building interiors/courtyards as blocked block centres.
    # Use that real geometry, away from every airport, without replacing its methods.
    campos = [l for l in p.mundo.lugares.values() if l.tipo in ("aeropuerto", "helipuerto")]
    xy = next((float(x), float(y)) for x in range(45, int(p.mundo.ancho), 90)
              for y in range(45, int(p.mundo.alto), 90)
              if p.mundo.superficie(x, y) == "pared"
              and all(math.hypot(l.x - x, l.y - y) > 100 for l in campos))
    v.x, v.y = p.j.x, p.j.y = xy
    assert not p.mundo.transitable(*xy) and p.mundo.punto_libre(*xy) != xy
    assert p._campo_cerca(v) is None
    return xy


def _aire(robot, modelo="helicoptero", real=True):
    p, v = _preparar(robot, modelo, real=real, conduccion="asistida")
    robot.tecla(pygame.K_d)
    _hasta(robot, lambda: v.fase == "vuelo")
    assert p.en_el_aire()
    return p, v


@pytest.mark.parametrize("modelo", ["helicoptero", "avioneta", "sedan", "lancha"])
@pytest.mark.parametrize("real", [False, True])
def test_f_aterriza_en_patio_sin_mover_el_punto_ni_salir_y_d_despega(robot, modelo, real):
    p, v = _aire(robot, modelo, real)
    _poner(p, VL.ATERRIZAJE)
    xy = _patio(p, v)
    modelos = copy.deepcopy(p.modelos)
    modelo_ocupado, salud = v.modelo, v.salud
    v.vel, v.rumbo = 2.0, 37.0  # permitted residual speed must not drift during this landing
    p._crucero = 12.0
    robot.tecla(pygame.K_f)
    assert v.fase == "aterrizando" and v.vel == 0 and not v.forzoso
    _hasta(robot, lambda: v.fase == "tierra")
    robot.frames(30)
    assert p.j.veh is v and p.pos() == (v.x, v.y) == xy
    assert v.alt == 0 and not p.en_el_aire() and v.salud == salud
    assert v.modelo is modelo_ocupado and p.modelos == modelos
    assert not p.crucero_activo() and not p.modo_asistido()
    robot.tecla(pygame.K_f)
    assert p.j.veh is v and p.pos() == xy  # no native exit-to-nearest-street snap
    assert "permanece a bordo" in robot.dicho()
    robot.tecla(pygame.K_d)
    robot.frames(1)
    assert v.fase in ("despegue", "vuelo") and v.alt > 0 and p.pos() == xy


@pytest.mark.parametrize("modelo", ["avioneta", "sedan"])
@pytest.mark.parametrize("durante", [False, True])
def test_guardar_recargar_conserva_cheat_identidad_y_patio_en_descenso_o_tierra(robot, modelo, durante):
    p, v = _aire(robot, modelo)
    _poner(p, VL.ATERRIZAJE)
    xy = _patio(p, v)
    robot.tecla(pygame.K_f)
    if durante:
        robot.frames(2)
    else:
        _hasta(robot, lambda: v.fase == "tierra")
    d = json.loads(json.dumps(p.a_dict()))
    assert d["vuelo_ocupado"]["aqui"] is True
    ident, alt = d["vuelo_ocupado"]["id"], v.alt
    robot.app.empezar_partida(d)
    p, nuevo = robot.p, robot.p.j.veh
    assert p.truco_guardado(VL.ATERRIZAJE) and p.truco(VL.ATERRIZAJE)
    assert nuevo is not v and nuevo._rv_id == ident and p.pos() == xy and nuevo.alt == alt
    _hasta(robot, lambda: nuevo.fase == "tierra")
    robot.frames(20)
    assert p.j.veh is nuevo and p.pos() == xy and nuevo.alt == 0
    robot.tecla(pygame.K_d)
    robot.frames(1)
    assert nuevo.alt > 0 and p.pos() == xy


def test_apagado_de_serie_conserva_edificio_prohibido_y_avioneta_forzosa(robot):
    p, v = _aire(robot, "avioneta")
    assert not p.truco_guardado(VL.ATERRIZAJE) and not p.truco(VL.ATERRIZAJE)
    _patio(p, v)
    robot.p.cfg["menu_bajar_vehiculo"] = False  # salida directa, sin la pregunta del inventario
    robot.tecla(pygame.K_f)
    assert v.fase == "vuelo" and "debajo hay un edificio" in robot.dicho()
    v.x, v.y = p.mundo.punto_libre(v.x, v.y)
    assert p._campo_cerca(v, pista=True) is None
    salud = v.salud
    robot.tecla(pygame.K_f)
    assert v.fase == "vuelo" and "Aquí no hay pista" in robot.dicho()
    robot.tecla(pygame.K_f)
    _hasta(robot, lambda: p.j.veh is None)
    assert v.alt == 0 and v.salud < salud


def test_mar_necesita_permiso_separado_y_no_concede_inmersion(robot):
    p, v = _aire(robot)
    _poner(p, VL.ATERRIZAJE)
    p.cambiar_mapa("mar", 900, 900)
    v.fase, v.alt, v.vel = "vuelo", 30.0, 0.0
    xy = p.pos()
    assert p.mundo.superficie(*xy) == "agua" and not A.puede_navegar(p, v)
    robot.tecla(pygame.K_f)
    assert v.fase == "vuelo" and p.pos() == xy and not A.en_agua(p, v)
    assert "No puedes posarte sobre el mar" in robot.dicho()
    _poner(p, "navegar_con_cualquiera")
    robot.tecla(pygame.K_f)
    _hasta(robot, lambda: v.fase == "tierra")
    assert p.j.veh is v and p.pos() == xy and A.en_agua(p, v)
    assert not VL.aterrizado_aqui(p, v) and not A.puede_sumergir(p, v)
    robot.tecla(pygame.K_x)
    assert A.profundidad(v) == 0 and v.alt == 0
    robot.tecla(pygame.K_d)
    robot.frames(1)
    assert v.alt > 0 and not A.en_agua(p, v)


@pytest.mark.parametrize("modelo", ["helicoptero", "lancha"])
def test_arena_de_isla_es_tierra_no_flotacion_ni_buceo(robot, modelo):
    p, v = _aire(robot, modelo)
    _poner(p, VL.ATERRIZAJE)
    p.cambiar_mapa("mar", 900, 900)
    isla = p.mundo.islas[0]
    xy = float(isla["x"]), float(isla["y"])
    v.x, v.y = p.j.x, p.j.y = xy
    v.fase, v.alt, v.vel = "vuelo", 30.0, 0.0
    assert p.mundo.superficie(*xy) == "arena"
    robot.p.cfg["menu_bajar_vehiculo"] = False  # salida directa, sin la pregunta del inventario
    robot.tecla(pygame.K_f)
    _hasta(robot, lambda: v.fase == "tierra")
    assert p.j.veh is v and p.pos() == xy and not A.en_agua(p, v)
    assert not A.puede_sumergir(p, v)
    robot.tecla(pygame.K_f)
    assert p.j.veh is None and p.pos() == xy and A.tierra_firme(p)
    assert not p.nadando and not p.buceando and (v.x, v.y) == xy
    robot.frames(2)
    assert p.j.veh is None and p.pos() == xy and not p.nadando
    robot.tecla(pygame.K_f)
    assert p.j.veh is v and p.pos() == xy
    v.motor_apagado, v.arranque_hasta = False, None
    robot.tecla(pygame.K_d)
    robot.frames(1)
    assert v.alt > 0 and p.pos() == xy


def test_f_cambia_de_convertido_y_d_despega_sin_fotograma_intermedio(robot):
    from pruebas.test_vuelo_libre import _preparar
    p, anterior = _preparar(robot, "sedan")
    assert p.tr_volador is anterior and anterior.modelo is not p.modelos["sedan"]
    robot.p.cfg["menu_bajar_vehiculo"] = False  # salida directa, sin la pregunta del inventario
    robot.tecla(pygame.K_f)
    assert p.j.veh is None and p.tr_volador is anterior
    siguiente = p.crear_vehiculo("autobus", p.j.x, p.j.y, 0, None)
    siguiente.propio = True
    p.ultimo_veh = None
    robot.tecla(pygame.K_f)
    assert p.j.veh is siguiente and p.tr_volador is anterior
    siguiente.motor_apagado, siguiente.arranque_hasta = False, None
    xy = p.pos()
    robot.tecla(pygame.K_d)
    assert p.tr_volador is siguiente and siguiente.fase == "despegue"
    assert anterior.modelo is p.modelos["sedan"] and anterior.alt == 0
    assert siguiente.modelo is not p.modelos["autobus"] and not p.modelos["autobus"].get("vuela")
    robot.frames(1)
    assert siguiente.alt > 0 and p.pos() == xy and p.j.veh is siguiente


def test_posarse_fuera_de_pista_no_paga_vuelo_ni_protege_ni_arranca_sin_motor(robot):
    p, v = _aire(robot, "avioneta")
    _poner(p, VL.ATERRIZAJE)
    xy = _patio(p, v)
    campo = next(l for l in p.mundo.lugares.values() if l.tipo == "aeropuerto")
    encargo = p.vuelo_trabajo = dict(veh=v, destino=campo.id, destino_mapa=p.mundo.id,
        origen=campo.id, n=0, dia=p.dia, paga=9999, propio=True, confort=0, que="Carga", km=1)
    dinero, salud = p.j.dinero, v.salud
    robot.tecla(pygame.K_f)
    _hasta(robot, lambda: v.fase == "tierra")
    assert p.vuelo_trabajo is encargo and p.j.dinero == dinero
    assert v.salud == salud and not p.truco_veh_intacto(v)
    p.danar_vehiculo(v, 10, responsable=False)
    assert v.salud < salud
    v.motor_apagado = True
    robot.tecla(pygame.K_d)
    robot.frames(1)
    assert v.alt == 0 and p.j.veh is v and p.pos() == xy


def test_caida_libre_sigue_explotando_con_aterrizar_donde_sea(robot):
    p, v = _aire(robot)
    _poner(p, VL.ATERRIZAJE)
    p.cfg["vuelo_descenso"] = "caida"
    robot.tecla(pygame.K_f)
    assert v.fase == VL.FASE and not VL.aterrizado_aqui(p, v)
    _hasta(robot, lambda: v.muerto)
    assert v not in p.vehiculos and p.j.veh is None


def test_quitar_vuelo_y_aterrizaje_en_patio_conserva_modelo_nativo_y_posicion_al_recargar(robot):
    p, v = _aire(robot, "sedan")
    _poner(p, VL.ATERRIZAJE)
    xy = _patio(p, v)
    robot.tecla(pygame.K_f)
    _hasta(robot, lambda: v.fase == "tierra")
    p.truco_alternar("volar_con_cualquiera")
    p.truco_alternar(VL.ATERRIZAJE)
    robot.frames(2)
    assert p.j.veh is v and p.pos() == xy and v.modelo is p.modelos["sedan"]
    assert p.tr_volador is None and not v.modelo.get("vuela")
    d = json.loads(json.dumps(p.a_dict()))
    assert d["vuelo_ocupado"]["aqui"] is True and d["vuelo_ocupado"]["convertido"] is False
    ident = v._rv_id
    robot.app.empezar_partida(d)
    p, nuevo = robot.p, robot.p.j.veh
    robot.frames(20)
    assert nuevo._rv_id == ident and p.pos() == xy and nuevo.modelo is p.modelos["sedan"]
    assert not p.truco("volar_con_cualquiera") and not p.truco(VL.ATERRIZAJE)
    assert p.tr_volador is None and not nuevo.modelo.get("vuela") and nuevo.alt == 0
    robot.tecla(pygame.K_d)
    robot.frames(1)
    assert nuevo.alt == 0 and p.pos() == xy and not p.en_el_aire()
    robot.tecla(pygame.K_f)
    assert p.j.veh is nuevo and p.pos() == xy
    assert "activa primero Volar con cualquier vehículo" in robot.dicho()


@pytest.mark.parametrize("modelo", ["lancha", "sedan"])
def test_muelles_nativos_siguen_en_agua_y_atracan_tras_validar_superficie(robot, modelo):
    from pruebas.test_agua_libre import _puerto, _junto, _vehiculo
    from pruebas.test_182_trucos import _partida
    p = _partida(robot)
    if modelo == "sedan":
        _poner(p, "navegar_con_cualquiera")
    puerto = _puerto(p)
    v = _vehiculo(p, puerto, modelo)
    assert A.zarpar(p, puerto, v) and A.en_agua(p, v)
    for muelle in [l for l in p.mundo.lugares.values() if l.tipo == "muelle"]:
        _junto(p, muelle)
        assert p.mundo.superficie(v.x, v.y) == "agua" and A.en_agua(p, v)
    destino = p.lug(puerto.get("a_lugar"))
    _junto(p, destino)
    assert A.atracar(p, destino, v) and p.j.veh is v and p.mundo.id == puerto.mapa
