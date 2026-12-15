"""Lugares y referencias nativas de los oficios del barrio."""
import copy
import hashlib
import json
import math
from pathlib import Path

import pygame
import pytest

from editor import modelo
from juego import enlinea, mundo, rutas
from pruebas.ayudas import partida

TRAPERO = "trapero_hierro"
# Huella de ciudad.json en v1.8.7 (2550d60e), sin los locales ni los dos cambios de la comunidad.
CIUDAD_CONSERVADA = "c6394caa1d1c0cf75a5d25ab1222395031fd28068e919523a2b2230ec5e328f5"
LOCALES_COMUNIDAD = {
    "lyons_entrada", "freiduria_historica", "confiteria_historica", TRAPERO,
    "casa_padres", "casa_tutora_familia", "pat_vauxhall", "pat_automat",
    "pat_dreamland", "pat_fornos", "pat_montjuic", "centro_ocio_bahia",
}
SECCIONES = (("trapero.json", "traperos"), ("reparto_leche.json", "reparto_leche"))


def _numero(texto):
    valor = float(texto)
    return int(valor) if valor.is_integer() else valor


def _dato(nombre):
    return json.loads((Path(rutas.DATOS) / nombre).read_text(encoding="utf-8"),
                      parse_float=_numero)


def _sin_extra(valor):
    if isinstance(valor, dict):
        assert "_extra" not in valor, valor
        for contenido in valor.values():
            _sin_extra(contenido)
    elif isinstance(valor, list):
        for contenido in valor:
            _sin_extra(contenido)


@pytest.fixture
def catalogo(datos_de_serie):
    return modelo.Catalogo()


def test_ciudad_conserva_los_datos_oficiales_con_los_locales_comunitarios():
    ciudad = _dato("ciudad.json")
    añadidos = [l for l in ciudad["lugares"] if l["id"] in LOCALES_COMUNIDAD]
    assert len(añadidos) == len(LOCALES_COMUNIDAD)
    assert {l["id"] for l in añadidos} == LOCALES_COMUNIDAD
    assert all(l.get("sin_conexion") is True for l in añadidos)
    viviendas = [l for l in añadidos if l["id"] in {"casa_padres", "casa_tutora_familia"}]
    assert len(viviendas) == 2 and all(l["tipo"] == "casa" for l in viviendas)
    ciudad["lugares"] = [l for l in ciudad["lugares"] if l["id"] not in LOCALES_COMUNIDAD]
    assert len(ciudad["lugares"]) == 148
    assert sum(l["id"] == "pb_funeraria" for l in ciudad["lugares"]) == 1
    parque = next(l for l in ciudad["lugares"] if l["id"] == "parque")
    assert parque["desc"] == ("El estanque de los patos, en mitad del Parque de la Alameda. "
                              "Bancos a la sombra y una zona de juegos infantiles para las salidas acompañadas.")
    parque["desc"] = "El estanque de los patos, en mitad del Parque de la Alameda. Bancos de madera y sombra de álamos."
    centro = next(l for l in ciudad["lugares"] if l["id"] == "centro_civico")
    assert centro.pop("carta") == "cafeteria"
    contenido = json.dumps(ciudad, ensure_ascii=False, sort_keys=True,
                           separators=(",", ":")).encode("utf-8")
    assert hashlib.sha256(contenido).hexdigest() == CIUDAD_CONSERVADA


@pytest.mark.parametrize("ident", sorted(LOCALES_COMUNIDAD))
def test_todo_local_comunitario_queda_fuera_del_catalogo_compartido(datos_de_serie, ident):
    datos = mundo.cargar_datos(con_mods=False, traducir=False)
    assert ident in mundo.solo_sin_conexion(datos, "lugares")
    compartido = enlinea.mundo_servidor()
    assert compartido["huella"] == "1d0b33876ae40ff3"
    assert ident not in {l["id"] for m in compartido["mapas"].values() for l in m["lugares"]}


def test_trapero_tiene_fachada_transitable_sonido_y_llegada_real(robot):
    p = partida(robot, vida_realista=False, permitir_trucos=False, horarios="apagado",
                sin_policia=True, movimiento="giro")
    l = p.lugares[TRAPERO]
    assert l.mapa == "puerto_bravo" == p.mundo.id
    assert l.tipo == "trapero" and l.get("edificio_id") == TRAPERO
    assert (l.get("bloque"), l.get("lado"), l.get("pos")) == ([2, 6], "E", 36)
    assert l.get("horario_tipo") == "tienda" and l.get("sin_conexion") is True
    assert l.get("sonido") == "lugar_tienda" and l.get("sonido") in p.mez.sonidos
    assert p.mundo.transitable(l.x, l.y) and p.mundo.superficie(l.x, l.y) == "acera"
    assert all(otro is l or math.hypot(otro.x - l.x, otro.y - l.y) > 12
               for otro in p.mundo.lugares.values())
    p.j.x, p.j.y, p.j.rumbo = l.x, l.y - 6, 0
    assert p.mundo.transitable(*p.pos())
    antes = math.hypot(p.j.x - l.x, p.j.y - l.y)
    robot.frames(3, mantener=(pygame.K_UP,), dt=.05)
    assert math.hypot(p.j.x - l.x, p.j.y - l.y) < antes
    assert p.j.veh is None and p.mundo.transitable(*p.pos())
    assert p.lugar_cercano(7) is l


def test_catalogo_oficial_y_huella_excluyen_el_puesto_local(datos_de_serie):
    datos = mundo.cargar_datos(con_mods=False, traducir=False)
    oficial = json.loads((Path(rutas.base()) / "servidor/mundo.json").read_text(encoding="utf-8"))
    actual = enlinea.mundo_servidor()
    assert enlinea.mundo_canonico(actual) == enlinea.mundo_canonico(oficial)
    assert actual["huella"] == oficial["huella"]
    assert TRAPERO not in json.dumps(actual, ensure_ascii=False)
    assert TRAPERO in mundo.solo_sin_conexion(datos, "lugares")


@pytest.mark.parametrize("archivo,seccion", SECCIONES)
def test_secciones_reales_se_cargan_y_pasan_el_editor_sin_perder_campos(catalogo, archivo, seccion):
    esperado = _dato(archivo)[seccion]
    assert esperado and catalogo.base[seccion] == esperado
    mod = modelo.Mod.desde_crudo({seccion: esperado})
    assert seccion not in mod.extra
    assert mod.secciones[seccion]
    _sin_extra(mod.secciones[seccion])
    errores, _ = modelo.comprobar(mod, catalogo)
    assert not errores, errores
    assert mod.crudo()[seccion] == esperado


@pytest.mark.parametrize("seccion,camino", [
    ("traperos", ("lugar",)),
    ("traperos", ("valores", 0)),
    ("traperos", ("iniciales", 0, "objeto")),
    ("reparto_leche", ("deposito",)),
    ("reparto_leche", ("producto",)),
    ("reparto_leche", ("clientes", 0, "lugar")),
])
def test_editor_rechaza_referencias_inexistentes_en_datos_reales(catalogo, seccion, camino):
    fichas = copy.deepcopy(catalogo.base[seccion])
    assert fichas
    destino = fichas[0]
    for clave in camino[:-1]:
        destino = destino[clave]
    destino[camino[-1]] = "referencia_inexistente_oficios_barrio"
    mod = modelo.Mod.desde_crudo({seccion: fichas})
    errores, _ = modelo.comprobar(mod, catalogo)
    assert errores and any("referencia_inexistente_oficios_barrio" in e for e in errores), errores


def test_reparto_usa_el_mercado_y_cuatro_viviendas_nativas_sin_duplicarlas(catalogo):
    datos = catalogo.base
    mapas = mundo.crear_mapas(datos)
    ciudad = mapas["puerto_bravo"]
    reparto, = datos["reparto_leche"]
    assert reparto["deposito"] == "mercado_pb"
    deposito = ciudad.lugares[reparto["deposito"]]
    assert deposito.tipo == "tienda" and not deposito.get("sin_conexion")
    assert ciudad.transitable(deposito.x, deposito.y)
    hogares = [c["lugar"] for c in reparto["clientes"]]
    assert len(hogares) == len(set(hogares)) == 4
    assert deposito.id not in hogares and TRAPERO not in hogares
    for ident in hogares:
        l = ciudad.lugares[ident]
        assert l.mapa == deposito.mapa and l.tipo in ("casa", "casa_pareja")
        assert ciudad.transitable(l.x, l.y)
        assert sum(x["id"] == ident for x in datos["ciudad"]["lugares"]) == 1
    leche = next(p for p in datos["productos"] if p["id"] == reparto["producto"])
    assert leche["id"] == "leche" and leche["caduca"] > 0
    assert deposito.id in dict(catalogo.opciones("lugar"))
    assert leche["id"] in dict(catalogo.opciones("producto"))


def test_objetos_del_trapero_son_valores_portatiles_reales(catalogo):
    ficha, = catalogo.base["traperos"]
    assert ficha["lugar"] == TRAPERO
    opciones = dict(catalogo.opciones("objeto_valor"))
    assert ficha["valores"] and set(ficha["valores"]) <= set(opciones)
    assert all(x["objeto"] in ficha["valores"] and x["cantidad"] > 0 for x in ficha["iniciales"])
    assert ficha["venta_componentes"] > ficha["compra_componentes"] > 0
    assert sum(x["cantidad"] for x in ficha["iniciales"]) + ficha["componentes"] <= ficha["capacidad"]
