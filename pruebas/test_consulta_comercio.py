"""La búsqueda nativa comparte lectura, no precios, existencias ni decisiones."""
from contextlib import nullcontext
import copy

import pytest

from juego import cafeterias, comercio_catalogo as K, necesidades_npc as N
from pruebas.test_necesidades_npc import _base, _persona


def _plan(p, q):
    q.necesidades_npc = {}
    assert N._planear(p, q)
    dato = copy.deepcopy(q.necesidades_npc)
    dato.pop("solicitud_comercio", None)
    return dato


def test_busqueda_nativa_equivalente_con_una_sola_lectura_del_mundo(robot, monkeypatch):
    p = _base(robot)
    q = _persona(p, dinero=100)
    N._preparar(p, q)
    q.hambre, q.sed, q.sueno, q.suciedad = 90, 0, 0, 0
    lecturas, original = [], cafeterias.registros
    def contar(partida):
        lecturas.append(partida)
        return original(partida)
    monkeypatch.setattr(cafeterias, "registros", contar)
    with monkeypatch.context() as parche:
        parche.setattr(K, "consulta", lambda p: nullcontext())
        esperado = _plan(p, q)
    assert len(lecturas) >= len(p.mundo.lugares)
    lecturas.clear()
    dinero = q.dinero, copy.deepcopy(q.tr_bolsillo), p.j.dinero
    assert _plan(p, q) == esperado
    assert lecturas == [p]
    assert (q.dinero, q.tr_bolsillo, p.j.dinero) == dinero
    assert not hasattr(p, "_consulta_catalogo_comercio")


def test_fin_de_consulta_observa_ediciones_y_opcion_sin_cache_persistente(robot):
    p = _base(robot)
    p.datos = copy.deepcopy(p.datos)
    l = next(l for l in p.mundo.lugares.values() if cafeterias.plantilla(p, l))
    with K.consulta(p):
        primera = K.servicios(p, l)
        assert primera and primera[0]["anexo"]
        with K.consulta(p):
            assert K.servicios(p, l) == primera
    plantilla = cafeterias.plantilla(p, l)
    plantilla["productos"] = ["agua_botella"]
    assert K.servicios(p, l)[0]["productos"] == ["agua_botella"]
    l.d["sin_cafeteria"] = True
    assert K.servicios(p, l) == []
    l.d["sin_cafeteria"] = False
    p.cfg["instalaciones_ocio"] = False
    assert K.servicios(p, l) == []
    p.cfg["instalaciones_ocio"] = True
    assert K.servicios(p, l)[0]["productos"] == ["agua_botella"]
    assert not hasattr(p, "_consulta_catalogo_comercio")


def test_consulta_no_oculta_ids_duplicados_ni_ambiguidad_de_negocio(robot):
    p = _base(robot)
    p.datos = copy.deepcopy(p.datos)
    l = p.lug("tienda_paco")
    fila = dict(id="duplicado", lugar=l.id, negocio=l.id, productos=["agua_botella"])
    p.datos["comercios_historicos"] = [fila, dict(fila)]
    with K.consulta(p):
        assert K.servicios(p, l) == []
    p.datos["comercios_historicos"].pop()
    with K.consulta(p):
        assert K.servicios(p, l) == [fila]
        assert K.negocio(p, l) is l
    otra = next(x for x in p.mundo.lugares.values() if x.id != l.id)
    p.datos["comercios_historicos"].append(dict(fila, id="otro", negocio=otra.id))
    with K.consulta(p):
        assert K.negocio(p, l) is None
    assert not hasattr(p, "_consulta_catalogo_comercio")


def test_fallo_de_oferta_descarta_consulta_antes_de_otra_busqueda(robot, monkeypatch):
    p = _base(robot)
    q = _persona(p)
    N._preparar(p, q)
    q.hambre = 90
    def fallar(*args):
        raise RuntimeError("oferta interrumpida")
    with monkeypatch.context() as parche:
        parche.setattr(N, "_ofertas", fallar)
        with pytest.raises(RuntimeError, match="oferta interrumpida"):
            N._planear(p, q)
    assert not hasattr(p, "_consulta_catalogo_comercio")
    assert _plan(p, q)["fase"] == "camino"


def test_la_oferta_se_resuelve_una_vez_sin_cambiar_precios_ni_agotados(robot, monkeypatch):
    p = _base(robot)
    l = p.lug("tienda_paco")
    productos = [x for _, filas in p.surtido(l) for x in filas]
    assert len(productos) > 1

    def comprobar():
        return [(x["id"], p.agotado(l, x), p.precio_producto(l, x)) for x in productos]

    esperado = comprobar()
    dia = p.dia
    p.dia += 1
    siguiente = comprobar()
    p.dia = dia
    llamadas, original = [], p.surtido

    def contar(local, tipo=None):
        llamadas.append(local.id)
        return original(local, tipo)

    monkeypatch.setattr(p, "surtido", contar)
    with K.consulta(p):
        assert comprobar() == esperado
        assert comprobar() == esperado
        assert len(llamadas) <= 2
        p.dia += 1
        assert comprobar() == siguiente
    assert not hasattr(p, "_consulta_catalogo_comercio")
    assert comprobar() == siguiente


def test_productos_repetidos_conservan_el_primero_y_se_renuevan(robot):
    p = _base(robot)
    p.datos = copy.deepcopy(p.datos)
    primero = {"id": "pan", "nombre": "Uno"}
    segundo = {"id": "pan", "nombre": "Dos"}
    p.datos["productos"] = [primero, segundo]
    with K.consulta(p):
        assert p.producto("pan") is primero and p.producto("otro") is None
    p.datos["productos"].reverse()
    with K.consulta(p):
        assert p.producto("pan") is segundo
