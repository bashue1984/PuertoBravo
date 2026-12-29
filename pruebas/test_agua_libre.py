"""Agua física, identidad de vehículos y capacidades locales guardadas."""
import copy
import json

import pygame
import pytest

from juego import agua_libre as A, menus_lugares, realismo_vehiculos as RV, trucos_armas, sistemas
from juego.entidades import Persona
from juego.menus import Opcion
from pruebas.test_182_trucos import _partida, _poner
from pruebas.ayudas import elegir


def _puerto(p):
    return next(l for l in p.lugares.values()
                if l.mapa == p.mundo.id and l.tipo == "embarcadero"
                and p.lug(l.get("a_lugar")) is not None
                and p.mapas[p.lug(l.get("a_lugar")).mapa].tipo == "mar")


def _junto(p, l):
    if p.j.veh is not None:
        p.j.veh.x, p.j.veh.y = l.x, l.y
        p.j.veh.vel = 0.
    else:
        p.j.x, p.j.y = l.x, l.y


def _vehiculo(p, l, modelo="sedan"):
    v = p.crear_vehiculo(modelo, l.x, l.y, 0, None)
    p._subir(v, False, callar=True)
    _junto(p, l)
    return v


def _barco(p):
    l = _puerto(p)
    _junto(p, l)
    menus_lugares._zarpar(p, l, "lancha", propio={"modelo": "lancha", "nombre": "Propia", "salud": 100})
    return l, p.j.veh


def _x():
    return pygame.event.Event(pygame.KEYDOWN, key=pygame.K_x, mod=0, repeat=False)


def test_capacidades_apagadas_nativas_y_x_en_tierra(robot):
    p = _partida(robot)
    l = _puerto(p)
    v = _vehiculo(p, l)
    assert not p.truco("navegar_con_cualquiera") and not p.truco("sumergir_vehiculos")
    assert not A.zarpar(p, l) and not A.tecla(p, _x())
    assert p.j.veh is v and not A.opciones_embarcadero(p, l, Opcion)
    p.salir_vehiculo(forzado=True)
    _, barco = _barco(p)
    assert A.en_agua(p, barco)
    assert A.tecla(p, _x()) and A.profundidad(barco) == 0
    assert p.j.barco_actual is not None


@pytest.mark.parametrize("modelo", ["sedan", "autobus", "helicoptero", "ferro_regional", "lancha"])
def test_zarpar_y_atracar_transfiere_objeto_exacto_sin_modificar_modelo(robot, modelo):
    p = _partida(robot, vuelo_real=True)
    _poner(p, "navegar_con_cualquiera")
    l = _puerto(p)
    v = _vehiculo(p, l, modelo)
    base = copy.deepcopy(v.modelo)
    v.salud = 37.
    v._rv_id = "agua-identidad-unica"
    sistemas.poner(v, dict(getattr(v, "mejoras", {}), motor=1))
    assert A.zarpar(p, l, v)
    assert p.j.veh is v and v in p.vehiculos and p.mundo.tipo == "mar"
    assert v.salud == 37 and v._rv_id == "agua-identidad-unica" and v.modelo == base
    assert A.en_agua(p, v) and A.profundidad(v) == 0
    muelle = p.lug(l.get("a_lugar"))
    _junto(p, muelle)
    assert A.atracar(p, muelle, v)
    assert p.j.veh is v and v in p.vehiculos and not v.muerto and p.mundo.id == l.mapa
    assert v.salud == 37 and v.mejoras["motor"] == 1 and v.modelo == base
    assert not A.en_agua(p, v) and not getattr(v, "_agua_libre", False)


def test_callback_capturado_revalida_distancia_vehiculo_y_permiso(robot, monkeypatch):
    p = _partida(robot)
    _poner(p, "navegar_con_cualquiera")
    l = _puerto(p)
    v = _vehiculo(p, l)
    opcion = A.opciones_embarcadero(p, l, Opcion)[0]
    mapa = p.mundo.id
    v.x += 100
    opcion.accion()
    assert p.mundo.id == mapa and p.j.veh is v
    _junto(p, l)
    p.truco_alternar("navegar_con_cualquiera")
    opcion.accion()
    assert p.mundo.id == mapa
    _poner(p, "navegar_con_cualquiera")
    with monkeypatch.context() as m:
        m.setattr(p.app, "partida", object())
        opcion.accion()
        assert p.mundo.id == mapa and p.j.veh is v
    p.salir_vehiculo(forzado=True)
    otro = _vehiculo(p, l)
    opcion.accion()
    assert p.mundo.id == mapa and p.j.veh is otro and v in p.vehiculos


def test_muelle_nadar_sin_rescate_y_regreso_nativo(robot, monkeypatch):
    p = _partida(robot)
    l = _puerto(p)
    _junto(p, l)
    rescates = []
    monkeypatch.setattr(p, "naufragar", lambda *a, **k: rescates.append(True))
    assert A.nadar_desde(p, l)
    assert p.mundo.tipo == "mar" and p.j.veh is None and p.nadando and not rescates
    posicion = p.pos()
    p.nadar(.01)
    assert p.mundo.tipo == "mar" and p.pos() == posicion
    muelle = p.lug(l.get("a_lugar"))
    p.j.x, p.j.y = muelle.x, muelle.y
    assert p.nadar(.01) is True
    assert p.mundo.id == l.mapa and not p.nadando and not rescates


def test_submarino_aire_scuba_infinito_y_salida_por_agotamiento(robot):
    p = _partida(robot)
    _, v = _barco(p)
    _poner(p, "sumergir_vehiculos")
    assert A.tecla(p, _x()) and A.profundidad(v) == 5 and v.alt == -5
    p.aire = 100
    A.paso(p, 3)
    normal = p.aire
    assert normal == pytest.approx(90)
    p.j.equipo_buceo = True
    p.aire = 100
    A.paso(p, 3)
    assert p.aire > normal
    _poner(p, "aire_infinito")
    A.paso(p, 300)
    assert p.aire == 100 and A.profundidad(v) == 5
    p.truco_alternar("aire_infinito")
    p.j.equipo_buceo = False
    p.aire = .1
    A.paso(p, 1)
    assert A.profundidad(v) == 0 and v.alt == 0 and p.j.veh is v


def test_submersion_guardada_solo_vehiculo_real_y_retirar_truco_sube(robot):
    p = _partida(robot)
    _, v = _barco(p)
    _poner(p, "sumergir_vehiculos")
    A.tecla(p, _x())
    p.aire, p.aguante = 61., 73.
    d = json.loads(json.dumps(p.a_dict()))
    assert d["veh"]["agua_libre"]["profundidad"] == 5
    robot.app.empezar_partida(d)
    p = robot.p
    assert p.j.veh is not None and p.j.veh.alt == -5 and A.profundidad(p.j.veh) == 5
    assert p.aire == 61 and p.aguante == 73
    p.truco_alternar("sumergir_vehiculos")
    A.paso(p, .1)
    assert A.profundidad(p.j.veh) == 0
    normal = p.crear_vehiculo("lancha", *p.pos(), 0, None)
    assert "agua_libre" not in RV.guardar_vehiculo(normal, {})


@pytest.mark.parametrize("red", ["en_servidor", "online_activo", "es_anfitrion", "enlace"])
def test_agua_es_local_y_no_muta_en_red(robot, monkeypatch, red):
    p = _partida(robot)
    _poner(p, "navegar_con_cualquiera", "sumergir_vehiculos")
    l = _puerto(p)
    v = _vehiculo(p, l)
    mapa, posicion = p.mundo.id, p.pos()
    if red == "enlace":
        monkeypatch.setattr(p.app, red, object())
    else:
        monkeypatch.setattr(p, red, True if red == "en_servidor" else lambda: True)
    assert not A.zarpar(p, l, v) and not A.tecla(p, _x())
    A.paso(p, 1)
    assert p.mundo.id == mapa and p.pos() == posicion and p.j.veh is v


def test_posarse_solo_flotan_capacidad_o_proteccion_del_ocupante(robot):
    p = _partida(robot)
    _, barco = _barco(p)
    p.salir_vehiculo(forzado=True)
    v = p.crear_vehiculo("sedan", barco.x, barco.y, 0, None)
    p._subir(v, False, callar=True)
    assert not A.al_posarse(p, v)
    _poner(p, "vehiculo_indestructible")
    assert A.al_posarse(p, v) and A.en_agua(p, v)
    p.salir_vehiculo(forzado=True)
    assert not p.truco_veh_intacto(v) and not A.al_posarse(p, v)


def test_barco_de_inventario_conserva_el_atraque_nativo(robot):
    p = _partida(robot)
    l, v = _barco(p)
    muelle = p.lug(l.get("a_lugar"))
    _junto(p, muelle)
    v._agua_libre = True
    ficha = copy.deepcopy(p.j.barco_actual)
    assert ficha and not A.muelle(p, muelle)
    assert p.j.veh is v and p.j.barco_actual == ficha and v in p.vehiculos


@pytest.mark.parametrize("accion", ["vender", "salir"])
def test_salida_sumergida_conserva_cuerpo_altura_y_reservas_incluso_al_cargar(robot, accion):
    p = _partida(robot)
    _, v = _barco(p)
    _poner(p, "sumergir_vehiculos", "convertir_vehiculo")
    A.tecla(p, _x())
    v.profundidad, v.alt = 9., -9.
    p.aire, p.aguante = 37., 42.
    mapa, posicion = p.mundo.id, p.pos()
    if accion == "vender":
        robot.tecla(pygame.K_BACKQUOTE, pygame.KMOD_SHIFT)
        assert v.muerto and v not in p.vehiculos
    else:
        robot.tecla(pygame.K_f)
        elegir(robot, "No")
        assert not v.muerto and v in p.vehiculos and v.profundidad == 9 and v.alt == -9
    assert p.j.veh is None and p.mundo.id == mapa and p.pos() == posicion
    assert p.nadando and p.buceando and A.profundidad_jugador(p) == 9
    assert (p.aire, p.aguante) == (37., 42.)
    assert trucos_armas.posicion(p) == (*posicion, -9.)
    d = json.loads(json.dumps(p.a_dict()))
    robot.app.empezar_partida(d)
    p = robot.p
    assert p.j.veh is None and p.mundo.id == mapa and p.pos() == posicion
    assert p.nadando and p.buceando and A.profundidad_jugador(p) == 9
    assert (p.aire, p.aguante) == (37., 42.)
    robot.tecla(pygame.K_x)
    assert not p.buceando and A.profundidad_jugador(p) == 0 and trucos_armas.posicion(p)[2] == 0
    robot.tecla(pygame.K_x)
    assert p.buceando and A.profundidad_jugador(p) == A.PROFUNDIDAD
    assert p.aire == 37. and trucos_armas.posicion(p)[2] == -A.PROFUNDIDAD



def test_atracar_con_brujula_y_vecino_que_ya_no_tiene_coche_ni_reserva(robot):
    p = _partida(robot, movimiento_vehiculo="brujula", movimiento_agua="brujula")
    _poner(p, "navegar_con_cualquiera")
    l = _puerto(p)
    v = _vehiculo(p, l)
    assert A.zarpar(p, l, v)
    muelle = p.lug(l.get("a_lugar"))
    _junto(p, muelle)
    assert A.atracar(p, muelle, v)
    vecino = Persona("civil", l.x, l.y, "Vecino")
    registro = {"plaza": {"id": max(p.plazas_activas, default=0) + 1}, "fase": "reclamar"}
    reservas = dict(p.plazas_activas)
    p.sis.rutinas_vehiculos._sin_coche(registro, vecino, None)
    assert registro["fase"] == "sin_coche" and p.plazas_activas == reservas
    assert p.j.veh is v and p.mundo.id == l.mapa


def test_conducir_barcos_en_tierra_se_guarda_como_permiso_independiente(robot):
    from juego import trucos
    p = _partida(robot)
    assert not p.truco("barcos_en_tierra")
    _poner(p, "barcos_en_tierra")
    assert not p.truco("navegar_con_cualquiera") and not p.truco("sumergir_vehiculos")
    assert sum(t["id"] == "barcos_en_tierra" for t in trucos.de_categoria("vehiculos")) == 1
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    assert robot.p.truco("barcos_en_tierra")
    robot.p.cfg["permitir_trucos"] = False
    assert not robot.p.truco("barcos_en_tierra")
