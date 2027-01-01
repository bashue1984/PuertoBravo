"""Rutas de la partida local sin consumir viajes al cerrar el menú."""
import pygame
import pytest

from juego import menus_lugar, menus_trucos, movilidad_personal as MP, inventario
from pruebas.test_182_trucos import _partida, _poner, _elegir
from pruebas.test_vehiculos_inventario import _coche, _guardar, _montar
from pruebas.test_vuelo_libre import _preparar
from pruebas.test_cheats import _calle_despejada


def _volar(robot):
    p = _partida(robot, vuelo_real=True, viajes_trayecto=False)
    _calle_despejada(p)
    _poner(p, "ultima_casa_y_tienda", "volar_con_cualquiera", "edificios_desde_vehiculo")
    _coche(p, "inodoro_orbital")
    _guardar(robot)
    v = _montar(robot)
    v.alt, v.fase, v.vel = 1050., "vuelo", 0.
    return p, v


@pytest.mark.parametrize("vehiculo", [True, False])
def test_dormir_en_aire_sin_arresto_no_aterriza(robot, vehiculo):
    if vehiculo:
        p, v = _volar(robot)
    else:
        p = _partida(robot)
        _calle_despejada(p)
        _poner(p, "vuelo_personal")
        robot.tecla(pygame.K_w, pygame.KMOD_SHIFT)
        v = None
    p.cfg["vida_realista"] = True
    p.j.estrellas, p.j.puntos_busqueda, p.j.sueno = 5, 90, 95
    antes = p.vuelo_alt(), p.pos(), p.reloj
    assert antes[0] > 2
    p.detener()
    assert not p.transicion and not p.jus_preso()
    inventario.abrir(p)
    _elegir(robot, "Dormir en vuelo")
    assert p.j.veh is v and p.vuelo_alt() == antes[0] and p.pos() == antes[1]
    assert not p.jus_preso() and p.reloj != antes[2] and p.j.sueno < 95


def test_segunda_f_devuelve_el_inodoro_y_conserva_la_altura(robot):
    p, v = _volar(robot)
    p.cfg["vuelo_descenso"] = "caida"
    n = p.j.paracaidas
    robot.tecla(pygame.K_f)
    assert v.fase == "caida_libre" and p.j.veh is v
    v._vl_vel_caida = 12.
    robot.tecla(pygame.K_f)
    assert p.j.veh is None and v not in p.vehiculos and not p._aparato_cae
    assert list(p.j.flota_portatil.unidades) == ["inodoro_orbital"]
    assert p.vuelo_alt() == 1050 and p._movilidad_personal["vz"] == 12
    assert p.j.paracaidas == n and not p.dc_sitio()[0]
    assert MP.paso(p, .05) and 1000 < p.vuelo_alt() < 1050


def test_abandonar_helicoptero_de_la_calle_no_lo_guarda(robot):
    p, v = _preparar(robot)
    v.alt, v.fase, p.cfg["vuelo_descenso"] = 75., "vuelo", "caida"
    robot.tecla(pygame.K_f)
    robot.tecla(pygame.K_f)
    assert p._aparato_cae["v"] is v and not p.j.flota_portatil.unidades
    assert not p.j.veh and MP.altura(p) == 75


@pytest.mark.parametrize("por_misiones", [True, False])
def test_bus_pendiente_sin_fuga_vigente_en_vuelo(robot, por_misiones):
    p, v = _volar(robot)
    p.jus().update(autobus_fuga="disponible", fugado=None, preso=None)
    p.j.estrellas, p.j.puntos_busqueda = 5, 90
    robot.tecla(pygame.K_m)
    if por_misiones:
        _elegir(robot, "Misiones disponibles")
        _elegir(robot, "Invitaciones")
    _elegir(robot, "Autobús a La Gaviota")
    robot.tecla(pygame.K_ESCAPE)
    assert p.j.veh is v and v.alt == 1050 and p.jus()["autobus_fuga"] == "disponible"
    _elegir(robot, "Autobús a La Gaviota")
    _elegir(robot, "Subir al autobús")
    assert p.jus()["autobus_fuga"] == "usado" and not p.j.veh and not p.jus()["fugado"]
    assert p.j.estrellas == 5 and list(p.j.flota_portatil.unidades) == ["inodoro_orbital"]
    robot.tecla(pygame.K_m)
    _elegir(robot, "Misiones disponibles")
    assert robot.app.pila[-1].opciones[0].texto == "Invitaciones"
    _elegir(robot, "Invitaciones")
    _elegir(robot, "Autobús a La Gaviota")
    _elegir(robot, "Quedarme aquí")
    assert p.jus()["autobus_fuga"] == "usado"


@pytest.mark.parametrize("sitio", ["tienda", "casa"])
def test_vater_en_casa_y_tienda_incluso_con_cero_ganas(robot, sitio):
    p = _partida(robot, vida_realista=True, ir_al_bano="realista")
    _calle_despejada(p)
    p.j.estrellas, p.j.bano.ganas = 5, 0.
    if sitio == "tienda":
        _poner(p, "ultima_casa_y_tienda")
        menus_trucos._tienda_campana(p, None)
    else:
        l = next(x for x in p.lugares.values() if x.tipo == "casa" and x.mapa == p.mundo.id)
        if l.id not in p.j.propiedades:
            p.j.propiedades.append(l.id)
        p.j.x, p.j.y = l.x, l.y
        menus_lugar._casa(p, l)
    assert sum(o.texto == "Usar el váter" for o in p.app.pila[-1].opciones) == 1
    p.j.bano.ganas = 83
    _elegir(robot, "Usar el váter")
    assert p.j.bano.ganas == 0 and p.j.estrellas == 5


def test_invitacion_no_permite_salir_de_la_carcel_en_autobus(robot):
    from pruebas.test_prision_prologo import entrar
    p, escena = entrar(robot)
    p.jus()["autobus_fuga"] = "usado"
    assert p.jus_preso() and p.app.pila[-1] is escena
    antes = p.mundo.id, p.pos()
    robot.tecla(pygame.K_m)
    _elegir(robot, "Misiones disponibles")
    _elegir(robot, "Invitaciones")
    m = p.app.pila[-1]
    _elegir(robot, "Autobús a La Gaviota")
    assert p.app.pila[-1] is m and p.jus_preso() and (p.mundo.id, p.pos()) == antes
