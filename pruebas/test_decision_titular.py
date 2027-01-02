"""Un titular del núcleo escoge su futuro. La presión solo se ofrece fuera del núcleo."""
import copy

import pytest

from juego import ciclo_vida as C, locales as LO, menus_lugar as ML, nucleo_estado as NE, oferta_propietario as OP
from juego import patrimonio_epocas as PE, plantas_comerciales as PL, sucesion_laboral as SL
from pruebas.ayudas import elegir
from pruebas.test_nucleo_leal import miembro
from pruebas.test_oferta_propietario import preparar, OFERTA
from pruebas.test_plantas_comerciales import BAJA, MENU


def _unir(p, r):
    q = miembro(p, nombre="Luz")
    r["titular_negocio"] = {"vida_id": NE.identidad(p, q)}
    return NE.ficha(p, q)


@pytest.mark.parametrize("decision", ["encargado", "planta", "salir"])
def test_compra_al_nucleo_respeta_su_decision_y_la_guarda(robot, monkeypatch, decision):
    p, l, r = preparar(robot)
    m = _unir(p, r)
    monkeypatch.setattr(PL, "preferencia", lambda *args: decision)
    precio = PE.precio(p, l)
    PE.menu_inmueble(p, l)
    assert not any(o.texto == BAJA for o in p.app.pila[-1].opciones)
    elegir(robot, OFERTA)
    elegir(robot, "Sí")
    assert not OP.titular(p, l) and not r["negocio"] and p.j.dinero == precio and r["dinero"] == 97 + precio
    assert not PE.comprar(p, l) and p.j.propiedades.count(l.id) == 1
    e = p.j.empresa[l.id]
    assert e["decision_titular"] == dict(miembro=m["id"], nombre="Luz", decision=decision)
    assert bool(e.get("antiguo_propietario")) == (decision == "encargado")
    altas = e.get("plantas", {}).get("altas", [])
    assert len(altas) == int(decision == "planta")
    if altas:
        assert altas[0]["miembro"] == m["id"]
    elegir(robot, MENU)
    assert any("Luz" in o.texto and "decidió" in o.texto for o in p.app.pila[-1].opciones)
    p.app.empezar_partida(copy.deepcopy(p.a_dict()))
    assert robot.p.j.empresa[l.id]["decision_titular"] == e["decision_titular"]


def test_truco_conserva_otros_titulares_y_no_fuerza_contratos(robot):
    p, l, r = preparar(robot)
    p.cfg["permitir_trucos"] = True
    m = _unir(p, r)
    taxi, tienda = [x for x in p.lugares.values() if x.tipo == "taxi" and PE.edificio(p, x)][:2]
    jefe = {"id": "jefe-taxi", "lugar": taxi.id, "nombre": "Vega", "dinero": 21}
    p.j.honra.setdefault(SL.CLAVE, {})[taxi.id] = jefe
    assert p.sis.nucleo._registrar({"id": "titular:" + taxi.id}, jefe["nombre"])
    p.j.trucos["vida"]["Otra"] = dict(negocio=tienda.id, dinero=0)
    p.j.dinero = 0
    p.truco_hacer("todas_las_propiedades")
    assert p.j.dinero == 0 and r["dinero"] == 97 and not r["negocio"]
    assert not PE.propio(p, tienda.id) and OP.titular(p, tienda)[3] == "Otra"
    assert p.j.empresa[l.id]["decision_titular"]["miembro"] == m["id"]
    assert p.j.empresa[taxi.id]["decision_titular"]["miembro"] == "titular:" + taxi.id
    antes = copy.deepcopy(p.j.empresa)
    p.truco_hacer("todas_las_propiedades")
    assert antes == p.j.empresa and p.j.propiedades.count(taxi.id) == p.j.propiedades.count(l.id) == 1


def test_presion_ordinaria_desaparece_al_reclutar_y_no_cobra_si_la_opcion_es_antigua(robot):
    p, _, _ = preparar(robot)
    l = next(x for x in p.lugares.values() if x.tipo == "tienda" and x.mapa == p.mundo.id
             and LO.clase_de(p, x) and OP.cotizar(p, x) and OP.cotizar(p, x)[0][0] == "local")
    p.j.dinero = saldo = 10_000_000
    p.j.x, p.j.y = l.x, l.y
    ML.lugar(p, l)
    presion = next(o for o in p.app.pila[-1].opciones if "Presionar al dueño" in o.texto)
    ident = "titular:" + l.id
    assert p.sis.nucleo._registrar({"id": ident}, LO.dueno_de(p, l))
    antes = p.app.pila[-1]
    presion.accion()
    assert p.app.pila[-1] is antes
    assert not LO.comprar_deuda(p, l) and not LO.amenazar(p, l) and not LO.investigar(p, l)
    assert not LO.tomar(p, l, "conquista", elegir=False) and p.j.dinero == saldo
    assert l.id not in p.j.locales
    p.app.cerrar(antes)
    ML.lugar(p, l)
    assert not any("Presionar al dueño" in o.texto for o in p.app.pila[-1].opciones)
    assert PE.comprar(p, l) and p.j.empresa[l.id]["decision_titular"]["miembro"] == ident
    assert NE.miembros(p)[ident]["saldo_comercial"] == saldo - p.j.dinero
    assert not OP.titular(p, l)


def test_truco_con_todos_los_titulares_locales_sin_crear_propietarios(robot):
    p, _, _ = preparar(robot)
    p.cfg["permitir_trucos"] = True
    miembros = p.sis.nucleo.estado()["miembros"]
    esperados = set()
    for l in p.lugares.values():
        if not OP.comercial(p, l):
            continue
        oferta = OP.cotizar(p, l)
        if not oferta or oferta[0][0] != "local":
            continue
        ident = "titular:" + l.id
        miembros[ident] = dict(id=ident, cuerpo=ident, vida={"id": ident}, nombre=oferta[0][3])
        esperados.add(l.id)
    assert esperados
    p.truco_hacer("todas_las_propiedades")
    assert "tienda_paco" in esperados and "bar_gaviota" not in esperados
    elegidos = {k: e["decision_titular"] for k, e in p.j.empresa.items() if e.get("decision_titular")}
    assert set(elegidos) == esperados
    assert {x["decision"] for x in elegidos.values()} == {"encargado", "planta", "salir"}
    assert len(p.j.propiedades) == len(set(p.j.propiedades))
    assert all(PE.propio(p, k) for k in elegidos)


def test_compra_a_plazos_de_un_negocio_del_nucleo(robot):
    from juego import menus_imperio
    from pruebas.test_180_locales import _elegir
    from pruebas.test_182_trucos import _poner
    p, _, r = preparar(robot)
    p.cfg["permitir_trucos"] = True
    _poner(p, "negocios_a_plazos")
    l = p.lugares["almacen_contrabando"]
    r["negocio"] = l.id
    m = _unir(p, r)
    p.j.dinero = p.j.banco = 0
    menus_imperio.contrabando(p, l)
    _elegir(robot, "Comprarlo a plazos")
    assert p.imp_tuyo(l) and l.id not in p.j.propiedades
    assert not r["negocio"] and r["dinero"] == 97 + l.get("precio")
    assert p.j.empresa[l.id]["decision_titular"]["miembro"] == m["id"]


def test_recuperar_un_regalo_desde_su_propio_menu(robot):
    from juego import recuperar_regalo as RR
    p, l, r = preparar(robot)
    r.clear()
    p.ced()["cedidos"][l.id] = dict(tipo="sueno", pid="lucia", a="Lucía", era="comprado")
    assert p.sis.nucleo._registrar({"id": "social:lucia"}, "Lucía", social="lucia")
    p.j.dinero = coste = RR.precio(p, l)
    antes = p.sn("lucia")["ahorro"]
    assert RR.comprar(p, l, coste)[0]
    assert p.j.dinero == 0 and p.sn("lucia")["ahorro"] == antes + coste
    assert p.j.empresa[l.id]["decision_titular"]["miembro"] == "social:lucia"


@pytest.mark.parametrize("truco", [False, True])
def test_valeria_es_la_unica_titular_de_la_boutique_y_cobra_una_vez(robot, truco):
    p, _, r = preparar(robot)
    l = p.lugares["boutique"]
    assert OP.titular(p, l)[0] == "social" and OP.titular(p, l)[1] is p.persona_social("valeria")
    assert PL._identidad(OP.titular(p, l)) == {"social_id": "valeria"}
    assert p.sis.nucleo._registrar(C.social(p, "valeria")["cuerpo"], "Valeria Duarte", social="valeria")
    assert OP.titular(p, l)[0] == "social"
    r["negocio"] = l.id
    assert OP.titular(p, l)[0] == "conocido"
    r.clear()
    coste = PE.precio(p, l)
    antes = p.sn("valeria")["ahorro"]
    p.j.dinero = coste
    if truco:
        p.cfg["permitir_trucos"] = True
        p.truco_hacer("todas_las_propiedades")
        p.truco_hacer("todas_las_propiedades")
    else:
        PE.menu_inmueble(p, l)
        elegir(robot, OFERTA)
        assert "Valeria Duarte" in p.app.pila[-1].titulo
        elegir(robot, "Sí")
    assert p.sn("valeria")["ahorro"] == antes + (0 if truco else coste)
    assert p.j.dinero == (coste if truco else 0)
    assert not OP.titular(p, l) and not PE.comprar(p, l)
    assert p.j.propiedades.count(l.id) == 1
    assert p.j.empresa[l.id]["decision_titular"]["miembro"] == "social:valeria"
    assert "titular:boutique" not in NE.miembros(p)


def test_titular_social_no_vuelve_si_desaparece_y_caduca_la_oferta(robot):
    p, _, _ = preparar(robot)
    l = p.lugares["boutique"]
    p.j.dinero = saldo = PE.precio(p, l)
    PE.menu_inmueble(p, l)
    elegir(robot, OFERTA)
    p.j.ciclo_vida.setdefault("sociales", {})["social:valeria"] = {"cuerpo": {"id": "social:valeria", "desaparecido": True}}
    assert not OP.titular(p, l)
    elegir(robot, "Sí")
    assert p.j.dinero == saldo and not PE.propio(p, l.id)
    p.j.ciclo_vida["sociales"]["social:valeria"]["cuerpo"] = {"id": "social:valeria", "muerto": True}
    assert not OP.titular(p, l)


def test_jefe_que_vende_el_centro_elige_su_salida_sin_perder_el_importe(robot, monkeypatch):
    p, l, r = preparar(robot)
    r.clear()
    cuerpo = {"id": "laboral:jefa"}
    jefe = dict(cuerpo={"ciclo_vida": cuerpo}, lugar=l.id, nombre="Mina", id="jefa", valor=3000,
                ingresos=100, dinero=0, oferta={"id": "pendiente", "precio": 300})
    p.j.honra.setdefault(SL.CLAVE, {})[l.id] = jefe
    assert p.sis.nucleo._registrar(cuerpo, "Mina")
    monkeypatch.setattr(PL, "preferencia", lambda *args: "salir")
    p.j.dinero = 300
    assert SL.comprar(p, l, "pendiente")
    assert not SL.comprar(p, l, "pendiente")
    assert jefe["resuelto"] == "compra" and jefe["dinero"] == 300 and not jefe.get("empleo_temporal")
    assert p.j.empresa[l.id]["decision_titular"]["decision"] == "salir"
    assert p.j.dinero == 0 and PE.propio(p, l.id) and NE.miembro(p, cuerpo)
