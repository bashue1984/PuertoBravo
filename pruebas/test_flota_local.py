"""Vehículos de serie, nombres opcionales y compras sin depender de otro juego."""
import random

import pygame
import pytest

from ayudas import elegir, partida, texto
from juego import air_services, enlinea, flota_local as F, menus_lugares as ML, vuelo
from juego import partida as PA, vehiculos_calle
from pruebas.test_171_calle import _al_descubierto


def _datos():
    d = {"vehiculos": [], "aeronaves": []}
    F.instalar(d)
    return d


def test_serie_variantes_y_huella_sin_conexion():
    d = _datos()
    F.instalar(d)
    assert len(d["vehiculos"]) == 21
    assert {"fl_titanic", "fl_olympic", "fl_concorde", "fl_comet"} <= set(F.TIPOS)
    cantidades = {"tierra": 76, "agua": 21, "aire": 50, "fijo": 50}
    filas = [(f"{clase}_{i}", f"Prueba {clase} {i}", clase)
             for clase, n in cantidades.items() for i in range(n)]
    limite = dict(cantidades, fijo=0)
    assert F.instalar_variantes(d, filas) == limite
    assert not any(F.instalar_variantes(d, filas).values())
    assert not any(F.instalar_variantes(d, [("bad/slug", "A", "tierra"), ("a", "\n\r", "aire"),
                                          ("b", "B", "otra"), None, ("c",)]).values())
    assert len(d["vehiculos"]) == 21 and len(d["aeronaves"]) == 5
    fuera = set(d["solo_sin_conexion"]["vehiculos"])
    assert enlinea.huella_datos(d) == enlinea.huella_datos({})
    modelos = F.Catalogo(((m["id"], m) for m in d["vehiculos"]), nombres=d["nombres_flota_local"])
    limpio = F.Catalogo((m["id"], m) for m in _datos()["vehiculos"])
    for familia, medio in F.TIPOS.items():
        assert familia in fuera and len(modelos.etiquetas(familia)) == cantidades[medio]
        base = modelos[familia]
        for ident, nombre in modelos.etiquetas(familia):
            variante = modelos[ident]
            assert ident in fuera and nombre.startswith("Prueba " + medio)
            assert variante == dict(base, id=ident, nombre=nombre)
            assert F.red(variante) == F.red(base)
            assert ident in limpio and limpio[ident] is limpio[familia]
            assert limpio.get(ident) is limpio[ident]
    assert len(modelos) == 21
    assert "fl_mirlo__../" not in limpio and limpio.get("otro__prueba") is None


def test_compatibilidad_de_etiquetas_previas_sin_depender_del_orden(robot):
    p = partida(robot)
    filas = [("antes", "Primer encargo", "tierra"), ("azul", "Agua clara", "agua"),
             ("nubes", "Horizonte", "aire")]
    for orden in (filas, list(reversed(filas))):
        d = _datos()
        F.instalar_variantes(d, orden)
        modelos = F.Catalogo(p.modelos, nombres=d["nombres_flota_local"])
        for base in ("fl_alba", "fl_cumbre", "fl_verbena"):
            alias = modelos[base + "__antes"]
            assert alias["nombre"] == "Primer encargo" and alias["familia_local"] == base
            assert alias["trabajo"] == modelos[base]["trabajo"]
            assert modelos.etiquetas(base) == [(base + "__antes", "Primer encargo")]
        assert modelos["fl_mirlo__antes"] is modelos["fl_mirlo"]
        assert modelos["fl_estela__azul"]["barco"]
        assert vuelo.aeronave(modelos["fl_nacar__nubes"])["pista"]
        assert not vuelo.aeronave(modelos["fl_mirlo__nubes"])["pista"]


def test_no_pisa_los_modelos_de_un_mod():
    propio = {"id": "fl_mirlo", "nombre": "Modelo propio"}
    d = {"vehiculos": [propio]}
    F.instalar(d)
    assert d["vehiculos"][0] is propio and propio["id"] not in d["solo_sin_conexion"]["vehiculos"]
    assert not any(v["id"] == propio["id"] for v in d["aeronaves"])


@pytest.mark.parametrize("lugar,abrir,titulo,modelo", [
    ("concesionario", ML.concesionario, "Flota local de carretera", "fl_alba"),
    ("concesionario", ML.concesionario, "Flota local de carretera", "fl_verbena"),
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


def test_nombre_personal_se_compra_y_sin_archivo_se_recupera_la_familia(robot, monkeypatch):
    p = partida(robot, dinero=500000)
    d = _datos()
    F.instalar_variantes(d, [("prueba_1", "Ronda privada", "tierra")])
    monkeypatch.setitem(p.app.datos, "nombres_flota_local", d["nombres_flota_local"])
    p.modelos.nombres = d["nombres_flota_local"]
    base = p.modelos["fl_verbena"]
    variante = p.modelos["fl_verbena__prueba_1"]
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
    assert any(v.modelo["id"] == "fl_verbena__prueba_1" and v.nombre == "Ronda privada"
               for v in robot.p.mis_vivos())
    guardado = robot.p.a_dict()
    monkeypatch.delitem(p.app.datos, "nombres_flota_local")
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


def test_verbena_rueda_con_los_controles_de_carretera(robot):
    p = partida(robot, conduccion="asistida", sin_policia=True, piloto_gps=False, movimiento_vehiculo="brujula")
    _al_descubierto(p)
    v = p.crear_vehiculo("fl_verbena", p.j.x, p.j.y, 0, None)
    assert p.hacer_mio(v) and vehiculos_calle.clase_de(v.modelo)["id"] == "pesado"
    assert v.modelo["orugas"] and v.modelo["campo"] and v.modelo["todoterreno"]
    p._subir(v, False, callar=True)
    v.motor_apagado, v.arranque_hasta, v.vel = False, None, 0.
    x = v.x
    robot.frames(12, mantener=(pygame.K_RIGHT,), dt=.05)
    assert p.j.veh is v and v.x > x and v.vel > 0
    antes = v.vel
    robot.frames(1, mantener=(pygame.K_SPACE,), dt=.1)
    assert 0 <= v.vel < antes
    assert air_services.network_model_id(p, v) == "tractor"


def test_verbena_del_puerto_solo_en_solitario(robot, monkeypatch):
    p = partida(robot)
    p.dia = 1
    p.teletransportar(180, 90)
    ids = p.mundo.barrio(310, 88)["vehiculos"]
    assert "fl_verbena" in F.trafico(p, ids, "tierra")
    assert "fl_verbena" not in F.trafico(p, ["moto", "taxi", "autobus"], "tierra")
    assert "fl_verbena" not in F.trafico(p, ids, "agua")
    p.dia = 2
    assert "fl_verbena" not in F.trafico(p, ids, "tierra")
    p.dia = 1

    class Sorteo(random.Random):
        def random(self):
            return .25

        def uniform(self, a, b):
            return 130 if (a, b) == (100, 180) else super().uniform(a, b)

        def choice(self, opciones):
            if "fl_verbena" in opciones:
                return "fl_verbena"
            if opciones == [-1, 1]:
                return 1
            if opciones == [-1, 0, 0, 1]:
                return 0
            return super().choice(opciones)

    with monkeypatch.context() as m:
        m.setattr(PA, "random", Sorteo(5))
        p._poblar()
    v = next(v for v in p.vehiculos if v.ia == "trafico" and v.modelo["id"] == "fl_verbena")
    assert v.ocupado and v.vel > 0 and not p.es_mio(v)
    monkeypatch.setattr(p, "en_servidor", True)
    assert F.trafico(p, ids, "tierra") == ids
    ML.concesionario(p, p.lug("concesionario"))
    assert not any(texto(o) == "Flota local de carretera" for o in p.app.pila[-1].opciones)
