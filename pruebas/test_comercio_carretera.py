"""Servicios de carretera: datos reales, pedidos presenciales y cuentas compartidas."""
import copy
import json
from pathlib import Path

import pytest

from editor import modelo
from juego import ciclo_vida as C, menus_comercio_local as MC, menus_lugar, necesidades_npc as N, cafeterias
from juego.comercio_catalogo import gestionado
from juego.menus import Menu, Opcion
from pruebas.ayudas import elegir, al_juego
from pruebas.test_171_cocina import _sin_azar
from pruebas.test_menus_comercio_local import _base as base_menu
from pruebas.test_navegacion_interiores import colocar, recargar
from pruebas.test_necesidades_npc import _persona

RAIZ = Path(__file__).resolve().parents[1]
SERVICIOS = ("vs_little_chef", "cb_happy_eater", "sl_welcome_break", "mf_venta_carretera")
MESAS = ("vs_little_chef", "mf_venta_carretera")
SEPARADOS = ("sl_welcome_break_surtidor", "sl_welcome_break_descanso", "mf_venta_surtidor")
PEDIDOS = [
    ("vs_little_chef", "carretera_desayuno"),
    ("cb_happy_eater", "sandwich"),
    ("sl_welcome_break", "toallitas"),
    ("mf_venta_carretera", "hist_sopa"),
]


def _base(robot, ident):
    p, l = base_menu(robot, ident)
    _sin_azar()
    p.personas = []
    p.t_evento = p.t_poblar = p.t_policia = 1e9
    p.j.encima = []
    return p, l


def _pedido(robot, ident, producto, modo="llevar"):
    p, l = _base(robot, ident)
    menus_lugar.lugar(p, l)
    assert isinstance(p.app.pila[-1], MC.MenuComercio)
    elegir(robot, ("Sentarme y consultar" if ident in MESAS else "Comer aquí")
           if modo == "comer" else "Comprar para llevar")
    elegir(robot, p.producto(producto)["nombre"])
    assert isinstance(p.app.pila[-1], MC.MenuPedido)
    return p, l, p.app.pila[-1]


def _accion(m):
    return next(o.accion for o in m.opciones if o.texto.startswith(("Pagar ", "Pedir ")))


def _cuentas(p):
    return copy.deepcopy((p.j.dinero, p.j.encima, p.j.comercio_local.datos,
                          {k: p.j.stats.get(k, 0) for k in ("compras", "gastado_comida", "tentempies")}))


def _stock(p, l, producto):
    return next(o["disponibles"] for o in p.sis.comercio_local.ofertas(l, l.id, "llevar")
                if o["id"] == producto)


def test_catalogo_carretera_tiene_ofertas_distintas_y_mostrador_principal():
    datos = json.loads((RAIZ / "data/datos/comercios_historicos.json").read_text(encoding="utf-8"))
    servicios = [s for s in datos["comercios_historicos"] if s["id"] in SERVICIOS]
    assert [s["id"] for s in servicios] == list(SERVICIOS)
    assert len({tuple(s["productos"]) for s in servicios}) == 4
    for s in servicios:
        assert s["id"] == s["lugar"] == s["negocio"]
        assert set(s["modos"]) == {"comer", "llevar"}
        assert s["existencias"] == s["reposicion"] == 24
        assert s["negocio"] not in SEPARADOS
        assert (s.get("estilo", "mostrador"), s.get("minutos", 0)) == (
            ("mesa", 5) if s["id"] in MESAS else ("mostrador", 0))
        editable = modelo.desempaquetar("comercio_historico", s)
        assert "_extra" not in editable
        assert modelo.empaquetar("comercio_historico", editable) == s


def test_desayuno_es_producto_nativo_y_textos_nuevos_tienen_ingles():
    from herramientas import candidato_ci
    pares = candidato_ci.translation_pairs(RAIZ)
    # El puente nativo devuelve el diccionario exacto que fusiona el candidato.
    assert isinstance(pares, dict)
    vida = json.loads((RAIZ / "data/datos/vida.json").read_text(encoding="utf-8"))
    producto = next(p for p in vida["productos"] if p["id"] == "carretera_desayuno")
    assert (producto["precio"], producto["hambre"], producto["caduca"], producto["pasillo"]) == (8, 55, 1, "preparados")
    editable = modelo.desempaquetar("producto", producto)
    assert "_extra" not in editable and modelo.empaquetar("producto", editable) == producto
    instalado = json.loads((RAIZ / "data/idiomas/en/textos.json").read_text(encoding="utf-8"))["textos"]
    fragmento = json.loads((RAIZ / "data/idiomas/en/mods/carretera.json").read_text(encoding="utf-8"))["textos"]
    fragmento.update(json.loads((RAIZ / "data/idiomas/en/mods/areas_servicio.json").read_text(encoding="utf-8"))["textos"])
    servicios = json.loads((RAIZ / "data/datos/comercios_historicos.json").read_text(encoding="utf-8"))["comercios_historicos"]
    textos = [producto["nombre"], producto["desc"]]
    for servicio in servicios:
        if servicio["id"] in SERVICIOS:
            textos.extend([servicio["nombre"], servicio["ayuda"]])
    for mapa in ("villaseca", "cala_brava", "san_lucero", "monteferro"):
        datos = json.loads((RAIZ / f"data/datos/mapas/{mapa}.json").read_text(encoding="utf-8"))
        for lugar in datos["lugares"]:
            if lugar["id"] in SERVICIOS + SEPARADOS:
                textos.extend([lugar["nombre"], lugar["desc"]])
    assert len(textos) == 24 and len(set(textos)) == 24
    for texto in textos:
        assert texto in fragmento and fragmento[texto].strip() and fragmento[texto] != texto
        assert pares.get(texto, instalado.get(texto)) == fragmento[texto]


@pytest.mark.parametrize("ident,producto", PEDIDOS)
def test_cuatro_comercios_venden_lotes_reales_sin_consumo_ni_duplicacion(robot, ident, producto):
    p, l, m = _pedido(robot, ident, producto)
    dinero, reloj = p.j.dinero, (p.dia, p.reloj)
    cuerpo = p.j.hambre, p.j.sed, p.j.salud, p.j.suciedad
    precio = p.precio_producto(l, p.producto(producto))
    repetir = _accion(m)
    elegir(robot, "Pagar ")
    assert p.j.dinero == dinero - precio
    assert p.j.encima == [p._lote_de(p.producto(producto), 1)]
    assert (p.j.hambre, p.j.sed, p.j.salud, p.j.suciedad) == cuerpo
    assert (p.dia, p.reloj) == reloj
    assert _stock(p, l, producto) == 23
    assert p.sis.comercio_local.caja(l) == {"saldo": precio, "ventas": precio, "cobrado": 0}
    antes = _cuentas(p)
    repetir()
    assert _cuentas(p) == antes


@pytest.mark.parametrize("ident,producto", [PEDIDOS[0], PEDIDOS[3]])
def test_mesa_real_espera_cinco_minutos_y_consume_solo_al_terminar(robot, ident, producto):
    p, l, m = _pedido(robot, ident, producto, "comer")
    dinero, reloj, mochila = p.j.dinero, p.reloj, copy.deepcopy(p.j.encima)
    recibidos = []
    def tiempo(minutos, dt=0.0):
        assert p.j.dinero == dinero and not p.j.comercio_local.datos
        recibidos.append((minutos, p.j.hambre))
    p.eventos.escuchar("tiempo", tiempo)
    try:
        repetir = _accion(m)
        elegir(robot, "Pedir ")
    finally:
        p.eventos.dejar("tiempo", tiempo)
    assert sum(m for m, _ in recibidos) == pytest.approx(5)
    assert p.reloj == pytest.approx(reloj + 5) and p.j.encima == mochila
    assert p.j.hambre == pytest.approx(max(0, recibidos[-1][1] - p.producto(producto)["hambre"]))
    assert p.j.dinero == dinero - p.precio_producto(l, p.producto(producto))
    assert _stock(p, l, producto) == 23 and len(p.j.comercio_local.datos["recibos"]) == 1
    antes = _cuentas(p), p.reloj, p.j.hambre
    repetir()
    assert (_cuentas(p), p.reloj, p.j.hambre) == antes


@pytest.mark.parametrize("ident,producto", [PEDIDOS[0], PEDIDOS[3]])
@pytest.mark.parametrize("interrupcion", ["movimiento", "menu", "reloj"])
def test_pedido_de_mesa_interrumpido_no_cobra_reserva_ni_entrega(robot, monkeypatch, ident, producto, interrupcion):
    p, l, m = _pedido(robot, ident, producto, "comer")
    antes = _cuentas(p)
    visto = []
    def interrumpir(minutos, dt=0.0):
        if visto:
            return
        visto.append(minutos)
        if interrupcion == "movimiento":
            p.j.x += 100
        elif interrupcion == "menu":
            p.app.abrir(Menu(p.app, "Interrupción", [Opcion("Volver")]))
    if interrupcion == "reloj":
        monkeypatch.setattr(p, "ritmo_reloj", lambda: 0)
    else:
        p.eventos.escuchar("tiempo", interrumpir)
    try:
        _accion(m)()
    finally:
        p.eventos.dejar("tiempo", interrumpir)
    assert _cuentas(p) == antes
    assert _stock(p, l, producto) == 24


@pytest.mark.parametrize("ident,producto", PEDIDOS)
def test_pedido_de_un_local_no_se_ejecuta_despues_de_visitar_otro(robot, ident, producto):
    p, l, m = _pedido(robot, ident, producto)
    callback = _accion(m)
    siguiente = SERVICIOS[(SERVICIOS.index(ident) + 1) % len(SERVICIOS)]
    colocar(p, siguiente)
    antes = _cuentas(p)
    callback()
    assert _cuentas(p) == antes and _stock(p, l, producto) == 24


@pytest.mark.parametrize("edad,fase", [(17, "adulta"), (18, "infancia"), (18, "transicion")])
def test_nuevas_tiendas_no_abren_el_comercio_adulto_durante_la_infancia(robot, edad, fase):
    p, l = _base(robot, "vs_little_chef")
    C.cuerpo(p)["edad_dias"] = edad * C.ANIO
    p.j.infancia.datos["fase"] = fase
    antes = _cuentas(p), list(p.app.pila)
    assert MC.menu_lugar(p, l) is None
    assert (_cuentas(p), list(p.app.pila)) == antes


@pytest.mark.parametrize("ident", SERVICIOS)
def test_npc_normal_compra_en_su_local_y_espera_su_tiempo_sin_cobrar_al_jugador(robot, ident):
    p, l = _base(robot, ident)
    q = _persona(p, lugar=l, dinero=100)
    q.hambre, q.sed = 90, 0
    assert N._planear(p, q)
    assert q.necesidades_npc["lugar"] == l.id
    oferta = q.necesidades_npc["oferta"]
    assert oferta["comercio"] == l.id
    producto = oferta["producto"]
    info = p.lote_info(p._lote_de(p.producto(producto), 1))
    duracion = (4 if info["bebida"] else 8) + (5 if ident in MESAS else 0)
    dinero = p.j.dinero
    assert N._entrar(p, q)
    assert q.necesidades_npc["restante"] == duracion
    coste = q.necesidades_npc["pagado"]
    assert q.dinero == q.tr_bolsillo["dinero"] == 100 - coste
    assert p.j.dinero == dinero and q.hambre == 90
    assert _stock(p, l, producto) == 23
    cuentas = copy.deepcopy(p.j.comercio_local.datos)
    N.avanzar(p, duracion - 1)
    assert q.necesidades_npc["restante"] == 1 and q.hambre >= 90
    assert not N._entrar(p, q)
    N.avanzar(p, 1)
    assert q.hambre < 90 and q.necesidades_npc.get("fase") != "cuidado"
    assert p.j.comercio_local.datos == cuentas and p.j.dinero == dinero


def test_tienda_welcome_break_articulos_no_comestibles_solo_para_llevar(robot):
    p, l = _base(robot, "sl_welcome_break")
    c = p.sis.comercio_local
    assert {"toallitas", "desodorante"} <= {o["id"] for o in c.ofertas(l, l.id, "llevar")}
    assert not {"toallitas", "desodorante"} & {o["id"] for o in c.ofertas(l, l.id, "comer")}
    p.j.suciedad = 80
    def permiso():
        return p.app.pila[-1] is p
    pedido = c.solicitud(l, l.id, "comer", permiso)
    assert pedido is not None
    antes = _cuentas(p), p.j.suciedad
    resultado = c.comprar(l, l.id, "toallitas", modo="comer", solicitud=pedido)
    assert not resultado["ok"]
    assert (_cuentas(p), p.j.suciedad) == antes
    menus_lugar.lugar(p, l)
    elegir(robot, "Comer aquí")
    opciones = [o.texto for o in p.app.pila[-1].opciones]
    assert not any(p.producto(ident)["nombre"] in texto
                   for ident in ("toallitas", "desodorante") for texto in opciones)
    al_juego(robot)
    menus_lugar.lugar(p, l)
    elegir(robot, "Comprar para llevar")
    elegir(robot, p.producto("toallitas")["nombre"])
    elegir(robot, "Pagar ")
    lote = next(x for x in p.j.encima if x["id"] == "toallitas")
    dinero, caja = p.j.dinero, copy.deepcopy(c.datos)
    al_juego(robot)
    assert p.comer_lote(p.j.encima, lote)
    assert p.j.suciedad < 80 and not p.j.encima
    assert p.j.dinero == dinero and c.datos == caja


def test_propiedad_y_caja_guardadas_incluyen_instalaciones_del_area(robot):
    p, l = _base(robot, "sl_welcome_break")
    p.j.dinero = 100000
    menus_lugar.lugar(p, l)
    elegir(robot, "Comprar el negocio")
    elegir(robot, "Confirmar compra")
    assert p.j.propiedades.count(l.id) == 1 and p.j.dinero == 65000
    assert not set(SEPARADOS) & set(p.j.propiedades)
    for ident in SEPARADOS:
        otro = p.lugares[ident]
        assert gestionado(p, otro)
        servicios = p.sis.comercio_local.servicios(otro)
        if otro.tipo == "hotel":
            assert len(servicios) == 1 and servicios[0]["id"] == "cafeteria:" + ident
            assert servicios[0]["anexo"] and servicios[0]["negocio"] == l.id
        else:
            assert servicios == []
        assert p.sis.comercio_local.es_dueno(otro) == (ident != "mf_venta_surtidor")
    al_juego(robot)
    menus_lugar.lugar(p, l)
    elegir(robot, "Comprar para llevar")
    elegir(robot, p.producto("toallitas")["nombre"])
    elegir(robot, "Pagar ")
    caja = p.sis.comercio_local.caja(l)
    q = recargar(robot, p)
    lugar = q.lugares[l.id]
    assert q.j.propiedades.count(l.id) == 1
    assert _stock(q, lugar, "toallitas") == 23 and q.sis.comercio_local.caja(lugar) == caja
    original = q.dia
    q.dia -= 1
    assert _stock(q, lugar, "toallitas") == 23
    q.dia = original
    assert _stock(q, lugar, "toallitas") == 23
    q.dia += 1
    assert _stock(q, lugar, "toallitas") == 24


def test_cafeteria_del_hotel_vende_presencialmente_y_abona_la_caja_del_area(robot):
    p, l = _base(robot, "sl_welcome_break_descanso")
    c = p.sis.comercio_local
    sid = "cafeteria:" + l.id
    cabecera = p.lugares["sl_welcome_break"]
    p.j.propiedades.append(cabecera.id)
    oferta = c.ofertas(l, sid, "llevar")[0]
    def permiso():
        return p.app.pila[-1] is p
    solicitud = c.solicitud(l, sid, "llevar", permiso)
    assert solicitud is not None
    dinero = p.j.dinero
    resultado = c.comprar(l, sid, oferta["id"], 1, modo="llevar", solicitud=solicitud)
    assert resultado["ok"] and p.j.dinero == dinero - oferta["precio"]
    assert c.caja(cabecera) == c.caja(l) == {
        "saldo": oferta["precio"], "ventas": oferta["precio"], "cobrado": 0}
    assert l.id not in c.datos["cajas"]
    assert any(x["id"] == oferta["id"] and x["n"] == 1 for x in p.j.encima)
    assert next(x for x in c.ofertas(l, sid, "llevar") if x["id"] == oferta["id"])["disponibles"] == oferta["disponibles"] - 1
    despues = _cuentas(p)
    assert c.comprar(l, sid, oferta["id"], 1, modo="llevar", solicitud=solicitud) == resultado
    assert _cuentas(p) == despues
    q = recargar(robot, p)
    assert q.sis.comercio_local.es_dueno(q.lugares[l.id])
    assert q.sis.comercio_local.caja(q.lugares[l.id]) == {
        "saldo": oferta["precio"], "ventas": oferta["precio"], "cobrado": 0}


@pytest.mark.parametrize("conexion", ["servidor", "cliente", "anfitrion", "enlace"])
def test_cafeterias_locales_no_resuelven_edificios_ni_ofrecen_catalogo_en_red(robot, monkeypatch, conexion):
    p, _ = _base(robot, "sl_welcome_break_descanso")
    l = p.lugares["sl_welcome_break_descanso"]
    assert cafeterias.plantilla(p, l) and cafeterias.registros(p)
    antes = _cuentas(p)
    if conexion == "servidor":
        p.en_servidor = True
    elif conexion == "cliente":
        monkeypatch.setattr(p, "online_activo", lambda: True)
    elif conexion == "anfitrion":
        monkeypatch.setattr(p, "es_anfitrion", lambda: True)
    else:
        monkeypatch.setattr(p.app, "enlace", object())
    assert cafeterias.plantilla(p, l) is None
    assert cafeterias.registros(p) == []
    assert not cafeterias.edificio(p, l)
    assert _cuentas(p) == antes
