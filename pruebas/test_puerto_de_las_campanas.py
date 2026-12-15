"""Puerto de las Campanas. Rutas reales de ida y vuelta, vida en la calle y aislamiento del servidor."""
import json
import math
from pathlib import Path

import pygame
import pytest

import ayudas
from juego import enlinea, i18n, menus_juego, mundo

PUERTO = "puerto_campanas"
RAIZ = Path(__file__).resolve().parents[1]
MOD = "puerto_de_las_campanas.json"


def test_plano_servicios_y_puertas_solo_sin_conexion(robot, monkeypatch):
    p = robot.nueva_partida()
    m = p.mapas[PUERTO]
    assert m.tipo == "pueblo" and not m.epoca
    assert len(m.barrios) == 4 and m.trafico > 0 and m.peatones > 0
    for i in range(m.NX - 1):
        for j in range(m.NY - 1):
            barrios = [b for b in m.barrios if b["i"][0] <= i <= b["i"][1] and b["j"][0] <= j <= b["j"][1]]
            assert len(barrios) == 1
            assert barrios[0]["vehiculos"] and all(v in p.modelos for v in barrios[0]["vehiculos"])
    locales = [l for l in m.lugares.values() if l.id.startswith("pdc_")]
    assert len(locales) == 24
    assert {"hospital", "hotel", "casa", "empleo", "negocio", "tienda", "pesca", "comida", "taxi"} <= {l.tipo for l in locales}
    for l in locales:
        assert l.desc and m.transitable(l.x, l.y), l.id
        assert all(o is l or math.hypot(l.x - o.x, l.y - o.y) >= 9 for o in locales), l.id
    assert m.tren_largo > 0 and m.lugares["pdc_aerodromo"].get("aerodromo")
    assert p.saltos_por_tierra("puerto_bravo", PUERTO) == p.saltos_por_tierra(PUERTO, "puerto_bravo") == 1
    for origen, entrada in (("pb_salida_campanas", "pdc_salida"), ("mar_campanas", "pdc_muelle")):
        a, b = p.lugares[origen], p.lugares[entrada]
        assert (a.get("a_mapa"), a.get("a_lugar")) == (PUERTO, b.id)
        assert (b.get("a_mapa"), b.get("a_lugar")) == (a.mapa, a.id)
        assert p.mapas[a.mapa].transitable(a.x, a.y)
    fuera = mundo.solo_sin_conexion(p.datos, "lugares")
    assert ({"pb_salida_campanas", "mar_campanas"} | {l.id for l in locales}) <= fuera
    assert PUERTO in mundo.solo_sin_conexion(p.datos, "mapas") and p.mapa_jugable(PUERTO)
    monkeypatch.setattr(p, "en_servidor", True)
    assert not p.mapa_jugable(PUERTO)
    assert p.mapa_jugable("puerto_bravo")


def test_no_cambia_la_huella_ni_se_publican_los_enlaces():
    servidor = enlinea.mundo_servidor()
    assert servidor["huella"] == "1d0b33876ae40ff3"
    assert PUERTO not in servidor["mapas"]
    for mapa, ident in (("puerto_bravo", "pb_salida_campanas"), ("mar", "mar_campanas")):
        assert all(l["id"] != ident for l in servidor["mapas"][mapa]["lugares"])


@pytest.mark.parametrize("origen,opcion,destino", [
    ("pb_salida_campanas", "Ir a ", "pdc_salida"),
    ("estacion_pb", "Autobús a ", "pdc_estacion"),
    ("puerto_bravo_tren", "Tren a ", "pdc_tren"),
    ("puerto_bravo_aeropuerto", "Avioneta de línea a ", "pdc_aerodromo"),
])
def test_ida_y_vuelta_desde_las_dos_terminales(robot, origen, opcion, destino, azar_fijo):
    ayudas.camino_corto(robot.app)
    p = ayudas.partida(robot, dinero=1000, cruces=False)
    for salida, llegada in ((origen, destino), (destino, origen)):
        a, b = p.lugares[salida], p.lugares[llegada]
        assert p.mundo.id == a.mapa
        p.j.x, p.j.y = a.x, a.y
        menus_juego.lugar(p, a)
        ayudas.elegir(robot, opcion + p.mapas[b.mapa].nombre)
        assert robot.app.pila[-1] is p and p.mundo.id == b.mapa, robot.dicho()
        assert math.hypot(p.j.x - b.x, p.j.y - b.y) < 3
    if origen != "pb_salida_campanas":
        assert p.j.dinero < 1000


def test_entrar_por_mar_y_encontrar_peatones_y_trafico(robot, azar_fijo):
    ayudas.camino_corto(robot.app)
    p = ayudas.partida(robot, dinero=1000, vacia=False)
    salida = p.lugares["pdc_salida"]
    p.cambiar_mapa(PUERTO, salida.x, salida.y)
    muelle = p.lugares["pdc_muelle"]
    p.j.x, p.j.y = muelle.x, muelle.y
    robot.tecla(pygame.K_RETURN)
    ayudas.elegir(robot, "Alquilar una lancha")
    assert p.mundo.id == "mar" and p.j.veh.modelo.get("barco")
    boya = p.lugares["mar_campanas"]
    v = p.j.veh
    assert v.dist(boya.x, boya.y) < 26
    v.x, v.y, v.vel = boya.x, boya.y - 8, 0
    menus_juego.lugar(p, boya)
    ayudas.elegir(robot, "Atracar y desembarcar en Puerto de las Campanas")
    assert p.mundo.id == PUERTO and p.j.veh is None and robot.app.pila[-1] is p
    assert math.hypot(p.j.x - muelle.x, p.j.y - muelle.y) < 3
    plaza = p.lugares["pdc_plaza"]
    p.j.x, p.j.y = plaza.x, plaza.y
    for _ in range(80):
        p._poblar()
        if any(n.tipo == "civil" for n in p.personas) and any(c.ia == "trafico" for c in p.vehiculos):
            break
    assert any(n.tipo == "civil" and not n.muerto for n in p.personas)
    assert any(c.ia == "trafico" and c.ocupado and c.vel > 0 for c in p.vehiculos)


def test_ingles_conserva_los_identificadores_y_traduce_las_indicaciones(monkeypatch):
    datos = json.loads((RAIZ / "data" / "mods" / MOD).read_text(encoding="utf-8"))
    catalogo = json.loads((RAIZ / "data" / "idiomas" / "en" / "mods" / MOD).read_text(encoding="utf-8"))["textos"]
    mapa = datos["mapas"][0]
    for fila in [datos["info"], mapa, *mapa["barrios"], *mapa["lugares"], *datos["lugares"]]:
        for clave in ("nombre", "descripcion", "desc"):
            if clave in fila:
                assert catalogo[fila[clave]].strip()
    monkeypatch.setenv("PUERTOBRAVO_IDIOMA", "en")
    monkeypatch.setattr(i18n, "_estado", dict(i18n._estado))
    assert i18n.cargar() == "en"
    i18n.traducir_datos(datos)
    lugares = {l["id"]: l for l in mapa["lugares"]}
    assert lugares["pdc_muelle"]["nombre"] == "Las Boyas Pier"
    assert "north entrance" in lugares["pdc_estacion"]["desc"]
    assert datos["lugares"][0]["a_mapa"] == PUERTO
    assert datos["lugares"][0]["nombre"].startswith("East exit, coast road")
