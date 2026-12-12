"""Issues 144 y 141 (1.8.6): más ciudad: cruceros, ferias, barrio de moda, mercadillo, contaminación y compras por internet."""
import random

from juego import config, ciudad_mas as CM


def test_las_opciones():
    for k in ("ciudad_gente", "mercadillo", "contaminacion", "compras_internet"):
        assert config.POR_DEFECTO[k] is True, k


def test_un_crucero_llena_la_ciudad(robot):
    p = robot.nueva_partida()
    cm = p.sis.ciudad_mas
    CM.AJ.n["crucero_pct"] = 100
    try:
        cm._al_dia(azar=random.Random(1))
    finally:
        CM.AJ.n["crucero_pct"] = CM.AJ._n["crucero_pct"]
    l = next(iter(p.lugares.values()))
    assert p.j.ciudad_mas.hoy == "crucero" and cm.factor(l) > 1


def test_comprar_por_internet_y_el_paquete(robot):
    p = robot.nueva_partida()
    cm = p.sis.ciudad_mas
    p.j.dinero = 1000
    o = next(x for x in cm.catalogo() if x["id"] == "botiquin")
    antes = int(p.j.objetos.get("botiquin", 0))
    assert "Llega" in cm.pedir(o)
    p.j.ciudad_mas.pedidos[0]["llega"] = 0
    CM.AJ.n["robado_pct"] = 0
    try:
        cm._al_tiempo(1, dt=0.1)
    finally:
        CM.AJ.n["robado_pct"] = CM.AJ._n["robado_pct"]
    assert int(p.j.objetos["botiquin"]) == antes + 1
    cm.pedir(o)
    p.j.ciudad_mas.pedidos[0]["llega"] = 0
    CM.AJ.n["robado_pct"] = 100
    try:
        cm._al_tiempo(1, dt=0.1)
    finally:
        CM.AJ.n["robado_pct"] = CM.AJ._n["robado_pct"]
    x = p.j.ciudad_mas.robados[0]
    banco = p.j.banco
    cm.reclamar(x)
    assert p.j.banco > banco and not p.j.ciudad_mas.robados


def test_el_mercadillo(robot):
    p = robot.nueva_partida()
    cm = p.sis.ciudad_mas
    p.dia = CM.AJ.entero("mercadillo_dia")
    assert cm.hoy_mercadillo()
    p.j.dinero = 500
    CM.AJ.n["chollo_pct"] = 100
    try:
        assert "chollo" in cm.rebuscar(random.Random(2)).lower()
    finally:
        CM.AJ.n["chollo_pct"] = CM.AJ._n["chollo_pct"]
