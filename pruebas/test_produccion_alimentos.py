"""Producción, almacén, materia prima y venta en las plantas de cada localidad."""
import pytest

from juego import produccion_alimentos as F, redes_urbanas as R
from juego.entidades import Jugador
from pruebas.ayudas import partida, elegir


def _ir(p, ident):
    d = next(d for d in F.catalogo(p) if d["id"] == ident)
    p.j.x, p.j.y = R.punto(p, ident)
    assert p.mundo.transitable(p.j.x, p.j.y)
    return d


def _abastecer(p, d):
    p.j.encima = [p._lote_de(p.producto(k), 1) for k in d["ingredientes"]]


def test_comprar_cerca_producir_con_luz_y_agua_y_recoger_chocolate(robot):
    p = partida(robot, dinero=50000)
    d = _ir(p, "f_chocolate")
    p.j.x += 90
    assert not F.comprar(p, d)
    p.j.x -= 90
    F.opcion(p).accion()
    elegir(robot, "Fábrica de chocolate")
    elegir(robot, "Comprar por")
    assert p.j.dinero == 50000 - d["precio"] and not F.comprar(p, d)
    _abastecer(p, d)
    for corte in ("linea", "presa"):
        R.averias(p).append(corte)
        elegir(robot, "Producir una tanda")
        assert p._total(p.encima()) == 3 and not F._propias(p)[d["id"]]["lotes"]
        R.averias(p).remove(corte)
    elegir(robot, "Producir una tanda")
    assert not p.encima() and F._propias(p)[d["id"]]["tandas"] == 1
    elegir(robot, "Recoger")
    assert p.encima()[0]["id"] == "chocolatina" and p.encima()[0]["n"] == 12
    assert not F._propias(p)[d["id"]]["lotes"]
    otro = Jugador()
    otro.de_dict(p.j.a_dict())
    assert otro.redes.datos == p.j.redes.datos


def test_matadero_y_procesado_respetan_las_existencias_de_granja(robot):
    p = partida(robot, dinero=50000, ganaderia=True)
    p.j.mundo_vida.granja = True
    g = p.sis.ganaderia
    g.comprar_animal("vaca")
    d = _ir(p, "f_matadero")
    assert F.comprar(p, d)
    assert F.sacrificar(p, d, "vaca") and g.adultos("vaca") == 0
    kg = g.carne_kg("vaca")
    assert kg >= 1
    F.sacrificar(p, d, "vaca")
    assert g.carne_kg("vaca") == kg
    d = _ir(p, "f_carne")
    assert F.comprar(p, d) and F.producir(p, d, granja=True)
    assert g.carne_kg("vaca") == pytest.approx(kg - 1)
    lote = F._propias(p)[d["id"]]["lotes"][0]
    assert lote["id"] == "carne_picada"
    dinero = p.j.dinero
    assert F.retirar(p, d, lote, True) and p.j.dinero == dinero + 15
    assert not F.retirar(p, d, lote, True) and p.j.dinero == dinero + 15
    d = _ir(p, "f_leche")
    g.st().productos["vaca"] = 5
    assert F.comprar(p, d) and F.producir(p, d, granja=True)
    assert g.existencias("leche") == 1


def test_no_se_transforman_lotes_alterados_caducados_o_incompletos(robot):
    p = partida(robot, dinero=50000)
    for ident in ("f_leche", "f_pan", "f_zumos"):
        d = _ir(p, ident)
        assert F.comprar(p, d)
        f = F._propias(p)[ident]
        _abastecer(p, d)
        p.j.encima[0]["comida_alterada"] = {"id": "x"}
        F.producir(p, d)
        assert not f["tandas"] and len(p.j.encima) == len(d["ingredientes"])
        p.j.encima.pop(0)
        F.producir(p, d)
        assert not f["tandas"]
        _abastecer(p, d)
        F.producir(p, d)
        assert f["tandas"] == 1 and f["lotes"][0]["id"] == d["producto"]
        lote = f["lotes"][0]
        lote["cad"] = -1
        dinero = p.j.dinero
        F.retirar(p, d, lote, True)
        assert not f["lotes"] and p.j.dinero == dinero


def test_limite_al_retirar_parte_de_una_tanda(robot):
    p = partida(robot, dinero=50000)
    d = _ir(p, "f_chocolate")
    assert F.comprar(p, d)
    lotes = F._propias(p)[d["id"]]["lotes"]
    lotes.append(p._lote_de(p.producto(d["producto"]), 5 * d["unidades"]))
    p.j.encima = [p._lote_de(p.producto("pan"), p.encima_capacidad() - 1)]
    F.retirar(p, d, lotes[0], False)
    assert p._total(lotes) == 59
    _abastecer(p, d)
    F.producir(p, d)
    assert p._total(lotes) == 59 and p._total(p.encima()) == 3
