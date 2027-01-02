"""Una identidad por persona, sin convertir una elección en una conversación o amistad."""
import copy
import json

import pygame
import pytest

from juego import aprender_estrella as AE, ciclo_vida as C, invitaciones_nucleo as I, nucleo_estado as NE
from juego import discernimiento, identidad_ensenanza
from juego.entidades import Persona
from pruebas.test_nucleo_leal import partida, miembro


def _calle(robot):
    p = partida(robot, mundo_se_abre=False)
    p.j.x, p.j.y = 100., 90.
    p.personas.clear()
    q = Persona("civil", 101., 90.)
    p.personas.append(q)
    return p, q


@pytest.mark.parametrize("eleccion", ("aprendida", "practica", "ninguna"))
def test_el_peaton_que_responde_conserva_nombre_y_eleccion_al_volver(robot, monkeypatch, eleccion):
    p, q = _calle(robot)
    c = C.cuerpo(p, q)
    conocidas = copy.deepcopy((p.j.stats.get("charlas"), p.j.relaciones, p.j.conocidos, NE.miembros(p)))
    monkeypatch.setattr(AE.AZAR, "choice", lambda alternativas: eleccion)
    respuesta = AE.ensenar(p, q)
    assert not NE.anonimo(q.nombre) and q.nombre in respuesta
    assert q.ficha["nombre"] == q.nombre == c["nombre"] and not q.ficha["presentado"]
    assert not q.ficha["frases"] and not q.ficha["confianza"] and not q.ficha.get("contacto_id")
    assert conocidas == (p.j.stats.get("charlas"), p.j.relaciones, p.j.conocidos, NE.miembros(p))
    ficha = copy.deepcopy(q.ficha)
    assert not AE.ensenar(p, q) and q.ficha == ficha
    p.cambiar_mapa("monteferro", 100, 100)
    assert p.mundo.id == "monteferro"
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    p = robot.app.partida
    p.app.pila[:] = [p]
    p.cambiar_mapa("puerto_bravo", 100, 90)
    b, = [a for a in p.personas if NE.identidad(p, a) == c["id"]]
    assert b.nombre == q.nombre and b.ficha == ficha and AE.decision(p, b) == eleccion
    p.j.x, p.j.y = b.x, b.y
    assert p.persona_para_hablar() is b
    robot.tecla(pygame.K_j)
    textos = [op.texto for op in p.app.pila[-1].opciones]
    assert "Pasar tiempo con " + q.nombre in textos and "Comer con " + q.nombre in textos
    assert b.ficha["presentado"] and p.j.stats["charlas"] == (conocidas[0] or 0) + 1


def test_el_peaton_aun_puede_conocer_y_aceptar_a_otro_miembro(robot, monkeypatch):
    p, q = _calle(robot)
    a = miembro(p, nombre="Silvia")
    monkeypatch.setattr(AE.AZAR, "choice", lambda alternativas: "aprendida")
    assert AE.ensenar(p, q)
    assert not NE.anonimo(q.nombre) and not NE.miembro(p, q)
    assert "comida" in I.paso(p, 5)
    assert "juntos" in I.paso(p, 5)
    assert I.confianza(p, a, q) == 40 and not NE.miembro(p, q)
    for _ in range(3):
        I.paso(p, 5)
    assert NE.miembro(p, q) and NE.ficha(p, q)["nombre"] == q.nombre


def test_guia_y_oyente_que_pospone_la_oracion_no_cambian_de_identidad(robot, monkeypatch):
    p, q = _calle(robot)
    guia = Persona("civil", q.x, q.y)
    p.personas.append(guia)
    C.cuerpo(p, guia)["faccion_ronda"] = "inquisicion"
    assert discernimiento.transmitir(p, q, "inquisicion", guia=guia)
    c = C.cuerpo(p, q)
    assert not NE.anonimo(guia.nombre) and not NE.anonimo(q.nombre)
    assert q.nombre != guia.nombre and c["guia_doctrina"] == guia.ciclo_vida["id"]
    nombre, ficha = q.nombre, copy.deepcopy(q.ficha)
    monkeypatch.setattr(discernimiento.AZAR, "random", lambda: 1.)
    assert "ahora" in AE.ensenar(p, q)
    assert q.nombre == nombre and q.ficha == ficha and c["faccion_ronda"] == "inquisicion"


def test_el_nombre_no_sustituye_un_oficio_un_contacto_o_un_apodo(robot):
    p, q = _calle(robot)
    q.nombre = "Tania, la librera"
    q.ficha = {"nombre": "Tania", "oficio": "Librera", "contacto_id": "libros", "confianza": 83}
    c = C.cuerpo(p, q)
    antes = copy.deepcopy(q.ficha)
    assert identidad_ensenanza.recordar(p, q, c) == "Tania, la librera"
    assert q.ficha == antes and q.nombre == c["nombre"]


def test_identidad_guardada_sin_duplicar_o_revitalizar_a_un_ausente(robot):
    p, q = _calle(robot)
    c = C.cuerpo(p, q)
    p.cambiar_mapa("monteferro", 100, 100)
    filas = p._necesidades_npc["mapas"]["puerto_bravo"]
    registro, = [r for r in filas if r["cuerpo"].get("ciclo_vida", {}).get("id") == c["id"]]
    vida = registro["cuerpo"]["ciclo_vida"]
    vida["muerto"] = True
    assert not identidad_ensenanza.recordar(p, None, vida) and NE.anonimo(registro["nombre"])
    vida["muerto"] = False
    filas.append(copy.deepcopy(registro))
    assert not identidad_ensenanza.recordar(p, None, vida) and NE.anonimo(registro["nombre"])
    filas.pop()
    nombre = identidad_ensenanza.recordar(p, None, vida)
    assert not NE.anonimo(nombre) and not any(NE.identidad(p, a) == c["id"] for a in p.personas)
    p.cambiar_mapa("puerto_bravo", 100, 90)
    b, = [a for a in p.personas if NE.identidad(p, a) == c["id"]]
    assert b.nombre == nombre == b.ficha["nombre"] == b.ciclo_vida["nombre"]
