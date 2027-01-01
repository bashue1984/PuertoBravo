"""El radar y el paseo a bordo no sustituyen el GPS de la calle ni el billete."""
import pygame
import pytest

from juego import pantallas, pasaje, paseo_recinto
from juego.menus import Menu
from pruebas.test_182_trucos import _poner
from pruebas.test_autobus_fuga import _escapar
from pruebas.test_comunidades import elegir
from pruebas.test_cubiertas import preparar
from pruebas.test_paseo_recinto import recorrer


def _autobus_fuga(robot):
    p = _escapar(robot)
    p.cfg["viajes_trayecto"] = p.cfg["interiores_transporte"] = p.cfg["permitir_trucos"] = True
    elegir(robot, "Subir al autobús")
    viaje = p.app.pila[-1]
    assert isinstance(viaje, pantallas.Viaje) and viaje.autobus
    robot.tecla(pygame.K_f)
    s = p.app.pila[-1]
    assert s.viaje is viaje and s.tipo == "autobus" and not s.sentado
    return p, viaje, s


def test_autobus_fuga_marca_pasea_salta_y_llega_con_el_mismo_billete(robot):
    p, viaje, s = _autobus_fuga(robot)
    gps = p.gps = {"dest": (120., 225.)}
    origen = p.mundo, p.pos(), p.radar_lista
    robot.tecla(pygame.K_F1)
    assert paseo_recinto.ayuda() in robot.dicho()
    robot.tecla(pygame.K_F6)
    robot.tecla(pygame.K_TAB)
    robot.tecla(pygame.K_TAB)
    assert s.destino["id"] == "aseos"
    p.app.voz.registro.clear()
    robot.tecla(pygame.K_b)
    assert "Aseos" in robot.dicho()
    robot.tecla(pygame.K_u)
    assert s.paseo.activo
    robot.frames(5)
    assert s.xy != s.zonas["asientos"][1:]
    robot.tecla(pygame.K_u)
    assert not s.paseo.activo
    recorrer(robot, s, s.zonas["aseos"][1:])
    assert not s.paseo.activo and s.destino is None
    robot.tecla(pygame.K_TAB)
    assert s.destino["id"] == "mando"
    robot.tecla(pygame.K_BACKQUOTE)
    assert s.xy == pytest.approx(s.zonas["aseos"][1:])
    _poner(p, "teletransporte_u")
    robot.tecla(pygame.K_BACKQUOTE)
    assert s.xy == s.zonas["mando"][1:]
    assert p.app.pila[-1] is s and 0 < viaje.t < viaje.total and not viaje.hecho
    assert p.gps is gps and (p.mundo, p.pos(), p.radar_lista) == origen
    viaje.t = viaje.total - .01
    robot.frames(dt=.05)
    bar = p.lugares["bar_gaviota"]
    assert viaje.hecho and p.app.pila[-1] is p and p._combate_interior is None
    assert p.pos() == (bar.x - 25, bar.y) and p.jus()["autobus_fuga"] == "usado" and p.jus()["fugado"]


def test_guia_sin_seleccion_marca_sin_mover_y_l_conserva_el_acceso_directo(robot):
    p, viaje, s = _autobus_fuga(robot)
    _poner(p, "teletransporte_u")
    for tecla in (pygame.K_u, pygame.K_BACKQUOTE):
        antes = s.xy
        robot.tecla(tecla)
        guia = p.app.pila[-1]
        assert isinstance(guia, Menu) and all(o.ayuda for o in guia.opciones)
        elegir(robot, "Puesto de conducción")
        assert s.destino is next(z for z in s.mundo.plano.puntos if z["id"] == "mando")
        assert s.xy == antes and not s.paseo.activo
        robot.tecla(pygame.K_u, pygame.KMOD_SHIFT)
        assert s.xy == s.zonas["mando"][1:] and s.destino is None
        robot.tecla(pygame.K_l)
        elegir(robot, "Asientos")
        assert s.xy == s.zonas["asientos"][1:] and s.destino is None
    robot.tecla(pygame.K_f)
    assert p.app.pila[-1] is viaje and not viaje.hecho
    guia.opciones[1].accion()
    assert s.destino is None and p.app.pila[-1] is viaje


def test_baliza_de_pasajero_sigue_al_mismo_cuerpo_en_el_autobus(robot):
    p, viaje, s = _autobus_fuga(robot)
    _poner(p, "teletransporte_u")
    robot.tecla(pygame.K_F6)
    robot.tecla(pygame.K_F6)
    robot.tecla(pygame.K_TAB)
    q = s.objetivo
    assert q in s.rondas
    robot.tecla(pygame.K_b)
    assert s.paseo.baliza is q
    antes = s.posiciones[q]
    robot.frames(10)
    assert s.posiciones[q] != antes
    robot.tecla(pygame.K_BACKQUOTE)
    assert s.xy == s.posiciones[q] and not viaje.hecho


@pytest.mark.parametrize("modelo", ["sedan", "autobus"])
def test_sentarse_detiene_la_marcha_y_no_salta_desde_un_asiento(robot, modelo):
    p, v = preparar(robot, modelo)
    p.cfg["interiores_transporte"] = p.cfg["permitir_trucos"] = True
    _poner(p, "teletransporte_u")
    robot.tecla(pygame.K_f)
    elegir(robot, "Subir como pasajero")
    s = p.app.pila[-1]
    if modelo == "autobus":
        robot.tecla(pygame.K_F6)
        robot.tecla(pygame.K_TAB, pygame.KMOD_SHIFT)
        robot.tecla(pygame.K_u)
        assert s.paseo.activo
        robot.tecla(pygame.K_RETURN)
    assert s.sentado and not s.paseo.activo
    antes = s.xy
    for k, mod in ((pygame.K_b, 0), (pygame.K_u, 0), (pygame.K_BACKQUOTE, 0), (pygame.K_u, pygame.KMOD_SHIFT)):
        p.app.voz.registro.clear()
        robot.tecla(k, mod)
        assert ("levantarte" if modelo == "autobus" else "Asiento del pasajero") in robot.dicho()
        assert s.xy == antes and s.sentado and not s.paseo.activo and p.app.pila[-1] is s
    if modelo == "autobus":
        robot.tecla(pygame.K_RETURN)
        robot.tecla(pygame.K_BACKQUOTE)
        assert not s.sentado and s.xy == s.zonas["mando"][1:]
    robot.tecla(pygame.K_f)
    assert p.j.veh is None and v in p.vehiculos


def test_paseo_desde_los_mandos_no_cambia_el_vehiculo_de_fuera(robot):
    p, v = preparar(robot, "autobus")
    p.cfg["interiores_transporte"] = p.cfg["permitir_trucos"] = True
    _poner(p, "teletransporte_u")
    p._subir(v, False)
    antes = v.x, v.y, v.rumbo, v.vel
    pasaje.opciones_mando(p)[-1].accion()
    s = p.app.pila[-1]
    robot.tecla(pygame.K_F6)
    robot.tecla(pygame.K_TAB, pygame.KMOD_SHIFT)
    robot.tecla(pygame.K_b)
    robot.tecla(pygame.K_u)
    robot.frames(3)
    assert s.paseo.activo and s.xy != s.zonas["asientos"][1:]
    robot.tecla(pygame.K_BACKQUOTE)
    assert s.xy == s.zonas["mando"][1:] and not s.paseo.activo
    robot.tecla(pygame.K_f)
    assert p.j.veh is v and (v.x, v.y, v.rumbo, v.vel) == antes
