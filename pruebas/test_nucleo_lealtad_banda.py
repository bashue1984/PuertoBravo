"""Lealtad real: impagos, préstamos, caja, delaciones y consentimiento."""
import copy
import json
import random

import pytest

from juego import nucleo_estado as NE, nucleo_lealtad as NL, ciclo_vida as C
from juego import capo, prestamo_vehiculos as PV, banda_negocios as BN, banda_romance as BR
from juego import banda_viva as BV
from pruebas.test_nucleo_leal import persona
from pruebas.test_183_foro856_banda import _partida, _banda, _con_mercancia, _con_coche, Azar
from pruebas.test_187_banda_negocios import _con_banda


def incorporar(p, f, edad=30):
    q = persona(p, tipo="aliado", nombre=f["n"])
    q.de_banda, q.bid = True, f["id"]
    C.cuerpo(p, q)["edad_dias"] = edad * 365.25
    assert p.sis.nucleo.agregar(q)
    assert NE.banda(p, f) is NE.ficha(p, q)
    return q


def test_traicion_nativa_no_roba_ni_deserta_antes_de_efectos(robot, monkeypatch):
    p = _partida(robot, adultos=True)
    f = _banda(p, n=1)[0]
    q = incorporar(p, f)
    _, casa = _con_mercancia(p)
    p.almacen(casa)["dinero"] = 500
    f["lealtad"] = 0
    antes = copy.deepcopy((p.j.almacen, p.j.stats, p.j.banda_gente))
    monkeypatch.setattr(capo.random, "choice", lambda xs: xs[0])
    assert p._traicion(f) == ""
    assert (p.j.almacen, p.j.stats, p.j.banda_gente) == antes
    assert q in p.personas


def test_bid_reutilizado_y_ficha_copiada_no_reciben_la_promesa(robot, monkeypatch):
    p = _partida(robot, adultos=True)
    f = _banda(p, n=1)[0]
    q = incorporar(p, f)
    assert NE.banda(p, dict(f)) is None
    _, casa = _con_mercancia(p)
    p.almacen(casa)["dinero"] = 500
    nuevo = dict(f)
    nuevo.pop("nucleo_persona")
    nuevo.pop("nucleo_cuerpo_inicial")
    nuevo["lealtad"] = 0
    p.j.banda_gente[:] = [nuevo]
    assert not NL.leal(p, f) and not NL.leal(p, nuevo)
    assert NE.miembro(p, q)
    monkeypatch.setattr(capo.random, "choice", lambda xs: xs[0])
    assert p._traicion(nuevo)
    assert p.almacen(casa)["dinero"] < 500 and p.j.stats.get("traiciones", 0) == 1
    assert q in p.personas and NE.miembro(p, q)


def test_impago_y_olvido_conservan_nucleo_sin_regalar_salarios(robot):
    p = _partida(robot)
    f, g = _banda(p, n=2)
    incorporar(p, f)
    f["lealtad"], g["lealtad"] = 0, 20
    dinero = p.j.dinero
    p.banda_impago()
    assert p.banda_ficha(g["id"]) is None and p.banda_ficha(f["id"]) is f
    assert p.banda_impago() == "" and p.j.banda == 1
    p.j.banda_paga = "baja"
    p.dia += 100
    p._lealtad_del_dia()
    assert f["lealtad"] == 100 and p.j.dinero == dinero


def test_prestamo_devuelve_vehiculo_y_comision_completa_sin_fuga(robot, monkeypatch):
    p = _partida(robot, adultos=True)
    f = _banda(p, n=1)[0]
    incorporar(p, f)
    _con_mercancia(p)
    casa, d = _con_coche(p)
    origen, _, clase = next(x for x in p.pres_vehiculos() if x[1] is d)
    loc = p.pres_destinos(clase)[0][0]
    # La prueba mide la comisión y la devolución, no la variación diaria del mercado.
    monkeypatch.setattr(p, "precio_calle", lambda sustancia: 100)
    _, esperado = p.pres_estimar(clase, loc)
    monkeypatch.setitem(PV.AJ.n, "control_pct", 0)
    monkeypatch.setitem(PV.AJ.n, "accidente_pct", 0)
    monkeypatch.setitem(PV.AJ.n, "fuga_pct", 100)
    assert p.pres_prestar(f, origen, d, clase, loc)[0]
    f["lealtad"] = 0
    dinero = p.j.dinero
    p.dia += PV.AJ.entero("dias")
    p.dia_prestamos(Azar(0))
    assert d in p.j.garajes[casa] and not p.pres_lista()
    assert p.j.dinero == dinero + esperado and esperado > 0
    assert p.banda_ficha(f["id"]) is f and not p.j.stats.get("traiciones", 0)
    assert not f.get("tarea")


def test_prestamo_no_anula_un_control_policial_ordinario(robot, monkeypatch):
    p = _partida(robot, adultos=True)
    f = _banda(p, n=1)[0]
    incorporar(p, f)
    _con_mercancia(p)
    casa, d = _con_coche(p)
    origen, _, clase = next(x for x in p.pres_vehiculos() if x[1] is d)
    loc = p.pres_destinos(clase)[0][0]
    assert p.pres_prestar(f, origen, d, clase, loc)[0]
    monkeypatch.setitem(PV.AJ.n, "control_pct", 100)
    p.dia += PV.AJ.entero("dias")
    dinero = p.j.dinero
    p.dia_prestamos(Azar(0))
    assert f.get("detenido") and d not in p.j.garajes[casa]
    assert p.j.dinero == dinero and not p.j.stats.get("traiciones", 0)


def test_negocio_entrega_la_caja_sin_sisa_y_otro_empleado_sigue_pudiendo_robar(robot, monkeypatch):
    p, l = _con_banda(robot)
    f, g = p.banda_fichas()[:2]
    incorporar(p, f)
    for k in ("punteria", "conduccion", "nervios", "exp", "rango", "meritos"):
        g[k] = copy.deepcopy(f[k])
    f["lealtad"] = g["lealtad"] = 0
    f["tarea"] = g["tarea"] = BN.tarea(l.id, "dia")
    monkeypatch.setitem(BN.AJ.n, "sisa_prob", 100)
    monkeypatch.setitem(BN.AJ.n, "pillar_prob", 100)
    banco = p.j.banco
    completo = p.sis.banda_negocios._turno(l, f, "dia", azar=random.Random(3))
    assert completo > 0 and not p.j.banda_negocios.pillados
    robado = p.sis.banda_negocios._turno(l, g, "dia", azar=random.Random(3))
    assert 0 < robado < completo
    assert p.j.banco == banco + completo + robado
    assert [x["id"] for x in p.j.banda_negocios.pillados] == [g["id"]]


def test_pelea_abstracta_no_hiere_a_otro_miembro_y_no_suprime_emociones(robot, monkeypatch):
    p = _partida(robot)
    a, b = _banda(p, n=2)
    incorporar(p, a)
    incorporar(p, b)
    bv = p.sis.banda_viva
    bv.cambiar_relacion(a, b, -100)
    monkeypatch.setitem(BV.AJ.n, "deriva", 0)
    monkeypatch.setitem(BV.AJ.n, "pelea_pct", 100)
    bv._deriva(Azar(0))
    assert not any(x["tipo"] == "pelea" for x in p.j.banda_viva.avisos)
    assert bv.relacion(a, b) < 0
    # Una pelea guardada antes de formar el núcleo tampoco causa lesiones.
    x = bv._nuevo_aviso("pelea", a, otro=b, texto="Discusión antigua")
    x["hasta"] = 0
    baja = a.get("baja"), b.get("baja")
    bv._caducar()
    assert (a.get("baja"), b.get("baja")) == baja
    assert not p.j.banda_viva.avisos
    a["lealtad"] = b["lealtad"] = 0
    assert bv._quemados(Azar(0)) == ""
    assert p.j.banda == 2


def test_romance_puede_rechazarse_y_terminar_sin_desercion(robot):
    p = _partida(robot, adultos=True)
    f = _banda(p, n=1)[0]
    incorporar(p, f)
    br = p.sis.banda_romance
    assert br.resolver({"id": f["id"]}, "no")
    assert "no_" + str(f["id"]) in p.j.banda_viva.romance
    assert BR.PREFIJO + str(f["id"]) not in p.j.relaciones
    r = br.contacto(f)
    r["estado"] = "ex"
    f["lealtad"] = 0
    br._al_dia(p.dia, azar=Azar(0.99))
    assert r["estado"] == "ex" and p.banda_ficha(f["id"]) is f
    assert p.j.banda_viva.romance[str(f["id"])]["estado"] == "ex"
    assert f["lealtad"] == 100


@pytest.mark.parametrize("familiar,edad", [(False, 12), (True, 35)])
def test_ficha_de_banda_no_inventa_adultez_ni_romance_familiar(robot, familiar, edad):
    p = _partida(robot, adultos=True)
    f = _banda(p, n=1)[0]
    q = incorporar(p, f, edad=edad)
    if familiar:
        NE.ficha(p, q)["familia"] = "familia:pariente"
    relaciones = copy.deepcopy(p.j.relaciones)
    br = p.sis.banda_romance
    assert br.contacto(f) is None
    assert br.opciones_ficha(f, lambda texto: None) == []
    br.resolver({"id": f["id"]}, "si")
    assert p.j.relaciones == relaciones and NE.miembro(p, q)


def test_golpe_fallido_no_expulsa_nucleo_pero_conserva_resultado(robot):
    p = _partida(robot)
    f, g = _banda(p, n=2)
    incorporar(p, f)
    f["lealtad"] = g["lealtad"] = 0
    p.golpe = {"veh": None, "papeles": {"a": {"ficha": f}, "b": {"ficha": g}},
               "botin": 0, "heridos": []}
    p.golpe_fin(False, callar=True)
    assert p.golpe is None and p.j.stats["golpes_fallidos"] == 1
    assert p.banda_ficha(f["id"]) is f and p.banda_ficha(g["id"]) is None


def test_alias_persiste_por_json_y_cambio_de_cuerpo(robot):
    p = _partida(robot)
    f = _banda(p, n=1)[0]
    q = incorporar(p, f)
    r = NE.ficha(p, q)
    nuevo = C.nuevo_cuerpo(p, 18)
    assert p.sis.nucleo.religar(r["id"], r["cuerpo"], nuevo, "prueba-banda")
    assert NE.banda(p, f) is r
    datos = json.loads(json.dumps(p.j.a_dict()))
    p.j.de_dict(datos)
    cargado = p.banda_fichas()[0]
    assert NL.leal(p, cargado) and cargado is not f and NE.banda(p, f) is None
    dinero, cantidad = p.j.dinero, p.j.banda
    p.banda_impago()
    assert p.j.banda == cantidad and p.j.dinero == dinero


def test_ligar_no_reasigna_nucleo_a_homonimo_o_bid_reciclado(robot):
    p = _partida(robot)
    f = _banda(p, n=1)[0]
    q = incorporar(p, f)
    identidad = C.cuerpo(p, q)["id"]
    reemplazo = dict(f)
    reemplazo.pop("nucleo_persona")
    reemplazo.pop("nucleo_cuerpo_inicial")
    p.j.banda_gente[:] = [reemplazo]
    pares = p.banda_ligar()
    assert all(actor is not q for actor, _ in pares)
    assert q.bid is None and C.cuerpo(p, q)["id"] == identidad
    assert not NL.leal(p, reemplazo) and NE.miembro(p, q)
