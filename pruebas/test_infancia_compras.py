"""Compras familiares reales: calendario, caja, tutor, lotes y límites de edad."""
import copy
import json
from pathlib import Path

import pytest

from editor import esquema
from juego import ciclo_vida as C, infancia_familia as F, menus_infancia as MI, mundo, encuentros as E
from juego.menus import Menu
from pruebas.test_infancia_integracion import nueva, elegir
from pruebas.test_171_cocina import _sin_azar


COMPRAS = ("compra_lyons_alimentacion", "compra_confiteria_historica", "compra_freiduria_historica")


def inicio(p):
    lugares = [p.lug(f["lugar"]) for f in p.datos["infancia_compras"]]
    lugares += [p.sis.comercio_local.negocio(l) for l in list(lugares)]
    horas = [E.horario_local(p, l) for l in lugares]
    return max(h[0] * 60 for h in horas if h is not None) + 30


@pytest.fixture
def familia(robot):
    p = nueva(robot)
    p.datos = copy.deepcopy(p.datos)
    C.cuerpo(p)["edad_dias"] = 10 * C.ANIO
    p.dia = 1
    C.estado(p)["dia"] = 1
    p.reloj = inicio(p)
    p.cfg["horarios"] = "todo"
    p.j.dinero = 1000
    p.j.encima = []
    _sin_azar()
    p.app.pila[-1].refrescar(False)
    return p


def abrir(p, actividad=COMPRAS[0]):
    menu = p.app.pila[-1]
    ficha = next(a for a in p.sis.infancia.reglas.opciones(p.sis.infancia.edad) if a["id"] == actividad)
    MI.actividad(p.sis.infancia, ficha, menu)
    compra = p.app.pila[-1]
    assert compra is not menu and hasattr(compra, "_compra_infantil"), (actividad, compra.titulo)
    return compra


def producto(p, menu, ident):
    nombre = p.producto(ident)["nombre"]
    return next(o for o in menu.opciones if o.texto.startswith("Comprar " + nombre + ":"))


def foto(p):
    return copy.deepcopy((p.j.dinero, p.j.encima, p.j.comercio_local.datos,
                          p.j.infancia.datos.get("actividades_anuales", {}),
                          p.j.infancia.datos["amistad"]))


def test_compra_real_cobra_stock_caja_lote_y_quince_minutos(familia):
    p = familia
    posicion = (p.mundo, p.j.x, p.j.y)
    m = abrir(p)
    l = p.lug("lyons_alimentacion")
    c = p.sis.comercio_local
    precio = p.precio_producto(l, p.producto("pan"))
    stock = next(o for o in c.ofertas(l, l.id, "llevar") if o["id"] == "pan")["disponibles"]
    producto(p, m, "pan").accion()
    assert p.j.dinero == 1000 - precio
    assert p.j.encima == [p._lote_de(p.producto("pan"), 1)]
    assert p.j.encima[0]["cad"] > p.dia
    assert c.caja(l)["saldo"] == precio
    assert next(o for o in c.ofertas(l, l.id, "llevar") if o["id"] == "pan")["disponibles"] == stock - 1
    assert p.reloj == inicio(p) + 15 and (p.mundo, p.j.x, p.j.y) == posicion
    assert p.j.infancia.datos["actividades_anuales"] == {COMPRAS[0]: 1}
    assert p.j.infancia.datos["amistad"] == 1
    assert isinstance(p.app.pila[-1], MI.MenuInfancia)


def test_repetir_cuesta_y_cada_destino_conserva_su_progreso(familia):
    p = familia
    for actividad, pid in ((COMPRAS[0], "pan"), (COMPRAS[0], "pan"),
                           (COMPRAS[1], "chocolatina"), (COMPRAS[2], "hist_pescado_patatas")):
        m = abrir(p, actividad)
        producto(p, m, pid).accion()
    assert p.j.stats["compras"] == 4 and p.j.infancia.datos["amistad"] == 3
    assert p.j.infancia.datos["actividades_anuales"] == dict.fromkeys(COMPRAS, 1)
    assert p.j.dinero < 1000 and sum(x["n"] for x in p.j.encima) == 4
    p.dia, p.reloj = 366, inicio(p)
    C.estado(p)["dia"] = 366
    producto(p, abrir(p), "pan").accion()
    assert p.j.infancia.datos["amistad"] == 4
    assert p.j.infancia.datos["actividades_anuales"][COMPRAS[0]] == 2


def test_accion_vieja_no_compra_otra_vez_ni_al_cambiar_de_anio(familia):
    p = familia
    m = abrir(p)
    accion = producto(p, m, "pan").accion
    accion()
    antes = foto(p)
    accion()
    assert foto(p) == antes
    p.dia = 366
    accion()
    assert foto(p) == antes


@pytest.mark.parametrize("cambio", ["sin_dinero", "sin_stock", "sin_espacio", "precio"])
def test_rechazo_previo_no_gasta_tiempo_ni_registra_actividad(familia, cambio):
    p = familia
    m = abrir(p)
    accion = producto(p, m, "pan").accion
    if cambio == "sin_dinero":
        p.j.dinero = 0
    elif cambio == "sin_stock":
        c = p.sis.comercio_local
        servicio = c._servicio(p.lug("lyons_alimentacion"), "lyons_alimentacion", "llevar")
        almacen = c._almacen(servicio)
        almacen["stock"]["pan"] = 0
        c.datos.setdefault("almacenes", {})[servicio["id"]] = almacen
    elif cambio == "sin_espacio":
        p.j.encima = [p._lote_de(p.producto("agua_botella"), 100000)]
    else:
        p.producto("pan")["precio"] += 5
    antes, reloj = foto(p), p.reloj
    accion()
    assert foto(p) == antes and p.reloj == reloj


@pytest.mark.parametrize("cambio", ["pantalla", "cuerpo", "muerto", "tutor", "guardian_muerto", "posicion", "adultez"])
def test_callback_guardado_revalida_cuerpo_tutor_menu_y_edad(familia, cambio):
    p = familia
    m = abrir(p)
    accion = producto(p, m, "pan").accion
    if cambio == "pantalla":
        p.app.abrir(Menu(p.app, "Otra pantalla", []))
    elif cambio == "cuerpo":
        C.cuerpo(p)["id"] = "cuerpo-distinto"
    elif cambio == "muerto":
        C.cuerpo(p)["muerto"] = True
    elif cambio == "tutor":
        p.j.infancia.datos["guardian_id"] = F._registros(p.sis.infancia)[1]["id"]
    elif cambio == "guardian_muerto":
        p.sis.infancia_compras._tutor()["cuerpo"]["muerto"] = True
    elif cambio == "posicion":
        p.j.x += 10
    else:
        C.cuerpo(p)["edad_dias"] = 18 * C.ANIO
        p.j.infancia.datos["fase"] = "transicion"
    antes, reloj = foto(p), p.reloj
    accion()
    assert foto(p) == antes and p.reloj == reloj


@pytest.mark.parametrize("cambio", ["tutor", "pantalla", "producto", "precio"])
def test_cambio_durante_el_tiempo_no_compra_ni_premia(familia, monkeypatch, cambio):
    p = familia
    m = abrir(p)
    anterior = C.paso
    def paso(actual, minutos):
        anterior(actual, minutos)
        if cambio == "tutor":
            p.sis.infancia_compras._tutor()["cuerpo"]["muerto"] = True
        elif cambio == "pantalla":
            p.app.abrir(Menu(p.app, "Interrupción", []))
        elif cambio == "producto":
            p.producto("pan")["cafeina"] = 2
        else:
            p.producto("pan")["precio"] += 1
    monkeypatch.setattr(C, "paso", paso)
    antes = foto(p)
    producto(p, m, "pan").accion()
    assert foto(p) == antes and p.reloj == inicio(p) + 15


def test_lista_positiva_impide_catalogos_adultos_y_cafeina(familia):
    p = familia
    s = p.sis.infancia_compras
    f = s.ficha(COMPRAS[0])
    assert not s.seguro(f, "cafe_lata") and not s.seguro(f, "pistola")
    p.producto("pan")["cafeina"] = 1
    assert not s.seguro(f, "pan")
    m = abrir(p)
    assert not any(o.texto.startswith("Comprar " + p.producto("pan")["nombre"] + ":") for o in m.opciones)
    assert not any("Robar" in o.texto or "Comprar el negocio" in o.texto for o in m.opciones)
    assert p.sis.comercio_local.solicitud(p.lug("lyons_alimentacion"), "lyons_alimentacion", "llevar", lambda: True) is None


def test_llamada_directa_no_completa_la_compra_sin_pedido_real(familia):
    p = familia
    antes = foto(p)
    assert not p.sis.infancia.realizar(COMPRAS[0])["ok"]
    assert not p.sis.infancia.realizar(COMPRAS[0], confirmar=lambda: True)["ok"]
    assert foto(p) == antes and p.reloj == inicio(p)


def test_ningun_familiar_vivo_no_inventa_acompanante(familia):
    p = familia
    for r in F._registros(p.sis.infancia):
        r["cuerpo"]["muerto"] = True
    F.actualizar(p.sis.infancia)
    menu = p.app.pila[-1]
    assert not p.sis.infancia_compras.abrir(COMPRAS[0], menu)
    assert p.app.pila[-1] is menu
    assert p.j.dinero == 1000 and not p.j.encima


def test_guardado_preserva_lotes_caja_y_progreso_sin_pedido_pendiente(familia):
    p = familia
    producto(p, abrir(p), "pan").accion()
    antes = foto(p)
    abrir(p)
    datos = copy.deepcopy(p.a_dict())
    p.app.empezar_partida(datos)
    q = p.app.partida
    assert foto(q) == antes and isinstance(q.app.pila[-1], MI.MenuInfancia)
    assert not q.sis.infancia_compras._pedidos
    assert q.sis.infancia_compras._confirmacion is None
    producto(q, abrir(q), "pan").accion()
    assert q.j.infancia.datos["amistad"] == 1 and sum(x["n"] for x in q.j.encima) == 2


def test_datos_editor_y_traducciones():
    from herramientas.i18n.fusionar import problema
    from juego import i18n
    datos = mundo.cargar_datos(con_mods=False, traducir=False)
    assert len(datos["infancia_compras"]) == 3
    assert "infancia_compras" in {k for k, _, _ in esquema.SECCIONES}
    campos = {c["k"] for c in esquema.ESQUEMAS["compra_infancia"]["campos"]}
    for ficha in datos["infancia_compras"]:
        assert set(ficha) == campos
        assert ficha["productos"]
    path = Path(__file__).resolve().parents[1] / "data/idiomas/en/mods/infancia_compras.json"
    pares = json.loads(path.read_text(encoding="utf-8"))["textos"]
    for es, en in pares.items():
        assert not problema(es, en), (es, en)
    cargadas = i18n._textos_de_mods("en", {})
    assert cargadas["Comprar dulces con tu familiar"] == "Shop for sweets with your guardian"


def test_pedido_infantil_no_autoriza_otra_cantidad_consumo_o_negocio(familia, monkeypatch):
    p = familia
    m = abrir(p)
    c, comprobar = p.sis.comercio_local, []
    original = c.comprar
    def comprar(l, servicio, item, **kw):
        s = kw["solicitud"]
        antes = foto(p)
        assert not original(l, servicio, item, 2, solicitud=s)["ok"]
        assert not original(l, servicio, "cafe_lata", solicitud=s)["ok"]
        assert not original(l, servicio, item, modo="comer", solicitud=s)["ok"]
        modo = s.modo
        s.modo = "negocio"
        assert not c.comprar_negocio(l, solicitud=s)["ok"]
        s.modo = "caja"
        assert not c.cobrar(l, solicitud=s)["ok"]
        s.modo = modo
        assert foto(p) == antes
        comprobar.append(True)
        return original(l, servicio, item, **kw)
    monkeypatch.setattr(c, "comprar", comprar)
    producto(p, m, "pan").accion()
    assert comprobar == [True] and sum(x["n"] for x in p.j.encima) == 1


def test_compra_infantil_tiene_formulario_sin_campos_perdidos():
    from editor import modelo
    from editor.esquema_infancia_compras import aplicar
    base = Path(__file__).resolve().parents[1] / "data/datos"
    datos = json.loads((base / "infancia_compras.json").read_text(encoding="utf-8"))
    mod = modelo.Mod.desde_crudo(datos)
    assert mod.extra == {}
    assert mod.crudo()["infancia_compras"] == datos["infancia_compras"]
    assert all("_extra" not in x for x in mod.secciones["infancia_compras"])
    formularios, secciones = {}, []
    aplicar(formularios, secciones)
    aplicar(formularios, secciones)
    assert [s[0] for s in secciones] == ["infancia_compras"]


def test_horario_real_no_se_saltea_para_comprar(familia):
    p = familia
    actividad = COMPRAS[0]
    l = p.lug("lyons_alimentacion")
    p.reloj = E.horario_local(p, l)[0] * 60 - 1
    menu = p.app.pila[-1]
    antes = foto(p), p.reloj
    ficha = next(a for a in p.sis.infancia.reglas.opciones(p.sis.infancia.edad) if a["id"] == actividad)
    MI.actividad(p.sis.infancia, ficha, menu)
    assert not hasattr(p.app.pila[-1], "_compra_infantil")
    assert p.app.pila[-1] is not menu
    assert "próxima apertura" in p.app.pila[-1].titulo
    assert (foto(p), p.reloj) == antes
