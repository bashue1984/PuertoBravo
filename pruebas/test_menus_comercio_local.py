"""Compras reales desde menús, contexto capturado y ayuda de los mostradores."""
import copy
import json
from pathlib import Path

import pygame
import pytest

from editor import modelo
from editor.esquema_comercios_historicos import aplicar
from juego import ciclo_vida as C, equipo_especial as E, encuentros, menus_lugar, menus_comercio_local as M
from juego.entidades import Jugador, Vehiculo
from juego.menus import Menu, Opcion
from pruebas.ayudas import partida, elegir, al_juego
from pruebas.test_navegacion_interiores import colocar, recargar

RAIZ = Path(__file__).resolve().parents[1]


def _base(robot, lugar="lyons_wimpy", edad=25):
    p = partida(robot, dinero=10000, horarios="apagado", permitir_trucos=False, vida_realista=True)
    C.cuerpo(p).update(edad_dias=edad * C.ANIO, limite_dias=150 * C.ANIO)
    p.j.infancia.datos["fase"] = "adulta"
    p.dia, p.reloj = 1, 600
    p.j.hambre, p.j.sed, p.j.salud = 80.0, 80.0, 50.0
    l = colocar(p, lugar)
    assert p.mundo.id == l.mapa
    return p, l


def _pedido(robot, lugar="lyons_wimpy", modo="llevar", producto="hist_hamburguesa"):
    p, l = _base(robot, lugar)
    menus_lugar.lugar(p, l)
    assert isinstance(p.app.pila[-1], M.MenuComercio)
    elegir(robot, ("Sentarme y consultar" if lugar in ("lyons_comedor", "lyons_salon_te") else "Comer aquí") if modo == "comer" else "Comprar para llevar")
    elegir(robot, p.producto(producto)["nombre"])
    assert isinstance(p.app.pila[-1], M.MenuPedido)
    return p, l, p.app.pila[-1]


def _estado(p):
    return (p.j.dinero, copy.deepcopy(p.j.encima), p.j.hambre, p.j.sed, p.j.salud, p.j.animo,
            copy.deepcopy(p.j.comercio_local.datos), dict(p.j.stats), p.dia, p.reloj, list(p.app.pila))


def _pagar(m):
    return next(o.accion for o in m.opciones if o.texto.startswith(("Pagar ", "Pedir ")))


def test_comprar_para_llevar_crea_lote_nativo_y_no_lo_consume(robot):
    p, l, m = _pedido(robot, "freiduria_historica", producto="hist_pescado_patatas")
    precio = p.precio_producto(l, p.producto("hist_pescado_patatas"))
    dinero, necesidades, reloj = p.j.dinero, (p.j.hambre, p.j.sed, p.j.salud), (p.dia, p.reloj)
    robot.tecla(pygame.K_RIGHT)
    assert m.cantidad == 2
    accion = _pagar(m)
    elegir(robot, "Pagar ")
    lote = next(x for x in p.j.encima if x["id"] == "hist_pescado_patatas")
    assert lote == {"id": "hist_pescado_patatas", "n": 2, "cad": p.dia + 1}
    assert p.j.dinero == dinero - 2 * precio
    assert (p.j.hambre, p.j.sed, p.j.salud) == necesidades and (p.dia, p.reloj) == reloj
    assert p.sis.comercio_local.caja(l)["saldo"] == 2 * precio
    antes = _estado(p)
    accion()
    assert _estado(p) == antes
    q = recargar(robot, p)
    assert next(x for x in q.j.encima if x["id"] == "hist_pescado_patatas") == lote
    assert q.sis.comercio_local.caja(q.lugares[l.id])["saldo"] == 2 * precio


def test_mesa_consume_una_unidad_con_efectos_nativos_sin_hueco_en_bolsa(robot):
    p, l, m = _pedido(robot, "lyons_comedor", "comer", "hist_sopa")
    p.j.encima = [{"id": "pan", "n": 20, "cad": 0}]
    bolsa = copy.deepcopy(p.j.encima)
    precio = p.precio_producto(l, p.producto("hist_sopa"))
    dinero, reloj = p.j.dinero, (p.dia, p.reloj)
    antes_de_servir = []
    def reloj_real(minutos, dt=0.0):
        assert p.j.dinero == dinero and not p.sis.comercio_local.datos
        antes_de_servir.append((minutos, p.j.hambre, p.j.sed, p.j.salud))
    p.eventos.escuchar("tiempo", reloj_real)
    assert not any(o.ajuste for o in m.opciones)
    elegir(robot, "Pedir ")
    p.eventos.dejar("tiempo", reloj_real)
    assert sum(x[0] for x in antes_de_servir) == pytest.approx(5)
    _, hambre, sed, salud = antes_de_servir[-1]
    assert p.j.dinero == dinero - precio and p.j.encima == bolsa
    # La comida nativa hidrata un 40 % de sus 30 puntos, además de los 10 de la sopa.
    assert (p.j.hambre, p.j.sed, p.j.salud) == pytest.approx((max(0, hambre - 30), max(0, sed - 22), salud + 8))
    assert (p.dia, p.reloj) == (reloj[0], reloj[1] + 5)


@pytest.mark.parametrize("edad,permite", [(17, False), (18, True), (64, True), (65, True)])
def test_menu_es_adulto_sin_restriccion_de_mayores(robot, edad, permite):
    p, l = _base(robot, edad=edad)
    antes = _estado(p)
    m = M.menu_lugar(p, l)
    assert isinstance(m, M.MenuComercio) is permite
    if not permite:
        assert _estado(p) == antes


@pytest.mark.parametrize("fase", ["infancia", "transicion"])
def test_no_abre_comercio_normal_durante_infancia_ni_condena(robot, fase):
    p, l = _base(robot)
    p.j.infancia.datos["fase"] = fase
    antes = _estado(p)
    assert M.menu_lugar(p, l) is None
    assert _estado(p) == antes


@pytest.mark.parametrize("cambio", [
    "cerrado", "cubierto", "reabierto", "refrescado", "jugador", "cuerpo", "partida",
    "mundo", "mapa_registro", "lugar", "edificio", "lejos", "vehiculo", "red",
    "muerto", "incapaz", "transicion", "infancia", "horario",
])
def test_callback_capturado_no_compra_fuera_de_su_contexto(robot, cambio):
    p, l, m = _pedido(robot)
    accion = _pagar(m)
    if cambio == "cerrado":
        p.app.cerrar(m)
    elif cambio in ("cubierto", "reabierto"):
        otro = Menu(p.app, "Otro", [Opcion("Esperar")])
        p.app.abrir(otro)
        if cambio == "reabierto":
            p.app.cerrar(otro)
    elif cambio == "refrescado":
        m.refrescar(False)
    elif cambio == "jugador":
        p.j = Jugador()
        C.cuerpo(p)["edad_dias"] = 25 * C.ANIO
    elif cambio == "cuerpo":
        p.j.ciclo_vida["jugador"] = C.nuevo_cuerpo(p, edad=25)
    elif cambio == "partida":
        p.app.partida = object()
    elif cambio == "mundo":
        p.mundo = p.mapas["puerto_bravo"]
    elif cambio == "mapa_registro":
        p.mapas = dict(p.mapas, **{p.mundo.id: copy.copy(p.mundo)})
    elif cambio == "lugar":
        p.lugares = dict(p.lugares, **{l.id: copy.copy(l)})
    elif cambio == "edificio":
        e = p.lugares["lyons_entrada"]
        p.lugares = dict(p.lugares, lyons_entrada=copy.copy(e))
    elif cambio == "lejos":
        p.j.x += 50
    elif cambio == "vehiculo":
        p.j.veh = Vehiculo(p.modelos["utilitario"], l.x, l.y)
    elif cambio == "red":
        p.en_servidor = True
    elif cambio == "muerto":
        C.cuerpo(p)["muerto"] = True
    elif cambio == "incapaz":
        E.estado(p.j)["aturdido"] = 20
    elif cambio == "transicion":
        p.transicion = True
    elif cambio == "infancia":
        p.j.infancia.datos["fase"] = "transicion"
    else:
        p.j.locales_vetados["lyons_entrada"] = {"hasta": p.dia + 1}
    antes = _estado(p)
    accion()
    assert _estado(p) == antes
    p.app.partida = p


def test_cambiar_precio_exige_revisar_antes_de_pagar(robot, datos_de_serie):
    p, l, m = _pedido(robot)
    accion = _pagar(m)
    producto = p.producto("hist_hamburguesa")
    producto["precio"] += 5
    antes = _estado(p)
    accion()
    despues = _estado(p)
    assert despues[:-1] == antes[:-1]
    assert "precio o la oferta ha cambiado" in robot.dicho().lower()
    precio = p.precio_producto(l, producto)
    elegir(robot, "Pagar ")
    assert p.j.dinero == antes[0] - precio


@pytest.mark.parametrize("problema", ["dinero", "capacidad", "consumo"])
def test_cobro_nativo_respeta_rechazos_y_consumo_saciado(robot, problema):
    modo = "comer" if problema == "consumo" else "llevar"
    p, l, m = _pedido(robot, modo=modo)
    if problema == "dinero":
        p.j.dinero = 0
    elif problema == "capacidad":
        p.j.encima = [{"id": "pan", "n": 20, "cad": 0}]
    else:
        p.j.salud = p.j.salud_max
        p.j.hambre = p.j.sed = 0
    antes = _estado(p)
    elegir(robot, "Pagar ")
    despues = _estado(p)
    if problema == "consumo":
        precio = p.precio_producto(l, p.producto("hist_hamburguesa"))
        assert despues[0] == antes[0] - precio
        assert despues[1:6] == antes[1:6] and despues[8:10] == antes[8:10]
        assert p.sis.comercio_local.caja(l) == {"saldo": precio, "ventas": precio, "cobrado": 0}
        assert p.j.comercio_local.datos["almacenes"][l.id]["stock"]["hist_hamburguesa"] == 23
        assert len(p.j.comercio_local.datos["recibos"]) == 1
        esperadas = dict(antes[7])
        for clave, cantidad in (("compras", 1), ("gastado_comida", precio), ("tentempies", 1)):
            esperadas[clave] = esperadas.get(clave, 0) + cantidad
        assert p.j.stats == esperadas
    else:
        assert despues[:-1] == antes[:-1]


@pytest.mark.parametrize("lugar,modos", [
    ("lyons_alimentacion", ["Comprar para llevar"]),
    ("lyons_wimpy", ["Comer aquí", "Comprar para llevar"]),
    ("lyons_comedor", ["Sentarme y consultar la carta: servicio de 5 minutos"]),
    ("lyons_salon_te", ["Sentarme y consultar la carta: servicio de 5 minutos", "Comprar para llevar"]),
    ("freiduria_historica", ["Comprar para llevar"]),
    ("confiteria_historica", ["Comprar para llevar"]),
])
def test_cada_servicio_tiene_su_flujo_sin_venta_generica_duplicada(robot, lugar, modos):
    p, l = _base(robot, lugar)
    menus_lugar.lugar(p, l)
    m = p.app.pila[-1]
    assert isinstance(m, M.MenuComercio)
    for _ in range(3):
        m.refrescar(False)
        menus_lugar._ampliar_edificio(p, l, m)
        opciones = [o.texto for o in m.opciones]
        for modo in modos:
            assert opciones.count(modo) == 1
        assert not any("recupera" in t.lower() and "salud" in t.lower() for t in opciones)
        assert not any(t.startswith("Comprar comida para llevar a casa") for t in opciones)
        assert not any(t.startswith("Recorrer el local") for t in opciones)
        assert sum(getattr(o, "comercio_negocio", False) for o in m.opciones) == 1
        assert not any(t.startswith(("Hacerme con", "Gestionar el local", "Exigir")) for t in opciones)


def test_f1_y_cantidad_no_cobran_y_cubren_todas_las_opciones_propias(robot):
    p, l = _base(robot, "confiteria_historica")
    m = M.menu_lugar(p, l)
    menus = [m]
    elegir(robot, "Comprar para llevar")
    menus.append(p.app.pila[-1])
    elegir(robot, p.producto("hist_caramelos_pera")["nombre"])
    menus.append(p.app.pila[-1])
    antes = p.j.dinero, copy.deepcopy(p.j.encima), copy.deepcopy(p.j.comercio_local.datos)
    for menu in menus:
        assert all(o.ayuda for o in menu.opciones)
    actual = menus[-1]
    for i in range(len(actual.opciones)):
        actual.i = i
        robot.tecla(pygame.K_F1)
    actual.i = 0
    for _ in range(25):
        robot.tecla(pygame.K_RIGHT)
    assert actual.cantidad == 20
    for _ in range(25):
        robot.tecla(pygame.K_LEFT)
    assert actual.cantidad == 1
    assert (p.j.dinero, p.j.encima, p.j.comercio_local.datos) == antes


def test_datos_servicios_hacen_ida_y_vuelta_sin_claves_ocultas():
    aplicar(modelo.ESQUEMAS, [])
    servicios = json.loads((RAIZ / "data/datos/comercios_historicos.json").read_text(encoding="utf-8"))["comercios_historicos"]
    productos = json.loads((RAIZ / "data/datos/vida.json").read_text(encoding="utf-8"))["productos"]
    ids = {p["id"] for p in productos}
    assert [s["id"] for s in servicios[:6]] == [
        "lyons_alimentacion", "lyons_wimpy", "lyons_comedor", "lyons_salon_te",
        "freiduria_historica", "confiteria_historica"]
    assert [s["id"] for s in servicios[6:]] == [
        "vs_little_chef", "cb_happy_eater", "sl_welcome_break", "mf_venta_carretera",
        "pat_vauxhall_comida", "pat_automat_comida", "pat_dreamland_comida",
        "pat_fornos_comida", "pat_montjuic_comida"]
    assert len({s["id"] for s in servicios}) == len(servicios)
    for s in servicios:
        editable = modelo.desempaquetar("comercio_historico", s)
        assert "_extra" not in editable
        assert modelo.empaquetar("comercio_historico", editable) == s
        assert s["productos"] and set(s["productos"]) <= ids
        assert set(s["modos"]) <= {"comer", "llevar"}
        assert len(s["productos"]) == len(set(s["productos"]))


def test_productos_nuevos_tienen_traduccion_y_formato_nativo():
    d = json.loads((RAIZ / "data/datos/vida.json").read_text(encoding="utf-8"))
    en = json.loads((RAIZ / "data/idiomas/en/mods/comercio_local.json").read_text(encoding="utf-8"))["textos"]
    nuevos = [p for p in d["productos"] if p["id"].startswith("hist_")]
    assert len(nuevos) == 13
    for p in nuevos:
        editable = modelo.desempaquetar("producto", p)
        assert "_extra" not in editable
        assert modelo.empaquetar("producto", editable) == p
        assert en[p["nombre"]] != p["nombre"] and en[p["desc"]] != p["desc"]

def test_primera_compra_sin_realismo_inicializa_cuerpo_antes_del_menu(robot):
    p, l = _base(robot)
    p.cfg["vida_realista"] = False
    p.j.ciclo_vida = {}
    menus_lugar.lugar(p, l)
    m = p.app.pila[-1]
    assert isinstance(m, M.MenuComercio)
    assert m.cuerpo == C.cuerpo(p)["id"]
    elegir(robot, "Comprar para llevar")
    elegir(robot, p.producto("hist_hamburguesa")["nombre"])
    dinero = p.j.dinero
    elegir(robot, "Pagar ")
    assert p.j.dinero < dinero
    assert any(x["id"] == "hist_hamburguesa" for x in p.j.encima)


@pytest.mark.parametrize("lugar,canonico,precio", [
    ("lyons_wimpy", "lyons_entrada", 80000),
    ("freiduria_historica", "freiduria_historica", 18000),
    ("confiteria_historica", "confiteria_historica", 14000),
])
def test_compra_nativa_del_negocio_y_caja_sin_duplicacion(robot, lugar, canonico, precio):
    p, l = _base(robot, lugar)
    p.j.dinero = 100000
    antes = list(p.j.propiedades)
    menus_lugar.lugar(p, l)
    elegir(robot, "Comprar el negocio")
    m = p.app.pila[-1]
    assert isinstance(m, M.MenuNegocio) and all(o.ayuda for o in m.opciones)
    accion = next(o.accion for o in m.opciones if o.texto.startswith("Confirmar compra"))
    elegir(robot, "Confirmar compra")
    assert p.j.dinero == 100000 - precio and p.j.propiedades == antes + [canonico]
    assert not p.j.locales.get(l.id)
    accion()
    assert p.j.dinero == 100000 - precio and p.j.propiedades.count(canonico) == 1
    al_juego(robot)
    menus_lugar.lugar(p, l)
    assert sum(getattr(o, "comercio_negocio", False) for o in p.app.pila[-1].opciones) == 1
    elegir(robot, "Comprar para llevar")
    producto = p.sis.comercio_local.servicios(l)[0]["productos"][0]
    elegir(robot, p.producto(producto)["nombre"])
    elegir(robot, "Pagar ")
    saldo = p.sis.comercio_local.caja(l)["saldo"]
    dinero = p.j.dinero
    al_juego(robot)
    menus_lugar.lugar(p, l)
    elegir(robot, "Gestionar ")
    m = p.app.pila[-1]
    cobrar = next(o.accion for o in m.opciones if getattr(o, "comercio_caja", False))
    elegir(robot, "Recoger la caja")
    assert p.j.dinero == dinero + saldo
    assert p.sis.comercio_local.caja(l) == dict(saldo=0, ventas=saldo, cobrado=saldo)
    cobrar()
    assert p.j.dinero == dinero + saldo
    q = recargar(robot, p)
    assert q.j.propiedades.count(canonico) == 1
    assert q.sis.comercio_local.caja(q.lugares[l.id]) == dict(saldo=0, ventas=saldo, cobrado=saldo)


@pytest.mark.parametrize("cambio", ["dinero", "precio", "cubierto", "cerrado", "jugador", "cuerpo"])
def test_confirmacion_de_negocio_revalida_contexto_y_oferta(robot, cambio, datos_de_serie):
    p, l = _base(robot, "confiteria_historica")
    p.j.dinero = 100000
    menus_lugar.lugar(p, l)
    elegir(robot, "Comprar el negocio")
    m = p.app.pila[-1]
    comprar = next(o.accion for o in m.opciones if o.texto.startswith("Confirmar compra"))
    if cambio == "dinero":
        p.j.dinero = 0
    elif cambio == "precio":
        p.lugares[l.id].d["precio"] += 100
    elif cambio == "cubierto":
        p.app.abrir(Menu(p.app, "Otro", [Opcion("Esperar")]))
    elif cambio == "cerrado":
        p.app.cerrar(m)
    elif cambio == "jugador":
        p.j = Jugador()
    else:
        p.j.ciclo_vida["jugador"] = C.nuevo_cuerpo(p, edad=25)
    antes = _estado(p), list(p.j.propiedades)
    comprar()
    assert (_estado(p), p.j.propiedades) == antes


@pytest.mark.parametrize("cambio", ["cubierto", "cerrado", "reabierto", "lejos", "jugador", "cuerpo", "muerto", "horario"])
def test_interrumpir_servicio_de_mesa_no_cobra_ni_entrega(robot, cambio):
    p, l, m = _pedido(robot, "lyons_comedor", "comer", "hist_sopa")
    jugador, dinero = p.j, p.j.dinero
    datos, bolsa = copy.deepcopy(p.sis.comercio_local.datos), copy.deepcopy(p.j.encima)
    observado = []
    oyentes = p.eventos.oyentes("tiempo")
    def interrumpir(minutos, dt=0.0):
        if observado:
            return
        if cambio in ("cubierto", "reabierto"):
            otro = Menu(p.app, "Otro", [Opcion("Esperar")])
            p.app.abrir(otro)
            if cambio == "reabierto":
                p.app.cerrar(otro)
        elif cambio == "cerrado":
            p.app.cerrar(m)
        elif cambio == "lejos":
            p.j.x += 50
        elif cambio == "jugador":
            p.j = Jugador()
        elif cambio == "cuerpo":
            p.j.ciclo_vida["jugador"] = C.nuevo_cuerpo(p, edad=25)
        elif cambio == "muerto":
            C.cuerpo(p)["muerto"] = True
            p.j.salud = 0
        else:
            p.j.locales_vetados["lyons_entrada"] = {"hasta": p.dia + 1}
        observado.append((p.j.hambre, p.j.sed, p.j.salud, p.j.dinero, copy.deepcopy(p.j.encima)))
    p.eventos.escuchar("tiempo", interrumpir)
    _pagar(m)()
    p.eventos.dejar("tiempo", interrumpir)
    assert observado
    assert jugador.dinero == dinero and jugador.encima == bolsa and jugador.comercio_local.datos == datos
    assert (p.j.hambre, p.j.sed, p.j.salud, p.j.dinero, p.j.encima) == observado[-1]
    assert p.eventos.oyentes("tiempo") == oyentes


def test_mesa_con_reloj_detenido_no_avanza_ni_cobra(robot, monkeypatch):
    p, l, m = _pedido(robot, "lyons_comedor", "comer", "hist_sopa")
    monkeypatch.setattr(p, "ritmo_reloj", lambda: 0)
    antes = _estado(p)
    elegir(robot, "Pedir ")
    assert _estado(p) == antes


@pytest.mark.parametrize("marmota", [False, True])
def test_mesa_cruza_medianoche_con_minutos_reales_y_un_solo_recibo(robot, marmota):
    p, l, m = _pedido(robot, "lyons_comedor", "comer", "hist_sopa")
    p.cfg["permitir_trucos"] = True
    if p.truco("dia_marmota") != marmota:
        p.truco_alternar("dia_marmota")
    p.reloj = 1438
    antes = p.j.dinero
    precio = p.precio_producto(l, p.producto("hist_sopa"))
    accion = _pagar(m)
    accion()
    assert p.reloj == 3 and p.dia == (1 if marmota else 2)
    assert p.j.dinero == antes - precio
    assert len(p.sis.comercio_local.datos["recibos"]) == 1
    despues = _estado(p)
    accion()
    assert _estado(p) == despues


def test_muerte_natural_durante_servicio_no_entrega_comida(robot):
    p, l, m = _pedido(robot, "lyons_comedor", "comer", "hist_sopa")
    cuerpo = C.cuerpo(p)
    C._terminal(cuerpo, "vejez")
    cuerpo["agonia"]["restante"] = 1
    dinero, reloj = p.j.dinero, p.reloj
    elegir(robot, "Pedir ")
    assert cuerpo["muerto"] and p.j.ciclo_vida["muerte_pendiente"]
    assert p.j.dinero == dinero and not p.sis.comercio_local.datos
    assert p.reloj == reloj + 1


def test_token_de_mesa_no_autoriza_compra_durante_la_espera(robot, monkeypatch):
    p, l, m = _pedido(robot, "lyons_comedor", "comer", "hist_sopa")
    original, capturado = p.sis.comercio_local.solicitud, []
    def capturar(*args, **kw):
        token = original(*args, **kw)
        capturado.append(token)
        return token
    monkeypatch.setattr(p.sis.comercio_local, "solicitud", capturar)
    resultados = []
    def intentar(minutos, dt=0.0):
        token = capturado[0]
        resultados.append(p.sis.comercio_local.comprar(l, "lyons_comedor", "hist_sopa", modo="comer",
                                                     permiso=token.permiso, solicitud=token))
        assert not resultados[-1]["ok"]
    p.eventos.escuchar("tiempo", intentar)
    elegir(robot, "Pedir ")
    p.eventos.dejar("tiempo", intentar)
    assert resultados and len(p.sis.comercio_local.datos["recibos"]) == 1


@pytest.mark.parametrize("cambio", ["ninguno", "otro", "salir", "sin_truco"])
def test_compra_desde_el_mismo_vehiculo_autorizado_y_motor_apagado(robot, cambio):
    p, l = _base(robot)
    p.cfg["permitir_trucos"] = True
    p.truco_alternar("edificios_desde_vehiculo")
    v = Vehiculo(p.modelos["utilitario"], l.x, l.y)
    p.vehiculos.append(v)
    p.j.veh = v
    v.motor_apagado = True
    menus_lugar.lugar(p, l)
    elegir(robot, "Comprar para llevar")
    elegir(robot, p.producto("hist_hamburguesa")["nombre"])
    m = p.app.pila[-1]
    comprar = _pagar(m)
    if cambio == "otro":
        p.j.veh = Vehiculo(p.modelos["utilitario"], l.x, l.y)
    elif cambio == "salir":
        p.j.veh = None
    elif cambio == "sin_truco":
        p.truco_alternar("edificios_desde_vehiculo")
    antes = _estado(p)
    comprar()
    if cambio == "ninguno":
        assert p.j.dinero < antes[0] and p.j.veh is v and v.motor_apagado
        assert any(x["id"] == "hist_hamburguesa" for x in p.j.encima)
    else:
        assert _estado(p) == antes


@pytest.mark.parametrize("servicio", [
    {"estilo": "otro"}, {"estilo": "mesa"}, {"estilo": "mesa", "minutos": 0},
    {"estilo": "mesa", "minutos": 61}, {"estilo": "mesa", "minutos": True},
    {"estilo": "mesa", "minutos": 1.5}, {"estilo": "mostrador", "minutos": 5},
])
def test_duracion_invalida_no_se_convierte_en_pedido_inmediato(servicio):
    assert M._demora(servicio, "comer") is None
    assert M._demora(servicio, "llevar") is None


def test_cierre_real_durante_servicio_cancela_sin_consumir(robot):
    p, l, m = _pedido(robot, "lyons_comedor", "comer", "hist_sopa")
    p.cfg["horarios"] = "todo"
    h = encuentros.horario_local(p, p.lugares["lyons_entrada"])
    assert h is not None
    p.reloj = h[1] * 60 - 2
    assert m.vigente()
    dinero, datos = p.j.dinero, copy.deepcopy(p.sis.comercio_local.datos)
    _pagar(m)()
    assert p.j.dinero == dinero and p.sis.comercio_local.datos == datos
    assert not m.aqui()
    assert p.reloj == (h[1] * 60 + 3) % 1440


@pytest.mark.parametrize("sin_productos", [False, True])
def test_listas_vacias_conservan_volver_seleccionable(robot, sin_productos):
    p, l = _base(robot, "confiteria_historica")
    p.datos = copy.deepcopy(p.datos)
    s = next(s for s in p.datos["comercios_historicos"] if s["lugar"] == l.id)
    s["productos" if sin_productos else "modos"] = []
    menus_lugar.lugar(p, l)
    if sin_productos:
        elegir(robot, "Comprar para llevar")
    m = p.app.pila[-1]
    volver = [o for o in m.opciones if o.texto == "Volver"]
    assert len(volver) == 1 and volver[0].accion and volver[0].ayuda
    elegir(robot, "Volver")
    assert m not in p.app.pila
