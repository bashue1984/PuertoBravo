"""Issue 178: un lugar de compra sin precio, o un negocio sin lo que da al día, no se vende nunca por cero. Su menú dice que
no está en venta y por qué; la hipoteca, los plazos, el mercado y el servidor no lo venden; al cargar un mod así, se avisa
con la localidad y el lugar; y el juego de serie y sus mods no dan ningún aviso."""
import copy
import json
import os
import time

import pytest

from ayudas import partida
from juego import mundo as M
from juego import venta_lugares as V
from juego import menus_honrado, menus_lugar, mercado_precios


# ---------------------------------------------------------------------------- la regla
def test_la_tabla_esta_en_los_datos_y_cubre_los_tipos_que_se_compran():
    d = M.cargar_datos(con_mods=False, traducir=False)
    tipos = {x["id"] for x in d["venta_lugares"]}
    assert {"casa", "negocio", "taller_armas", "exportacion", "contrabando"} <= tipos
    assert V.REGLAS["negocio"]["ingresos"] and not V.REGLAS["taller_armas"]["ingresos"] and V.REGLAS["casa"]["cero_no_se_vende"]


@pytest.mark.parametrize("lugar, vende", [
    ({"id": "a", "tipo": "negocio"}, False),
    ({"id": "a", "tipo": "negocio", "precio": 5000}, False),                       # sin lo que da al día
    ({"id": "a", "tipo": "negocio", "precio": 5000, "ingresos": 0}, False),
    ({"id": "a", "tipo": "negocio", "precio": 0, "ingresos": 100}, False),
    ({"id": "a", "tipo": "negocio", "precio": -10, "ingresos": 100}, False),
    ({"id": "a", "tipo": "negocio", "precio": "mucho", "ingresos": 100}, False),
    ({"id": "a", "tipo": "negocio", "precio": "NaN", "ingresos": 100}, False),
    ({"id": "a", "tipo": "negocio", "precio": 500, "ingresos": "inf"}, False),
    ({"id": "a", "tipo": "negocio", "precio": 0.5, "ingresos": 100}, False),
    ({"id": "a", "tipo": "negocio", "precio": 5000, "ingresos": 100}, True),
    ({"id": "a", "tipo": "taller_armas"}, False),
    ({"id": "a", "tipo": "taller_armas", "precio": 25000}, True),
    ({"id": "a", "tipo": "exportacion", "precio": 0}, False),
    ({"id": "a", "tipo": "contrabando", "precio": 30000}, True),
    ({"id": "a", "tipo": "casa"}, False),
    ({"id": "a", "tipo": "casa", "precio": 0}, False),
    ({"id": "a", "tipo": "casa", "precio": 6000}, True),
])
def test_que_se_vende(lugar, vende):
    assert V.se_vende(lugar) is vende
    assert bool(V.motivo(lugar)) is not vende
    assert (V.precio_valido(lugar) > 0) is vende                                   # nunca un precio cero de algo que se vende


def test_de_que_se_avisa():
    malos = V.problemas([{"id": "sin", "tipo": "negocio"}, {"id": "abuela", "tipo": "casa", "precio": 0},
                         {"id": "casa_sin", "tipo": "casa"}, {"id": "taller", "tipo": "taller_armas"},
                         {"id": "bien", "tipo": "negocio", "precio": 1, "ingresos": 1}, {"id": "tren", "tipo": "estacion"}], V.REGLAS)
    assert [m[0] for m in malos] == ["sin", "casa_sin", "taller"]                  # una casa con cero a propósito no se vende, sin aviso


def test_las_estaciones_guardan_su_billete():
    assert V.precio_valido({"id": "e", "tipo": "estacion", "precio": 30}) == 30


# ---------------------------------------------------------------------------- al cargar
def _mod(lugares):
    return {"info": {"nombre": "Prueba issue 178"}, "lugares": lugares}


def _lugar(ident, tipo, **mas):
    return dict({"id": ident, "nombre": "Sitio " + ident, "tipo": tipo, "bloque": [2, 1], "lado": "N", "pos": 20, "desc": "Un sitio de prueba."}, **mas)


@pytest.fixture
def con_mod(tmp_path, monkeypatch, datos_de_serie):
    from juego import rutas
    monkeypatch.setattr(rutas, "MODS", str(tmp_path))

    def poner(contenido):
        with open(tmp_path / "zz_prueba_178.json", "w", encoding="utf-8") as f:
            json.dump(contenido, f, ensure_ascii=False)
        return M.cargar_datos(traducir=False)
    return poner


def test_un_mod_con_un_negocio_y_un_taller_sin_precio_avisa_y_no_los_vende(con_mod):
    d = con_mod(_mod([_lugar("zz_central", "negocio"), _lugar("zz_taller", "taller_armas"),
                      _lugar("zz_bueno", "negocio", precio=9000, ingresos=200),
                      _lugar("zz_sin_caja", "negocio", pos=40, precio=7000)]))
    avisos = [e for e in d["errores_mods"] if "zz_" in e]
    assert len(avisos) == 3, d["errores_mods"]
    assert any("puerto_bravo" in e and "zz_central" in e and "da al día" in e for e in avisos)
    assert any("puerto_bravo" in e and "zz_taller" in e and "precio" in e for e in avisos)
    assert not any("zz_bueno" in e for e in avisos)
    # el mercado no los pone en venta, y al servidor llegan con precio cero
    cat = {a["cosa"] for a in mercado_precios.catalogo(M.crear_mapas(d), [], [])}
    assert "zz_bueno" in cat and "zz_central" not in cat and "zz_sin_caja" not in cat
    from juego import enlinea
    lugares = {l["id"]: l for l in enlinea.mundo_servidor()["mapas"]["puerto_bravo"]["lugares"]}
    assert lugares["zz_central"]["precio"] == 0 and lugares["zz_taller"]["precio"] == 0 and lugares["zz_sin_caja"]["precio"] == 0 and lugares["zz_bueno"]["precio"] == 9000


def test_muchos_lugares_sin_precio_dan_un_solo_aviso(con_mod):
    d = con_mod(_mod([_lugar("zz_n%d" % k, "negocio", pos=5 + k * 6) for k in range(9)]))
    avisos = [e for e in d["errores_mods"] if "zz_n" in e]
    assert len(avisos) == 1 and "9 lugares" in avisos[0] and "puerto_bravo" in avisos[0] and "zz_n0" in avisos[0] and "4 más" in avisos[0]


def test_el_juego_de_serie_y_sus_mods_no_dan_avisos():
    d = M.cargar_datos(traducir=False)                                             # con los mods de serie de data/mods
    assert not [e for e in d["errores_mods"] if "lugares de compra" in e or "No se vende" in e], d["errores_mods"]
    assert not V.problemas([l for m in d["mapas"] for l in m.get("lugares", [])], V.reglas_de(d["venta_lugares"]))
    raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    marisma = json.load(open(os.path.join(raiz, "componentes_extra", "mod_marisma_negra", "marisma_negra.json"), encoding="utf-8"))
    lugares = list(marisma.get("lugares", [])) + [l for m in marisma.get("mapas", []) for l in m.get("lugares", [])]
    assert not V.problemas(lugares, V.REGLAS)


def test_el_editor_avisa_con_la_localidad_y_el_lugar():
    from editor import modelo
    cat = modelo.Catalogo()
    mod = modelo.Mod()
    mod.secciones["lugares"] = [modelo.desempaquetar("lugar", dict(_lugar("zz_central", "negocio"), mapa="puerto_bravo")),
                                modelo.desempaquetar("lugar", dict(_lugar("zz_bueno", "negocio", precio=9000, ingresos=200), mapa="puerto_bravo"))]
    _errores, avisos = modelo.comprobar(mod, cat)
    propios = [a for a in avisos if "No se venderá" in a]
    assert len(propios) == 1 and "zz_central" in propios[0] and "puerto_bravo" in propios[0]


# ---------------------------------------------------------------------------- jugando
def _sitio(p, ident, tipo, **mas):
    """Un lugar nuevo en la puerta de la Taberna El Ancla Oxidada, como lo traería un mod."""
    base = p.lugares["bar_puerto"]
    d = dict(base.d, id=ident, nombre="Sitio " + ident, tipo=tipo, desc="Un sitio de prueba.")
    for k in ("precio", "ingresos", "discoteca"):
        d.pop(k, None)
    d.update(mas)
    l = M.Lugar(d, p.mundo)
    p.lugares[l.id] = l
    p.j.x, p.j.y = l.x, l.y
    return l


def _textos(p):
    m = p.app.pila[-1]
    return [o.texto if isinstance(o.texto, str) else o.texto() for o in m.opciones]


def test_un_negocio_sin_precio_no_se_compra(robot):
    p = partida(robot, dinero=100000)
    l = _sitio(p, "zz_central", "negocio")
    menus_lugar.lugar(p, l)
    textos = " | ".join(_textos(p))
    assert "Este negocio no está en venta" in textos and "Comprar" not in textos
    assert menus_honrado.opcion_hipoteca(p, l, lambda: None) == []
    assert p.truco_opciones_negocio(l, menus_lugar.Opcion, lambda: None) == []
    assert l.id not in p.j.propiedades and p.j.dinero == 100000


def test_un_taller_de_armas_sin_precio_no_es_gratis(robot):
    p = partida(robot, dinero=100000)
    l = _sitio(p, "zz_taller", "taller_armas")
    menus_lugar.lugar(p, l)
    textos = " | ".join(_textos(p))
    assert "no está en venta" in textos and "Comprar el taller" not in textos
    ok, texto = p.imp_comprar(l)
    assert not ok and "no está en venta" in texto
    assert not p.imp_tuyo(l) and p.j.dinero == 100000


def test_lo_que_tiene_precio_se_sigue_comprando(robot):
    from ayudas import elegir
    p = partida(robot, dinero=100000)
    l = _sitio(p, "zz_bueno", "negocio", precio=9000, ingresos=200)
    menus_lugar.lugar(p, l)
    elegir(robot, "Comprar el negocio por 9000 euros")
    assert l.id in p.j.propiedades and p.j.dinero == 100000 - 9000
    t = _sitio(p, "zz_taller_bueno", "taller_armas", precio=25000)
    ok, _texto = p.imp_comprar(t)
    assert ok and p.imp_tuyo(t) and p.j.dinero == 100000 - 9000 - 25000


def test_una_casa_sin_precio_no_esta_en_venta(robot):
    p = partida(robot, dinero=100000)
    l = _sitio(p, "zz_casa", "casa", garaje=1)
    menus_lugar.lugar(p, l)
    textos = " | ".join(_textos(p))
    assert "Esta vivienda no está en venta" in textos and "Comprar" not in textos


def test_las_casas_familiares_no_se_venden_en_el_mercado_general(robot):
    p = partida(robot, dinero=100000)
    for lid in ("casa_padres", "casa_tutora_familia"):
        l = p.lugares[lid]
        assert l.get("precio") == 0 and not V.se_vende(l)
        assert not V.problemas([l.d], V.REGLAS)
        assert not menus_honrado.opcion_hipoteca(p, l, lambda: None)


def test_hipoteca_caducada_no_concede_un_negocio_sin_ingresos(robot, monkeypatch):
    p = partida(robot, dinero=100000)
    l = _sitio(p, "zz_cambio", "negocio", precio=9000, ingresos=200)
    monkeypatch.setattr(p, "hon_credito_motivo", lambda tipo: "")
    opcion, = menus_honrado.opcion_hipoteca(p, l, lambda: pytest.fail("No se puede vender sin ingresos"))
    antes = p.j.dinero, p.j.banco, list(p.j.creditos)
    l.d.pop("ingresos")
    opcion.accion()
    assert (p.j.dinero, p.j.banco, p.j.creditos) == antes and l.id not in p.j.propiedades


# ---------------------------------------------------------------------------- en un servidor
def test_el_servidor_solo_vende_lo_que_le_llega_con_precio(tmp_path):
    """El servidor solo vende casas y negocios con precio; lo que no está en venta le llega con precio cero (arriba)."""
    from test_servidor import Banco, Cli, mundo
    m = copy.deepcopy(mundo())
    pb = m["mapas"]["puerto_bravo"]
    pb["lugares"] = list(pb["lugares"]) + [dict(next(l for l in pb["lugares"] if l["id"] == "bar_puerto"), id="zz_central", precio=0, ingresos=0)]
    banco = Banco(tmp_path)
    try:
        banco.hacer(lambda: banco.srv._poner_mundo(m, guardar=False))
        casa = next(l for l in pb["lugares"] if l["tipo"] == "casa" and l["precio"] > 0)
        a = Cli(banco, "Ana")
        a.estado(di=50000)
        time.sleep(0.2)
        for ident in ("casa_abuela", "hospital", "zz_central"):                    # la casa del principio, un sitio que no es de compra y uno sin precio
            a.enviar({"t": "prop_comprar", "lugar": ident})
        a.enviar({"t": "prop_comprar", "lugar": casa["id"]})
        a.leer("prop", filtro=lambda x: x.get("lugar") == casa["id"])
        props = banco.hacer(lambda: {i: banco.srv.alm.propiedad(i) for i in ("casa_abuela", "hospital", "zz_central", casa["id"])})
        assert [i for i, f in props.items() if f is not None] == [casa["id"]]
    finally:
        banco.parar()
