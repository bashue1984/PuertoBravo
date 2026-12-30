"""La amistad, el juego y el consentimiento se prueban sin sustituir la reacción."""
import json

import pygame
import pytest

from juego import charla, ciclo_vida
from pruebas.test_cosquillas import _escena


def cerca(robot, genero="m"):
    p, q = _escena(robot)
    p.cfg["mi_genero"] = "h"
    p.cfg["atraccion"] = "todos"
    p.cfg["pareja_familiar"] = True
    q.ficha.update(nombre=q.nombre, genero=genero, edad=30, le_atraen="hm", disponible=True)
    charla.ficha(q)
    return p, q


def aceptar(robot):
    s = robot.p.sis.cosquillas
    s.tiempo(dt=90.)
    assert s.propuesta
    robot.tecla(pygame.K_SEMICOLON)
    return robot.dicho()


def test_confesion_amistad_sin_forzar_pareja_una_vez_y_agenda_guardada(robot):
    p, q = cerca(robot)
    pareja = p.j.pareja
    q.ficha["afecto"] = 56
    texto = aceptar(robot)
    assert "de verdad me he enamorado" in texto and "cultivando nuestra amistad" in texto
    assert not p.sis.cosquillas.propuesta and p.j.pareja == pareja and not q.ficha.get("interes")
    assert (q.ficha["confianza"], q.ficha["afecto"]) == (85, 66)
    vida = q.ciclo_vida["id"]
    k, = [k for k in p.j.conocidos if k.get("vida_id") == vida]
    assert k["amistad"] > 0 and k["confesion_cosquillas"]
    assert "Te toca" in aceptar(robot)
    assert k["confianza"] == 20
    robot.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    unico, = [c for c in robot.p.j.conocidos if c.get("vida_id") == vida]
    assert unico["confesion_cosquillas"] and unico["amistad"] == 20


def test_correspondido_no_cambia_pareja(robot):
    p, q = cerca(robot)
    q.ficha["interes"] = True
    pareja = p.j.pareja
    assert "Yo también siento lo mismo" in aceptar(robot)
    assert p.j.pareja == pareja


@pytest.mark.parametrize("modo", ["mismo", "genero_partida", "preferencias", "solo_amigos", "rechazo",
                                   "familia", "sin_amor", "amistad"])
def test_risa_y_devolucion_con_la_misma_persona(robot, modo, monkeypatch):
    p, q = cerca(robot, "h" if modo in ("mismo", "genero_partida") else "m")
    if modo == "genero_partida":
        p.cfg["mi_genero"], p.j.genero = "x", "h"
    elif modo == "preferencias":
        p.cfg["atraccion"] = "hombres"
    elif modo == "solo_amigos":
        q.ficha["solo_amigos"] = True
    elif modo == "rechazo":
        q.ficha["calabazas"] = True
    elif modo == "familia":
        q._familia_id = "f"
        ciclo_vida.estado(p)["familia"]["f"] = {"cuerpo": ciclo_vida.cuerpo(p, q), "afecto": 93}
    elif modo == "sin_amor":
        monkeypatch.setattr(p, "vida_sentimental", lambda: False)
    elif modo == "amistad":
        p.cfg["cosquillas_amor"] = "amistad"
    sonidos = []
    monkeypatch.setattr(p, "son", lambda nombre, **kw: sonidos.append(nombre))
    assert "¡Te toca!" in aceptar(robot)
    assert p.sis.cosquillas.devolver and sonidos.count("risa") == 1
    assert q.ficha["confianza"] == 85
    if modo == "familia":
        assert p.j.ciclo_vida["familia"]["f"]["afecto"] == 100
    robot.tecla(pygame.K_SEMICOLON)
    assert "Eva acepta" in robot.dicho() and sonidos.count("risa") == 2
    assert not p.sis.cosquillas.propuesta


def test_eleccion_explicita_segun_atraccion(robot):
    p, q = cerca(robot, "h")
    p.cfg["cosquillas_amor"] = "atraccion"
    assert "lágrimas de alegría" in aceptar(robot)


def test_amistad_social_respeta_solo_amigos_y_su_identidad(robot):
    p, q = cerca(robot)
    pers = next(f for f in p.dato_adulto("personas") if f["genero"] == "m" and f.get("edad", 0) >= 18)
    pid = q._vida_social_id = pers["id"]
    r = p.relacion(pid)
    r.update(afinidad=79, solo_amigos=True, confianza=98, afecto=108)
    assert "¡Te toca!" in aceptar(robot)
    assert r["afinidad"] > 79 and r["confianza"] == 100 and r["afecto"] == 108
    assert r["solo_amigos"] and not r.get("confesion_cosquillas")
