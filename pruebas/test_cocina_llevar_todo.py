"""Sacar de una vez lo que hay en la nevera o en la despensa (menus_cocina.py)."""
from juego import menus_cocina
from pruebas.ayudas import elegir, partida, texto


def _cocina(robot, sitio="nevera"):
    p = partida(robot)
    casa = p.lugares["casa_abuela"]
    if casa.id not in p.j.propiedades:
        p.j.propiedades.append(casa.id)
    p.j.encima.clear()
    p.despensa(casa).clear()
    for ident, n in (("huevos", 3), ("leche", 4), ("arroz", 5)):
        p._meter(p.despensa(casa), p._lote_de(p.producto(ident), n))
    menus_cocina.menu_sitio(p, casa, sitio)
    return p, casa


def test_todo_lo_de_la_nevera_y_nada_de_la_despensa(robot):
    p, casa = _cocina(robot)
    elegir(robot, "Llevártelo todo")
    assert p.de_sitio(casa, "nevera") == [] and p._total(p.encima()) == 7 and p._total(p.de_sitio(casa, "despensa")) == 5
    assert "Te llevas 7 cosas" in robot.dicho()
    assert "vacía" in texto(robot.app.pila[-1].opciones[0])


def test_solo_lo_que_queda_de_una_cosa(robot):
    p, casa = _cocina(robot)
    elegir(robot, "Leche")
    elegir(robot, "Llevarte todo lo que queda de esto")
    assert [x["id"] for x in p.encima()] == ["leche"] and p._total(p.encima()) == 4
    assert [x["id"] for x in p.de_sitio(casa, "nevera")] == ["huevos"]


def test_si_no_cabe_coge_lo_que_antes_caduca_y_dice_cuanto_queda(robot):
    p, casa = _cocina(robot)
    p._meter(p.encima(), p._lote_de(p.producto("atun"), p.encima_cabe() - 5))
    elegir(robot, "Llevártelo todo")
    assert p.encima_cabe() == 0 and "aquí se quedan 2" in robot.dicho()
    assert [(x["id"], x["n"]) for x in p.de_sitio(casa, "nevera")] == [("huevos", 2)]
    elegir(robot, "Llevártelo todo")
    assert "No puedes cargar con más" in robot.dicho() and p._total(p.de_sitio(casa, "nevera")) == 2
