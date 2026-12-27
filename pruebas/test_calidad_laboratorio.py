"""El precio especial corresponde solo a existencias reales producidas en solitario."""
import json

import pytest

from juego import adultos, calidad_laboratorio as CL, carga_epocas, empresa_temporal as ET
from juego import laboratorio as L, menus_adultos as MA
from juego.entidades import Jugador, Persona
from juego.menus import Menu, Opcion
from pruebas.test_182_trucos import _poner
from pruebas.test_produccion_sustancias import base, laboratorio


def _opcion(p, prefijo):
    return next(o for o in p.app.pila[-1].opciones if o.texto.startswith(prefijo))


def _crear(p):
    casa = next(l for l in p.mundo.lugares.values() if l.tipo == "casa" and l.id != "casa_abuela")
    p.j.propiedades.append(casa.id)
    p.j.laboratorios.append(casa.id)
    p.j.material = 1
    L.opciones_casa(p, casa, Menu, Opcion)[0].accion()
    return casa, _opcion(p, "Fabricar cristal")


@pytest.mark.parametrize("minijuego", [True, False])
def test_ultra_material_existencias_y_guardado(robot, monkeypatch, minijuego):
    p = base(robot)
    p.cfg["minijuego_laboratorio"] = minijuego
    _poner(p, "laboratorio_ultra")
    p.j.sustancias = {"cristal": 7}
    antiguo = json.loads(json.dumps(p.j.a_dict()))
    monkeypatch.setattr(p, "hueco_mercancia", lambda cantidad=1: min(cantidad, 3))
    monkeypatch.setattr(L.random, "random", lambda: .99)
    casa, op = _crear(p)
    assert "calidad ultra" in op.ayuda
    op.accion()
    op.accion()  # El material ya se gastó.
    clave = CL.clave("cristal")
    assert isinstance(p.app.pila[-1], Menu)
    assert p.j.material == 0 and p.j.stats["fabricado"] == 16
    assert p.j.sustancias == {"cristal": 7, clave: 3} and p.carga() == 10
    assert p.almacen(casa.id)["sust"] == {clave: 13}
    copia = Jugador()
    copia.de_dict(json.loads(json.dumps(p.j.a_dict())))
    assert copia.sustancias == p.j.sustancias and copia.almacen[casa.id]["sust"] == {clave: 13}
    copia.de_dict(antiguo)
    assert copia.sustancias == {"cristal": 7}


def test_proveedor_cuenta_ambas_calidades_sin_comprar_ultra_ni_cobrar_dos_veces(robot):
    p = base(robot)
    _poner(p, "laboratorio_ultra")
    clave = CL.clave("cristal")
    p.j.sustancias = {"cristal": 5, clave: 13}
    l = next(l for l in p.mundo.lugares.values() if l.tipo == "proveedor")
    normal = int(p.precio_sustancia("cristal", l)[0] * .85)
    assert CL.precio_proveedor(p, p.sustancia(clave), l) == 2 * normal
    MA.proveedor(p, l)
    _opcion(p, "Cristal de calidad ultra").accion()
    assert not any(o.texto.startswith("Comprar") for o in p.app.pila[-1].opciones)
    dinero, negro = p.j.dinero, p.hon().get("negro", 0)
    venta = _opcion(p, "Vender hasta 10")
    p.cfg["pacifismo"] = True
    venta.accion()
    assert p.j.dinero == dinero and p.j.sustancias[clave] == 13
    p.cfg["pacifismo"] = False
    venta.accion()
    assert p.j.sustancias == {"cristal": 5, clave: 3}
    assert p.j.dinero == dinero + 20 * normal and p.hon()["negro"] == negro + 20 * normal
    p.truco_alternar("laboratorio_ultra")
    nuevo = int(p.precio_sustancia("cristal", l)[0] * .85)
    vender = _opcion(p, "Vender todo")
    vender.accion()
    vender.accion()
    assert p.j.sustancias == {"cristal": 5, clave: 0}
    assert p.j.dinero == dinero + 20 * normal + 3 * nuevo
    assert p.j.stats["vendido"] == 20 * normal + 3 * nuevo


def test_venta_calle_y_consumo_respetan_cantidad_y_efectos_normales(robot, monkeypatch):
    p = base(robot)
    _poner(p, "laboratorio_ultra")
    clave = CL.clave("cristal")
    p.j.sustancias = {clave: 4}
    p.personas = [Persona("civil", *p.pos(), "Cliente")]
    normal = p.precio_calle("cristal")
    assert p.precio_calle(clave) == normal * 2
    p.cfg["pacifismo"] = True
    p.ofrecer_mercancia()
    assert p.j.sustancias[clave] == 4 and not getattr(p.personas[0], "ofrecido", False)
    p.cfg["pacifismo"] = False
    with monkeypatch.context() as m:
        m.setattr(adultos.random, "random", lambda: .3)
        m.setattr(adultos.random, "randint", lambda a, b: 2)
        p.ofrecer_mercancia()
    assert p.j.sustancias[clave] == 2 and p.j.stats["vendido"] == normal * 4
    MA.menu_sustancias(p)
    _opcion(p, "Tomar cristal de calidad ultra").accion()
    assert p.j.sustancias[clave] == 1 and p.j.efectos[-1]["id"] == "cristal"
    assert clave not in p.j.adiccion and "cristal" in p.j.adiccion
    p.perder_mercancia()
    assert not p.j.sustancias[clave]


def test_pacifismo_y_red_sin_ventaja_y_sin_material_fantasma(robot):
    p = base(robot)
    _poner(p, "laboratorio_ultra")
    _, op = _crear(p)
    p.cfg["pacifismo"] = True
    op.accion()
    assert p.j.material == 1 and p.carga() == 0 and not CL.activo(p)
    p.cfg["pacifismo"] = False
    p.en_servidor = True
    assert not CL.activo(p)
    assert p.precio_calle(CL.clave("cristal")) == p.precio_calle("cristal")


def test_ultra_en_1929_descubre_el_producto_base_y_viaja_sin_duplicarse(robot, monkeypatch):
    p = base(robot, pasado=True)
    _poner(p, "laboratorio_ultra")
    monkeypatch.setattr(L.random, "random", lambda: .99)
    laboratorio(robot, p, minijuego=True)
    clave = CL.clave("laudano")
    assert p.j.sustancias[clave] == 16 and ET.conocido(p, "sustancia", "laudano", "presente")
    assert not ET.conocido(p, "sustancia", clave, "presente")
    assert carga_epocas.guardar(p, "sustancia", clave)
    assert not p.j.sustancias.get(clave) and not carga_epocas.guardar(p, "sustancia", clave)
    ticket = carga_epocas.consultar(p)[-1]["id"]
    assert carga_epocas.retirar(p, ticket) and not carga_epocas.retirar(p, ticket)
    assert p.j.sustancias[clave] == 16
