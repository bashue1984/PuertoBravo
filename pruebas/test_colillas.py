"""El origen humano exige un puro encendido desechado por ese mismo cuerpo."""
import json

import pygame

from juego import ciclo_vida as C, estado_redes as ER, fuego_silvestre, inventario, menus_lugar
from juego import riesgos_persistentes as RP, salud_social as SS
from pruebas.ayudas import al_juego, elegir
from pruebas.test_adultos import _activar
from pruebas.test_bienestar_salud import preparar, poner_lugar
from pruebas.test_necesidades_npc import _persona


def _focos(p):
    return [f for f in p.vc_fuegos if "silvestre" in f]


def test_compra_guardado_apagado_y_decision_explicita(robot):
    p = preparar(robot)
    bar = poner_lugar(p, "bar")
    menus_lugar.lugar(p, bar)
    elegir(robot, "Comprar un puro para llevar")
    elegir(robot, "Comprar un puro para llevar")
    dinero = 500 - 2 * SS.AJ.entero("tabaco_precio")
    assert p.j.dinero == dinero and p.sis.salud_social.reserva("puro") == 2
    assert not p.sis.salud_social.estado()["tabaco"]
    al_juego(robot)
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    p = robot.p
    al_juego(robot)
    p.teletransportar(*ER.punto(p, "selva"))
    assert fuego_silvestre.campo(p, *p.pos())
    inventario.abrir(p)
    elegir(robot, "Puros para fumar, 2")
    menu = p.app.pila[-1]
    assert menu.opciones[0].texto == "Fumar y apagar la colilla" and menu.opciones[0].ayuda
    soltar = menu.opciones[1].accion
    robot.tecla(pygame.K_ESCAPE)
    soltar()
    assert not _focos(p) and p.sis.salud_social.reserva("puro") == 2
    elegir(robot, "Puros para fumar, 2")
    elegir(robot, "Fumar y apagar")
    assert not _focos(p) and p.sis.salud_social.reserva("puro") == 1
    elegir(robot, "Puros para fumar, 1")
    elegir(robot, "Fumar y tirar")
    assert len(_focos(p)) == 1 and RP.jugador(_focos(p)[0]["fuente"])
    assert p.j.dinero == dinero and not p.sis.salud_social.reserva("puro")
    assert p.sis.salud_social.estado()["tabaco"] == 2


def test_no_hay_colilla_automatica_y_se_revalida_el_sitio(robot):
    p = preparar(robot)
    p.teletransportar(*ER.punto(p, "montana"))
    salud = p.sis.salud_social
    assert salud.fumar() and not _focos(p)
    salud.estado()["para_llevar"] = {"puro": 1}
    inventario.abrir(p)
    elegir(robot, "Puros para fumar")
    soltar = next(o.accion for o in p.app.pila[-1].opciones if o.texto.startswith("Fumar y tirar"))
    p.teletransportar(*ER.punto(p, "selva"))
    soltar()
    assert not _focos(p) and salud.reserva("puro") == 1
    al_juego(robot)
    p.cfg["fenomenos_locales"] = False
    inventario.abrir(p)
    elegir(robot, "Puros para fumar")
    assert not any(o.texto.startswith("Fumar y tirar") for o in p.app.pila[-1].opciones)
    al_juego(robot)
    C.cuerpo(p)["edad_dias"] = C.ANIO * 17
    assert not salud.opciones_tabaco(lambda: None)
    assert not salud.fumar(de_reserva="puro") and salud.reserva("puro") == 1


def test_vecino_solo_causa_fuego_si_fuma_y_no_apaga(robot, monkeypatch):
    p = preparar(robot)
    q = _persona(p, dinero=50)
    q.x, q.y = ER.punto(p, "reserva_natural")
    C.cuerpo(p, q)["edad_dias"] = 35 * C.ANIO
    salud = p.sis.salud_social
    salud.estado(q)["fuma"] = True
    monkeypatch.setitem(SS.AJ.n, "colilla_encendida_pct", 0)
    p.dia += 1
    salud._al_dia(p.dia)
    assert not _focos(p) and salud.estado(q)["tabaco"] == 1
    monkeypatch.setitem(SS.AJ.n, "colilla_encendida_pct", 100)
    p.dia += 1
    salud._al_dia(p.dia)
    salud._al_dia(p.dia)
    assert salud.estado(q)["tabaco"] == 2 and q.dinero == 50 - 2 * SS.AJ.entero("tabaco_precio")
    assert len(_focos(p)) == 1
    foco = _focos(p)[0]
    assert not RP.jugador(foco["fuente"]) and RP.autor(p, foco["fuente"]) is q
    assert (foco["x"], foco["y"]) == (q.x, q.y)
    q.dinero = q.tr_bolsillo["dinero"] = 0
    p.dia += 1
    salud._al_dia(p.dia)
    assert len(_focos(p)) == 1 and salud.estado(q)["tabaco"] == 2


def test_variantes_toman_una_unidad_real_sin_consumir_sustancias(robot, monkeypatch):
    _activar(robot)
    p = preparar(robot)
    bar = poner_lugar(p, "bar")
    menus_lugar.lugar(p, bar)
    for producto in ("un cigarrillo", "tabaco de liar", "alcohol"):
        elegir(robot, "Comprar " + producto + " para llevar")
    assert p.j.sustancias["alcohol"] == 1 and not p.j.efectos
    al_juego(robot)
    p.teletransportar(*ER.punto(p, "selva"))
    causas = []
    monkeypatch.setattr(fuego_silvestre, "colilla", lambda p, x, y, actor, tipo: causas.append((actor, tipo)) or True)
    inventario.abrir(p)
    for texto in ("Cigarrillos", "Tabaco de liar"):
        elegir(robot, texto)
        elegir(robot, "Fumar y tirar")
    assert causas == [(p.j, "cigarrillo"), (p.j, "tabaco")]
    p.j.sustancias.update({"hierba": 1, "ultra:hierba": 1, "laudano": 1, "pastillas": 2})
    elegir(robot, "Sustancias")
    assert not any(o.texto.startswith("Desechar una unidad de Pastillas") for o in p.app.pila[-1].opciones)
    elegir(robot, "Desechar una unidad de Hierba de calidad ultra")
    elegir(robot, "Apagar y desechar")
    assert not p.j.sustancias["ultra:hierba"] and p.j.sustancias["hierba"] == 1 and len(causas) == 2
    for nombre, ident in (("Alcohol", "alcohol"), ("Hierba", "hierba"), ("Láudano", "laudano")):
        elegir(robot, "Desechar una unidad de " + nombre)
        elegir(robot, "Tirar los restos")
        assert not p.j.sustancias[ident]
    assert causas[2:] == [(p.j, "alcohol"), (p.j, "sustancia"), (p.j, "sustancia")]
    assert not p.j.efectos and p.j.sustancias["pastillas"] == 2


def test_vecinos_pagan_en_el_comercio_y_gestionan_los_restos_una_vez(robot, monkeypatch):
    _activar(robot)
    p = preparar(robot)
    salud = p.sis.salud_social
    vecinos = [_persona(p, lugar=poner_lugar(p, sitio), dinero=200) for sitio in ("bar", "proveedor")]
    for q in vecinos:
        C.cuerpo(p, q)["edad_dias"] = 40 * C.ANIO
        salud.estado(q)["fuma"] = False
    monkeypatch.setitem(SS.AJ.n, "compra_inflamable_pct", 100)
    monkeypatch.setitem(SS.AJ.n, "colilla_encendida_pct", 100)
    monkeypatch.setattr(SS.N, "_abierto", lambda p, l: True)
    p.dia += 1
    salud._al_dia(p.dia)
    bebida, articulo = [salud.estado(q)["para_desechar"] for q in vecinos]
    assert bebida == "alcohol" and articulo in ("hierba", "lagrima_oraculo", "eco_aurora")
    assert [q.dinero for q in vecinos] == [194, 200 - p.sustancia(articulo)["precio"]] and not _focos(p)
    for q, sitio in zip(vecinos, ("selva", "montana")):
        q.x, q.y = ER.punto(p, sitio)
    p.dia += 1
    salud._al_dia(p.dia)
    salud._al_dia(p.dia)
    assert all("para_desechar" not in salud.estado(q) for q in vecinos)
    assert len(_focos(p)) == 2 and all(not RP.jugador(f["fuente"]) for f in _focos(p))
    assert all(any(RP.autor(p, f["fuente"]) is q for f in _focos(p)) for q in vecinos)
    assert [f["intensidad"] for f in _focos(p)] == [2, 2]


def test_fumar_y_abandonar_dos_restos_juntos_produce_un_solo_foco_mixto(robot, monkeypatch):
    _activar(robot)
    p = preparar(robot)
    q = _persona(p, dinero=100)
    q.x, q.y = ER.punto(p, "selva")
    C.cuerpo(p, q)["edad_dias"] = 30 * C.ANIO
    salud = p.sis.salud_social
    estado = salud.estado(q)
    estado.update(fuma=True, para_desechar="alcohol")
    monkeypatch.setitem(SS.AJ.n, "colilla_encendida_pct", 100)
    p.dia += 1
    salud._al_dia(p.dia)
    salud._al_dia(p.dia)
    assert "para_desechar" not in estado and estado["tabaco"] == 1
    assert q.dinero == 100 - SS.AJ.entero("tabaco_precio")
    assert [f["intensidad"] for f in _focos(p)] == [3]
    assert RP.autor(p, _focos(p)[0]["fuente"]) is q
