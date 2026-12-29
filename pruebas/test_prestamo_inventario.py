"""El préstamo usa la misma unidad del inventario durante toda la partida."""
import pytest

from ayudas import al_juego
from ayudas.menus import elegir
from juego import coche_pareja as CP, vehiculos_inventario as VI
from test_183_foro856_social import _partida, _persona
from test_231_vehiculos_propiedades import _aparcado, _cargar


@pytest.fixture
def pareja(robot):
    p = _partida(robot, prestar_coche=True, prestar_coche_pide="normal", prestar_coche_cuales="todos")
    pers, _ = _persona(p, pareja=True)
    for fichas in p.j.garajes.values():
        fichas.clear()
    return p, pers


def _guardar(p, modelo="sedan", salud=50):
    f = {"modelo": modelo, "nombre": "Brisa", "salud": salud, "salud_max": 170,
         "datos": {"modelo": modelo, "nombre": "Brisa", "salud": salud, "litros": 30., "mejoras": {"motor": 2}}}
    VI.registros(p)[modelo] = f
    return f


def _opcion(p, modelo="sedan"):
    [op] = CP.opciones_inventario(p, modelo, lambda: None)
    assert op.ayuda and "Brisa" in op.texto
    return op


def test_sin_pareja_no_hay_prestamo(robot):
    p = _partida(robot)
    assert CP.opciones_inventario(p, "sedan", lambda: None) == []


@pytest.mark.parametrize("modelo", ("lancha", "avioneta", "ferro_regional"))
def test_prestar_y_recuperar_antes_de_tiempo(pareja, modelo):
    p, pers = pareja
    f = _guardar(p, modelo)
    accion = _opcion(p, modelo)
    assert pers["nombre"] in accion.texto
    accion.accion()
    assert f["prestamo"]["pid"] == pers["id"] and "tiene tu" in p.cp_estado_txt()
    assert p.cp_tus_coches() == []
    assert CP.opciones_inventario(p, _guardar(p)["modelo"], lambda: None) == []
    _opcion(p, modelo).accion()
    assert not f.get("prestamo") and p.cp()["suyo"] is None
    assert not p.mis_vivos() and not p.mis_lejos and not any(p.j.garajes.values())


def test_peticion_guarda_carga_y_devuelve_sin_duplicar(robot, pareja, monkeypatch):
    p, pers = pareja
    _guardar(p, "avioneta")
    monkeypatch.setattr(CP.random, "random", lambda: 0.)
    p.cfg["prestar_coche_cuales"] = "garaje"
    p.cp_dia()
    assert p.cp_peticion() is None
    p.cfg["prestar_coche_cuales"] = "todos"
    p.cp_dia()
    assert p.cp_peticion()[1]["modelo"] == "avioneta"
    p.cp_responder(pers, True)
    q = _cargar(robot, p)
    f = VI.registros(q)["avioneta"]
    assert f["prestamo"]["vuelve"] == q.cp()["suyo"]["vuelve"]
    monkeypatch.setattr(CP.random, "random", lambda: .999)
    q.dia = f["prestamo"]["vuelve"]
    q.cp_dia()
    assert not f.get("prestamo") and q.cp()["suyo"] is None
    assert not q.mis_lejos and not q.mis_vivos() and not any(q.j.garajes.values())
    assert f["datos"]["mejoras"]["motor"] == 2
    assert "vuelve al inventario" in robot.dicho()


def test_ruptura_y_accion_caducada(pareja):
    p, pers = pareja
    f = _guardar(p)
    prestar = _opcion(p)
    prestar.accion()
    p.j.pareja = ""
    p.cp_actualizar()
    assert not f.get("prestamo") and p.cp()["suyo"] is None
    _persona(p, "h", pareja=True)
    assert p.j.pareja != pers["id"]
    prestar.accion()
    assert not f.get("prestamo")


def test_si_lo_destroza_se_recupera_reparado(robot, pareja, monkeypatch):
    p, _ = pareja
    f = _guardar(p, salud=1)
    _opcion(p).accion()
    f["datos"].update(motor_roto=True, realismo_vehiculo={"pinchada": True, "km": 9})
    monkeypatch.setattr(CP.random, "random", lambda: 0.)
    p.dia = f["prestamo"]["vuelve"]
    CP.actualizar_inventario(p)
    assert not f.get("prestamo") and f["salud"] == f["datos"]["salud"] == f["salud_max"]
    assert not f["datos"].get("motor_roto") and not f["datos"]["realismo_vehiculo"].get("pinchada")
    assert f["datos"]["realismo_vehiculo"]["km"] == 9 and not p.j.seguro_pend
    assert "recuperado los restos" in robot.dicho()


def test_si_vuelve_con_golpes_solo_se_arregla_la_ficha_prestada(pareja, monkeypatch):
    p, pers = pareja
    f = _guardar(p)
    _opcion(p).accion()
    otro = {"modelo": "sedan", "nombre": "Brisa", "salud": 20}
    p.j.garajes.setdefault("casa", []).append(otro)
    monkeypatch.setattr(CP.random, "random", lambda: 0.)
    p.dia = f["prestamo"]["vuelve"]
    p.cp_dia()
    assert f["salud"] == f["datos"]["salud"] < 50
    p.cp_reclamar(pers, "pagar")
    assert f["salud"] == f["datos"]["salud"] == 50 and f["datos"]["litros"] == 30
    assert otro["salud"] == 20


def test_no_prestar_dos_veces_la_misma_unidad(pareja, monkeypatch):
    p, pers = pareja
    f = _guardar(p)
    monkeypatch.setattr(CP.random, "random", lambda: 0.)
    p.cp_dia()
    assert p.cp_peticion()
    v = _aparcado(p)
    v.vehiculo_inventario = "sedan"
    assert p.cp_tus_coches() == [] and p.cp_peticion() is None
    p.cp_responder(pers, True)
    assert not f.get("prestamo") and v in p.vehiculos


def test_menu_con_teclado_oculta_el_vehiculo_prestado_y_permite_recuperarlo(robot, pareja):
    p, _ = pareja
    al_juego(robot)
    f = _guardar(p)
    VI.abrir(p, p.app.pila[-1])
    menu = p.app.pila[-1]
    elegir(robot, "Prestar Brisa")
    assert f.get("prestamo") and all(o.texto != "Brisa" for o in menu.opciones)
    elegir(robot, "Recuperar Brisa")
    assert not f.get("prestamo") and any(o.texto == "Brisa" for o in menu.opciones)


def test_la_ficha_del_astillero_conserva_el_casco_y_el_combustible(pareja, monkeypatch):
    p, pers = pareja
    f = _guardar(p, "lancha")
    barco = f["datos"]["barco"] = {"salud": 50, "litros": 30, "astillero": {"casco": 1}}
    _opcion(p, "lancha").accion()
    monkeypatch.setattr(CP.random, "random", lambda: 0.)
    p.dia = f["prestamo"]["vuelve"]
    p.cp_dia()
    assert barco["salud"] == f["salud"] < 50 and barco["litros"] == f["datos"]["litros"] < 30
    p.cp_reclamar(pers, "pagar")
    assert barco == {"salud": 50, "litros": 30, "astillero": {"casco": 1}}
