"""Propiedad real, liquidación repetible por viaje y menús remotos persistentes."""
import copy
import json

import pytest

from juego import patrimonio_epocas as P, empresa_temporal as ET, viajes_temporales as VT
from juego import ciclo_vida as C, vidas_epocas as V
from juego.menus import Menu
from pruebas.test_historica import partida, pasado, ir


def negocio(p):
    return next(l for l in p.lugares.values() if l.tipo == "negocio"
                and p.mapas[l.mapa].epoca is None and int(l.get("ingresos", 0)) > 0)


@pytest.mark.parametrize("cobro", ["mano", "banco", "recoger"])
def test_propiedad_y_97_anios_por_cada_regreso_real(robot, cobro):
    p = partida(robot, permitir_trucos=False)
    p.j.cobro_negocios = cobro
    moderno = C.cuerpo(p)["id"]
    antes = p.j.dinero, p.j.banco
    pasado(p)
    l = negocio(p)
    p.j.dinero = P.precio(p, l) + 1000
    assert P.comprar(p, l)
    assert not P.comprar(p, l)
    tasa = P.ingreso_diario(p, l)
    assert tasa > 0 and P.dias_acumulados() == 97 * C.ANIO
    ir(p, "casa_abuela")
    assert C.cuerpo(p)["id"] == moderno and l.id in p.j.propiedades
    monto = tasa * P.dias_acumulados()
    if cobro == "mano":
        assert p.j.dinero == antes[0] + monto
    elif cobro == "banco":
        assert p.j.banco == antes[1] + monto
    else:
        assert p.j.cajas[l.id] == monto
        p.repartir_ingresos_negocios(tasa)
        assert p.j.cajas[l.id] >= monto
    original = copy.deepcopy((p.j.dinero, p.j.banco, p.j.cajas, ET.consultar(p)))
    viaje = copy.deepcopy(ET.estado(p)["viajes"]["ultimo"])
    assert not VT.llegar(p, viaje)
    p.eventos.emitir("viaje_temporal_completado", viaje=viaje)
    assert (p.j.dinero, p.j.banco, p.j.cajas, ET.consultar(p)) == original
    pasado(p)
    tasa2 = P.ingreso_diario(p, l)
    ir(p, "casa_abuela")
    assert len([v for v in P.libro(p)["llegadas"].values() if v["dias"]]) == 2
    assert sum(v["negocios"] for v in P.libro(p)["llegadas"].values()) == monto + tasa2 * P.dias_acumulados()


def test_guardado_y_venta_no_restauran_titulo_ni_repiten_cobro(robot):
    p = partida(robot, permitir_trucos=False)
    pasado(p)
    l = negocio(p)
    p.j.dinero = P.precio(p, l) + 10
    assert P.comprar(p, l)
    ir(p, "casa_abuela")
    dinero = p.j.dinero
    datos = copy.deepcopy(p.a_dict())
    json.dumps(datos, allow_nan=False)
    p.app.empezar_partida(datos)
    q = robot.p
    assert q.j.dinero == dinero and l.id in q.j.propiedades
    q.j.propiedades.remove(l.id)
    q.a_dict()
    pasado(q)
    assert l.id not in q.j.propiedades
    ir(q, "casa_abuela")
    assert l.id not in q.j.propiedades and q.j.dinero == dinero


def test_titulo_vacio_sin_alquiler_no_inventa_ingresos(robot):
    p = partida(robot, permitir_trucos=False)
    actual = p.j.dinero
    pasado(p)
    l = next(l for l in p.lugares.values() if l.tipo == "monumento")
    p.j.dinero = P.precio(p, l)
    assert P.comprar(p, l)
    ir(p, "casa_abuela")
    assert l.id in p.j.propiedades and p.j.dinero == actual
    assert sum(v["rentas"] + v["negocios"] for v in P.libro(p)["llegadas"].values()) == 0


def test_menu_compra_sigue_abierto_sin_viaje_ni_servicios(robot):
    p = partida(robot, permitir_trucos=False)
    pasado(p)
    l = negocio(p)
    p.j.dinero = P.precio(p, l) * 10
    cuerpo, mapa, pos, reloj = C.cuerpo(p), p.mundo, p.pos(), p.reloj
    P.menu_inmueble(p, l)
    m = p.app.pila[-1]
    assert isinstance(m, Menu)
    comprar = next(o.accion for o in m.opciones if o.texto.startswith("Comprar el inmueble:"))
    comprar()
    assert p.app.pila[-1] is m and l.id in p.j.propiedades
    saldo = p.j.dinero
    comprar()
    assert p.j.dinero == saldo
    assert C.cuerpo(p) is cuerpo and p.mundo is mapa and p.pos() == pos and p.reloj == reloj
    assert any(o.texto == "Cambiar precios" for o in m.opciones)
    next(o.accion for o in m.opciones if o.texto == "Cambiar precios")()
    assert p.app.pila[-1] is m and p.j.empresa[l.id]["precios"] != "normales"


def test_compra_rechazada_y_callback_de_otro_cuerpo_no_gastan(robot):
    p = partida(robot, permitir_trucos=False)
    l = negocio(p)
    p.j.dinero = 0
    assert not P.comprar(p, l) and l.id not in p.j.propiedades
    p.j.dinero = P.precio(p, l) * 2
    P.menu_inmueble(p, l)
    m = p.app.pila[-1]
    accion = next(o.accion for o in m.opciones if o.texto.startswith("Comprar el inmueble:"))
    pasado(p)
    antes = copy.deepcopy((p.j.dinero, p.j.propiedades))
    accion()
    assert (p.j.dinero, p.j.propiedades) == antes


def test_salida_falsificada_no_registra_ingresos(robot):
    p = partida(robot)
    pasado(p)
    l = V.actual(p)
    viaje = VT.preparar(p, l, "1929", "presente")
    falso = dict(viaje, numero=viaje["numero"] + 1)
    antes = copy.deepcopy(P.libro(p))
    p.sis.patrimonio_epocas.preparar(falso)
    assert P.libro(p) == antes
