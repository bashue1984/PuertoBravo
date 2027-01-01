"""Separación de titulares, cobros y compras en edificios compartidos."""
import copy

import pytest

from juego import acceso_propietarios as AP, menus_lugar as ML, necesidades_npc as N, negocio_legalidad as NL
from juego import nucleo_estado as NE, oferta_propietario as OP, patrimonio_epocas as PE, plantas_comerciales as PL
from pruebas.ayudas import elegir
from pruebas.test_necesidades_npc import _base, _persona, _restaurante
from pruebas.test_nucleo_leal import miembro
from pruebas.test_oferta_propietario import preparar, OFERTA

MENU = "Plantas y copropiedad"
BAJA = "Comprar solo la planta baja y conservar el negocio de arriba"


def opcion(p, prefijo):
    opciones = [o for o in p.app.pila[-1].opciones if o.texto.startswith(prefijo)]
    assert len(opciones) == 1, [o.texto for o in p.app.pila[-1].opciones]
    return opciones[0]


@pytest.mark.parametrize("rechaza", [False, True])
def test_titular_independiente_sin_contrato_y_compra_en_persona(robot, rechaza):
    p, l, r = preparar(robot)
    r["quiere_vender"] = not rechaza
    PE.menu_inmueble(p, l)
    elegir(robot, OFERTA if rechaza else BAJA)
    assert "planta baja" in p.app.pila[-1].titulo
    confirmar = opcion(p, "Sí").accion
    precio = PE.precio(p, l)
    confirmar()
    confirmar()
    e = p.j.empresa[l.id]
    assert "antiguo_propietario" not in e and "empleo_temporal" not in r
    assert not r["negocio"] and p.j.dinero == precio and r["dinero"] == 97 + precio
    assert OP.titular(p, l) is None
    elegir(robot, MENU)
    assert not opcion(p, "Planta 1, Luz").accion
    elegir(robot, "Volver")
    ML._negocio(p, l)
    elegir(robot, MENU)
    opcion(p, "Planta 1, Luz").accion()
    prod = PL._surtido(p, l)[0]
    coste = p.precio_producto(l, prod)
    opcion(p, prod["nombre"] + ",").accion()
    assert p.j.dinero == precio - coste and r["dinero"] == 97 + precio + coste
    assert p.j.encima[-1] == p._lote_de(prod)
    assert e["plantas"]["altas"][0]["ventas"] == 1
    p.app.empezar_partida(copy.deepcopy(p.a_dict()))
    assert robot.p.j.empresa[l.id]["plantas"] == e["plantas"]
    assert not OP.titular(robot.p, robot.p.lugares[l.id])


def test_socios_personas_distintas_y_obra_unica(robot):
    p, l, _ = preparar(robot)
    socio = miembro(p, nombre="Ari")
    otro = miembro(p, nombre="Noa")
    assert PE.comprar(p, l)
    PE.menu_inmueble(p, l)
    elegir(robot, MENU)
    asociar = opcion(p, "Compartir la planta baja con Ari").accion
    asociar()
    asociar()
    saldo, coste = p.j.dinero, PL.obra(p, l)
    construir = opcion(p, "Construir una planta para Noa").accion
    p.j.dinero = 0
    assert not PL.incorporar(p, l, NE.ficha(p, otro), coste)
    p.j.dinero = saldo
    construir()
    construir()
    d = p.j.empresa[l.id]["plantas"]
    assert len(d["socios"]) == len(d["altas"]) == 1 and p.j.dinero == saldo - coste
    assert AP.permite(p, l, socio) and AP.permite(p, l, otro)
    otra = _persona(p)
    otra.nombre = "Ari"
    assert not AP.permite(p, l, otra)
    p.j.cobro_negocios = "banco"
    inicial = p.j.banco
    NL.repartir(p, {l.id: 101})
    assert p.j.banco == inicial + 51
    assert socio.dinero == socio.tr_bolsillo["dinero"] == 123
    assert otro.dinero == 73
    PL.venta(p, l, 1, 5)
    assert otro.dinero == otro.tr_bolsillo["dinero"] == 78
    assert d["altas"][0]["nombre"] == "Noa" and d["altas"][0]["ingresos"] == 5
    p.j.cobro_negocios = "recoger"
    PE._cajas(p, {l.id: 300})
    assert socio.dinero == 273 and p.j.cajas[l.id] == 150


def test_nucleo_no_rechaza_y_el_cambio_de_decision_invalida_precio(robot):
    p, l, r = preparar(robot)
    PE.menu_inmueble(p, l)
    elegir(robot, OFERTA)
    r["rechaza_venta"] = True
    elegir(robot, "Sí")
    assert not PE.propio(p, l.id) and r["dinero"] == 97
    q = miembro(p)
    r["titular_negocio"] = {"vida_id": NE.identidad(p, q)}
    assert not PL.rechaza(p, OP.titular(p, l))
    assert PE.comprar(p, l) and p.j.empresa[l.id]["antiguo_propietario"]["nombre"] == "Luz"


def test_cliente_descontento_compra_arriba_sin_pagar_dos_veces(robot):
    p = _base(robot)
    l = _restaurante(p)
    p.j.dinero = PE.precio(p, l) * 2
    assert PE.comprar(p, l)
    propietaria = miembro(p, nombre="Ada")
    assert PL.incorporar(p, l, NE.ficha(p, propietaria), PL.obra(p, l))
    q = _persona(p, lugar=l, dinero=500)
    q.ficha = {"confianza": 0}
    oferta = next(o for o in N._ofertas(p, l, "hambre") if o["precio"] > 0)
    q.necesidades_npc = {"fase": "camino", "necesidad": "hambre", "lugar": l.id, "oferta": oferta}
    assert N._entrar(p, q) and q.necesidades_npc["planta"] == 1
    assert not N._entrar(p, q)
    assert q.dinero == 500 - oferta["precio"] and propietaria.dinero == 73 + oferta["precio"]
    assert not PL.elegir_npc(p, l, propietaria)
