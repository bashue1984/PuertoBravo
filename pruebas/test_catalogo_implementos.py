"""Los implementos portátiles se compran una vez y viajan en el inventario del jugador."""
import pygame

from ayudas.menus import elegir
from juego import catalogo_sonidos, equipo_especial, menus_constructor
from pruebas.test_182_trucos import _partida as calle
from pruebas.test_184_constructor import _partida

PORTATILES = ("obra_bola", "obra_cazo", "obra_gancho", "obra_horquilla")


def _almacen(robot, **opciones):
    p = _partida(robot, **opciones)
    l = p.lug("cons_materiales_pb")
    p.teletransportar(l.x, l.y)
    menus_constructor.menu_lugar(p, l)
    return p


def test_compra_y_ayuda_en_el_almacen(robot):
    p = _almacen(robot)
    assert set(PORTATILES) <= p.armas_d.keys()
    assert not set(PORTATILES).intersection(a["id"] for a in p.datos["armas"])
    for ident in PORTATILES:
        a = p.armas_d[ident]
        assert a["tipo"] == "cuerpo" and a["especial"] == "implemento"
        assert a["sonido"] in catalogo_sonidos.FICHAS and a["sonido_acierto"] in catalogo_sonidos.FICHAS
        texto = "Comprar " + a["nombre"]
        dinero = p.j.dinero
        elegir(robot, texto, tecla=pygame.K_F1)
        assert all(t in robot.dicho() for t in ("Control", "Espacio", "0"))
        assert p.j.dinero == dinero and ident not in p.j.armas
        fila = elegir(robot, texto)
        assert p.j.dinero == dinero - a["precio"] and p.j.arma == ident and ident in p.j.armas
        fila.accion()
        assert p.j.dinero == dinero - a["precio"]
        assert all(not o.texto.startswith(texto) for o in p.app.pila[-1].opciones)


def test_truco_armas_y_partida_guardada(robot):
    p = calle(robot)
    p.truco_hacer("todas_las_armas")
    assert set(PORTATILES) <= p.j.armas.keys()
    p.elegir_arma("obra_cazo")
    robot.app.empezar_partida(p.a_dict())
    p = robot.app.partida
    equipo_especial.registrar(p)
    assert p.j.arma == "obra_cazo" and p.arma()["especial"] == "implemento"
    assert all(p.orden_armas.count(k) == 1 and k in p.j.armas for k in PORTATILES)


def test_no_comprar_sin_dinero_en_red_ni_con_menu_cerrado(robot):
    p = _almacen(robot)
    p.j.dinero = 0
    fila = elegir(robot, "Comprar Bola de demolición")
    assert "obra_bola" not in p.j.armas and p.j.dinero == 0
    p.j.dinero = 10000
    p.en_servidor = True
    try:
        fila.accion()
        assert p.j.dinero == 10000 and "obra_bola" not in p.j.armas
    finally:
        p.en_servidor = False
    robot.tecla(pygame.K_ESCAPE)
    fila.accion()
    assert p.j.dinero == 10000 and "obra_bola" not in p.j.armas


def test_pacifismo_conserva_los_materiales_y_oculta_las_armas(robot):
    p = _almacen(robot, pacifismo=True)
    textos = [o.texto for o in p.app.pila[-1].opciones]
    assert not any(t.startswith("Comprar Bola de demolición") for t in textos)
    assert any(t.startswith("Comprar material suelto") for t in textos)
