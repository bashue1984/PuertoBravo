"""Caja real: pagos, lotes, cuerpos y existencias compartidas sin ventas fantasma."""
import copy
import json
from types import SimpleNamespace

import pytest

from juego import comercio_local as CL, locales, necesidades_npc as N, ciclo_vida
from juego.entidades import Jugador, Persona
from juego.estado_comercio_local import EstadoComercioLocal
from pruebas.test_necesidades_npc import _base, _persona
from pruebas.test_171_cocina import _sin_azar
from pruebas.test_182_trucos import _poner
from pruebas.test_herencia_personaje import preparar, hijo, elegir


@pytest.fixture
def tienda(robot):
    p = _base(robot)
    p.datos = copy.deepcopy(p.datos)
    _sin_azar()
    l = p.lug("tienda_paco")
    p.j.x, p.j.y = l.x, l.y
    p.reloj = 12 * 60
    p.j.dinero = 1000
    p.j.encima = []
    p.datos["comercios_historicos"] = [
        dict(id="mostrador", lugar=l.id, negocio=l.id, nombre="Mostrador de prueba", ayuda="Comida.",
             modos=["comer", "llevar"], productos=["agua_botella", "sandwich"], existencias=3, reposicion=3)]
    ciclo_vida.cuerpo(p)
    assert isinstance(p.j.comercio_local, EstadoComercioLocal)
    assert isinstance(p.sis.comercio_local, CL.ComercioLocal)
    return p, l, p.sis.comercio_local


def pedido(p, l, c, modo="llevar", servicio="mostrador"):
    permiso = lambda: p.app.partida is p and p.app.pila[-1] is p
    s = c.solicitud(l, servicio, modo, permiso)
    assert s is not None
    return s


def comprar(p, l, c, n=1, producto="sandwich", modo="llevar", s=None):
    return c.comprar(l, "mostrador", producto, n, modo=modo, solicitud=s or pedido(p, l, c, modo))


def foto(p):
    return copy.deepcopy((p.j.dinero, p.j.encima, p.j.stats, p.j.comercio_local.datos,
                          p.j.hambre, p.j.sed, p.j.salud, p.j.animo, p.j.cafeina))


def test_llevar_conserva_lotes_caducidad_y_cobra_una_vez(tienda):
    p, l, c = tienda
    precio = p.precio_producto(l, p.producto("sandwich"))
    p.j.hambre = 90
    s = pedido(p, l, c)
    r = comprar(p, l, c, 2, s=s)
    assert r["ok"] and r["precio"] == precio * 2
    assert p.j.dinero == 1000 - precio * 2 and p.j.hambre == 90
    assert p.j.encima == [p._lote_de(p.producto("sandwich"), 2)]
    assert c.caja(l) == dict(saldo=precio * 2, ventas=precio * 2, cobrado=0)
    assert next(o for o in c.ofertas(l, "mostrador", "llevar") if o["id"] == "sandwich")["disponibles"] == 1
    antes = foto(p)
    assert comprar(p, l, c, 2, s=s) == r
    assert foto(p) == antes
    assert not comprar(p, l, c, 1, s=s)["ok"] and foto(p) == antes


@pytest.mark.parametrize("n", [0, -1, True, 1.5, "1", float("inf"), float("nan"), 4])
def test_cantidad_invalida_no_sanea_ni_muta(tienda, n):
    p, l, c = tienda
    p.j.encima = [dict(id="producto_ausente", n=0, cad=0)]
    s = pedido(p, l, c)
    antes = foto(p)
    assert not comprar(p, l, c, n, s=s)["ok"]
    assert foto(p) == antes


def test_producto_ajeno_y_llamada_nativa_sin_permiso_no_cobran(tienda):
    p, l, c = tienda
    antes = foto(p)
    assert not comprar(p, l, c, producto="tomates")["ok"]
    assert not p.comprar_productos(l, {"sandwich": 1})
    assert foto(p) == antes
    s = pedido(p, l, c)
    assert p.comprar_productos(l, {"sandwich": 1}, servicio="mostrador", solicitud=s)
    assert p.j.stats["compras"] == antes[2].get("compras", 0) + 1


def test_fondos_y_capacidad_no_modifican_lotes_existentes(tienda):
    p, l, c = tienda
    p.j.dinero = 0
    antes = foto(p)
    assert comprar(p, l, c)["motivo"] == "dinero" and foto(p) == antes
    p.j.dinero = 1000
    p.j.encima = [p._lote_de(p.producto("agua_botella"), 20)]
    antes = foto(p)
    assert comprar(p, l, c)["motivo"] == "capacidad" and foto(p) == antes
    _poner(p, "capacidad_ilimitada")
    assert comprar(p, l, c)["ok"] and sum(x["n"] for x in p.j.encima) == 21


def test_cambio_de_precio_exige_nueva_confirmacion(tienda, monkeypatch):
    p, l, c = tienda
    s = pedido(p, l, c)
    precio = p.precio_producto
    monkeypatch.setattr(p, "precio_producto", lambda *a: precio(*a) + 1)
    antes = foto(p)
    assert comprar(p, l, c, s=s)["motivo"] == "precio_cambiado" and foto(p) == antes
    assert comprar(p, l, c)["ok"]


@pytest.mark.parametrize("cambio", ["menu", "lejos", "muerto", "cuerpo", "infancia", "vehiculo", "partida"])
def test_callback_obsoleto_no_toca_dinero_ni_mercancia(tienda, cambio):
    p, l, c = tienda
    s = pedido(p, l, c)
    if cambio == "menu":
        p.app.pila.append(object())
    elif cambio == "lejos":
        p.j.x += 100
    elif cambio == "muerto":
        p.j.salud = 0
    elif cambio == "cuerpo":
        p.j.ciclo_vida["jugador"]["id"] = "otro-cuerpo"
    elif cambio == "infancia":
        p.j.infancia.datos = dict(fase="infancia")
    elif cambio == "vehiculo":
        p.j.veh = object()
    else:
        p.app.partida = object()
    antes = foto(p)
    assert comprar(p, l, c, s=s)["motivo"] == "contexto" and foto(p) == antes
    if cambio == "vehiculo":
        p.j.veh = None
    if cambio == "menu":
        p.app.pila.pop()
    if cambio == "partida":
        p.app.partida = p


def test_permiso_que_cambia_protagonista_no_compromete(tienda):
    p, l, c = tienda
    s = pedido(p, l, c)
    viejo = p.j
    nuevo = Jugador()
    def sustituir():
        p.j = nuevo
        return True
    s.permiso = sustituir
    dinero = viejo.dinero
    assert comprar(p, l, c, s=s)["motivo"] == "contexto"
    assert viejo.dinero == dinero and not viejo.comercio_local.datos
    p.j = viejo


def test_cierre_se_revalida_al_comprar_y_canonical(tienda, monkeypatch):
    p, l, c = tienda
    padre = p.lug("bar_puerto")
    p.datos["comercios_historicos"][0]["negocio"] = padre.id
    s = pedido(p, l, c)
    original = p.lugar_abierto
    monkeypatch.setattr(p, "lugar_abierto", lambda lugar: False if lugar is padre else original(lugar))
    antes = foto(p)
    assert comprar(p, l, c, s=s)["motivo"] == "contexto" and foto(p) == antes


def test_comer_nativo_sin_hueco_en_bolsa_y_no_repite_efectos(tienda):
    p, l, c = tienda
    p.j.encima = [p._lote_de(p.producto("agua_botella"), 20)]
    p.j.hambre = 90
    s = pedido(p, l, c, "comer")
    antes = copy.deepcopy(p.j.encima)
    r = comprar(p, l, c, modo="comer", s=s)
    assert r["ok"] and p.j.encima == antes
    assert p.j.hambre == 90 - p.producto("sandwich")["hambre"]
    assert p.j.stats["tentempies"] == 1 and p.j.stats["compras"] == 1
    despues = foto(p)
    assert comprar(p, l, c, modo="comer", s=s)["ok"] and foto(p) == despues


def test_rechazo_nativo_o_callback_fallido_no_cobra_ni_alimenta(tienda, monkeypatch):
    p, l, c = tienda
    p.j.hambre = p.j.sed = 0
    monkeypatch.setattr(p, "_sin_ganas", lambda info: "Sin hambre.")
    antes = foto(p)
    assert comprar(p, l, c, modo="comer")["motivo"] == "consumo" and foto(p) == antes
    monkeypatch.setattr(p, "_sin_ganas", lambda info: "")
    lote = p._lote_de(p.producto("sandwich"), 1)
    lotes = [lote]
    assert p.comer_lote(lotes, lote, confirmar=lambda: False) is None
    assert lotes == [p._lote_de(p.producto("sandwich"), 1)] and foto(p) == antes
    assert p.comer_lote(lotes, lote)
    assert not lotes and p.j.stats["tentempies"] == 1


def test_fallo_de_sonido_no_repite_cobro_stock_ni_comida(tienda, monkeypatch):
    p, l, c = tienda
    p.j.hambre = 90
    s = pedido(p, l, c, "comer")
    original = p.son
    def fallar(nombre, *a, **kw):
        if nombre == "caja":
            raise RuntimeError("sonido simulado")
        return original(nombre, *a, **kw)
    monkeypatch.setattr(p, "son", fallar)
    with pytest.raises(RuntimeError, match="sonido simulado"):
        comprar(p, l, c, modo="comer", s=s)
    despues = foto(p)
    assert comprar(p, l, c, modo="comer", s=s)["ok"] and foto(p) == despues


def test_reposicion_no_repite_dia_retroceso_ni_guardado(tienda):
    p, l, c = tienda
    assert comprar(p, l, c, 3)["ok"]
    stock = lambda: next(o["disponibles"] for o in c.ofertas(l, "mostrador", "llevar") if o["id"] == "sandwich")
    d = json.loads(json.dumps(p.j.a_dict()))
    p.j.de_dict(d)
    assert stock() == 0 and comprar(p, l, c)["motivo"] == "agotado"
    dia = p.dia
    p.dia -= 1
    assert stock() == 0
    p.dia = dia
    assert stock() == 0
    p.dia += 1
    assert stock() == 3 and comprar(p, l, c, 3)["ok"] and stock() == 0
    p.reloj = 0
    assert stock() == 0


def test_caja_canonica_cobra_exacto_sin_bono_ni_ingreso_pasivo(tienda):
    p, l, c = tienda
    p.j.propiedades.append(l.id)
    p.j.locales[l.id] = dict(modo="propio")
    assert comprar(p, l, c)["ok"]
    saldo = c.caja(l)["saldo"]
    assert locales.ingreso(p, l) == 0 and p.ingreso_negocio(l) == 0
    assert p.ingreso_negocio(l, detalle=True) == (0, 0)
    antes = p.j.dinero
    s = pedido(p, l, c, "caja", "")
    assert c.cobrar(l, solicitud=s)["precio"] == saldo
    assert p.j.dinero == antes + saldo == 1000 and c.caja(l)["saldo"] == 0
    assert c.caja(l)["ventas"] == c.caja(l)["cobrado"] == saldo
    despues = foto(p)
    assert c.cobrar(l, solicitud=s)["ok"] and foto(p) == despues
    assert locales.en_persona(p, l) is None
    assert locales.cobrar_en_persona(p, SimpleNamespace(propio={}, l=l), 100) == 0
    assert foto(p) == despues


def test_propietario_cambia_antes_de_recoger(tienda):
    p, l, c = tienda
    p.j.propiedades.append(l.id)
    assert comprar(p, l, c)["ok"]
    s = pedido(p, l, c, "caja", "")
    p.j.propiedades.remove(l.id)
    antes = foto(p)
    assert c.cobrar(l, solicitud=s)["motivo"] == "dueno" and foto(p) == antes


def test_no_altera_otro_negocio_ni_compra_nativa(tienda):
    p, l, c = tienda
    otro = p.lug("tienda_centro")
    antes = p.j.dinero
    assert p.comprar_productos(otro, {"agua_botella": 1})
    assert p.j.dinero < antes and not c.datos
    negocio = next(x for x in p.lugares.values() if x.tipo == "negocio" and x.get("ingresos", 0) > 0)
    assert p.ingreso_negocio(negocio) > 0


def test_ultimo_producto_compartido_entre_npc_y_jugador(tienda):
    p, l, c = tienda
    p.datos["comercios_historicos"][0]["existencias"] = 1
    q = _persona(p, lugar=l, dinero=100)
    q.hambre = 90
    assert N._planear(p, q)
    assert q.necesidades_npc["oferta"].get("comercio") == "mostrador"
    s = pedido(p, l, c)
    assert N._entrar(p, q)
    coste = q.necesidades_npc["pagado"]
    assert q.dinero == q.tr_bolsillo["dinero"] == 100 - coste
    assert c.caja(l)["saldo"] == coste and p.j.dinero == 1000
    assert comprar(p, l, c, s=s)["motivo"] == "agotado"
    assert q.hambre == 90
    N._terminar(p, q)
    assert q.hambre == 90 - p.producto("sandwich")["hambre"]
    assert c.caja(l)["saldo"] == coste


def test_npc_sin_fondos_o_stock_no_se_alimenta(tienda):
    p, l, c = tienda
    q = _persona(p, lugar=l, dinero=100)
    q.hambre = 90
    assert N._planear(p, q)
    q.tr_bolsillo["dinero"] = q.dinero = 0
    antes = copy.deepcopy(c.datos)
    assert not N._entrar(p, q)
    assert c.datos == antes and q.hambre == 90
    q.tr_bolsillo["dinero"] = q.dinero = 100
    assert N._planear(p, q)
    assert comprar(p, l, c, 3)["ok"]
    antes = copy.deepcopy(c.datos)
    assert not N._entrar(p, q) and c.datos == antes and q.hambre == 90


def test_comida_npc_pagada_se_guarda_y_termina_sin_doble_venta(tienda):
    p, l, c = tienda
    q = _persona(p, lugar=l, dinero=100)
    q.hambre = 90
    assert N._planear(p, q) and N._entrar(p, q)
    coste = q.necesidades_npc["pagado"]
    cuerpo = json.loads(json.dumps(N.guardar_persona(q)))
    cuentas = json.loads(json.dumps(p.j.a_dict()))
    restaurado = Persona("civil", l.x, l.y, q.nombre)
    N.cargar_persona(restaurado, cuerpo)
    p.personas[:] = [restaurado]
    p.j.de_dict(cuentas)
    N._terminar(p, restaurado)
    assert restaurado.hambre == 90 - p.producto("sandwich")["hambre"]
    assert restaurado.tr_bolsillo["dinero"] == 100 - coste
    assert c.caja(l)["saldo"] == coste and len(c.datos["recibos"]) == 1


def test_estado_antiguo_y_copia_no_comparten_ledger():
    e = EstadoComercioLocal()
    e.de_dict({})
    assert e.datos == {}
    d = {"comercio_local_datos": {"cajas": {"local": {"saldo": 8}}}}
    e.de_dict(d)
    e.datos["cajas"]["local"]["saldo"] = 1
    assert d["comercio_local_datos"]["cajas"]["local"]["saldo"] == 8


def test_heredero_conserva_caja_mundial_y_ngplus_la_reinicia(robot):
    from juego import herencia_personaje as H
    p = preparar(robot)
    hijo(p)
    mundo = {"cajas": {"local": {"saldo": 23, "ventas": 40, "cobrado": 17}},
             "almacenes": {"mostrador": {"dia": p.dia, "stock": {"sandwich": 1}}}}
    p.j.comercio_local.datos = copy.deepcopy(mundo)
    p.j.salud = 0
    assert H.muerte_natural(p)
    elegir(robot, "Continuar con Elena")
    assert robot.p.j.comercio_local.datos == mundo
    robot.p.j.comercio_local.datos["cajas"]["local"]["saldo"] = 0
    assert p.j.comercio_local.datos == mundo
    otro = preparar(robot)
    otro.j.comercio_local.datos = copy.deepcopy(mundo)
    otro.j.salud = 0
    assert H.muerte_natural(otro)
    assert robot.p is not otro and robot.p.j.comercio_local.datos == {}
