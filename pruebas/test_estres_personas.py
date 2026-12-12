"""Fuentes de estrés reales, preferencias guardadas y NPC sin permisos prestados."""
import copy
import json

import pygame
import pytest

from juego import caos, ciclo_vida as C, estres_personas as E, justicia_npc as J
from juego import mente as MN, menus_mente_vida as MM, necesidades_npc as N
from juego import realismo_npc as RN, trucos as T
from juego.entidades import Jugador, Persona
from juego.menus import Menu
from pruebas.test_182_trucos import _partida, _poner, _elegir, _enemigo


def preparar(robot):
    p = _partida(robot, estres="fuerte", voces_interiores="no", vida_realista=False,
                 sin_policia=True, invulnerable=False, atropellos_realistas=False)
    p.mv()["estres"] = 0.
    p._mv_t_suc = {}
    return p


def npc(p, dx=3, tipo="civil", actitud="rechaza"):
    q = Persona(tipo, p.j.x + dx, p.j.y, "Persona de prueba")
    q.ficha = {"nombre": q.nombre, "genero": "h", "edad": 30, "actitud_delito": actitud}
    q.salud = 100
    p.personas.append(q)
    return q


@pytest.mark.parametrize("actitud", ["rechaza", "indiferente", "disfruta"])
def test_delitos_jugador_dependen_solo_de_su_actitud(robot, actitud):
    p = preparar(robot)
    p.mv()["actitud_delito"] = actitud
    caos._consecuencias(p, "vehiculo")
    assert (p.mv()["estres"] > 0) == (actitud == "rechaza")
    p.mv()["estres"] = 0
    p.mv_al_sonar("factura")
    assert p.mv()["estres"] > 0


@pytest.mark.parametrize("actitud", ["rechaza", "indiferente", "disfruta"])
def test_muerte_real_de_enemigo_aplica_actitud_sin_repetir(robot, actitud):
    p = preparar(robot)
    p.mv()["actitud_delito"] = actitud
    q = _enemigo(p, p.j.x + 3, p.j.y, salud=1)
    p.danar_persona(q, 2)
    assert q.muerto
    assert p.mv()["estres"] == pytest.approx(E.AJ("delito") * p.mv_factor_estres() if actitud == "rechaza" else 0)
    antes = p.mv()["estres"]
    caos.peaton_muere(p, q)
    assert p.mv()["estres"] == antes


def test_objetivos_deportivos_y_ambientales_no_son_delitos_del_jugador(robot):
    p = preparar(robot)
    diana = npc(p)
    diana.inofensivo = True
    E.delito(p, p.j, diana)
    q = npc(p, dx=5)
    p.herir_por_otro(q, 1000, None)
    assert q.muerto and p.mv()["estres"] == 0


@pytest.mark.parametrize("categoria,sonido", [
    ("peligro", "disparo_pistola"), ("peligro", "explosion"),
    ("policia", "estrella_sube"), ("policia", "esposas"), ("policia", "celda"),
    ("salud", "dolor"), ("salud", "hospital_despertar"),
    ("relaciones", "ruptura"), ("relaciones", "toque_difuntos"),
    ("crianza", "recien_nacido"), ("facturas", "factura"), ("misiones", "mision_fallo"),
])
def test_cada_interruptor_filtra_su_sonido_y_conserva_otras_fuentes(robot, categoria, sonido):
    p = preparar(robot)
    assert not p.truco("sin_estres_" + categoria)
    _poner(p, "sin_estres_" + categoria)
    p.mv_al_sonar(sonido)
    assert p.mv()["estres"] == 0
    p.mv_al_sonar("dolor" if categoria == "facturas" else "factura")
    assert p.mv()["estres"] > 0
    p.mv()["estres"] = 40
    p.mv_al_sonar("tomar_copa")
    assert p.mv()["estres"] == 40
    E.aliviar_actividad(p, E.preparar_alivio(p))
    assert p.mv()["estres"] == max(0, 40 - MN.AJE("terapia_alivio"))
    p.truco_alternar("sin_estres_" + categoria)
    p._mv_t_suc = {}
    p.mv()["estres"] = 0
    p.mv_al_sonar(sonido)
    assert p.mv()["estres"] > 0


def test_pensamientos_conservan_costes_ajenos_y_alivio(robot):
    p = preparar(robot)
    _poner(p, "sin_estres_pensamientos")
    p.mv()["pens"]["prueba"] = {"ok": True}
    p.j.animo = 80
    p.mv_pens_quitar("prueba")
    assert p.mv()["estres"] == 0 and p.j.animo < 80
    p.mv()["estres"] = 40
    p.mv_estres(-6, fuente="pensamientos")
    assert p.mv()["estres"] == 34
    p.mv_estres(6)
    assert p.mv()["estres"] > 34


def test_interruptor_delitos_y_proteccion_no_son_inmortalidad(robot):
    p = preparar(robot)
    _poner(p, "sin_estres_delitos", "estres_seguro")
    q = npc(p)
    E.delito(p, p.j, q)
    assert E.actitud(p) == "rechaza" and p.mv()["estres"] == 0
    p.mv_al_sonar("factura")
    assert p.mv()["estres"] > 0
    salud = p.j.salud
    p.danar_jugador(5, p.pos())
    assert p.j.salud < salud


def test_menu_de_actitud_es_teclado_y_se_guarda_por_personaje(robot):
    p = preparar(robot)
    assert E.actitud(p) == "rechaza"
    opciones = MM.opciones_movil(p)
    assert any(o.texto == "Actitud ante tus propios delitos" for o in opciones)
    E.menu_actitud(p)
    assert isinstance(p.app.pila[-1], Menu)
    _elegir(robot, "los disfrutas")
    assert p.app.pila[-1] is p and E.actitud(p) == "disfruta"
    guardado = json.loads(json.dumps(p.j.a_dict()))
    nuevo = Jugador()
    nuevo.de_dict(guardado)
    assert nuevo.mente["actitud_delito"] == "disfruta"
    assert "actitud_delito" not in Jugador().mente


@pytest.mark.parametrize("actitud", ["rechaza", "indiferente", "disfruta"])
def test_crimen_npc_no_observado_tiene_estres_personal_no_del_jugador(robot, actitud):
    p = preparar(robot)
    _poner(p, "estres_seguro", "sin_estres_delitos", "sin_estres_peligro")
    q, victima = npc(p, actitud=actitud), npc(p, dx=7)
    assert not J.registrar(p, q, victima, testigo=False, evento="agresion_real")
    esperado = E.AJ("delito") * p.mv_factor_estres() if actitud == "rechaza" else 0
    assert E.estado(p, q)["estres"] == pytest.approx(esperado)
    assert J.nivel(p, q) == 0 and p.mv()["estres"] == 0
    assert not J.registrar(p, q, victima, testigo=False, evento="agresion_real")
    p.herir_por_otro(victima, 1000, q)
    assert victima.muerto and E.estado(p, q)["estres"] == pytest.approx(esperado)


def test_npc_sonidos_locales_persistencia_y_recuperacion(robot):
    p = preparar(robot)
    _poner(p, "sin_estres_peligro", "estres_seguro")
    cerca, lejos = npc(p), npc(p, dx=E.AJ("radio_peligro") + 10)
    p.mv_al_sonar("disparo_pistola")
    nivel = E.estado(p, cerca)["estres"]
    assert nivel > 0 and E.estado(p, lejos)["estres"] == 0 and p.mv()["estres"] == 0
    p.mv_al_sonar("disparo_pistola")
    p.mv_al_sonar("factura")
    assert E.estado(p, cerca)["estres"] == nivel
    guardado = json.loads(json.dumps(N.guardar_persona(cerca)))
    cuerpo = C.cuerpo(p, cerca)["id"]
    cerca.ciclo_vida = {}
    N.cargar_persona(cerca, guardado)
    assert C.cuerpo(p, cerca)["id"] == cuerpo
    assert E.estado(p, cerca)["estres"] == nivel and E.actitud(p, cerca) == "rechaza"
    p.reloj += 60
    assert E.estado(p, cerca)["estres"] == pytest.approx(max(0, nivel - MN.AJE("baja_hora")))
    assert "Estrés:" in N.descripcion(p, cerca)


def test_npc_actitud_no_se_infiere_de_profesion_ni_se_sortea_otra_vez(robot, monkeypatch):
    p = preparar(robot)
    q = npc(p, tipo="banda", actitud="indiferente")
    assert E.actitud(p, q) == "indiferente"
    q.ficha["actitud_delito"] = "rechaza"
    q.tipo = "policia"
    monkeypatch.setattr(E.random, "choice", lambda valores: "disfruta")
    assert E.actitud(p, q) == "indiferente"
    nuevo = npc(p)
    del nuevo.ficha["actitud_delito"]
    assert E.actitud(p, nuevo) == "disfruta"
    monkeypatch.setattr(E.random, "choice", lambda valores: "rechaza")
    assert E.actitud(p, nuevo) == "disfruta"


def test_estres_npc_afecta_punteria_sin_dano_ni_trucos_prestados(robot):
    p = preparar(robot)
    q = npc(p)
    _poner(p, "estres_seguro")
    E.estado(p, q)["estres"] = 100
    salud = q.salud
    assert RN.factor_punteria(p, q) == pytest.approx(1 - MN.AJE("temblor_punteria"))
    assert q.salud == salud
    p.cfg["estres"] = "no"
    assert RN.factor_punteria(p, q) == 1


@pytest.mark.parametrize("conexion", ["servidor", "pendiente", "anfitrion", "amigos"])
def test_no_se_mutan_npc_en_red(robot, monkeypatch, conexion):
    p = preparar(robot)
    q, victima = npc(p), npc(p, dx=7)
    antes = copy.deepcopy(C.cuerpo(p, q))
    if conexion == "servidor":
        p.en_servidor = True
    elif conexion == "pendiente":
        p.app.enlace = object()
    elif conexion == "anfitrion":
        monkeypatch.setattr(p, "es_anfitrion", lambda: True)
    else:
        monkeypatch.setattr(p, "online_activo", lambda: True)
    E.delito(p, q, victima)
    E.sonido(p, "explosion", None, 4)
    assert RN.factor_punteria(p, q) == 1
    assert C.cuerpo(p, q) == antes


def test_interruptores_tienen_datos_codigo_y_estado_apagado(robot):
    p = preparar(robot)
    datos = {x["id"]: x for x in T.TRUCOS}
    categorias = ("peligro", "policia", "salud", "relaciones", "crianza", "facturas", "misiones", "pensamientos", "delitos")
    for categoria in categorias:
        ident = "sin_estres_" + categoria
        assert T.TIPOS[ident] == (T.I, "solo")
        assert datos[ident]["categoria"] == "salud" and datos[ident]["ayuda"]
        assert not p.truco(ident)


def test_ruido_no_inventa_personalidad_criminal_de_animales(robot):
    p = preparar(robot)
    animal = npc(p, tipo="perro")
    victima = npc(p, dx=8)
    antes = copy.deepcopy(getattr(animal, "ciclo_vida", None))
    E.delito(p, animal, victima)
    E.sonido(p, "explosion", None, 4)
    assert RN.factor_punteria(p, animal) == 1
    assert getattr(animal, "ciclo_vida", None) == antes


def test_una_agresion_posterior_puede_volver_a_estresar(robot, monkeypatch):
    p = preparar(robot)
    q = npc(p)
    ahora = [500.]
    monkeypatch.setattr(E.time, "monotonic", lambda: ahora[0])
    E.delito(p, p.j, q)
    primero = p.mv()["estres"]
    E.delito(p, p.j, q)
    assert primero > 0 and p.mv()["estres"] == primero
    ahora[0] += MN.AJE("cada_seg") + 1
    E.delito(p, p.j, q)
    assert p.mv()["estres"] > primero
