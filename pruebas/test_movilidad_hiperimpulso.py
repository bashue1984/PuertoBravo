"""Portable equipment uses real F landings, native destinations and crash fires."""
import copy
import json
import math

import pygame
import pytest

from juego import agua_libre as A, hiperimpulso as H, vuelo_libre as VL
from pruebas.test_171_calle import _oir
from pruebas.test_182_trucos import _poner
from pruebas.test_movilidad_aterrizaje import _aire, _patio
from pruebas.test_vuelo_libre import _preparar, _hasta


def _equipo(p):
    p.j.objetos[H.OBJETO] = 1
    p.cfg["vuelo_descenso"] = "hiperimpulso"
    assert H.disponible(p)


@pytest.mark.parametrize("modelo", ["helicoptero", "avioneta", "sedan", "lancha"])
@pytest.mark.parametrize("real", [False, True])
def test_f_con_unidad_portatil_aterriza_vertical_instantaneo_sin_cambiar_modelos(robot, modelo, real):
    p, v = _aire(robot, modelo, real)
    _equipo(p)
    _poner(p, VL.ATERRIZAJE)
    xy = _patio(p, v)
    modelos, modelo_ocupado = copy.deepcopy(p.modelos), v.modelo
    salud, fuel, litros = v.salud, v.queroseno, getattr(v, "litros", None)
    v.vel, v.rumbo, p._crucero = 35.0, 37.0, 12.0
    sonidos = _oir(p)
    robot.tecla(pygame.K_f)
    assert v.fase == "tierra" and v.alt == 0 and p.j.veh is v and p.pos() == xy
    assert v.vel == 0 and not p.crucero_activo() and "aterrizaje" in sonidos
    assert v.salud == salud and v.queroseno == fuel and getattr(v, "litros", None) == litros
    assert v.modelo is modelo_ocupado and p.modelos == modelos and not p.truco_veh_intacto(v)
    robot.frames(20)
    assert p.pos() == xy and v.alt == 0 and p.j.veh is v
    robot.tecla(pygame.K_d)
    robot.frames(1)
    assert v.alt > 0 and p.pos() == xy  # ordinary engine-powered takeoff remains available


@pytest.mark.parametrize("fase", ["despegue", "caida_libre", "sin_motor"])
def test_equipo_detiene_ascenso_o_caida_sin_necesitar_motor_ni_combustible(robot, fase):
    p, v = _preparar(robot)
    _equipo(p)
    robot.tecla(pygame.K_d)
    robot.frames(1)
    if fase != "despegue":
        _hasta(robot, lambda: v.fase == "vuelo")
        if fase == VL.FASE:
            p.cfg["vuelo_descenso"] = "caida"
            robot.tecla(pygame.K_f)
            robot.frames(2)
            assert v._vl_vel_caida > 0
            p.cfg["vuelo_descenso"] = "hiperimpulso"
        else:
            v.fase = "sin_motor"
    assert v.fase == fase and v.alt > 0
    v.motor_apagado, v.queroseno, v.litros = True, 0.0, 0.0
    xy, salud = p.pos(), v.salud
    robot.tecla(pygame.K_f)
    assert p.j.veh is v and v.alt == 0 and v.fase == "tierra" and p.pos() == xy
    assert v.salud == salud and v._vl_vel_caida == 0 and v._vl_tocados == set()
    assert v.motor_apagado and v.queroseno == 0 and v.litros == 0
    robot.tecla(pygame.K_d)
    robot.frames(1)
    assert v.alt == 0 and p.pos() == xy  # landing equipment does not power D


def test_sin_unidad_f_desciende_normalmente_y_no_cancela_una_caida_en_curso(robot):
    p, v = _aire(robot)
    p.cfg["vuelo_descenso"] = "hiperimpulso"
    assert not H.disponible(p)
    alt = v.alt
    robot.tecla(pygame.K_f)
    assert v.fase == "aterrizando" and v.alt == alt and p.j.veh is v
    assert "No tienes un hiperimpulsor disponible" in robot.dicho()
    robot.frames(1)
    assert 0 < v.alt < alt
    p.cfg["menu_bajar_vehiculo"] = False  # Probar el descenso sin detenerse a elegir si se guarda.
    _hasta(robot, lambda: p.j.veh is None)
    p._subir(v, False, callar=True)
    v.motor_apagado, v.arranque_hasta = False, None
    robot.tecla(pygame.K_d)
    _hasta(robot, lambda: v.fase == "vuelo")
    p.cfg["vuelo_descenso"] = "caida"
    robot.tecla(pygame.K_f)
    robot.frames(2)
    alt, velocidad = v.alt, v._vl_vel_caida
    p.cfg["vuelo_descenso"] = "hiperimpulso"
    robot.tecla(pygame.K_f)
    assert v.fase == VL.FASE and v.alt == alt and v._vl_vel_caida == velocidad
    robot.frames(1)
    assert v.alt < alt and v._vl_vel_caida > velocidad


def test_hiperimpulso_respeta_edificio_y_pista_y_no_simula_llegada_de_mision(robot):
    p, v = _aire(robot, "avioneta")
    _equipo(p)
    xy = _patio(p, v)
    alt = v.alt
    campo = next(l for l in p.mundo.lugares.values() if l.tipo == "aeropuerto")
    encargo = p.vuelo_trabajo = dict(veh=v, destino=campo.id, destino_mapa=p.mundo.id,
        origen=campo.id, n=0, dia=p.dia, paga=9999, propio=True, confort=0, que="Carga", km=1)
    dinero, salud = p.j.dinero, v.salud
    robot.tecla(pygame.K_f)
    assert v.alt == alt and v.fase == "vuelo" and p.pos() == xy
    assert "debajo hay un edificio" in robot.dicho()
    v.x, v.y = p.mundo.punto_libre(*xy)
    assert p._campo_cerca(v, pista=True) is None
    for _ in range(2):
        robot.tecla(pygame.K_f)
        assert v.alt == alt and v.fase == "vuelo" and v.salud == salud
    assert "El hiperimpulsor no sustituye la pista" in robot.dicho()
    _poner(p, VL.ATERRIZAJE)
    xy = p.pos()
    robot.tecla(pygame.K_f)
    assert v.alt == 0 and p.pos() == xy and p.j.veh is v and v.salud == salud
    assert p.vuelo_trabajo is encargo and p.j.dinero == dinero
    p.danar_vehiculo(v, 10, responsable=False)
    assert v.salud < salud  # portable equipment never grants vehicle immunity


def test_hiperimpulso_en_pista_real_conserva_la_entrega_nativa(robot):
    p, v = _aire(robot, "avioneta")
    _equipo(p)
    campo = next(l for l in p.mundo.lugares.values() if l.tipo == "aeropuerto")
    candidatos = [(float(x), float(y)) for x in range(int(campo.x) - 50, int(campo.x) + 51, 5)
                  for y in range(int(campo.y) - 50, int(campo.y) + 51, 5)
                  if p.mundo.transitable(x, y) and math.hypot(x - campo.x, y - campo.y) < 60]
    v.x, v.y = p.j.x, p.j.y = min(candidatos, key=lambda xy: math.hypot(xy[0] - campo.x, xy[1] - campo.y))
    assert p._campo_cerca(v, pista=True) is campo and p._campo_cerca(v) is campo
    p.vuelo_trabajo = dict(veh=v, destino=campo.id, destino_mapa=p.mundo.id,
        origen=campo.id, n=0, dia=p.dia, paga=9999, propio=True, confort=0, que="Carga", km=1)
    dinero, xy = p.j.dinero, p.pos()
    robot.tecla(pygame.K_f)
    assert v.alt == 0 and p.j.veh is v and p.pos() == xy
    assert p.vuelo_trabajo is None and p.j.dinero > dinero
    assert p.j.stats["vuelos_comerciales"] == 1


def test_hiperimpulso_rechazado_no_borra_dano_de_aterrizaje_forzoso_en_curso(robot):
    p, v = _aire(robot, "avioneta")
    xy = _patio(p, v)
    v.x, v.y = p.mundo.punto_libre(*xy)
    assert p._campo_cerca(v, pista=True) is None
    robot.p.cfg["menu_bajar_vehiculo"] = False  # salida directa, sin la pregunta del inventario
    robot.tecla(pygame.K_f)
    robot.tecla(pygame.K_f)
    assert v.fase == "aterrizando" and v.forzoso
    _equipo(p)
    alt, salud = v.alt, v.salud
    robot.tecla(pygame.K_f)
    assert v.alt == alt and v.fase == "aterrizando" and v.forzoso
    _hasta(robot, lambda: p.j.veh is None)
    assert v.salud < salud and v.alt == 0


@pytest.mark.parametrize("modelo", ["helicoptero", "lancha"])
def test_hiperimpulso_al_mar_respeta_flotacion_y_no_concede_buceo(robot, modelo):
    p, v = _aire(robot, modelo)
    _equipo(p)
    _poner(p, VL.ATERRIZAJE)
    p.cambiar_mapa("mar", 900, 900)
    v.fase, v.alt, v.vel = "vuelo", 50.0, 0.0
    xy, salud = p.pos(), v.salud
    assert p.mundo.superficie(*xy) == "agua"
    if modelo == "helicoptero":
        robot.tecla(pygame.K_f)
        assert v.alt == 50 and v.fase == "vuelo" and not A.en_agua(p, v)
        assert "No puedes posarte sobre el mar" in robot.dicho()
        _poner(p, "navegar_con_cualquiera")
    robot.tecla(pygame.K_f)
    assert p.j.veh is v and v.alt == 0 and v.fase == "tierra" and p.pos() == xy
    assert A.en_agua(p, v) and not A.puede_sumergir(p, v) and v.salud == salud
    robot.tecla(pygame.K_x)
    assert v.alt == 0 and A.profundidad(v) == 0
    robot.tecla(pygame.K_d)
    robot.frames(1)
    assert v.alt > 0 and not A.en_agua(p, v)


def test_guardar_equipo_y_aterrizaje_conserva_identidad_y_funciona_en_otro_vehiculo(robot):
    p, v = _aire(robot, "sedan")
    _equipo(p)
    _poner(p, VL.ATERRIZAJE)
    xy = _patio(p, v)
    robot.tecla(pygame.K_f)
    d = json.loads(json.dumps(p.a_dict()))
    ident = v._rv_id
    robot.app.empezar_partida(d)
    p, nuevo = robot.p, robot.p.j.veh
    assert p.cfg["vuelo_descenso"] == "hiperimpulso" and H.disponible(p)
    assert nuevo is not v and nuevo._rv_id == ident and p.pos() == xy and nuevo.alt == 0
    nuevo.x, nuevo.y = p.mundo.punto_libre(*xy)
    p.salir_vehiculo()
    otro = p.crear_vehiculo("helicoptero", p.j.x, p.j.y, 0, None)
    p._subir(otro, False, callar=True)
    otro.motor_apagado, otro.arranque_hasta = False, None
    robot.tecla(pygame.K_d)
    robot.frames(1)
    assert otro.alt > 0 and H.disponible(p)
    xy = p.pos()
    robot.tecla(pygame.K_f)
    assert otro.alt == 0 and p.j.veh is otro and p.pos() == xy
    assert p.j.objetos[H.OBJETO] == 1  # the unit follows the player, not one vehicle


@pytest.mark.parametrize("isla", [False, True])
@pytest.mark.parametrize("bomberos", [False, True])
def test_caida_sobre_isla_deja_restos_ardiendo_pero_mar_abierto_no(robot, isla, bomberos):
    p, v = _preparar(robot, bomberos_acuden=bomberos)
    # Native crash damage followed by the first real fire tick must not send
    # this observer to hospital and unload the scene before checking wreckage.
    # Ordinary armour still takes damage; no player/vehicle immunity is enabled.
    p.j.blindaje = 100.0
    p.cambiar_mapa("mar", 900, 900)
    mapa, salud, blindaje = p.mundo, p.j.salud, p.j.blindaje
    if isla:
        terreno = p.mundo.islas[0]
        v.x, v.y = p.j.x, p.j.y = float(terreno["x"]), float(terreno["y"])
    xy = p.pos()
    assert p.mundo.superficie(*xy) == ("arena" if isla else "agua")
    assert not any(p.truco(k) for k in ("fuego_propagable", "armas_incendio", "minas"))
    assert not p.truco_veh_intacto(v)
    p.cfg["vuelo_descenso"] = "caida"
    v.fase, v.alt, v.vel = "vuelo", 40.0, 0.0
    sonidos = _oir(p)
    robot.tecla(pygame.K_f)
    _hasta(robot, lambda: v.muerto)
    assert v not in p.vehiculos and p.j.veh is None and "explosion" in sonidos
    assert p.mundo is mapa and not p.transicion
    assert 0 < p.j.salud < salud and 0 <= p.j.blindaje < blindaje
    fuegos = [f for f in p.vc_fuegos if math.hypot(f["x"] - xy[0], f["y"] - xy[1]) < 1]
    assert bool(fuegos) is isla
    assert p.vc_bomberos is None  # road firefighters cannot teleport onto an island
    if isla:
        fuego = fuegos[0]
        assert not fuego.get("persistente") and fuego["fuerza"] > 0 and fuego["t"] > 0
        p.j.x, p.j.y = xy
        fuego["t_quema"] = 0.0
        salud, blindaje = p.j.salud, p.j.blindaje
        p._vc_fuegos_paso(.25)
        assert p.mundo is mapa and 0 < p.j.salud < salud and p.j.blindaje <= blindaje
        antes = fuego["t"]
        p.j.x, p.j.y = 900, 900
        p._vc_fuegos_paso(.25)
        assert fuego in p.vc_fuegos and fuego["t"] < antes
