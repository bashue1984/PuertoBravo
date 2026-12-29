"""La caja cobra una vez todas las líneas. El paquete y el peculio sobreviven al cierre del menú."""
import random

import pygame

from juego import ciudad_mas as CM, menus_lugar as ML, informatica_comunidad as IC, portatil as PT
from juego.menus import Opcion
from juego import vestuario
from pruebas.test_cesta_ropa_y_desgaste import _en_tienda, _nueva
from pruebas.ayudas import elegir
from pruebas.test_181_justicia_carcel import _partida, _condenar


def marcar(robot, texto):
    m = robot.app.pila[-1]
    m.i = next(i for i, o in enumerate(m.opciones) if o.texto.startswith(texto))
    robot.tecla(pygame.K_RIGHT)
    assert "En la cesta: 2" in m.opciones[m.i].texto


def abrir_web(robot):
    p = _partida(robot)
    p.j.dinero = 10 ** 9
    p.sis.ciudad_mas.opciones_movil(Opcion)[0].accion()
    return p


def test_pedido_web_varias_lineas_y_paquete_antiguo(robot, monkeypatch):
    p = abrir_web(robot)
    cm = p.sis.ciudad_mas
    st = cm.st()
    marcar(robot, "Botiquín")
    marcar(robot, "Juego de ganzúas")
    antes = p.j.dinero
    robot.tecla(pygame.K_RETURN)
    assert {o["id"]: o["cantidad"] for o in st.pedidos} == {"botiquin": 2, "ganzua": 2}
    assert antes - p.j.dinero == sum(o["precio"] for o in st.pedidos)
    antes = {k: int(p.j.objetos.get(k, 0)) for k in ("botiquin", "ganzua")}
    st.pedidos.append(dict(id="botiquin", nombre="Botiquín", precio=65, llega=0))
    for o in st.pedidos:
        o["llega"] = 0
    monkeypatch.setitem(CM.AJ.n, "robado_pct", 0)
    cm._al_tiempo(1, dt=0.1, azar=random.Random(1))
    assert not st.pedidos
    assert p.j.objetos["botiquin"] == antes["botiquin"] + 3
    assert p.j.objetos["ganzua"] == antes["ganzua"] + 2


def test_web_todo_cancelar_y_reclamar_solo_una_vez(robot, monkeypatch):
    p = abrir_web(robot)
    cm = p.sis.ciudad_mas
    st = cm.st()
    antes = p.j.dinero
    elegir(robot, "Comprar todo")
    robot.tecla(pygame.K_ESCAPE)
    assert p.j.dinero == antes and not st.pedidos
    elegir(robot, "Comprar todo")
    elegir(robot, "Confirmar compra")
    assert {o["id"] for o in st.pedidos} == {o["id"] for o in cm.catalogo()}
    assert antes - p.j.dinero == sum(o["precio"] for o in st.pedidos)
    assert next(o for o in st.pedidos if o["id"] == "botiquin")["cantidad"] > 1
    for o in st.pedidos:
        o["llega"] = 0
    monkeypatch.setitem(CM.AJ.n, "robado_pct", 100)
    cm._al_tiempo(1, dt=0.1, azar=random.Random(1))
    x = st.robados[0]
    antes = p.j.banco
    assert cm.reclamar(x)
    assert not cm.reclamar(x)
    assert p.j.banco == antes + int(x["precio"] * CM.AJ("reclamar_pct") / 100)


def test_economato_cobra_peculio_y_respeta_bolsa(robot):
    p = _partida(robot)
    _condenar(robot, p, 40)
    preso = p.jus_preso()
    preso["peculio"] = 0
    p.j.dinero = 1000
    elegir(robot, "Economato")
    antes = p._total(p.encima())
    marcar(robot, "Botella de agua")
    marcar(robot, "Chocolatina")
    robot.tecla(pygame.K_RETURN)
    assert p._total(p.encima()) == antes and p.j.dinero == 1000
    preso["peculio"] = 100
    robot.tecla(pygame.K_RETURN)
    assert p._total(p.encima()) == antes + 4 and p.j.dinero == 1000 and preso["peculio"] == 96
    elegir(robot, "Comprar todo")
    elegir(robot, "Confirmar compra")
    assert p._total(p.encima()) == p.encima_capacidad() and p.j.dinero == 1000
    assert preso["peculio"] < 96
    assert all(any(x["id"] == k for x in p.encima()) for k in ("chocolatina", "agua_botella", "manzanas", "toallitas", "cepillo"))


def test_objetos_tienda_no_cobra_solo_el_ultimo(robot):
    p = _partida(robot)
    p.j.dinero = 5000
    l = next(l for l in p.lugares.values() if l.tipo == "tienda" and l.get("vende") is None and not l.get("informatica_comunidad"))
    ML._tienda(p, l)
    antes = {k: int(p.j.objetos.get(k, 0)) for k in ("botiquin", "ganzua")}
    marcar(robot, "Botiquín")
    marcar(robot, "Juego de ganzúas")
    robot.tecla(pygame.K_RETURN)
    assert p.j.dinero == 5000 - 2 * (60 + 150)
    assert all(p.j.objetos[k] == n + 2 for k, n in antes.items())
    elegir(robot, "Comprar todo")
    elegir(robot, "Confirmar compra")
    assert p.j.dinero == 5000 - 2 * (60 + 150)
    assert all(p.j.objetos[k] == n + 2 for k, n in antes.items())
    p.j.dinero = 10 ** 9
    elegir(robot, "Comprar todo")
    elegir(robot, "Confirmar compra")
    assert all(p.j.objetos[k] == n + 100002 for k, n in antes.items())
    assert p.j.objetos["walkman"] == 1 and p.j.objetos["escaner"] == 1


def test_farmacia_reserva_recetas_y_botiquin(robot):
    p = _partida(robot)
    p.j.dinero = 10 ** 9
    p.j.salud_vida.receta = "gripe"
    antes = p.j.objetos.get("botiquin", 0)
    ML._farmacia(p, p.lugares["farmacia"])
    elegir(robot, "Comprar todo")
    elegir(robot, "Confirmar compra")
    fc = p.sis.farmacia_clinica
    assert fc.cajas("gripe") == 1 and fc.cajas("resfriado") > 0
    assert p.j.objetos["botiquin"] == antes + 100000 and not p.j.salud_vida.receta
    elegir(robot, "Comprar todo")
    elegir(robot, "Confirmar compra")
    assert fc.cajas("gripe") == 1


def test_armeria_no_compra_servicios(robot):
    p = _partida(robot)
    p.j.dinero = 10 ** 10
    local = next(l for l in p.lugares.values() if l.tipo == "armeria")
    antes = p.j.objetos.get("ganzua", 0)
    armas = set(p.j.armas)
    ML._armeria(p, local)
    m = elegir(robot, "Comprar todo")
    elegir(robot, "Confirmar compra")
    assert p.j.objetos["ganzua"] == antes + 100000 and set(p.j.armas) > armas
    assert p.app.pila[-1] is m


def test_informatica_compras_conjuntas(robot):
    p = _partida(robot)
    p.j.dinero = 10 ** 9
    ML._tienda(p, p.mundo.lugares["pb_informatica"])
    elegir(robot, "Comprar todo")
    elegir(robot, "Confirmar compra")
    assert IC.equipo(p) and PT.estado(p)["externa"] > 0


def test_toda_la_ropa_y_las_flechas(robot):
    p = _en_tienda(robot, dinero=10 ** 7)
    elegir(robot, "Ropa de calle")
    nombre, precio = _nueva(robot)
    robot.tecla(pygame.K_RIGHT)
    otro, precio2 = _nueva(robot)
    robot.tecla(pygame.K_RIGHT)
    robot.tecla(pygame.K_RETURN)
    assert p.j.dinero == 10 ** 7 - precio - precio2
    assert vestuario.es_tuyo(p, "prenda", nombre) and vestuario.es_tuyo(p, "prenda", otro)
    robot.tecla(pygame.K_ESCAPE)
    elegir(robot, "Comprar todo")
    elegir(robot, "Confirmar compra")
    assert len(vestuario.vestuario(p)["calzado"]) >= 2
    assert not p.sis.cesta_ropa.cosas


def test_armeria_todo_en_catalogo_por_paginas(robot):
    p = _partida(robot)
    p.j.dinero = 10 ** 10
    local = next(l for l in p.lugares.values() if l.tipo == "armeria")
    ML._armeria(p, local)
    elegir(robot, "Equipo de Frente Sonoro")
    elegir(robot, "Armas de fuego")
    elegir(robot, "Comprar todo")
    elegir(robot, "Confirmar compra")
    assert "fs_fusil" in p.j.armas
    assert sum(k.startswith("fs_") for k in p.j.armas) > 28
