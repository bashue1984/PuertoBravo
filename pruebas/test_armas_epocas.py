"""La colección histórica usa el inventario de combate y no se regala dos veces."""
import json

import pygame

from juego import armas_epocas as AE, menus_lugar
from pruebas.test_comunidades import elegir, fila
from pruebas.test_historica import partida
from pruebas.test_cheats_inventario import _elegir


def test_los_siete_lotes_se_guardan_y_no_recargan_otra_vez(robot):
    p = partida(robot)
    for anio, ident in ((-300000, "hist_venablo"), (-1200, "hist_bronce"), (410, "hist_gladius"),
                        (1250, "hist_maza"), (1521, "hist_ropera"), (1914, "hist_smle"), (1939, "hist_mas36")):
        assert ident not in p.j.armas
        assert AE.entregar(p, anio) and ident in p.j.armas
    assert "hist_piedra" in p.j.armas and "hist_bayoneta" in p.j.armas
    p.j.armas["hist_smle"]["reserva"] = 1
    p.j.armas.pop("hist_venablo")
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict(), allow_nan=False)))
    q = robot.p
    q.app.pila[:] = [q]
    AE.entregar(q, 1918)
    AE.entregar(q, -300000)
    assert q.j.armas["hist_smle"]["reserva"] == 1 and "hist_venablo" not in q.j.armas
    robot.tecla(pygame.K_i)
    elegir(robot, "Armas")
    elegir(robot, "Cuerpo a cuerpo")
    _elegir(robot, "Gladius")
    assert q.j.arma == "hist_gladius"


def test_vendedor_local_y_ordenes_caducadas(robot):
    p = partida(robot)
    l = p.lugares["armeria_centro"]
    p.j.x, p.j.y = l.x, l.y
    menus_lugar.lugar(p, l)
    elegir(robot, "Armas históricas")
    comprar = fila(p, "Fusil MAS-36").accion
    saldo = p.j.dinero
    elegir(robot, "Fusil MAS-36")
    assert saldo > p.j.dinero and p.j.armas["hist_mas36"]["cargador"] > 0
    saldo = p.j.dinero
    comprar()
    assert saldo == p.j.dinero
    balas = p.j.armas["hist_mas36"]["reserva"]
    elegir(robot, "Munición para Fusil MAS-36")
    assert p.j.armas["hist_mas36"]["reserva"] > balas
    p.cfg["pacifismo"] = True
    fila(p, "Gladius").accion()
    assert "hist_gladius" not in p.j.armas
    assert not AE.entregar(p, 410)
    p.cfg["pacifismo"] = False
    p.en_servidor = True
    try:
        assert not AE.entregar(p, 410)
    finally:
        p.en_servidor = False


def test_todas_las_armas_da_el_catalogo_y_funciona_el_fusil(robot):
    p = partida(robot)
    p.cfg["permitir_trucos"] = True
    p.truco_hacer("todas_las_armas")
    assert {i for i in p.j.armas if i.startswith("hist_")} == set(AE.IDS)
    p.elegir_arma("hist_smle")
    n = p.j.armas["hist_smle"]["cargador"]
    robot.tecla(pygame.K_SPACE)
    assert p.j.armas["hist_smle"]["cargador"] == n - 1
