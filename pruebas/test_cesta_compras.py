"""Un pedido con varios productos debe conservar las garantías de una compra individual."""
import copy

import pygame

from juego import infancia_familia as F, menus_comercio_local as M, menus_cocina, menus_juego
from pruebas.ayudas import elegir
from pruebas.test_infancia_compras import COMPRAS, abrir, familia, inicio, producto
from pruebas.test_menus_comercio_local import _base
from pruebas.test_ventanilla_comida import _en_coche
from pruebas import test_interiores_fisicos as interiores, test_posesion_compras as posesion
from pruebas import test_171_cocina as cocina
from pruebas.test_182_trucos import _poner
from juego import inventario_lotes as lotes


def _marcar(robot, menu, opcion, *teclas):
    menu.i = menu.opciones.index(opcion)
    for tecla in teclas or (pygame.K_RIGHT,):
        robot.tecla(tecla)


def test_bombones_y_caramelos_un_pedido_una_actividad(familia, robot):
    p = familia
    s = p.sis.infancia
    c = p.sis.comercio_local
    l = p.lug("confiteria_historica")
    m = abrir(p, COMPRAS[1])
    compra = {"hist_bonbons": 2, "hist_toffee": 3}
    for pid, n in compra.items():
        _marcar(robot, m, producto(p, m, pid), *([pygame.K_RIGHT] * (n - 1)))
    assert "5 unidades" in m.opciones[m.i].texto
    robot.tecla(pygame.K_RETURN)
    precio = p.compra_total(l, compra)
    assert p.j.dinero == 1000 - precio and c.caja(l)["saldo"] == precio
    assert {x["id"]: x["n"] for x in p.despensa(F._hogar(s))} == compra
    assert p.j.stats["compras"] == len(c.datos["recibos"]) == 1
    assert p.reloj == inicio(p) + 15 and s.datos["actividades_anuales"] == {COMPRAS[1]: 1}
    assert all(r["confianza"] == 3 for r in F._registros(s))
    datos = copy.deepcopy(p.a_dict())
    p.app.empezar_partida(datos)
    q = p.app.partida
    assert q.j.comercio_local.datos == c.datos and q.j.despensa == p.j.despensa


def test_dos_productos_sin_sitio_para_ambos_no_cobran(familia, robot):
    p = familia
    m = abrir(p, COMPRAS[1])
    casa = F._hogar(p.sis.infancia)
    for pid in ("hist_bonbons", "hist_toffee"):
        _marcar(robot, m, producto(p, m, pid))
    p.j.despensa[casa.id] = [p._lote_de(p.producto("pan"), p.sitio_capacidad(casa, "despensa") - 3)]
    antes = copy.deepcopy(p.j.despensa)
    robot.tecla(pygame.K_RETURN)
    assert p.j.dinero == 1000 and p.reloj == inicio(p) and p.j.despensa == antes
    assert not p.j.comercio_local.datos and not p.j.encima


def test_todo_en_confiteria_con_limite_y_cancelacion(familia, robot):
    p = familia
    s = p.sis.infancia
    c = p.sis.comercio_local
    l = p.lug("confiteria_historica")
    m = abrir(p, COMPRAS[1])
    maximos = {x["id"]: x["maximo"] for x in c.ofertas(l, l.id, "llevar") if p.sis.infancia_compras.seguro(m._compra_infantil["ficha"], x["id"])}
    elegir(robot, "Comprar todo")
    robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1] is m and p.j.dinero == 1000
    elegir(robot, "Comprar todo")
    elegir(robot, "Confirmar compra")
    comprados = {x["id"]: x["n"] for x in p.despensa(F._hogar(s))}
    assert comprados.keys() == maximos.keys()
    assert sum(comprados.values()) == p.sitio_capacidad(F._hogar(s), "despensa")
    assert p.j.dinero == 1000 - p.compra_total(l, comprados)
    assert c.caja(l)["saldo"] == 1000 - p.j.dinero


def test_confiteria_adulta_todo_y_pagos_conjuntos(robot):
    p, l = _base(robot, "confiteria_historica")
    M.menu_lugar(p, l)
    elegir(robot, "Comprar para llevar")
    m = p.app.pila[-1]
    for op in m.opciones[:2]:
        _marcar(robot, m, op)
    robot.tecla(pygame.K_RETURN)
    assert p._total(p.encima()) == 4 and len(p.encima()) == 2
    elegir(robot, "Comprar todo")
    elegir(robot, "Confirmar compra")
    assert p._total(p.encima()) == p.encima_capacidad()
    assert p.sis.comercio_local.caja(l)["saldo"] == 10000 - p.j.dinero


def test_compra_rapida_paga_solo_lo_marcado(robot):
    p, l = _base(robot, "tienda_paco")
    cocina._sin_azar()
    menus_cocina.menu_rapido(p, l)
    m = p.app.pila[-1]
    for op in [o for o in m.opciones if o.ajuste][:2]:
        _marcar(robot, m, op)
    robot.tecla(pygame.K_DOWN)
    robot.tecla(pygame.K_RETURN)
    assert [x["n"] for x in p.encima()] == [2, 2]
    elegir(robot, "Comprar todo")
    elegir(robot, "Confirmar compra")
    assert p._total(p.encima()) == p.encima_capacidad()


def test_ventanilla_todo_se_paga_una_vez(robot):
    p, l = _en_coche(robot)
    p.j.dinero = 10000
    menus_juego.lugar(p, l)
    elegir(robot, "Comprar todo")
    elegir(robot, "Confirmar compra")
    assert p.app.pila[-1].titulo == "Tu bolsa"
    assert p._total(p.encima()) == p.encima_capacidad() and p.j.dinero < 10000


def test_estante_fisico_todo_una_vez(robot):
    p, l = interiores.preparar(robot)
    s = interiores.abrir(robot, p, l)
    punto = next(punto for punto in s.plano.puntos if punto["tipo"] == "estante")
    interiores.situar(s, punto["id"])
    robot.tecla(pygame.K_RETURN)
    elegir(robot, "Comprar todo")
    repetir = interiores.elegir(robot, "Confirmar compra")
    assert p._total(p.encima()) == p.encima_capacidad()
    assert not p.sis.interiores_fisicos.compras._pedido(s)
    saldo = p.j.dinero
    repetir()
    assert p.j.dinero == saldo < 1000


def test_todo_desde_caja_poseida_cobra_solo_al_comprador(robot):
    p, q, l, s = posesion.preparar(robot, finito=True)
    antes = posesion.fuente(p)
    posesion.estante(robot, p, s)
    posesion.caja(robot, s)
    elegir(robot, "Comprar todo")
    elegir(robot, "Confirmar compra")
    assert q.dinero < 500 and lotes.cantidad(lotes.guardados(q)) == 2
    assert posesion.fuente(p) == antes and p.app.pila[-1] is s


def test_pasillo_compra_todas_las_secciones_y_anula_la_cesta_anterior(robot, datos_de_serie):
    p = cocina._empezar(robot)
    cocina._sin_azar()
    p.j.dinero = 10000
    _, t = cocina._entrar_en_tienda(robot, p, p.lugares["tienda_paco"])
    robot.tecla(pygame.K_RIGHT)
    robot.tecla(pygame.K_RIGHT)
    robot.tecla(pygame.K_RETURN)
    robot.tecla(pygame.K_RETURN)
    assert t.n_cesta() == 1
    elegir(robot, "Comprar todo")
    elegir(robot, "Confirmar compra")
    assert p._total(p.encima()) == p.encima_capacidad() and not t.cesta
    assert len({p.producto(x["id"])["pasillo"] for x in p.encima()}) > 1


def test_todos_los_dulces_maximo_y_cambio_de_cantidad(familia, robot):
    p = familia
    p.cfg["permitir_trucos"] = True
    _poner(p, "capacidad_ilimitada")
    p.j.dinero = 100000
    s = p.sis.infancia
    casa = F._hogar(s)
    abrir(p, COMPRAS[1])
    elegir(robot, "Comprar todo")
    m = p.app.pila[-1]
    assert "120 unidades" in m.opciones[0].texto
    _marcar(robot, m, m.opciones[1], pygame.K_LEFT)
    assert "119 unidades" in m.opciones[0].texto
    elegir(robot, "Confirmar compra")
    assert sorted(x["n"] for x in p.despensa(casa)) == [23, 24, 24, 24, 24]


def test_todo_confirma_mismo_precio_y_no_repite_cobros(familia, robot):
    p = familia
    m = abrir(p, COMPRAS[1])
    elegir(robot, "Comprar todo")
    p.producto("hist_toffee")["precio"] += 1
    elegir(robot, "Confirmar compra")
    assert p.app.pila[-1] is m and p.j.dinero == 1000
    assert not p.j.comercio_local.datos and p.reloj == inicio(p)
