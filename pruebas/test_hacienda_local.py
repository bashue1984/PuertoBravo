"""Política fiscal y obras de bolsillo. Se prueban los menús y los cobros reales del mandato."""
import pytest

from ayudas import elegir, al_juego
from juego import alcaldia as AL, alquiler, hacienda_local as HL, inquilinos_trato, menus_alcaldia as MA, menus_lugar, negocio_legalidad as NL
from pruebas.test_184_alcalde import _alcalde, _partida, PB, PUEBLO, Azar


def _abolir(robot, p):
    MA.menu_presupuesto(p, PB)
    elegir(robot, "Hacienda municipal")
    elegir(robot, "Abolir los impuestos")
    assert HL.voluntaria(p, PB)
    al_juego(robot)


def _lugar(p, mid, tipo=None):
    return next(l for l in p.lugares.values() if l.mapa == mid and
                (not tipo or (l.tipo == tipo and (tipo != "casa" or l.get("precio", 0) > 0))))


def test_solo_el_titular_con_efectos_y_sin_conexion(robot):
    p = _partida(robot)
    assert not HL.mandato(p)
    p.alc_yo()["titeres"].append(PUEBLO)
    p.alc_l(PUEBLO)["titere"] = {"nombre": "Ana"}
    assert p.alc_gobiernas(PUEBLO) and not HL.vigente(p, PUEBLO)
    _alcalde(p, PB)
    assert HL.mandato(p) == PB and not HL.vigente(p, PUEBLO)
    for k, v in (("hacienda_local", False), ("politica_municipal", "no"), ("alcaldia", "candidatura")):
        antes = p.cfg[k]
        p.cfg[k] = v
        assert not HL.vigente(p, PB) and not HL.aportar(p, PB, 100)
        p.cfg[k] = antes
    p.en_servidor = True
    assert not HL.mandato(p) and not HL.aportar(p, PB, 100)
    assert p.j.dinero == 200000


def test_contratar_y_reparar_sin_arcas(robot):
    p = _partida(robot)
    l = _alcalde(p, PB)
    l["arcas"] = 0
    obra = p.alc_obras_posibles(PB)[0]
    oid = obra["id"]
    p.j.dinero = obra["coste"] - 1
    prestigio, apoyo = p.j.ciudadania, p.alc_aprobacion(PB)
    p.alc_contratar(PB, oid, propia=True)
    assert not l["obras"] and p.j.ciudadania == prestigio and p.j.dinero == obra["coste"] - 1
    p.j.dinero = 200000
    p.alc_contratar(PB, oid, propia=True, mordida=True)
    assert not l["obras"]
    MA.menu_obras(p, PB)
    elegir(robot, obra["nombre"].capitalize(), contiene=True)
    elegir(robot, "Financiar la obra de mi bolsillo")
    al_juego(robot)
    assert len(l["obras"]) == 1 and l["arcas"] == 0 and not l["obras"][0]["defecto"]
    assert p.alc_aprobacion(PB) > apoyo and p.j.ciudadania > prestigio
    p.alc_contratar(PB, oid, propia=True)
    assert len(l["obras"]) == 1 and p.j.dinero == 200000 - obra["coste"]
    p.dia += obra["dias"]
    p._alc_dia_obras(PB)
    h = l["hechas"][0]
    h["defecto"] = True
    antes = p.j.ciudadania
    MA.menu_obras(p, PB)
    elegir(robot, "de mi bolsillo", contiene=True)
    coste = int(obra["coste"] * AL.AJ("obra_reparar_pct") / 100)
    assert not h["defecto"] and l["arcas"] == 0 and p.j.ciudadania > antes
    assert p.j.dinero == 200000 - obra["coste"] - coste


def test_donativos_vecinales_de_bolsillo_y_recaudacion(robot):
    p = _partida(robot)
    l = _alcalde(p, PB)
    l["grupos"] = dict.fromkeys(l["grupos"], 30)
    p.alc_cambiar_partida(PB, "impuestos", 1)
    ing, gas = p.alc_cuentas(PB)
    _abolir(robot, p)
    assert p.alc_nivel_partida(PB, "impuestos") == 0
    assert p.alc_cambiar_partida(PB, "impuestos", 1) is None
    voluntario, gastos = p.alc_cuentas(PB)
    assert 0 < voluntario < ing and gastos == gas
    p.cfg["pacifismo"] = True
    assert p.alc_cuentas(PB)[0] > voluntario
    p.alc_yo()["inv"] = 1
    assert p.alc_cuentas(PB)[0] < voluntario
    p.alc_yo()["inv"] = 0
    arcas = l["arcas"]
    HL.abrir(p, PB)
    elegir(robot, "Donar 100 ")
    apoyo = p.alc_aprobacion(PB)
    elegir(robot, "Donar 100 ")
    assert l["arcas"] == arcas + 200 and p.j.dinero == 199800
    assert p.alc_aprobacion(PB) == apoyo
    elegir(robot, "Restablecer los impuestos")
    assert p.alc_nivel_partida(PB, "impuestos") == 1
    assert not HL.voluntaria(p, PB) and p.alc_cuentas(PB)[0] == ing


def test_cobro_de_viviendas_y_negocios_de_dos_municipios(robot, monkeypatch):
    p = _partida(robot, impuestos_facturas=True)
    _alcalde(p, PB)
    casa = _lugar(p, PB, "casa")
    p.j.propiedades.append(casa.id)
    p.hon()["deuda"] = 120
    assert "contribución de tus viviendas" in dict(p.hon_cobro_detalle())
    local, fuera = _lugar(p, PB, "negocio"), _lugar(p, PUEBLO)
    p.hon()["caja"] = 200
    _abolir(robot, p)
    assert HL.exento(p, local) and not HL.exento(p, fuera)
    NL.repartir(p, {local.id: 800, fuera.id: 500})
    assert p.hon()["caja"] == 700
    monkeypatch.setattr(alquiler, "random", Azar())
    p._dia_rentas({casa.id: {"renta": 60}}, inquilinos_trato)
    assert p.hon()["caja"] == 700
    p.sis.banda_negocios._ingresar(75, local.id)
    assert p.hon()["caja"] == 700
    p.sis.banda_negocios._ingresar(75, fuera.id)
    assert p.hon()["caja"] == 775
    assert HL.gravable(p, 220, None) == 220
    factura = dict(p.hon_cobro_detalle())
    assert "contribución de tus viviendas" not in factura
    assert any("luz y agua" in k for k in factura)
    assert factura["deuda atrasada, con su recargo"] == 120
    assert factura["impuesto de tus negocios"] > 0


def test_indice_diario_limites_guardado_y_fin_de_mandato(robot):
    p = _partida(robot)
    l = _alcalde(p, PB)
    local, fuera = _lugar(p, PB), _lugar(p, PUEBLO)
    p.azar_activo = lambda: False
    previo = p.mercado("comida", local.id)
    otro = p.mercado("comida", fuera.id)
    empeno = p.mercado("empenos", local.id)
    saldo = l["arcas"]
    ing, gas = p.alc_cuentas(PB)
    p._alc_dia_gobierno(PB, Azar())
    assert l["arcas"] == saldo + ing - gas
    HL.dia(p, PB)
    assert p.mercado("comida", local.id) == pytest.approx(previo * 1.02)
    assert p.mercado("comida", fuera.id) == otro and p.mercado("empenos", local.id) == empeno
    _abolir(robot, p)
    avisos = []
    p.po_noticia = avisos.append
    for _ in range(18):
        p.dia += 1
        HL.dia(p, PB)
    assert len(avisos) == 3 and "tributaria" in avisos[0]
    assert p.mercado("comida", local.id) == pytest.approx(previo * 0.8)
    tienda = next(l for l in p.mundo.lugares.values() if l.tipo == "tienda" and (p.tipo_tienda(l) or {}).get("id") == "supermercado")
    saldo = p.j.dinero
    menus_lugar._tienda(p, tienda)
    elegir(robot, "Droguería y productos de limpieza")
    elegir(robot, "Detergente en polvo,")
    assert p.j.dinero == saldo - 4
    al_juego(robot)
    p.cfg["hacienda_local"] = False
    assert HL.factor(p, local.id) == 1 and not HL.voluntaria(p, PB)
    p.cfg["hacienda_local"] = True
    robot.app.empezar_partida(p.a_dict())
    robot.saltar_dialogos()
    q = robot.p
    assert HL.voluntaria(q, PB) and HL.factor(q, local.id) == 0.8
    q.alc_dimitir(PB)
    assert not HL.voluntaria(q, PB) and HL.factor(q, local.id) == 1
