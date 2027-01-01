"""Tienda de la tripulación, armas nativas, mejoras y límites de la partida local."""
import copy
import json

import pytest

from juego import alianza_alienigena, armas_alienigenas as A, combate, equipo_especial, menus_juego
from juego.menus import Menu
from pruebas.test_182_trucos import _enemigo, _partida, _poner


def _alianza(p):
    a = alianza_alienigena.estado(p, True)
    a.update(confianza=100, rescatados=["faro"])
    return a


def test_tienda_valida_rescate_confianza_dinero_contexto_y_cierre(robot):
    p = _partida(robot, trucos=False)
    assert not A.opciones(p)
    a = _alianza(p)
    a["rescatados"] = []
    assert not A.opciones(p)
    a.update(confianza=99, rescatados=["faro"])
    assert not A.opciones(p)
    a["confianza"] = 100
    cerca = True
    menu = Menu(p.app, "Tienda", lambda: A.opciones(p, lambda: cerca))
    p.app.abrir(menu)
    fila = menu.opciones[0]
    assert fila.ayuda == p.armas_d[A.LANZA]["desc"]
    p.j.dinero = 0
    fila.accion()
    assert A.LANZA not in p.j.armas
    p.j.dinero = 40000
    a["confianza"] = 50
    fila.accion()
    a["confianza"], cerca = 100, False
    fila.accion()
    cerca = True
    p.app.cerrar(menu)
    fila.accion()
    assert p.j.dinero == 40000 and A.LANZA not in p.j.armas


def test_compra_y_repuesto_sin_trucos_inventario_y_guardado(robot):
    p = _partida(robot, trucos=False)
    _alianza(p)
    p.j.dinero = 100000
    alianza_alienigena.menu(p)
    menu = p.app.pila[-1]
    for ident in (A.LANZA, A.REPETIDOR):
        antes, a = p.j.dinero, p.armas_d[ident]
        k, = [i for i, o in enumerate(menu.opciones) if a["nombre"] in o.texto]
        fila = menu.opciones[k]
        assert a["nombre"] in fila.texto and str(a["precio"]) in fila.texto
        fila.accion()
        fila.accion()  # Una fila antigua no compra munición por accidente.
        assert p.j.arma == ident and p.j.dinero == antes - a["precio"]
        assert p.j.armas[ident]["cargador"] == a["cargador"]
        assert p.j.armas[ident]["reserva"] == a["balas"]
        assert str(a["precio_balas"]) in menu.opciones[k].texto
        menu.opciones[k].accion()
        assert p.j.dinero == antes - a["precio"] - a["precio_balas"]
        assert p.j.armas[ident]["reserva"] == 2 * a["balas"]
    p.app.cerrar(menu)
    menus_juego.menu_armas(p)
    next(o for o in p.app.pila[-1].opciones if o.texto == "A distancia").accion()
    next(f for f in p.app.pila[-1].opciones if p.armas_d[A.LANZA]["nombre"] in f.texto).accion()
    assert p.j.arma == A.LANZA and not p.trucos_marcada()
    antes = copy.deepcopy(p.j.armas)
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    q = p.app.partida
    assert q.j.arma == A.LANZA and q.j.armas == antes
    assert len(A.opciones(q)) == 2
    for ident in (A.LANZA, A.REPETIDOR):
        assert q.orden_armas.count(ident) == 1 and ident in q.armas_d


def test_ambas_con_mejoras_conservan_el_catalogo_y_los_mods(robot):
    p = _partida(robot)
    assert not any(a["id"] in (A.LANZA, A.REPETIDOR) for a in p.datos["armas"])
    assert not A.opciones(p)
    p.truco_hacer("todas_las_armas")
    assert not p.j.armas[A.LANZA].get("silenciador") and p.j.armas[A.REPETIDOR]["silenciador"]
    for ident in (A.LANZA, A.REPETIDOR):
        m = p.j.armas[ident]
        assert m["ampliado"] and m["cargador"] == p.capacidad(ident) == int(1.5 * p.armas_d[ident]["cargador"])
        assert m["reserva"] > 0 and equipo_especial.especial(p, ident) is None
    _alianza(p)
    mod = dict(p.armas_d["pistola"], id=A.REPETIDOR)
    p.armas_d[A.REPETIDOR] = mod
    equipo_especial.registrar(p)
    assert p.armas_d[A.REPETIDOR] is mod and p.orden_armas.count(A.REPETIDOR) == 1
    assert len(A.opciones(p)) == 1


@pytest.mark.parametrize("ident", (A.LANZA, A.REPETIDOR))
def test_disparo_normal_cadencia_ruido_alcance_recarga_y_trucos(robot, monkeypatch, ident):
    p = _partida(robot, punteria="completa")
    p.dar_arma(ident, 20)
    a, m = p.arma(), p.j.armas[ident]
    assert bool(a.get("automatica")) == (ident == A.REPETIDOR)
    q = p.objetivo = _enemigo(p, p.j.x + 50, p.j.y, salud=300)
    ruidos = []
    monkeypatch.setattr(p, "_ruido_disparo", lambda *args, **kwargs: ruidos.append(1))
    monkeypatch.setattr(combate.random, "random", lambda: 0.)
    p.atacar()
    assert (q.salud < 300) == (ident == A.LANZA)
    assert bool(ruidos) == (ident == A.REPETIDOR)
    assert p.j.t_ataque == a["cadencia"]
    p.atacar()
    assert m["cargador"] == a["cargador"] - 1
    p.recargar()
    assert m["cargador"] == a["cargador"] and m["reserva"] == 19
    _poner(p, "municion_infinita")
    q.x, p.j.t_ataque = p.j.x + 3, 0
    salud = q.salud
    p.atacar()
    assert q.salud < salud and m["cargador"] == a["cargador"]


def test_pacifismo_y_conexion_anulan_la_compra_y_el_disparo(robot, monkeypatch):
    p = _partida(robot)
    _alianza(p)
    p.dar_arma(A.REPETIDOR, 10)
    p.j.dinero = 60000
    menu = Menu(p.app, "Tienda", lambda: A.opciones(p))
    p.app.abrir(menu)
    fila = menu.opciones[0]
    antes = copy.deepcopy(p.j.armas)
    p.cfg["pacifismo"] = True
    assert not A.opciones(p)
    fila.accion()
    p.atacar()
    assert p.j.dinero == 60000 and p.j.armas == antes
    p.cfg["pacifismo"] = False
    monkeypatch.setattr(p.app, "enlace", object())
    assert not A.opciones(p)
    fila.accion()
    p.atacar()
    assert p.j.dinero == 60000 and p.j.armas == antes
    p.armas_d.pop(A.LANZA)
    A.registrar(p)
    assert A.LANZA not in p.armas_d
