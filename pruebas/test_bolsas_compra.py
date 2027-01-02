"""Cuánta compra cabe encima: la opción, las bolsas de tela y la mochila grande."""
import json
import os

from juego import bolsas_compra as B, compra, menus_cocina
from ayudas import partida
from ayudas.menus import cambiar_opcion


def test_la_opcion_las_bolsas_y_la_mochila_grande_suman(robot):
    p = partida(robot, dinero=1000)
    c = cambiar_opcion(robot, "compra_espacio")
    assert "consecuencias" in c.seccion
    p.cfg["compra_espacio"] = "normal"
    assert p.encima_max() == p.encima_cabe() == compra.AJ.entero("capacidad_encima") == 20      # de serie, como siempre
    p.cfg["compra_espacio"] = "poco"
    assert p.encima_max() == 10
    p.cfg["compra_espacio"] = "muchisimo"
    assert p.encima_max() == 100
    p.cfg["compra_espacio"] = "normal"
    tienda = next(l for l in p.lugares.values() if p.surtido(l))
    o = next(o for o in menus_cocina.opcion_rapida(p, tienda) if "bolsa de tela" in o.texto)
    o.accion()
    assert p.encima_max() == 28 and p.j.dinero == 997
    o.accion()
    o.accion()                                                      # la tercera no se vende ni se cobra
    assert p.encima_max() == 36 and p.j.dinero == 994 and "ya llevas" in o.texto
    p.j.mochila_grande = True
    assert p.encima_max() == 46


def test_bajar_la_opcion_con_la_compra_encima_no_pierde_nada(robot):
    p = partida(robot, dinero=1000)
    tienda = next(l for l in p.lugares.values() if p.surtido(l))
    prod = next(x for _pa, genero in p.surtido(tienda) for x in genero if not p.agotado(tienda, x))
    assert p.comprar_productos(tienda, {prod["id"]: 15})
    p.cfg["compra_espacio"] = "poco"
    assert p.encima_cabe() == 0 and p._total(p.encima()) == 15
    assert not p.comprar_productos(tienda, {prod["id"]: 1})
    assert "caben 10" in robot.dicho()


def test_los_datos_y_el_editor():
    from editor import esquema
    from juego import rutas
    with open(os.path.join(rutas.DATOS, "evolucion.json"), encoding="utf-8") as f:
        d = json.load(f)["bolsas_compra"][0]
    assert set(d) == {cp["k"] for cp in esquema.ESQUEMAS["ajuste_bolsas_compra"]["campos"]}
    assert B.AJ.entero("bolsas_max") == d["bolsas_max"]
