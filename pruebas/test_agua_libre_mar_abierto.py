"""El paso a alta mar con vehículos físicos, nadando y en vuelo personal."""
import pygame
import pytest

from juego import agua_libre as A, combustible, menus_lugar, movilidad_personal as MP
from pruebas.test_182_trucos import _partida, _poner
from pruebas.test_agua_libre import _junto, _puerto, _vehiculo
from pruebas.test_movilidad_personal import _elevar


def _zarpar(robot, modelo="sedan"):
    p = _partida(robot, mar_abierto="normal", piratas="normal")
    _poner(p, "navegar_con_cualquiera")
    puerto = _puerto(p)
    v = _vehiculo(p, puerto, modelo)
    assert A.zarpar(p, puerto, v)
    _junto(p, p.lug("mar_altura"))
    return p, v


@pytest.mark.parametrize("por_menu", [True, False])
def test_paso_doble_con_vehiculo_fisico_conserva_deposito(robot, por_menu):
    p, v = _zarpar(robot)
    v.litros = 7.
    capacidad = combustible.capacidad(v)
    if por_menu:
        menus_lugar.lugar(p, p.lug("mar_altura"))
    else:
        v.x, v.y, v.vel, v.rumbo = 1200., .1, 12., 180.
        antes = p.j.stats["metros_coche"]
        p.cfg["movimiento_agua"] = "brujula"
        p.app.teclas.add(pygame.K_DOWN)
        try:
            p.conducir(.05)
        finally:
            p.app.teclas.discard(pygame.K_DOWN)
        assert p.j.stats["metros_coche"] - antes < 1
    assert p.mundo.id == "alta_mar" and p.j.veh is v and A.en_agua(p, v)
    assert not getattr(v, "gasoleo_mar", False)
    assert combustible.capacidad(v) == capacidad and v.litros == 7.
    _junto(p, p.lug("am_recalada"))
    menus_lugar.lugar(p, p.lug("am_recalada"))
    assert p.mundo.id == "mar" and p.j.veh is v and A.en_agua(p, v)


def test_ni_un_aparato_en_vuelo_ni_un_conductor_ajeno_pasan_por_mar(robot):
    p, v = _zarpar(robot, "helicoptero")
    v.alt = 50.
    menus_lugar.lugar(p, p.lug("mar_altura"))
    assert not p.sis.mar_abierto.borde(v, 1200, -1, "fuera")
    assert p.mundo.id == "mar" and p.j.veh is v
    otro = p.crear_vehiculo("lancha", v.x, v.y, 0, None)
    assert not p.sis.mar_abierto.borde(otro, 1200, -1, "fuera")


def test_cala_cerrada_al_anfibio_y_remolque_conserva_el_vehiculo(robot):
    p, v = _zarpar(robot)
    assert p.sis.mar_abierto.borde(v, 1200, -1, "fuera")
    cala = p.lug("am_cala")
    _junto(p, cala)
    assert not p.sis.piratas.deja_atracar()
    assert not A.atracar(p, cala, v)
    p.j.dinero = 5000
    assert p.sis.mar_abierto.remolcar()
    assert p.mundo.tipo != "mar" and p.j.veh is v and v in p.vehiculos
    assert not v.muerto and not v._agua_libre and v.alt == 0


@pytest.mark.parametrize("punto", ["am_recalada", "am_cala"])
def test_aterrizar_y_nadar_no_usa_una_recalada_ni_la_cala(robot, punto):
    p = _partida(robot, mar_abierto="normal")
    _poner(p, MP.CHEAT)
    l = p.lug(punto)
    p.cambiar_mapa(l.mapa, l.x, l.y)
    _elevar(robot, "libre")
    assert MP.aterrizar(p)
    robot.frames(80, dt=.05)
    assert p.nadando and p.mundo.id == "alta_mar"
    p._agua_entrada = None
    assert not A.nadar(p, .05)
    assert p.mundo.id == "alta_mar" and p.nadando
