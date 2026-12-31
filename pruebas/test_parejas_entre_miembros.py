"""Parejas simultáneas del núcleo, elegidas por los propios miembros."""
import json

import pygame
import pytest

from juego import bodas_nucleo as B, ciclo_vida as C, i18n, nucleo_estado as NE
from pruebas.test_181_justicia_carcel import _elegir, _textos
from pruebas.test_bodas_nucleo import _abrir, _alta
from pruebas.test_guardias_pareja import _pareja as guardias
from pruebas.test_nucleo_leal import partida, persona


PAREJAS = "Parejas entre miembros del núcleo"
INVITAR = "Invitar a Ana a elegir con quién salir"
BODA = "Invitar a Ana a elegir pareja para casarse"


def test_varias_parejas_persisten_y_cada_boda_conserva_las_demas(robot):
    p = partida(robot, pareja_familiar=True, mi_genero="m", atraccion="mujeres")
    _alta(p, "Ana", "m", "h")
    for nombre in ("Alan", "Iván", "David"):
        _alta(p, nombre, "h", "m", unirse=nombre != "David")
    _alta(p, "Luis", "h", "h")
    _abrir(robot, p)
    _elegir(robot, PAREJAS)
    for _ in range(3):
        _elegir(robot, INVITAR)
    _elegir(robot, "Invitar a Alan a elegir")
    parejas = list(B._noviazgos(p))
    assert len(parejas) == 2
    assert {v["b"] for v in parejas} == {NE.contacto(p, k)["id"] for k in ("Alan", "Iván")}
    assert not p.j.pareja and not B._uniones(p)
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    p = p.app.partida
    assert list(B._noviazgos(p)) == parejas
    _abrir(robot, p)
    assert sum("están saliendo" in t for t in _textos(robot)) == 2
    _elegir(robot, BODA)
    assert len(B._uniones(p)) == len(list(B._noviazgos(p))) == 1
    assert next(B._noviazgos(p))["b"] != B._uniones(p)[0]["b"]
    _elegir(robot, BODA)
    _elegir(robot, PAREJAS)
    _elegir(robot, INVITAR)
    assert len(B._uniones(p)) == 2 and not list(B._noviazgos(p)) and not p.j.pareja


@pytest.mark.parametrize("campo,valor", [
    ("interes", False), ("acepta_otras_parejas", False), ("quiere_pareja", False),
    ("solo_amigos", True), ("le_atraen", "h"), ("parentesco", "familia"), ("edad_dias", 17 * C.ANIO),
])
def test_preferencias_y_limites_se_comprueban_al_elegir(robot, campo, valor):
    p = partida(robot, pareja_familiar=True)
    _alta(p, "Ana", "m", "h")
    r = _alta(p, "Alan", "h", "m")
    _abrir(robot, p)
    _elegir(robot, PAREJAS)
    datos = C.social(p, "Alan")["cuerpo"] if campo == "edad_dias" else r["contacto"]
    datos[campo] = valor
    _elegir(robot, INVITAR)
    assert not list(B._noviazgos(p)) and not B._uniones(p)


@pytest.mark.parametrize("campo", ["interes", "quiere_pareja", "acepta_otras_parejas"])
def test_respeta_la_negativa_del_peaton_ausente(robot, campo):
    p = partida(robot, pareja_familiar=True)
    _alta(p, "Ana", "m", "h")
    q = persona(p, nombre="Alan")
    q.genero = "h"
    q.ficha.update(genero="h", edad=35, le_atraen="m", disponible=True)
    q.ficha[campo] = False
    assert p.sis.nucleo.agregar(q)
    m = NE.ficha(p, q)
    p.personas.remove(q)
    assert B._actor(p, m) is None and m["perfil_boda"][campo] is False
    assert B._pareja(p, NE.contacto(p, "Ana"), boda=False) is None


def test_sin_boda_pueden_salir_y_el_menu_cerrado_no_inicia_otra_relacion(robot, monkeypatch):
    p = partida(robot, pareja_familiar=True)
    _alta(p, "Ana", "m", "h")
    _alta(p, "Alan", "h", "m")["contacto"]["quiere_casarse"] = False
    idioma = i18n.actual()
    try:
        monkeypatch.delenv("PUERTOBRAVO_IDIOMA", raising=False)
        assert i18n.cargar("en") == "en"
        B.menu(p)
        _elegir(robot, "Dating within the core gang")
        texto = "Invite Ana to choose a dating partner"
        antigua = next(o.accion for o in p.app.pila[-1].opciones if o.texto == texto)
        robot.tecla(pygame.K_ESCAPE)
        antigua()
        assert not list(B._noviazgos(p))
        _elegir(robot, "Dating within the core gang")
        _elegir(robot, texto)
        assert "Ana and Alan are dating." in _textos(robot)
        robot.tecla(pygame.K_ESCAPE)
        _elegir(robot, "Invite Ana to choose a spouse")
        assert len(list(B._noviazgos(p))) == 1 and not B._uniones(p)
    finally:
        i18n.cargar(idioma)


def test_pareja_de_guardias_no_se_duplica_ni_cambia_el_calendario(robot):
    p, _, iris, raul = guardias(robot)
    a, b = NE.ficha(p, iris), NE.ficha(p, raul)
    for _ in range(2):
        B.trato_guardias(p, a, b)
        p.dia += 1
    assert len(list(B._noviazgos(p))) == 1
    B.menu(p)
    _elegir(robot, PAREJAS)
    _elegir(robot, "Invitar a " + iris.nombre + " a elegir")
    assert not p.sis.nucleo.estado().get("parejas")
    assert B.trato_guardias(p, b, a)
    assert len(B._uniones(p)) == 1 and not list(B._noviazgos(p))
