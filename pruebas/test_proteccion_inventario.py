"""El vehículo sacado del inventario conserva su protección hasta que se recoge."""
import pygame
import pytest

from juego import desguace, locales, menus_taller, rehabilitacion, seleccion_robo
from juego import target_conversion, trucos_mundo, trucos_robo, vehicle_conversion, vehiculos_epocas
from juego import trucos_servicio_ferro as servicio
from juego.menus import Opcion
from juego.vuelo_pantalla import Crucero
from pruebas.test_182_trucos import _partida, _poner
from pruebas.test_cheats_ferrocarril import _servicio


def _sacar(p, modelo="sedan"):
    v = p.crear_vehiculo(modelo, *p.pos(), 0, None)
    v.vehiculo_inventario, v.propio = modelo, True
    return v


def test_no_se_convierte_al_volante_ni_en_el_mercado(robot):
    p = _partida(robot)
    _poner(p, "convertir_vehiculo", "mercado_vehiculos")
    v = _sacar(p)
    v.salud = salud = v.salud_max / 2
    p._subir(v, False, callar=True)
    assert v.salud == salud
    saldo = p.j.dinero
    robot.tecla(pygame.K_BACKQUOTE, pygame.KMOD_SHIFT)
    assert p.j.veh is v and p.j.dinero == saldo and not v.muerto
    ok, aviso = vehicle_conversion.convert_occupied(p, action=True)
    assert not ok and "inventario" in aviso
    ops = trucos_mundo.opciones_mercado(p, None, Opcion, lambda: None)
    assert not any("vender" in o.texto for o in ops)
    assert not p.j.stats.get("vehiculos_convertidos")
    assert "inventario" in vehiculos_epocas.motivo(p, v)
    assert not p.vehiculo_para_llevar()


def test_intentar_vender_en_pleno_vuelo_no_interrumpe_el_crucero(robot):
    p = _partida(robot, vuelo_real=True, sin_policia=True)
    p.app.vuelo_en_pruebas = True
    _poner(p, "convertir_vehiculo")
    v = _sacar(p, "helicoptero")
    p._subir(v, False, callar=True)
    destino = next(d for d in p.vuelo_destinos(v) if d["mapa"].id != p.mundo.id)
    pantalla = Crucero(p, v, destino)
    p.app.abrir(pantalla)
    saldo = p.j.dinero
    robot.tecla(pygame.K_BACKQUOTE, pygame.KMOD_SHIFT)
    assert p.app.pila[-1] is pantalla and not pantalla.hecho
    assert p.j.veh is v and not v.muerto and p.j.dinero == saldo


def test_fijar_uno_protegido_no_vende_el_ocupado_ni_impide_vender_otro_igual(robot):
    p = _partida(robot)
    _poner(p, "convertir_vehiculo")
    v = _sacar(p)
    otro = p.crear_vehiculo("sedan", *p.pos(), 0, None)
    p._subir(otro, False, callar=True)
    saldo = p.j.dinero
    seleccion_robo.anotar(p, v, "q")
    robot.tecla(pygame.K_BACKQUOTE, pygame.KMOD_SHIFT)
    assert p.j.veh is otro and v in p.vehiculos and not v.muerto and p.j.dinero == saldo
    assert not target_conversion.valido(p, v)
    assert not vehicle_conversion.convert_target(p, v)[0]
    seleccion_robo.anotar(p, otro, "q")
    robot.tecla(pygame.K_BACKQUOTE, pygame.KMOD_SHIFT)
    assert otro.muerto and p.j.dinero == saldo + vehicle_conversion.quote(p, otro)
    assert v in p.vehiculos and not v.muerto


@pytest.mark.parametrize("modelo", ["sedan", "lancha", "inodoro_orbital"])
def test_no_sufre_danos_ni_explota_incluso_aparcado_y_sin_trucos(robot, modelo):
    p = _partida(robot, trucos=False)
    v = _sacar(p, modelo)
    salud = v.salud
    p.danar_vehiculo(v, salud * 3)
    p.explotar(v)
    assert v in p.vehiculos and not v.muerto and v.salud == salud and v.ardiendo < 0
    assert not p.explosiones


def test_no_lo_roban_ni_lo_desmontan_ni_lo_duplican_en_el_garaje(robot):
    p = _partida(robot)
    v = _sacar(p)
    saldo = p.j.dinero
    assert p.rb_riesgo(v, p.mundo, v.x, v.y) == 0
    assert p.rb_intento(v, p.mundo, v.x, v.y, forzar="Banda") is None
    assert not trucos_robo.vehiculo_presente(p, v)
    assert desguace.precio(p, v) == 0 and "inventario" in desguace.por_que_no(v)
    assert "inventario" in locales._motivo_robado(p, v)
    assert not p.exp_meter_vehiculo(None, v)[0]
    assert not p._pd_requisar_vehiculo(v)
    assert "inventario" in rehabilitacion.motivo_reciclaje(p, None, v)
    assert not p._vc_enganchable(p.crear_vehiculo("grua", *p.pos(), 0, None), v)
    v.pc_id = 1
    assert "inventario" in p.pc_motivo_quemar({"id": 1, "mapa": p.mundo.id})
    assert not p.hacer_mio(v)
    casa = next(l for l in p.lugares.values() if l.get("garaje", 0))
    assert not p.mandar_al_garaje(v, casa, cobrar=False)
    assert not p.j.garajes.get(casa.id)
    menus_taller.despiezar(p, casa, v)
    assert v in p.vehiculos and not v.muerto and p.j.dinero == saldo


def test_el_hangar_no_crea_una_segunda_nave(robot):
    p = _partida(robot)
    v = _sacar(p, "helicoptero")
    l = next(l for l in p.lugares.values() if l.tipo == "aeropuerto")
    h = p.hangar(l, crear=True)
    assert not p.hangar_guardar(l, v)
    assert v in p.vehiculos and not h["naves"]


def test_volver_a_la_via_y_salir_de_nuevo_no_borra_la_proteccion(robot):
    p, c = _servicio(robot, "tranvia")
    _poner(p, "convertir_vehiculo")
    assert servicio.sacar(c)
    v = p.j.veh
    v.vehiculo_inventario = v.modelo["id"]
    l = c.anden["lugar"]
    v.x, v.y, v.vel, v.alt, v.fase = l.x, l.y, 0., 0., "tierra"
    saldo = p.j.dinero
    assert servicio.volver(c)
    robot.tecla(pygame.K_BACKQUOTE, pygame.KMOD_SHIFT)
    assert not c.hecho and p.app.pila[-1] is c and p.j.dinero == saldo
    assert servicio.sacar(c)
    assert p.j.veh.vehiculo_inventario == v.vehiculo_inventario
    assert not vehicle_conversion.convert_occupied(p)[0]
