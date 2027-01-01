"""Recuperar la invitación, comprar tras el regalo y traer modelos del catálogo local."""
import json

import pygame
import pytest

from juego import alianza_alienigena as AA, nave_alienigena as N, hogar_aurora as H
from juego import equitacion, modelos_viajeros, air_services, menus_trucos as MT, trucos as T
from pruebas.ayudas import elegir
from pruebas.test_182_trucos import _partida
from pruebas.test_misiones_localidades import _abrir
from pruebas.test_hogar_aurora import tripulacion
from pruebas.test_nave_alienigena import _con_aliados


@pytest.mark.parametrize("misiones", [False, True])
def test_invitacion_pendiente_a_pie_y_tras_guardar_la_nave(robot, misiones):
    p = tripulacion(robot)
    elegir(robot, "Seguir a bordo")
    robot.tecla(pygame.K_f)
    elegir(robot, "Sí")
    assert p.j.veh is None and N.ID in p.j.flota_portatil.unidades
    robot.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    p = robot.p
    assert AA.estado(p)["aurora"] == {"ofrecido": True}
    if misiones:
        assert _abrir(robot).opciones[0].texto == 'Invitaciones'
        elegir(robot, 'Invitaciones')
    else:
        AA.menu(p)
    elegir(robot, "Recuperar Aurora")
    elegir(robot, "Viajar a Aurora")
    assert isinstance(p.app.pila[-1], H.Superficie) and p.j.veh is None
    assert list(p.j.flota_portatil.unidades) == [N.ID]


def test_sin_invitacion_no_regala_el_viaje(robot):
    p = _con_aliados(robot)
    assert not H.opciones(p, AA.estado(p))
    assert not any(o.texto in ("Invitaciones", "Recuperar Aurora") for o in _abrir(robot).opciones)


@pytest.mark.parametrize("modelo", N.FLOTA)
def test_regalo_unico_y_compra_repetible_sin_doble_cobro(robot, modelo):
    p = _con_aliados(robot)
    original, _ = N.entregar(p, True, modelo)
    precio = p.modelos[modelo]["precio"]
    original.x += 40
    p.j.dinero = precio * 2
    AA.menu(p)
    fila = next(o for o in p.app.pila[-1].opciones if o.texto.startswith("Comprar " + original.nombre))
    assert str(precio) in fila.texto.replace(".", "").replace(" ", "")
    fila.accion()
    assert p.j.dinero == precio and len(p.mis_vivos()) == 2
    fila.accion()
    assert p.j.dinero == precio and len(p.mis_vivos()) == 2
    assert original in p.mis_vivos() and p.j.comunidad.nucleo["naves_recibidas"] == [modelo]
    assert N.entregar(p, True, modelo)[0] is None


def test_venta_sin_efectivo_sin_plaza_y_si_falla_la_titularidad(robot, monkeypatch):
    p = _con_aliados(robot)
    v, _ = N.entregar(p, True)
    p.quitar_vehiculo(v)
    robot.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    p = robot.p
    precio = p.modelos[N.ID]["precio"]

    def intento(saldo):
        p.j.dinero = saldo
        AA.menu(p)
        elegir(robot, "Comprar " + v.nombre)
        assert p.j.dinero == saldo and not p.mis_vivos()

    intento(precio - 1)
    with monkeypatch.context() as m:
        m.setattr(N, "_hueco", lambda p: None)
        intento(precio)
    with monkeypatch.context() as m:
        m.setattr(p, "hacer_mio", lambda *a, **kw: False)
        intento(precio)


def _traer(p):
    MT.SUBMENUS["traer_vehiculo"](p, T.POR_ID["traer_vehiculo"])
    return p.app.pila[-1]


@pytest.mark.parametrize("modelo", [N.INODORO, "eq_camello", "pod_carrera", "fl_titanic", "helicoptero_medico"])
def test_traer_toda_la_flota_local_sin_meterla_en_el_trafico(robot, modelo):
    p = _partida(robot)
    ids = set(p.modelos)
    lista = _traer(p)
    etiquetas = {o.texto for o in lista.opciones}
    for k in (*ids, *N.FLOTA, *equitacion.MONTURAS, *modelos_viajeros.AERONAVES, *air_services.MODELS.values()):
        assert p.modelos[k]["nombre"] in etiquetas, k
    assert set(p.modelos) == ids
    elegir(robot, p.modelos[modelo]["nombre"])
    v, = p.vehiculos
    assert v.modelo["id"] == modelo and v.propio and not v.cerrado
    assert not AA.estado(p).get("aurora") and not p.j.comunidad.nucleo.get("naves_recibidas")


def test_traer_variante_y_descartar_atajo_si_cambia_la_partida(robot):
    p = _partida(robot)
    p.modelos.nombres = {"tierra": {"ronda": "Ronda privada"}}
    menu = _traer(p)
    accion = next(o.accion for o in menu.opciones if o.texto == p.modelos[N.ID]["nombre"])
    elegir(robot, "Nombres personales para " + p.modelos["fl_verbena"]["nombre"])
    elegir(robot, "Ronda privada")
    assert p.app.pila[-1] is p and p.vehiculos[0].modelo["id"] == "fl_verbena__ronda"
    accion()
    assert len(p.vehiculos) == 1


def test_viajar_desde_el_inodoro_en_vuelo_tras_rechazar_el_primer_viaje(robot):
    p = tripulacion(robot)
    elegir(robot, "Seguir a bordo")
    robot.tecla(pygame.K_f)
    elegir(robot, "Sí")
    otro, _ = N.entregar(p, True, N.INODORO)
    p._subir(otro, False)
    otro.alt, otro.volando, otro.fase = 1050., True, "vuelo"
    assert p.vuelo_alt() == 1050.
    _abrir(robot)
    elegir(robot, "Invitaciones")
    elegir(robot, "Recuperar Aurora")
    elegir(robot, "Viajar a Aurora")
    assert isinstance(p.app.pila[-1], H.Superficie) and p.j.veh is otro and p.vuelo_alt() == 1050.


def test_otra_nave_del_mismo_modelo_no_gasta_el_primer_regalo(robot):
    p = _con_aliados(robot)
    previa = p.crear_vehiculo(N.ID, p.j.x + 80, p.j.y, 0, None)
    regalo, _ = N.entregar(p, True)
    assert regalo and regalo is not previa and not p.es_mio(previa)
    assert p.j.comunidad.nucleo["naves_recibidas"] == [N.ID]


def test_en_el_mar_hay_modelos_de_tierra_y_la_lista_no_permite_pasar_a_red(robot, monkeypatch):
    p = _partida(robot)
    monkeypatch.setattr(p.mundo, "tipo", "mar")
    menu = _traer(p)
    textos = [o.texto for o in menu.opciones]
    assert p.modelos["sedan"]["nombre"] in textos and p.modelos["fl_titanic"]["nombre"] in textos
    accion = next(o.accion for o in menu.opciones if o.texto == p.modelos[N.ID]["nombre"])
    monkeypatch.setattr(p, "en_servidor", True)
    accion()
    assert not p.vehiculos
    robot.tecla(pygame.K_ESCAPE)
    textos = [o.texto for o in _traer(p).opciones]
    assert not any(p.modelos[k]["nombre"] in textos for k in (N.ID, "fl_titanic", "eq_camello", "pod_carrera"))
