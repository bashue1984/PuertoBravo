"""Compra, hurto, alquiler y trabajo con la maquinaria de obra de la partida local."""
import pygame
import pytest

from ayudas import partida, texto
from ayudas.menus import elegir
from juego import alquileres, constructor as C, flota_local as F, maquinaria_obra, menus_constructor, menus_lugares
from pruebas.test_184_constructor import NADA, _con_casa, _partida


MODELOS = ("fl_topadora", "fl_excavadora", "fl_grua_obra", "fl_cargadora")


@pytest.mark.parametrize("ident", MODELOS)
def test_comprar_y_pedir_las_llaves(robot, ident):
    p = partida(robot, dinero=500000)
    l = p.lug("concesionario")
    p.teletransportar(l.x, l.y)
    menus_lugares.concesionario(p, l)
    elegir(robot, "Flota local de carretera")
    mo = p.modelos[ident]
    elegir(robot, mo["nombre"], tecla=pygame.K_F1)
    assert mo["desc"] in robot.dicho()
    elegir(robot, mo["nombre"])
    v, = [v for v in p.mis_vivos() if v.modelo["id"] == ident]
    assert v.propio and p.j.dinero == 500000 - mo["precio"]
    antes = p.j.stats.get("vehiculos_robados", 0)
    menus_lugares.concesionario(p, l)
    elegir(robot, "Robar maquinaria de obra")
    elegir(robot, mo["nombre"])
    ajeno, = [a for a in p.vehiculos if a.modelo["id"] == ident and a is not v]
    assert not p.es_mio(ajeno) and not ajeno.cerrado
    assert p.j.stats["vehiculos_robados"] == antes + 1
    assert p.j.puntos_busqueda > 0 and p.j.dinero == 500000 - mo["precio"]


@pytest.mark.parametrize("ident", MODELOS)
def test_alquiler_en_almacen_y_recogida(robot, ident):
    p = _partida(robot)
    l = p.lug("cons_materiales_pb")
    p.teletransportar(l.x, l.y)
    menus_constructor.menu_lugar(p, l)
    mo = p.modelos[ident]
    antes, banco = p.j.dinero, p.j.banco
    elegir(robot, "Alquilar " + mo["nombre"])
    al = p.sis.alquileres
    v = al._v
    assert v.modelo is mo and v.tag == "alquiler" and not v.cerrado
    fianza = alquileres.AJ.entero("fianza")
    assert p.j.dinero == antes - mo["alquiler_obra"] - fianza
    al.alquilar(ident)
    assert al._v is v and p.j.dinero == antes - mo["alquiler_obra"] - fianza
    p._subir(v, False, callar=True)
    assert C.vehiculo_carga(p) == (v, mo["carga_obra"])
    assert C.comprar_material(p, None, {"cemento": 100}, "cargar")
    assert C.carga_total(p) == mo["carga_obra"]
    p.dia += 1
    al._al_dia(p.dia)
    assert al._v is v
    p.j.veh = None
    al._al_tiempo(1)
    assert v not in p.vehiculos and not p.j.alquiler.que and p.j.banco == banco + fianza


def test_obra_no_se_alquila_ni_circula_en_red(robot, monkeypatch):
    p = _partida(robot)
    al = p.sis.alquileres
    lugar = p.lug("cons_obra_pb")
    assert al.que_hay(lugar) == MODELOS
    ids = ["camion", "grua"]
    vistos = set()
    for p.dia in range(1, 9):
        vistos.update(F.trafico(p, ids, "tierra"))
    assert vistos.issuperset(MODELOS)
    p.cfg["alquileres"] = False
    assert not al.opciones_lugar(lugar)
    p.cfg["alquileres"] = True
    monkeypatch.setattr(p, "en_servidor", True)
    assert not al.opciones_lugar(lugar) and F.trafico(p, ids, "tierra") == ids
    menus_lugares.concesionario(p, p.lug("concesionario"))
    assert not any(texto(o).startswith("Robar maquinaria de obra") for o in p.app.pila[-1].opciones)


@pytest.mark.parametrize("ident,fase", [
    ("fl_topadora", "terreno"),
    ("fl_excavadora", "cimientos"), ("fl_excavadora", "instalaciones"),
    ("fl_grua_obra", "estructura"), ("fl_grua_obra", "cerramientos"),
    ("fl_cargadora", "acabados"),
])
def test_la_maquina_adecuada_rinde_el_doble_solo_en_su_fase(robot, ident, fase):
    p = _partida(robot, constructor_inspecciones="nunca")
    pr = _con_casa(p)
    assert C.empezar_obra(p, "par_pb_puerto", "tu")
    o = pr["obra"]
    o["total"] = 1000
    o["avance"] = next(a for a, b, f in C._fases_tramos() if f["id"] == fase) * o["total"]
    o["material"] = C.falta_total(pr)
    base = C.AJ("jornada_tu") * 1.4 * (0.75 + C.estado(p)["habilidad"] / 200.0) / C.f_tiempo(p)
    v = p.crear_vehiculo(ident, *p.pos(), 0, None)
    p.ultimo_veh = v
    assert C.jornada(p, "par_pb_puerto", 1.0, rng=NADA) == pytest.approx(base * 2)
    assert v.nombre in robot.dicho()
    assert C.motivo_jornada(p, pr)
    v.x += 500
    p.dia += 1
    assert C.jornada(p, "par_pb_puerto", 1.0, rng=NADA) < base * 1.1


def test_peon_con_maquina_cobra_el_suplemento(robot):
    p = _partida(robot)
    al = p.sis.alquileres
    al.alquilar("fl_grua_obra")
    v = al._v
    v.x, v.y = p.pos()
    paga = int(round(C.AJ("peon_paga") * 1.2 * p.mult_trabajo("albanil")))
    assert C.jornada_peon(p, 1.0) == paga + v.modelo["alquiler_obra"]
    assert v.nombre in robot.dicho()


def test_fin_de_fase_no_acelera_el_resto_y_una_maquina_averiada_no_ayuda(robot):
    p = _partida(robot)
    v = p.crear_vehiculo("fl_topadora", *p.pos(), 0, None)
    p.ultimo_veh = v
    obra = {"total": 100, "avance": 6}
    terreno, cimientos = C._fases_tramos()[:2]
    assert maquinaria_obra.rendimiento(p, 10, obra, terreno)[0] == pytest.approx(11)
    assert maquinaria_obra.rendimiento(p, 10, obra, cimientos) == (10, "")
    v.salud = 0
    assert maquinaria_obra.rendimiento(p, 10, obra, terreno) == (10, "")
    assert maquinaria_obra.suplemento(p) == (0, "")
