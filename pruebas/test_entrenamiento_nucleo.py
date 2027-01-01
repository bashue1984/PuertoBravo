"""El núcleo entrena sin crear heridos, muertes, venganzas ni robos."""
import copy

import pygame
import pytest

from juego import entrenamiento_nucleo as EN, estres_personas as EP, nucleo_estado as NE
from juego import conservacion_urbana as CU, justicia_npc
from pruebas.test_181_justicia_carcel import _elegir, _textos
from pruebas.test_boda_penal import _iris
from pruebas.test_guardias_nucleo import hablar, invitacion
from pruebas.test_nucleo_leal import partida, miembro, persona


def _abrir(robot, p, q):
    p.objetivo = q
    robot.tecla(pygame.K_j)
    _elegir(robot, "Entrenar o gastar una broma")


def test_puntos_separados_refrigerio_y_revancha(robot, monkeypatch):
    p = partida(robot, estres="suave")
    q = miembro(p, nombre="Iris Costa")
    p.j.hambre = p.j.sed = q.hambre = q.sed = 80.
    p.j.animo = 45
    EP.estado(p, q)["estres"] = p.mv()["estres"] = 85
    textos = []
    monkeypatch.setattr(p, "decir", lambda s, *a, **k: textos.append(s))
    salud = (p.j.salud, q.salud, q.dinero, p.j.dinero, copy.deepcopy(q.tr_bolsillo))
    for i in range(4):
        assert EN.golpe(p, p.j, q, 25, "punos")
        if i < 3:
            assert p.sis.nucleo.asalto.puntos[1] == 100 - 25 * (i + 1)
    assert p.sis.nucleo.asalto is None
    assert "¡Bu!" in textos[-1] and "Iris Costa" in textos[-1]
    assert p.j.animo > 45 and EP.estado(p, q)["animo"] > 50
    assert EP.estado(p, q)["estres"] < 85 and p.mv()["estres"] < 85
    assert max(p.j.hambre, p.j.sed, q.hambre, q.sed) < 80
    assert (p.j.salud, q.salud, q.dinero, p.j.dinero, q.tr_bolsillo) == salud
    assert not q.muerto and not q.hostil and not p.j.estrellas
    assert EN.golpe(p, p.j, q, 25, "punos")
    assert p.sis.nucleo.asalto.puntos[1] == 75


@pytest.mark.parametrize("suceso", ["Amenaza de broma", "Reto de rendición"])
def test_menu_reto_sin_extorsion_y_sin_reutilizar_invitaciones(robot, suceso):
    p = partida(robot)
    q = miembro(p)
    _abrir(robot, p, q)
    _elegir(robot, suceso)
    assert "mío" in p.app.pila[-1].titulo or "rindo" in p.app.pila[-1].titulo
    _elegir(robot, "Empezar un combate amistoso")
    assert q.dinero == 73 and not q.hostil and not p.j.estrellas
    assert NE.miembro(p, q)
    _elegir(robot, "Entrenar o gastar una broma")
    _elegir(robot, "Otro asalto")
    assert p.sis.nucleo.asalto.puntos[1] == 50
    _elegir(robot, "Entrenar o gastar una broma")
    opcion = next(o for o in p.app.pila[-1].opciones if o.texto.startswith("Otro asalto"))
    p.personas.remove(q)
    opcion.accion()
    assert p.sis.nucleo.asalto.puntos[1] == 50


def test_no_se_acusa_sin_testigos_y_respeta_las_protecciones(robot, monkeypatch):
    p = partida(robot, danos_urbanos=True, conservacion_urbana=True)
    p.personas.clear()
    p.vehiculos.clear()
    q = miembro(p)
    textos = []
    monkeypatch.setattr(p, "decir", lambda s, *a, **k: textos.append(s))
    monkeypatch.setattr(p, "vg_te_ve", lambda *a: False)
    viajeros = p.j.salud, q.salud, q.dinero
    assert EN.golpe(p, p.j, q, 25, "pistola")
    assert "pistola" in textos[-1].lower() and not p.j.estrellas
    testigo = persona(p, "policia", nombre="Testigo")
    testigo.x += 2
    sitio = CU.objetivo(p, q.x, q.y)
    antes = CU.salud(p, sitio)
    assert sitio and antes > 0
    assert EN.golpe(p, p.j, q, 500, "lanzacohetes")
    assert "cohete" in textos[-1] and CU.salud(p, sitio) < antes
    assert p.j.puntos_busqueda > 0
    assert (p.j.salud, q.salud, q.dinero) == viajeros
    assert not q.hostil and q.estado != "huye"
    p.cfg["danos_urbanos"] = False
    despues = CU.salud(p, sitio)
    assert EN.golpe(p, p.j, q, 500, "lanzacohetes")
    assert CU.salud(p, sitio) == despues


def test_terceros_identidad_y_reglas(robot):
    p = partida(robot)
    q = miembro(p)
    otro = miembro(p, nombre="Compañera")
    externo = persona(p, nombre=q.nombre)
    assert not EN.golpe(p, p.j, externo)
    assert not EN.golpe(p, q, q)
    p.cfg["pacifismo"] = True
    assert not EN.golpe(p, p.j, q)
    p.cfg["pacifismo"] = False
    p.cfg["entrenamiento_nucleo"] = False
    assert not EN.golpe(p, p.j, q)
    p.cfg["entrenamiento_nucleo"] = True
    salud = p.j.salud, q.salud, otro.salud
    _abrir(robot, p, q)
    _elegir(robot, "Ver un combate")
    assert otro.nombre in _textos(robot) and q.nombre not in _textos(robot)
    _elegir(robot, otro.nombre)
    assert (p.j.salud, q.salud, otro.salud) == salud and p.sis.nucleo.asalto is None
    assert not p.j.estrellas and not q.hostil and not otro.hostil
    assert justicia_npc.nivel(p, q) == 0 and justicia_npc.nivel(p, otro) == 0
    q.ciclo_vida["edad_dias"] = 12 * 365
    assert not EN.golpe(p, p.j, q)


def test_broma_en_prision_conserva_la_invitacion_y_sus_limites(robot):
    p, s, q, r = _iris(robot)
    s.posiciones[q] = s.xy
    r["hoy"].pop("penal_privado")
    hablar(robot, s, q)
    _elegir(robot, invitacion(q))
    _elegir(robot, "Entrenar o gastar una broma")
    _elegir(robot, "Amenaza de broma")
    _elegir(robot, "Proponer un encuentro privado")
    assert r["hoy"].get("penal_privado") == p.dia
    assert not q.hostil and not getattr(p.sis.nucleo, "asalto", None)
