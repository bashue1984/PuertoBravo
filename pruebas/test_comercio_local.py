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
    l.d["edificio_id"] = l.id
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


@pytest.mark.parametrize("cambio", ["menu", "lejos", "muerto", "cuerpo", "infancia", "vehiculo", "partida", "caida", "transicion", "local_obsoleto"])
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
    elif cambio == "caida":
        p.caida = {"altura": 40}
    elif cambio == "transicion":
        p.transicion = 1
    elif cambio == "local_obsoleto":
        p._local = l
        p.j.x += 100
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
    padre.d["edificio_id"] = padre.id
    l.d["edificio_id"] = padre.id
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
    pagado = copy.deepcopy(q.necesidades_npc)
    assert not N._entrar(p, q) and q.necesidades_npc == pagado
    N.avanzar(p, 2)
    assert q.necesidades_npc["restante"] == 6 and q.hambre >= 90
    cuerpo = json.loads(json.dumps(N.guardar_persona(q)))
    cuentas = json.loads(json.dumps(p.j.a_dict()))
    restaurado = Persona("civil", l.x, l.y, q.nombre)
    N.cargar_persona(restaurado, cuerpo)
    p.personas[:] = [restaurado]
    p.j.de_dict(cuentas)
    pagado = copy.deepcopy(c.datos)
    assert restaurado.necesidades_npc["restante"] == 6
    assert N.persona(p, restaurado, .25) and not N._entrar(p, restaurado)
    N.avanzar(p, 5)
    assert restaurado.necesidades_npc["restante"] == 1 and restaurado.hambre >= 90
    N.avanzar(p, 1)
    assert restaurado.necesidades_npc.get("fase") != "cuidado" and restaurado.hambre < 90
    assert restaurado.tr_bolsillo["dinero"] == 100 - coste
    assert c.datos == pagado and c.caja(l)["saldo"] == coste and len(c.datos["recibos"]) == 1


def test_estado_antiguo_y_copia_no_comparten_ledger():
    e = EstadoComercioLocal()
    e.de_dict({})
    assert e.datos == {}
    d = {"comercio_local_datos": {"cajas": {"local": {"saldo": 8}}}}
    e.de_dict(d)
    e.datos["cajas"]["local"]["saldo"] = 1
    assert d["comercio_local_datos"]["cajas"]["local"]["saldo"] == 8


def test_heredero_conserva_caja_mundial(robot):
    from juego import herencia_personaje as H
    p = preparar(robot)
    hijo(p)
    mundo = {"cajas": {"local": {"saldo": 23, "ventas": 40, "cobrado": 17}},
             "almacenes": {"mostrador": {"dia": p.dia, "stock": {"sandwich": 1}}}}
    p.j.comercio_local.datos = copy.deepcopy(mundo)
    p.j.salud = 0
    assert H.muerte_natural(p)
    elegir(robot, "Continuar como Elena")
    robot.saltar_dialogos()
    assert robot.p is p and p.j.nombre == "Elena"
    assert p.j.comercio_local.datos == mundo
    p.j.comercio_local.datos["cajas"]["local"]["saldo"] = 0
    assert mundo["cajas"]["local"]["saldo"] == 23


def test_muerte_sin_heredero_conserva_comercio_en_hospital(robot):
    from juego import herencia_personaje as H
    p = preparar(robot)
    cuerpo = ciclo_vida.cuerpo(p)["id"]
    mundo = {"cajas": {"local": {"saldo": 23, "ventas": 40, "cobrado": 17}}}
    p.j.comercio_local.datos = copy.deepcopy(mundo)
    p.j.salud = 0
    assert H.muerte_natural(p)
    robot.saltar_dialogos()
    assert robot.p is p and ciclo_vida.cuerpo(p)["id"] != cuerpo
    assert ciclo_vida.edad(p) == 18 and p.j.comercio_local.datos == mundo


def test_ngplus_manual_reinicia_comercio_como_el_resto_del_mundo(robot, monkeypatch, tmp_path):
    import pygame
    from juego import menus_partidas as MP
    p = preparar(robot)
    p.j.comercio_local.datos = {"cajas": {"local": {"saldo": 23, "ventas": 40, "cobrado": 17}}}
    p.j.dinero = 1234
    monkeypatch.setattr(MP, "CARPETA", str(tmp_path / "partidas"))
    MP.escribir_ranura(p, "1")
    MP.partida_mas(p.app)
    menu = p.app.pila[-1]
    menu.i = 0
    robot.tecla(pygame.K_RETURN)
    assert robot.p is not p and robot.p.j.comercio_local.datos == {}
    assert robot.p.j.dinero == 1234
    assert MP.leer_ranura("1")["jugador"]["comercio_local_datos"] == p.j.comercio_local.datos


def test_npc_en_combate_no_compra_por_callback_directo(tienda):
    p, l, c = tienda
    q = _persona(p, lugar=l, dinero=100)
    q.hambre = 90
    assert N._planear(p, q)
    q.hostil, q.avisado = True, True
    antes = copy.deepcopy(c.datos)
    r = c.comprar_npc(q, l, q.necesidades_npc["oferta"])
    assert not r["ok"] and c.datos == antes and q.dinero == 100 and q.hambre == 90


def test_producto_malformado_falla_antes_de_debitar(tienda, monkeypatch):
    p, l, c = tienda
    s = pedido(p, l, c)
    prod = p.producto
    monkeypatch.setattr(p, "producto", lambda pid: dict(prod(pid), caduca="mal") if pid == "sandwich" else prod(pid))
    antes = foto(p)
    assert comprar(p, l, c, s=s)["motivo"] == "pedido"
    assert foto(p) == antes


def test_confirmacion_revalida_fondos_y_mercancia(tienda, monkeypatch):
    p, l, c = tienda
    p.j.hambre = 90
    original = p.comer_lote
    def competir(lotes, lote, **kw):
        p.j.dinero = 0
        return original(lotes, lote, **kw)
    monkeypatch.setattr(p, "comer_lote", competir)
    assert comprar(p, l, c, modo="comer")["motivo"] == "consumo"
    assert p.j.hambre == 90 and not p.j.encima and not c.datos and p.j.dinero == 0

def test_caja_no_pisa_venta_intercalada_en_permiso(tienda):
    p, l, c = tienda
    p.j.propiedades.append(l.id)
    assert comprar(p, l, c)["ok"]
    s = pedido(p, l, c, "caja", "")
    veces = 0
    def intercalar():
        nonlocal veces
        veces += 1
        if veces == 2:
            d = copy.deepcopy(c.datos)
            d["cajas"][l.id]["saldo"] += 7
            d["cajas"][l.id]["ventas"] += 7
            p.j.comercio_local.datos = d
        return True
    s.permiso = intercalar
    dinero, saldo = p.j.dinero, c.caja(l)["saldo"]
    assert c.cobrar(l, solicitud=s)["motivo"] == "contexto"
    assert p.j.dinero == dinero and c.caja(l)["saldo"] == saldo + 7


@pytest.mark.parametrize("marcado", [False, True])
def test_vehiculo_muerto_rechaza_incluso_con_truco(tienda, marcado):
    from juego.entidades import Vehiculo
    p, l, c = tienda
    v = Vehiculo(p.modelos["utilitario"], l.x, l.y)
    p.vehiculos.append(v)
    p._subir(v, False)
    _poner(p, "edificios_desde_vehiculo")
    s = pedido(p, l, c)
    v.salud = 0
    v.muerto = marcado
    antes = foto(p)
    assert not comprar(p, l, c, s=s)["ok"] and foto(p) == antes

def test_compra_negocio_nativa_con_recibo_unico_y_caja_compartida(tienda):
    p, l, c = tienda
    l.d["precio"] = 500
    s = pedido(p, l, c, "negocio", "")
    assert c.oferta_negocio(l)["disponible"]
    r = c.comprar_negocio(l, solicitud=s)
    assert r["ok"] and r["precio"] == 500 and p.j.dinero == 500
    assert p.j.propiedades.count(l.id) == 1 and c.es_dueno(l)
    assert not c.oferta_negocio(l)["disponible"]
    antes = foto(p)
    assert c.comprar_negocio(l, solicitud=s) == r and foto(p) == antes
    assert p.j.propiedades.count(l.id) == 1
    assert comprar(p, l, c)["ok"]
    recoger = pedido(p, l, c, "caja", "")
    assert c.cobrar(l, solicitud=recoger)["ok"] and p.j.dinero == 500


@pytest.mark.parametrize("cambio", ["precio", "fondos", "lejos", "ya_comprado"])
def test_compra_negocio_revalida_presupuesto_y_propiedad(tienda, cambio):
    p, l, c = tienda
    l.d["precio"] = 500
    s = pedido(p, l, c, "negocio", "")
    if cambio == "precio":
        l.d["precio"] += 1
    elif cambio == "fondos":
        p.j.dinero = 499
    elif cambio == "lejos":
        p.j.x += 50
    else:
        p.j.propiedades.append(l.id)
    antes = foto(p), list(p.j.propiedades)
    assert not c.comprar_negocio(l, solicitud=s)["ok"]
    assert (foto(p), p.j.propiedades) == antes

def test_no_duplica_menus_de_trabajo_o_propiedad_en_mostrador_gestionado(tienda):
    from juego.menus import Menu, Opcion
    p, l, c = tienda
    menu = Menu(p.app, "Mostrador", [Opcion("Producto")])
    antes = list(menu.opciones)
    locales.opciones_lugar(p, l, menu)
    assert menu.opciones == antes
    otro = p.lug("tienda_centro")
    menu = Menu(p.app, "Tienda", [Opcion("Producto")])
    locales.opciones_lugar(p, otro, menu)
    assert len(menu.opciones) > 1

@pytest.mark.parametrize("ident", ["lyons_alimentacion", "lyons_wimpy", "lyons_comedor", "lyons_salon_te",
                                   "freiduria_historica", "confiteria_historica"])
def test_seis_mostradores_reales_usan_catalogo_y_lote_nativo(robot, ident):
    p = _base(robot)
    p.reloj = 12 * 60
    p.j.dinero, p.j.hambre, p.j.sed = 10000, 90, 90
    l = p.lug(ident)
    assert l is not None
    if p.mundo.id != l.mapa:
        p.cambiar_mapa(l.mapa, l.x, l.y)
    p.j.x, p.j.y = l.x, l.y
    c = p.sis.comercio_local
    servicio = c.servicios(l)[0]
    modo = "llevar" if "llevar" in servicio["modos"] else "comer"
    o = c.ofertas(l, servicio["id"], modo)[0]
    s = pedido(p, l, c, modo, servicio["id"])
    antes, bolsa = p.j.dinero, copy.deepcopy(p.j.encima)
    if modo == "comer" and servicio.get("estilo") == "mesa":
        assert c.esperar(l, s, lambda: True)
    r = c.comprar(l, servicio["id"], o["id"], modo=modo, solicitud=s)
    assert r["ok"] and p.j.dinero == antes - o["precio"]
    assert c.caja(l)["saldo"] == o["precio"]
    assert next(x["disponibles"] for x in c.ofertas(l, servicio["id"], modo) if x["id"] == o["id"]) == 23
    if modo == "llevar":
        assert p.j.encima == bolsa + [p._lote_de(p.producto(o["id"]), 1)]
    else:
        assert p.j.encima == bolsa and p.j.hambre < 90


def test_compra_real_de_lyons_una_propiedad_y_caja_para_ambas_plantas(robot):
    p = _base(robot)
    p.reloj, p.j.dinero = 720, 100000
    c = p.sis.comercio_local
    l = p.lug("lyons_wimpy")
    p.cambiar_mapa(l.mapa, l.x, l.y)
    s = pedido(p, l, c, "negocio", "")
    assert c.comprar_negocio(l, solicitud=s)["ok"]
    assert "lyons_entrada" in p.j.propiedades and l.id not in p.j.propiedades
    total = 0
    for ident in ("lyons_wimpy", "lyons_salon_te"):
        l = p.lug(ident)
        p.cambiar_mapa(l.mapa, l.x, l.y)
        servicio = c.servicios(l)[0]
        o = c.ofertas(l, servicio["id"], "llevar")[0]
        s = pedido(p, l, c, "llevar", servicio["id"])
        assert c.comprar(l, servicio["id"], o["id"], solicitud=s)["ok"]
        total += o["precio"]
    assert set(c.datos["cajas"]) == {"lyons_entrada"} and c.caja(l)["saldo"] == total
    assert c.cobrar(l, solicitud=pedido(p, l, c, "caja", ""))["precio"] == total
    assert p.j.dinero == 20000 and p.j.propiedades.count("lyons_entrada") == 1
    assert all(x not in p.j.propiedades for x in ("lyons_alimentacion", "lyons_wimpy", "lyons_comedor", "lyons_salon_te"))


@pytest.mark.parametrize("mapa", ["lyons_planta_baja", "lyons_planta_alta"])
def test_cliente_nacido_por_poblar_camino_real_y_pago_una_vez(robot, mapa):
    import random
    from juego import trucos_robo
    p = _base(robot)
    p.reloj = 720
    p.cambiar_mapa(mapa, 45, 45)
    p.personas = []
    estado_azar = random.getstate()
    try:
        random.seed(413)
        for _ in range(40):
            p._poblar()
            if len(p.personas) >= 3:
                break
        candidatos = [q for q in p.personas if N.humano(q) and N._libre(p, q)
                      and trucos_robo._bolsillo(p, q)["dinero"] >= 20]
        assert candidatos, [(q.tipo, q.nombre, getattr(q, "tr_bolsillo", None)) for q in p.personas]
        q = candidatos[0]
        q.hambre = 90
        dinero = q.tr_bolsillo["dinero"]
        origen = q.x, q.y
        jugador = p.j.dinero
        for _ in range(1600):
            N.persona(p, q, .1)
            if q.necesidades_npc.get("fase") == "cuidado":
                break
        assert q.necesidades_npc.get("fase") == "cuidado"
        a = q.necesidades_npc
        assert a["oferta"].get("comercio") and (q.x, q.y) != origen
        l = p.lug(a["lugar"])
        assert q.dist(l.x, l.y) <= 2.5 and a["pagado"] > 0
        assert q.tr_bolsillo["dinero"] == dinero - a["pagado"]
        assert p.sis.comercio_local.caja(l)["saldo"] == a["pagado"] and p.j.dinero == jugador
        N._terminar(p, q)
        assert q.hambre < 90 and p.sis.comercio_local.caja(l)["saldo"] == a["pagado"]
    finally:
        random.setstate(estado_azar)

def test_guardado_nativo_completo_conserva_recibos_stock_y_caja(tienda, robot):
    p, l, c = tienda
    assert comprar(p, l, c, 2)["ok"]
    d = json.loads(json.dumps(p.a_dict()))
    anterior = copy.deepcopy(c.datos)
    robot.app.empezar_partida(d)
    nuevo = robot.p
    assert nuevo is not p and nuevo.j.comercio_local.datos == anterior
    nuevo.j.comercio_local.datos["cajas"][l.id]["saldo"] = 0
    assert c.datos == anterior

@pytest.mark.parametrize("estilo,minutos", [("mesa", 0), ("mesa", 61), ("mesa", True),
                                           ("mesa", float("nan")), ("mostrador", 5), ("invalido", 0)])
def test_servicio_malformado_no_se_convierte_en_venta_instantanea(tienda, estilo, minutos):
    p, l, c = tienda
    p.datos["comercios_historicos"][0].update(estilo=estilo, minutos=minutos)
    antes = foto(p)
    assert c.ofertas(l, "mostrador", "comer") == []
    assert c.solicitud(l, "mostrador", "comer", lambda: True) is None
    assert foto(p) == antes


def test_primera_compra_adulta_sin_realismo_prepara_identidad_antes_del_menu(tienda):
    p, l, c = tienda
    p.cfg["vida_realista"] = False
    p.j.ciclo_vida = {}
    assert c.preparar(l)
    ident = p.j.ciclo_vida["jugador"]["id"]
    permiso = lambda: p.j.ciclo_vida["jugador"]["id"] == ident
    s = c.solicitud(l, "mostrador", "llevar", permiso)
    assert s is not None
    assert c.comprar(l, "mostrador", "sandwich", solicitud=s)["ok"]

def test_servicio_no_puede_cobrar_para_otro_edificio(tienda):
    p, l, c = tienda
    s = pedido(p, l, c)
    p.datos["comercios_historicos"][0]["negocio"] = "bar_puerto"
    antes = foto(p)
    assert comprar(p, l, c, s=s)["motivo"] == "contexto" and foto(p) == antes

def mesa(p):
    p.datos["comercios_historicos"][0].update(estilo="mesa", minutos=5)
    p.j.hambre = 90


def test_mesa_exige_certificado_nativo_no_solo_permiso_true(tienda):
    p, l, c = tienda
    mesa(p)
    s = pedido(p, l, c, "comer")
    antes = foto(p)
    assert comprar(p, l, c, modo="comer", s=s)["motivo"] == "servicio" and foto(p) == antes
    reloj, dinero, hambre = p.reloj, p.j.dinero, p.j.hambre
    assert c.esperar(l, s, lambda: True)
    assert p.reloj == pytest.approx(reloj + 5) and p.j.dinero == dinero and p.j.hambre >= hambre
    assert comprar(p, l, c, modo="comer", s=s)["ok"]
    despues = foto(p)
    assert comprar(p, l, c, modo="comer", s=s)["ok"] and foto(p) == despues
    assert not c.esperar(l, s, lambda: True) and p.reloj == pytest.approx(reloj + 5)


def test_mesa_no_acepta_tiempo_inventado_ni_vuelve_a_esperar(tienda, monkeypatch):
    p, l, c = tienda
    mesa(p)
    s = pedido(p, l, c, "comer")
    oyentes = p.eventos.oyentes("tiempo")
    def sin_tiempo(horas):
        p.reloj += horas * 60
    monkeypatch.setattr(p, "pasar_horas", sin_tiempo)
    assert not c.esperar(l, s, lambda: True)
    assert comprar(p, l, c, modo="comer", s=s)["motivo"] == "servicio"
    assert p.j.dinero == 1000 and not c.datos
    assert p.eventos.oyentes("tiempo") == oyentes
    assert not c.esperar(l, s, lambda: True)


def test_mesa_durante_espera_no_paga_y_detecta_interrupcion_que_luego_desaparece(tienda, monkeypatch):
    p, l, c = tienda
    mesa(p)
    s = pedido(p, l, c, "comer")
    original = p.pasar_horas
    def interrumpir(horas):
        assert comprar(p, l, c, modo="comer", s=s)["motivo"] == "servicio"
        original(horas / 2)
        x = p.j.x
        p.j.x += 100
        original(horas / 2)
        p.j.x = x
    monkeypatch.setattr(p, "pasar_horas", interrumpir)
    assert not c.esperar(l, s, lambda: True)
    assert comprar(p, l, c, modo="comer", s=s)["motivo"] == "servicio"
    assert p.j.dinero == 1000 and not c.datos and p.j.hambre >= 90


def test_excepcion_del_reloj_cancela_certificado_y_libera_observador(tienda, monkeypatch):
    p, l, c = tienda
    mesa(p)
    s = pedido(p, l, c, "comer")
    oyentes = p.eventos.oyentes("tiempo")
    def fallar(horas):
        raise RuntimeError("fallo de reloj")
    monkeypatch.setattr(p, "pasar_horas", fallar)
    with pytest.raises(RuntimeError, match="fallo de reloj"):
        c.esperar(l, s, lambda: True)
    assert p.eventos.oyentes("tiempo") == oyentes and not c.datos
    assert comprar(p, l, c, modo="comer", s=s)["motivo"] == "servicio"


def test_mesa_cambia_precio_durante_el_servicio_no_cobra_sin_confirmacion(tienda, monkeypatch):
    p, l, c = tienda
    mesa(p)
    s = pedido(p, l, c, "comer")
    assert c.esperar(l, s, lambda: True)
    precio = p.precio_producto
    monkeypatch.setattr(p, "precio_producto", lambda *a: precio(*a) + 1)
    assert comprar(p, l, c, modo="comer", s=s)["motivo"] == "precio_cambiado"
    assert p.j.dinero == 1000 and not c.datos


def test_para_llevar_en_salon_de_mesa_no_exige_espera(tienda):
    p, l, c = tienda
    mesa(p)
    reloj = p.reloj
    assert comprar(p, l, c)["ok"] and p.reloj == reloj


@pytest.mark.parametrize("producto,necesidad,base", [("agua_botella", "sed", 4), ("sandwich", "hambre", 8)])
@pytest.mark.parametrize("mesa", [False, True])
def test_npc_consume_solo_despues_del_tiempo_nativo(tienda, producto, necesidad, base, mesa):
    p, l, c = tienda
    servicio = p.datos["comercios_historicos"][0]
    servicio["productos"] = [producto]
    if mesa:
        servicio.update(estilo="mesa", minutos=5)
    q = _persona(p, lugar=l, dinero=100)
    q.hambre = q.sed = 0
    setattr(q, necesidad, 90)
    assert N._planear(p, q) and N._entrar(p, q)
    duracion = base + (5 if mesa else 0)
    assert q.necesidades_npc["restante"] == duracion
    coste = q.necesidades_npc["pagado"]
    cuentas = copy.deepcopy(c.datos)
    assert c.ofertas(l, "mostrador", "comer")[0]["disponibles"] == 2
    assert q.tr_bolsillo["dinero"] == 100 - coste
    assert getattr(q, necesidad) == 90
    N.avanzar(p, duracion - 1)
    assert q.necesidades_npc["restante"] == 1 and getattr(q, necesidad) >= 90
    assert not N._entrar(p, q) and c.datos == cuentas
    N.avanzar(p, 1)
    assert q.necesidades_npc.get("fase") != "cuidado" and getattr(q, necesidad) < 90
    assert q.tr_bolsillo["dinero"] == 100 - coste and c.datos == cuentas
    assert c.caja(l)["saldo"] == coste and len(c.datos["recibos"]) == 1


def test_npc_cuidado_interrumpido_no_repite_la_compra_al_recargar(tienda):
    p, l, c = tienda
    q = _persona(p, lugar=l, dinero=100)
    q.hambre = 90
    assert N._planear(p, q) and N._entrar(p, q)
    oferta = copy.deepcopy(q.necesidades_npc["oferta"])
    N.avanzar(p, 1)
    assert q.necesidades_npc["restante"] == 7
    cuentas, bolsillo = copy.deepcopy(c.datos), q.tr_bolsillo["dinero"]
    q.hostil = q.avisado = True
    assert not N.persona(p, q, .25) and q.necesidades_npc == {}
    cuerpo = json.loads(json.dumps(N.guardar_persona(q)))
    restaurado = Persona("civil", l.x, l.y, q.nombre)
    N.cargar_persona(restaurado, cuerpo)
    p.personas[:] = [restaurado]
    assert restaurado.necesidades_npc == {}
    assert not N._entrar(p, restaurado)
    assert not c.comprar_npc(restaurado, l, oferta)["ok"]
    N.avanzar(p, 8)
    assert restaurado.hambre >= 90 and restaurado.tr_bolsillo["dinero"] == bolsillo
    assert c.datos == cuentas and len(c.datos["recibos"]) == 1
