"""Bodas voluntarias entre personas adultas del núcleo, por identidad y no por nombre."""
import json

import pygame

from juego import bodas_nucleo as B, ciclo_vida as C, identidad_prision as IP, nucleo_estado as NE, i18n
from pruebas.test_181_justicia_carcel import _elegir, _textos
from pruebas.test_boda_penal import _iris, PEDIR
from pruebas.test_guardias_nucleo import hablar, invitacion
from pruebas.test_nucleo_leal import partida, persona


def _alta(p, pid, genero, gustos, *, unirse=True):
    r = p.relacion(pid)
    r.update(afinidad=100, contacto=dict(id=pid, nombre=pid, genero=genero, le_atraen=gustos,
                                         edad=28, disponible=True, interes=True, lugar="bar_gaviota",
                                         caracter="amable", oficio="Música", gustos=[], ritmo="jugando"))
    if unirse:
        assert p.sis.nucleo.agregar_social(pid)
    return r


def _abrir(robot, p):
    p.sis.nucleo.menu()
    _elegir(robot, "Matrimonios del núcleo")


def test_varios_matrimonios_no_sustituyen_la_pareja_y_se_conservan(robot):
    p = partida(robot)
    p.cfg["pareja_familiar"] = True
    p.cfg["mi_genero"], p.cfg["atraccion"] = "h", "mujeres"
    for nombre in ("Aina", "Sandra", "Sonia"):
        _alta(p, nombre, "m", "h")
    _alta(p, "Nico", "h", "hm")
    _alta(p, "Luisa", "m", "m")
    _alta(p, "Eva", "m", "h", unirse=False)
    _abrir(robot, p)
    assert not any("Proponer matrimonio a " + k in _textos(robot) for k in ("Nico", "Luisa", "Eva"))
    for nombre in ("Aina", "Sandra", "Sonia"):
        _elegir(robot, "Proponer matrimonio a " + nombre)
        _elegir(robot, "Sí, acepto")
        assert B.conyuge(p, nombre) and p.j.pareja == "Aina"
        assert "Proponer matrimonio a " + nombre not in _textos(robot)
    assert p.j.stats["bodas"] == 3 and not p.celos("Sandra")
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    p = p.app.partida
    assert p.j.pareja == "Aina" and B.conyuge(p, "Sandra") and B.conyuge(p, "Sonia")
    _abrir(robot, p)
    assert sum(t.startswith("Casados con ") for t in _textos(robot)) == 3


def test_los_miembros_eligen_otros_conyuges_sin_heredar_los_gustos_del_jugador(robot):
    p = partida(robot)
    p.cfg["pareja_familiar"] = True
    p.cfg["mi_genero"], p.cfg["atraccion"] = "m", "mujeres"
    _alta(p, "Ana", "m", "h")
    for n in ("Alan", "Iván", "David"):
        _alta(p, n, "h", "m", unirse=n != "David")
    _alta(p, "Luis", "h", "h")
    _abrir(robot, p)
    for _ in range(3):
        _elegir(robot, "Invitar a Ana a elegir")
    enlaces = B._uniones(p)
    assert len(enlaces) == 2
    assert {m["b"] for m in enlaces} == {NE.contacto(p, pid)["id"] for pid in ("Alan", "Iván")}
    assert not p.j.pareja
    assert p.sis.nucleo.agregar_social("David")
    _elegir(robot, "Invitar a Ana a elegir")
    assert len(enlaces) == 3
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    assert B._uniones(p.app.partida) == enlaces


def test_negativa_menores_familia_y_confirmacion_antigua(robot):
    p = partida(robot)
    p.cfg["pareja_familiar"] = True
    p.cfg["mi_genero"], p.cfg["atraccion"] = "h", "mujeres"
    r = _alta(p, "Lola", "m", "h")
    _alta(p, "Nina", "m", "h")
    NE.contacto(p, "Nina")["familia"] = "madre"
    _alta(p, "Luz", "m", "h")
    C.social(p, "Luz")["cuerpo"]["edad_dias"] = 17 * C.ANIO
    _abrir(robot, p)
    assert not any("Nina" in t or "Luz" in t for t in _textos(robot))
    _elegir(robot, "Proponer matrimonio a Lola")
    r["contacto"]["interes"] = False
    _elegir(robot, "Sí, acepto")
    assert not p.j.pareja and not p.j.stats.get("bodas")


def test_iris_segunda_boda_solo_si_ya_acepto_el_nucleo(robot):
    p, s, q, r = _iris(robot)
    anterior = _alta(p, "Aina", "m", "h", unirse=False)
    p.j.pareja = "Aina"
    anterior.update(estado="pareja", compromiso="casados", boda_dia=1)
    hablar(robot, s, q)
    assert not any(t.startswith(PEDIR) for t in _textos(robot))
    _elegir(robot, invitacion(q))
    _elegir(robot, PEDIR)
    _elegir(robot, "Sí, acepto")
    assert p.j.pareja == "Aina" and B.conyuge(p, "Aina")
    assert B.conyuge(p, IP.clave(q.prision_id)) and r["compromiso"] == "casados"
    assert anterior["boda_dia"] == 1


def test_persona_presente_que_todavia_no_estaba_en_la_agenda(robot):
    p = partida(robot)
    p.cfg["pareja_familiar"] = True
    p.cfg["mi_genero"], p.cfg["atraccion"] = "m", "hombres"
    q = persona(p, nombre="Luis")
    q.genero = "h"
    q.ficha.update(nombre=q.nombre, genero="h", edad=35, le_atraen="m", interes=True,
                   disponible=True, oficio="Música", caracter="amable")
    assert p.sis.nucleo.agregar(q)
    _abrir(robot, p)
    _elegir(robot, "Proponer matrimonio a Luis")
    _elegir(robot, "Sí, acepto")
    assert B.conyuge(p, q.ficha["contacto_id"]) and p.j.pareja == q.ficha["contacto_id"]
    assert C.social(p, p.j.pareja)["cuerpo"] is q.ciclo_vida


def test_segunda_boda_exige_el_acuerdo_y_la_atraccion_de_todos(robot):
    p = partida(robot)
    p.cfg["pareja_familiar"] = True
    p.cfg["mi_genero"], p.cfg["atraccion"] = "h", "mujeres"
    pri = _alta(p, "Lola", "m", "h")
    segunda = _alta(p, "Rosa", "m", "h")
    _alta(p, "Óscar", "h", "h")
    _alta(p, "Carla", "m", "m")
    _alta(p, "Laura", "m", "h", unirse=False)
    p.j.pareja = "Lola"
    pri.update(estado="pareja", compromiso="casados", boda_dia=1)
    _abrir(robot, p)
    boton = "Proponer matrimonio a Rosa"
    assert [t for t in _textos(robot) if t.startswith("Proponer matrimonio a ")] == [boton]
    menu = robot.app.pila[-1]
    for datos, campo in ((segunda["contacto"], "interes"), (segunda, "quiere_casarse"),
                         (pri["contacto"], "acepta_otras_bodas"), (segunda["contacto"], "acepta_otras_bodas")):
        datos[campo] = False
        menu.refrescar(False)
        assert boton not in _textos(robot)
        datos[campo] = True
    menu.refrescar(False)
    _elegir(robot, boton)
    segunda["contacto"]["le_atraen"] = "m"
    _elegir(robot, "Sí, acepto")
    assert not B.conyuge(p, "Rosa") and B.conyuge(p, "Lola")
    segunda["contacto"]["le_atraen"] = "h"
    menu.refrescar(False)
    _elegir(robot, boton)
    p.cfg["pareja_familiar"] = p.cfg["adultos"] = False
    _elegir(robot, "Sí, acepto")
    assert not B.conyuge(p, "Rosa") and p.j.pareja == "Lola"
    robot.tecla(pygame.K_ESCAPE)
    robot.app.pila[-1].refrescar(False)
    assert "Matrimonios del núcleo" not in _textos(robot)


def test_menu_en_ingles_y_rechazo_mutuo_sin_duplicar_invitaciones(robot, monkeypatch):
    p = partida(robot)
    p.cfg["pareja_familiar"] = True
    _alta(p, "Alex", "h", "m")
    otra = _alta(p, "Jane", "m", "h")
    otra["contacto"]["quiere_casarse"] = False
    _alta(p, "Nora", "m", "h", unirse=False)
    idioma = i18n.actual()
    try:
        monkeypatch.delenv("PUERTOBRAVO_IDIOMA", raising=False)
        assert i18n.cargar("en") == "en"
        p.sis.nucleo.menu()
        assert "Core gang marriages" in _textos(robot)
        assert any("Nora" in t for t in _textos(robot))
        assert sum("Jane" in t for t in _textos(robot)) == 1
        _elegir(robot, "Core gang marriages")
        _elegir(robot, "Invite Alex to choose a spouse")
        assert not B._uniones(p)
        assert not any("Nora" in t or "Jane" in t for t in _textos(robot))
    finally:
        i18n.cargar(idioma)
