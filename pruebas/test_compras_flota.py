"""Compras portátiles en los menús de la partida y conservación de cada unidad anterior."""
import json

import pytest

from ayudas import elegir, partida, texto
from juego import carretera, compras_flota as CF, flota_viajera, menus_lugares as ML
from juego import nave_alienigena as N, trucos_mundo as TM, vehiculos_inventario as VI
from juego.menus import Opcion
from pruebas.test_182_trucos import _partida, _poner
from pruebas.test_nave_alienigena import _campo, _con_aliados


@pytest.mark.parametrize("lugar,abrir,titulo,modelo", [
    ("concesionario", ML.concesionario, "", "sedan"),
    ("concesionario", ML.concesionario, "Flota local de carretera", "fl_alba"),
    ("nautica_pb", ML.nautica, "", "lancha"),
    ("nautica_pb", ML.nautica, "Flota local de navegación", "fl_titanic"),
    ("puerto_bravo_aeropuerto", ML.aeropuerto, "Flota local de aviación", "fl_nacar"),
])
def test_compra_y_segunda_unidad_sin_liquidacion(robot, lugar, abrir, titulo, modelo):
    p = partida(robot, dinero=30000000, compras_al_inventario=True)
    l = p.lug(lugar)
    p.teletransportar(l.x, l.y)
    m = p.modelos[modelo]
    for i in range(2):
        p.app.pila[:] = [p]
        abrir(p, l)
        if titulo:
            elegir(robot, titulo)
        prefijo = ("En inventario, " if i else "") + m["nombre"]
        elegir(robot, prefijo)
        assert p.j.dinero == 30000000 - (i + 1) * m["precio"]
        ficha = VI.registros(p)[modelo]
        if not i:
            primera = ficha
        assert ficha is primera and ficha["datos"]["modelo"] == modelo
        if m.get("barco"):
            assert ficha["datos"]["barco"]["en"] == ""
            assert len([b for b in p.j.barcos if b["modelo"] == modelo]) == i
        else:
            assert len([v for v in p.mis_vivos() if v.modelo["id"] == modelo]) == i


def test_mercado_descuenta_una_vez_y_respeta_estado(robot):
    p = _partida(robot, compras_al_inventario=True)
    _poner(p, "mercado_vehiculos")
    p.j.dinero = 40000
    lote = dict(modelo="sedan", precio=12000, estado=63)
    p.tru()["mercado"] = dict(lotes=[lote], dia=p.dia)
    lugar = p.lug("concesionario")
    op, = TM.opciones_mercado(p, lugar, Opcion, lambda: None)
    op.accion()
    op.accion()
    f = VI.registros(p)["sedan"]
    assert f["salud"] == pytest.approx(.63 * f["salud_max"])
    assert p.j.dinero == 28000 and not p.mis_vivos()
    p.tru()["mercado"]["lotes"].append(dict(lote))
    op, = TM.opciones_mercado(p, lugar, Opcion, lambda: None)
    assert texto(op).startswith("En inventario, Segunda mano:")


def test_fichas_de_amarre_y_garaje_no_pierden_ajustes(robot):
    p = partida(robot, astillero=True)
    b = dict(modelo="fl_estela", nombre="La Perla", en="puerto", salud=27, litros=13.5, astillero={"casco": 2})
    f = CF.desde_ficha(p, b, barco=True)
    assert f["salud_max"] == p.modelos["fl_estela"]["salud"] * 1.5
    b["astillero"]["casco"] = 0
    assert b["en"] == "puerto" and f["datos"]["barco"]["en"] == ""
    VI.registros(p)["fl_estela"] = json.loads(json.dumps(f))
    v = p._veh_de_dict(f["datos"])
    assert VI.restaurar(p, v, "fl_estela")
    assert v.nombre == "La Perla" and v.salud == 27 and v.salud_max == f["salud_max"]
    assert v.litros == 13.5 and v.mejoras_barco == {"casco": 2}
    d = dict(modelo="sedan", salud=140, ajuste={"salud": 400}, mejoras={"blindaje": 1})
    f = CF.desde_ficha(p, d)
    assert f["salud_max"] == p._veh_de_dict(d).salud_max > 400
    for cambio in (dict(modelo="desconocido"), dict(salud=0), dict(ardiendo=True), dict(alquilado=True)):
        assert CF.desde_ficha(p, dict(d, **cambio)) is None


def test_compras_especiales_no_cambian_el_regalo(robot):
    p = _campo(robot)
    p.cfg["compras_al_inventario"] = True
    p.j.dinero = 3000000
    regalo, _ = N.entregar(p, True)
    assert regalo in p.vehiculos and not VI.registros(p)
    coste = p.modelos[N.ID]["precio"]
    _, mensaje = N.entregar(p, True, precio=coste)
    assert "inventario" in mensaje and p.j.dinero == 3000000 - coste
    assert regalo in p.vehiculos and VI.en_inventario(p, N.ID)
    mo = p.modelos["aerobus"]
    ok, mensaje = flota_viajera._entregar(p, mo)
    assert ok and "inventario" in mensaje and VI.en_inventario(p, "aerobus")
    assert "inventario" in p.sis.carretera.comprar(p.lug("concesionario"))
    assert VI.en_inventario(p, carretera.modelo_trailer(p.datos)["id"])


def test_las_naves_se_rotulan_solo_en_ventas(robot):
    p = _con_aliados(robot)
    VI.registros(p)[N.ID] = CF.desde_ficha(p, dict(modelo=N.ID, salud=100))
    assert N.opciones_flota(p)[0].texto == "Pedir la nave Aurora"
    p.j.comunidad.nucleo["naves_recibidas"] = [N.ID]
    assert N.opciones_flota(p)[0].texto.startswith("En inventario, Comprar ")


def test_no_hay_compra_portatil_en_red_ni_sin_fondos(robot, monkeypatch):
    p = partida(robot, dinero=0, compras_al_inventario=True)
    with monkeypatch.context() as m:
        m.setattr(p, "en_servidor", True)
        assert not CF.disponible(p, "sedan")
    assert CF.disponible(p, "sedan")
    ML.concesionario(p, p.lug("concesionario"))
    elegir(robot, p.modelos["sedan"]["nombre"])
    assert not p.mis_vivos() and not VI.registros(p)
