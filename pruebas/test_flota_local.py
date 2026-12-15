"""Vehículos de serie, nombres opcionales y compras sin depender de otro juego."""
import random

import pygame
import pytest

from ayudas import elegir, partida, texto
from juego import air_services, enlinea, flota_local as F, menus_lugares as ML, vuelo


def _datos():
    d = {"vehiculos": [], "aeronaves": []}
    F.instalar(d)
    return d


def test_serie_variantes_y_huella_sin_conexion():
    d = _datos()
    F.instalar(d)
    assert len(d["vehiculos"]) == 12
    cantidades = {"tierra": 76, "agua": 21, "aire": 50, "fijo": 50}
    filas = [(f"{clase}_{i}", f"Prueba {clase} {i}", clase)
             for clase, n in cantidades.items() for i in range(n)]
    limite = dict(cantidades, fijo=0)
    assert F.instalar_variantes(d, filas) == limite
    assert not any(F.instalar_variantes(d, filas).values())
    assert not any(F.instalar_variantes(d, [("bad/slug", "A", "tierra"), ("a", "\n\r", "aire"),
                                          ("b", "B", "otra"), None, ("c",)]).values())
    assert len(d["vehiculos"]) == 159 and len(d["aeronaves"]) == 53
    assert set(d["solo_sin_conexion"]["vehiculos"]) == {m["id"] for m in d["vehiculos"]}
    assert enlinea.huella_datos(d) == enlinea.huella_datos({})
    modelos = F.Catalogo((m["id"], m) for m in d["vehiculos"])
    for m in d["vehiculos"][12:]:
        base = modelos[m["familia_local"]]
        assert "precio" not in m and base["precio"] > 0
        for campo in ("motor", "vel_max", "acel", "salud", "barco", "vuela", "trabajo"):
            assert m.get(campo) == base.get(campo)
        assert F.red(m) == F.red(base)
    limpio = F.Catalogo((m["id"], m) for m in _datos()["vehiculos"])
    for m in d["vehiculos"][12:]:
        assert m["id"] in limpio and limpio[m["id"]]["id"] == m["familia_local"]
        assert limpio.get(m["id"]) is limpio[m["id"]]
    assert "fl_mirlo__../" not in limpio and limpio.get("otro__prueba") is None


def test_no_pisa_los_modelos_de_un_mod():
    propio = {"id": "fl_mirlo", "nombre": "Modelo propio"}
    d = {"vehiculos": [propio]}
    F.instalar(d)
    assert d["vehiculos"][0] is propio and propio["id"] not in d["solo_sin_conexion"]["vehiculos"]
    assert not any(v["id"] == propio["id"] for v in d["aeronaves"])


@pytest.mark.parametrize("lugar,abrir,titulo,modelo", [
    ("concesionario", ML.concesionario, "Flota local de carretera", "fl_alba"),
    ("nautica_pb", ML.nautica, "Flota local de navegación", "fl_estela"),
    ("puerto_bravo_aeropuerto", ML.aeropuerto, "Flota local de aviación", "fl_nacar"),
])
def test_compra_desde_un_menu_real(robot, lugar, abrir, titulo, modelo):
    p = partida(robot, dinero=500000)
    l = p.lug(lugar)
    p.teletransportar(l.x, l.y)
    abrir(p, l)
    fondo = p.app.pila[-1]
    elegir(robot, titulo)
    robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1] is fondo and p.j.dinero == 500000
    elegir(robot, titulo)
    m = p.modelos[modelo]
    elegir(robot, m["nombre"])
    assert p.j.dinero == 500000 - m["precio"]
    if m.get("barco"):
        assert any(b["modelo"] == modelo and b["en"] == l.get("embarcadero") for b in p.j.barcos)
        return
    v, = [v for v in p.mis_vivos() if v.modelo["id"] == modelo]
    assert v.propio and not v.cerrado
    if m.get("vuela"):
        assert vuelo.aeronave(m)["pista"] and v.fase == "tierra" and v.alt == 0
    p._subir(v, False, callar=True)
    assert p.j.veh is v and p.es_mio(v)


def test_nombre_personal_se_compra_y_sin_archivo_se_recupera_la_familia(robot):
    p = partida(robot, dinero=500000)
    d = _datos()
    F.instalar_variantes(d, [("prueba_1", "Ronda privada", "tierra")])
    variante = d["vehiculos"][-1]
    p.modelos[variante["id"]] = variante
    base = p.modelos[variante["familia_local"]]
    l = p.lug("concesionario")
    p.teletransportar(l.x, l.y)
    ML.concesionario(p, l)
    elegir(robot, "Flota local de carretera")
    assert not any(texto(o) == "Ronda privada" for o in p.app.pila[-1].opciones)
    elegir(robot, "Nombres personales para " + base["nombre"])
    elegir(robot, "Ronda privada")
    assert p.j.dinero == 500000 - base["precio"]
    assert any(v.modelo["id"] == variante["id"] for v in p.mis_vivos())
    guardado = p.a_dict()
    robot.app.empezar_partida(guardado)
    robot.saltar_dialogos()
    q = robot.p
    assert any(v.modelo["id"] == base["id"] and q.es_mio(v) for v in q.vehiculos)


def test_trafico_terrestre_y_maritimo_sin_reemplazar_la_flota_anterior(robot, monkeypatch):
    p = partida(robot)
    l = p.lug("parada_taxi")
    p.teletransportar(l.x, l.y)
    original = random.choice

    def preferir_local(lista):
        for opcion in lista:
            if isinstance(opcion, str) and opcion in F.TIPOS:
                return opcion
        return original(lista)

    monkeypatch.setattr(random, "choice", preferir_local)
    for _ in range(40):
        p._poblar()
        if any(v.ia == "trafico" and v.modelo["id"] in F.TIPOS for v in p.vehiculos):
            break
    veh = next(v for v in p.vehiculos if v.ia == "trafico" and v.modelo["id"] in F.TIPOS)
    assert veh.ocupado and veh.vel > 0 and F.TIPOS[veh.modelo["id"]] == "tierra"
    antes = ["moto", "autobus", "camion", "taxi"]
    despues = F.trafico(p, antes, "tierra")
    assert despues[:4] == antes and len(despues) == 6
    mar = p.mapas["mar"]
    x, y = mar.punto_libre(mar.ancho / 2, mar.alto / 2)
    p.cambiar_mapa(mar.id, x, y)
    for _ in range(10):
        p._poblar()
        if any(v.ia == "barco" for v in p.vehiculos):
            break
    barco = next(v for v in p.vehiculos if v.ia == "barco")
    assert barco.ocupado and barco.destino and F.TIPOS[barco.modelo["id"]] == "agua"
    monkeypatch.setattr(p, "en_servidor", True)
    assert F.trafico(p, antes, "tierra") == antes


def test_mirlo_de_prensa_con_piloto_y_sin_cambiar_el_servicio_medico(robot):
    p = partida(robot)
    p.dia = 2
    x, y = p.pos()
    noticia = air_services._spawn(p, air_services.NEWS, x, y, airborne=True)["veh"]
    medicina = air_services._spawn(p, air_services.MEDICAL, x + 10, y)["veh"]
    assert noticia.modelo["id"] == "fl_mirlo" and noticia.ocupado and noticia.alt > 0
    assert not vuelo.aeronave(noticia.modelo)["pista"]
    assert medicina.modelo["id"] == air_services.MODELS[air_services.MEDICAL]
    assert air_services.network_model_id(p, noticia) == "helicoptero"
