"""El género por ingredientes de tus bares y restaurantes (cocina_negocios.py): los platos gastan, se acaban, dejan de
servirse, se reponen (proveedor, encargado, granja, pesca), caducan y se nota en la caja. Con «no», todo como antes."""
import json
import os
import random

import pytest

from ayudas import partida, texto
from juego import clientela as C, cocina_negocios as CN, config, locales as L, menus_cocina_negocios as MC, menus_lugar, rutas
from juego.entidades import Jugador
from juego.menus import Menu


class _Siempre:
    """Un azar que siempre saca lo que no falla."""
    def random(self):
        return 0.999

    def choice(self, s):
        return list(s)[0]


_DESDE = {}


def _callar(robot):
    """Desde aquí se cuenta lo que se oye."""
    _DESDE["n"] = len(robot.app.voz.registro)


def _oido(robot):
    return " | ".join(robot.app.voz.registro[_DESDE.get("n", 0):])


def elegir(m, trozo):
    """Intro en la opción de este menú que empieza así."""
    return next(o for o in m.opciones if texto(o).startswith(trozo)).accion()


def _p(robot, lid="pb_restaurante", **op):
    op.setdefault("llamadas_plantilla", "no")
    _DESDE.clear()
    p = partida(robot, dinero=100000, **op)
    p.lluvia = False
    p.dia = 15
    p.reloj = 12 * 60.0
    if lid:
        p.j.propiedades.append(lid)
    return p, p.sis.cocina_negocios, p.lugares.get(lid)


def _toma(p, lid):
    l = p.lugares[lid]
    L.tomar(p, l, "deuda", elegir=False)
    L.cambiar_modo(p, l, "propio")
    return l


def _quitar(cn, l, ing):
    c = cn.cocina(l)
    c["lotes"] = [x for x in c["lotes"] if x["id"] != ing]
    cn._apuntar(l, cn._estado(l), c)


def _dia(p, l, horas=range(0, 24)):
    for h in horas:
        p.sis.clientela._hora(h)
    return p.j.clientela.hoy.get(l.id) or {"v": 0, "p": 0, "c": 0, "agot": []}


# ------------------------------------------------------------------ los datos y las opciones
def test_cada_plato_de_las_cartas_lleva_ingredientes_que_existen(robot):
    p, _, _ = _p(robot)
    productos = {x["id"] for x in p.datos["productos"]}
    for c in p.datos["cartas"]:
        for x in c["platos"]:
            if x["tipo"] == "comida":
                assert x["id"] in CN.PLATOS, (c["id"], x["id"])
    for plato, ings in CN.PLATOS.items():
        assert all(i in CN.INGREDIENTES or i in productos for i in ings), plato
    for x in p.datos["ingredientes_cocina"]:
        assert x["id"] in productos or (x.get("nombre") and x.get("precio")), x["id"]


def test_los_numeros_y_las_frases_de_los_datos_son_los_de_serie():
    with open(os.path.join(rutas.DATOS, "cocina_negocios.json"), encoding="utf-8") as f:
        g = json.load(f)["ajuste_cocina_negocios"][0]
    assert set(g) == set(CN.AJ._n) | set(CN.AJ._l) | {"id"}
    assert all(float(g[k]) == float(v) for k, v in CN.AJ._n.items())


def test_las_opciones_tienen_sus_grados():
    assert config.POR_DEFECTO["cocina_negocios"] == "sencillo" and config.OPCIONES["cocina_negocios"] == ["no", "sencillo", "completo"]
    assert config.POR_DEFECTO["cocina_avisos"] == "todos" and "no" in config.OPCIONES["cocina_avisos"]


# ------------------------------------------------------------------ qué negocios
def test_un_restaurante_comprado_de_antes_empieza_con_genero(robot):
    p, cn, l = _p(robot)
    datos = p.j.a_dict()
    datos.pop("cne_locales", None)                             # una partida de antes de esto
    datos["locales"] = {l.id: {"modo": "comprado", "genero": {}, "vendes": None, "coches": [], "margen": "normal", "precios": "normales"}}
    j = Jugador()
    j.de_dict(datos)
    assert j.cocina_negocios.locales == {}
    p.j.locales = datos["locales"]
    assert cn.lleva(l) and len(cn.platos(l)) == 4 == len(cn.se_sirven(l))
    assert all(cn.raciones(l, i) > 0 for i in cn.uso(l))
    g = p.j.locales[l.id]["genero"]
    assert g["cocina"] > 0 and g["bebidas"] > 0
    assert any(x is l for x, _ in p.sis.clientela.negocios())


@pytest.mark.parametrize("lid", ["pizzeria", "chiringuito", "heladeria", "vs_panaderia", "taberna_puerto"])
def test_las_pizzerias_los_chiringuitos_y_las_panaderias_tambien_pueden_ser_tuyos(robot, lid):
    p, cn, _ = _p(robot, None)
    l = _toma(p, lid)
    assert cn.lleva(l) and cn.platos(l) and len(cn.se_sirven(l)) == len(cn.platos(l))
    L.cambiar_modo(p, l, "tributo")
    assert not cn.lleva(l)                                     # cobrando tributo, la cocina es cosa de su dueño


def test_lo_que_no_es_tuyo_o_no_es_de_comida_no_tiene_cocina(robot):
    p, cn, _ = _p(robot, None)
    assert not cn.lleva(p.lugares["pizzeria"]) and not cn.lleva(None)
    assert not cn.lleva(_toma(p, "tienda_paco"))
    assert cn.falta_para(p.lugares["pizzeria"], "calzone") == []


def test_con_no_todo_es_como_antes(robot):
    p, cn, l = _p(robot, cocina_negocios="no")
    assert L.mostrador_local(p, l) is None and not p.sis.clientela.negocios() and cn.factor(l) == 1.0
    assert MC.opciones_lugar(p, l) == [] and MC.opciones_movil(p) == []
    bar = p.lugares["bar_puerto"]
    p.j.propiedades.append(bar.id)
    e = L.estado_comprado(p, bar)
    random.seed(3)
    _dia(p, bar)
    assert p.j.cocina_negocios.locales == {} and e["genero"]["cocina_bar"] >= 0


def test_en_un_servidor_no_cuenta(robot):
    p, cn, l = _p(robot)
    p.en_servidor = True
    try:
        assert not cn.si() and not cn.lleva(l)
    finally:
        p.en_servidor = False


# ------------------------------------------------------------------ servir y acabarse
def test_los_clientes_gastan_ingredientes_y_con_de_todo_se_vende_todo(robot):
    p, cn, l = _p(robot, "bar_puerto")
    antes = {i: cn.raciones(l, i) for i in cn.uso(l)}
    random.seed(4)
    d = _dia(p, l)
    assert d["v"] > 10 and d["p"] == 0
    gastado = sum(antes[i] - cn.raciones(l, i) for i in antes)
    assert gastado >= p.j.cocina_negocios.stats["platos"] > 0


def test_con_la_escala_realista_cada_venta_gasta_su_parte(robot):
    p, cn, l = _p(robot, "bar_puerto")
    e, sec = cn._estado(l), {"id": "cocina_bar", "nombre": "cocina"}
    cn.cocina(l)["fuera"] = [x["id"] for x in cn.platos(l, True)][1:]
    plato = cn.platos(l)[0]["id"]
    antes = {i: cn.raciones(l, i) for i in CN.PLATOS[plato]}
    for _ in range(20):
        assert cn.vender(l, e, sec, {"q": 0, "e": 0}, unidad=1 / 20.0) == ""
    assert all(antes[i] - cn.raciones(l, i) == pytest.approx(CN.AJ("raciones_unidad"), abs=1) for i in antes)


def test_lo_que_falta_deja_de_servirse_y_esa_noche_el_negocio_da_menos(robot):
    p, cn, l = _p(robot, cocina_avisos="todos")
    for i in ("pescado", "solomillo", "chocolate"):
        _quitar(cn, l, i)
    assert cn.se_sirven(l) == [] and cn.unidades(l) == 0
    random.seed(5)
    d = _dia(p, l)
    assert d["p"] > 0 and "Solomillo" in " ".join(d["agot"])
    con_falta = p.sis.clientela.factor(l)
    d.update(v=d["v"] + d["p"], p=0)
    assert con_falta < p.sis.clientela.factor(l)


def test_avisa_una_vez_de_lo_que_se_acaba_y_de_los_platos_que_caen(robot):
    p, cn, l = _p(robot)
    c = cn.cocina(l)
    for x in c["lotes"]:
        if x["id"] == "solomillo":
            x["n"] = 2
    _callar(robot)
    cn.repasar(l)
    cn.repasar(l)
    assert _oido(robot).count("solomillo") == 1
    _quitar(cn, l, "solomillo")
    _callar(robot)
    cn.repasar(l)
    cn.repasar(l)
    t = _oido(robot)
    assert t.count("falta solomillo") == 1 and "menú" in t.lower()
    p.cfg["cocina_avisos"] = "no"
    _quitar(cn, l, "chocolate")
    _callar(robot)
    cn.repasar(l)
    assert "chocolate" not in _oido(robot)


def test_quitar_un_plato_de_la_carta_deja_de_gastar_y_resta_algo(robot):
    p, cn, l = _p(robot)
    m = MC.menu_platos(p, l)
    elegir(m, "Solomillo")
    assert "solomillo" in cn.cocina(l)["fuera"] and "Solomillo" not in [x["nombre"] for x in cn.platos(l)]
    assert cn.factor(l) < 1.0
    for o in list(m.opciones)[:-1]:
        if "fuera" not in texto(o):
            o.accion()
    assert len(cn.platos(l)) == 1                              # siempre queda uno
    elegir(m, "Solomillo")
    assert "solomillo" not in cn.cocina(l)["fuera"]


def test_comer_en_tu_restaurante_gasta_y_lo_que_falta_no_te_lo_sirven(robot):
    p, cn, _ = _p(robot, None)
    l = _toma(p, "pizzeria")
    p.j.salud = 20
    antes = cn.raciones(l, "queso")
    m = Menu(p.app, "La carta", menus_lugar.opciones_carta(p, l))
    p.app.abrir(m)
    elegir(m, "Pizza margarita")
    assert cn.raciones(l, "queso") == antes - 1
    _quitar(cn, l, "queso")
    p.j.salud, dinero = 20, p.j.dinero
    _callar(robot)
    elegir(m, "Pizza margarita")
    assert p.j.dinero == dinero and "falta queso" in _oido(robot)


# ------------------------------------------------------------------ reponer
def test_pedir_lo_que_falta_cobra_y_llega_con_el_repartidor(robot):
    p, cn, l = _p(robot)
    _quitar(cn, l, "solomillo")
    falta = cn.lo_que_falta(l)
    total = cn.coste(l, falta)
    dinero = p.j.dinero
    m = MC.menu(p, l, False)
    elegir(m, "Pedir lo que falta")
    assert p.j.dinero == dinero - total > 0 and cn.raciones(l, "solomillo") == 0
    assert cn.lo_que_falta(l) == {}                            # ya viene: no se pide dos veces
    p.sis.clientela._repartos(C._minuto(p) + 3000)
    assert cn.raciones(l, "solomillo") == cn.tope(l, "solomillo") and cn.se_sirven(l) == cn.platos(l)


def test_la_caja_del_local_paga_antes_que_tu(robot):
    p, cn, l = _p(robot, reparto_negocios="al_momento")
    _quitar(cn, l, "solomillo")
    p.j.cajas[l.id] = 5000
    dinero = p.j.dinero
    assert cn.pedir(l, cn.lo_que_falta(l)) and p.j.dinero == dinero and p.j.cajas[l.id] < 5000
    assert cn.raciones(l, "solomillo") > 0
    p.j.cajas[l.id] = p.j.dinero = p.j.banco = 0
    _quitar(cn, l, "pescado")
    assert not cn.pedir(l, cn.lo_que_falta(l)) and cn.raciones(l, "pescado") == 0


def test_el_encargado_repone_solo_si_se_lo_dices(robot):
    p, cn, l = _p(robot, reparto_negocios="al_momento", clientela_repone="nadie")
    _quitar(cn, l, "solomillo")
    cn.cocina(l)["repone"] = "encargado"
    cn.repasar(l)
    assert cn.raciones(l, "solomillo") == 0                    # sin nadie que trabaje allí, no repone nadie
    p.hon_emp(l)["encargado"] = True
    cn.repasar(l)
    assert cn.raciones(l, "solomillo") > 0
    _quitar(cn, l, "solomillo")
    cn.cocina(l)["repone"] = "tu"
    p.cfg["clientela_repone"] = "solo"
    cn.repasar(l)
    assert cn.raciones(l, "solomillo") == 0


def test_el_genero_que_traen_los_pedidos_de_siempre_llega_a_los_ingredientes(robot):
    """Un pedido de la sección (el mostrador, las llamadas, la política o un almacén) no va a otro almacén: es el mismo género."""
    p, cn, l = _p(robot, "bar_puerto", reparto_negocios="al_momento")
    cn.cocina(l)["lotes"] = []
    e = cn._estado(l)
    cn._apuntar(l, e, cn.cocina(l))
    assert e["genero"]["cocina_bar"] == 0
    e["genero"]["cocina_bar"] = 4                              # lo que deja cualquiera de ellos en el estante
    cn._mirar(l, e)
    assert e["genero"]["cocina_bar"] == 4 and cn.se_sirven(l) == cn.platos(l)
    una = cn.raciones(l, "patatas")
    e["genero"]["cocina_bar"] = 8
    cn._mirar(l, e)
    assert cn.raciones(l, "patatas") == pytest.approx(2 * una, abs=1)
    cn._mirar(l, e)
    assert cn.raciones(l, "patatas") == pytest.approx(2 * una, abs=1)      # mirar otra vez no crea nada


def test_la_unidad_de_cocina_cuesta_lo_que_sus_ingredientes(robot):
    p, cn, l = _p(robot, "bar_puerto")
    una = L.coste_unidades(p, l, "cocina_bar", 1)
    por_raciones = sum(CN.AJ("raciones_unidad") * parte * cn.precio_racion(i) for i, parte in cn.uso(l).items())
    assert una == int(round(por_raciones)) > 0
    assert L.coste_unidades(p, l, "grifo", 1) > 0


def test_lo_de_tu_granja_surte_la_cocina(robot, monkeypatch):
    p, cn, _ = _p(robot, None, reparto_negocios="al_momento")
    l = _toma(p, "pizzeria")
    _quitar(cn, l, "queso")
    dc = p.sis.despensa_campo
    e = {"id": "queso", "origen": "agroindustria", "clave": "queso", "kg_por_unidad": 1, "da": 1}
    hay = [3]
    monkeypatch.setattr(dc, "entradas", lambda: [(e, hay[0])] if hay[0] else [])

    def tomar(x, n):
        hay[0] -= n
        return n
    monkeypatch.setattr(dc, "_tomar", tomar)
    dinero = p.j.dinero
    m = MC.menu(p, l, True)
    elegir(m, "Traer lo de tu granja")
    assert cn.raciones(l, "queso") == 3 * cn.raciones_de("queso") and hay[0] == 0 and p.j.dinero == dinero
    assert next(x for x in cn.cocina(l)["lotes"] if x["id"] == "queso")["cal"] == CN.AJ("calidad_propia")


def test_la_pesca_y_la_conserva_valen_y_lo_de_veda_no(robot):
    p, cn, l = _p(robot)
    for i in ("pescado", "ahumado"):
        _quitar(cn, l, i)
    p.j.pescado = [{"nombre": "una dorada", "valor": 20}, {"nombre": "una lubina al humo", "valor": 24, "conservera": "ahumado"}, {"nombre": "un mero", "valor": 40, "veda": True}]
    elegir(MC.menu(p, l, True), "Dejar lo que llevas")
    assert cn.raciones(l, "pescado") == 5 and cn.raciones(l, "ahumado") == 6
    assert [x["nombre"] for x in p.j.pescado] == ["un mero"]
    assert not any("Dejar lo que" in texto(o) for o in MC.menu(p, l, False).opciones)      # por el móvil, no


# ------------------------------------------------------------------ completo: calidad, caducidad e inspección
def test_en_completo_lo_fresco_caduca_y_en_sencillo_no(robot):
    p, cn, l = _p(robot, cocina_negocios="completo")
    cn.cocina(l)
    p.dia += 3
    assert any(x["id"] == "pescado" for x in cn.caducados(l))
    p.cfg["cocina_negocios"] = "sencillo"
    assert cn.caducados(l) == []
    p.cfg["cocina_negocios"] = "completo"
    cn._al_dia(p.dia)
    assert cn.raciones(l, "pescado") > 0                       # sin nadie allí, nadie lo tira
    p.hon_emp(l)["encargado"] = True
    cn._al_dia(p.dia)
    assert cn.raciones(l, "pescado") == 0 and p.j.cocina_negocios.stats["tirado"] > 0


def test_sanidad_multa_por_lo_caducado(robot):
    p, cn, l = _p(robot, cocina_negocios="completo")
    cn.cocina(l)
    banco = p.j.banco = 5000
    assert cn.inspeccion(l) is None and p.j.banco == banco
    p.dia += 5
    nv = p.sis.negocios_vivos

    class Azar(_Siempre):
        n = 0

        def random(self):
            self.n += 1
            return 0.0 if self.n == 1 else 0.999               # solo la inspección
    nv.al_cerrar_dia({l.id: {"c": 5, "v": 5, "p": 0, "q": 0, "e": 0, "agot": []}}, Azar())
    assert p.j.banco == banco - CN.AJ.entero("multa_caducado") and "caducado" in _oido(robot)


def test_el_proveedor_cambia_el_precio_la_calidad_y_lo_que_da_el_negocio(robot):
    p, cn, l = _p(robot, cocina_negocios="completo", reparto_negocios="al_momento")
    precio, factor = {}, {}
    for prov in ("saldos", "mayorista", "mercado"):
        c = cn.cocina(l)
        c["lotes"], c["prov"] = [], prov
        cn._apuntar(l, cn._estado(l), c)
        falta = cn.lo_que_falta(l)
        precio[prov] = cn.coste(l, falta)
        assert cn.pedir(l, falta, rng=_Siempre())
        c.pop("n", None), c.pop("suma", None)
        d = {"q": 0, "e": 0}
        for _ in range(5):
            assert cn.vender(l, cn._estado(l), {"id": "cocina", "nombre": "cocina"}, d, _Siempre()) == ""
        factor[prov] = cn.factor(l)
    assert precio["saldos"] < precio["mayorista"] < precio["mercado"]
    assert factor["saldos"] < factor["mayorista"] < factor["mercado"]


def test_donde_tengo_y_el_movil_la_ensenan(robot):
    p, cn, l = _p(robot)
    s = [x for x in p.sis.donde_tengo.sitios() if x.lugar is l]
    assert s and any("raciones" in c for c in s[0].cosas)
    m = MC.menu_todas(p)
    assert "4 de 4 platos" in texto(m.opciones[0])
    m.opciones[0].accion()
    assert "La cocina de" in str(p.app.pila[-1].titulo if isinstance(p.app.pila[-1].titulo, str) else p.app.pila[-1].titulo())
    elegir(p.app.pila[-1], "Los ingredientes")
    assert any("raciones" in texto(o) for o in p.app.pila[-1].opciones)


def test_se_puede_atender_tu_restaurante_en_persona(robot):
    p, cn, l = _p(robot)
    assert any("en persona" in texto(o) for o in L.opciones_negocio(p, l, lambda: None))
    pant = L.en_persona(p, l)
    assert [s["id"] for s, _ in pant.turno.secciones] == ["cocina", "bebidas"] if hasattr(pant, "turno") else pant is not None


def test_la_partida_guardada_lo_lleva(robot):
    p, cn, l = _p(robot)
    cn.cocina(l)["fuera"] = ["solomillo"]
    j = Jugador()
    j.de_dict(json.loads(json.dumps(p.j.a_dict())))
    assert j.cocina_negocios.locales == p.j.cocina_negocios.locales
