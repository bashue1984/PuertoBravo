"""La invitación fuera de clase no exige hechizos ni cambia el aprendizaje."""
import json

import pygame
import pytest

from juego import amistad_maestra as AM, ciclo_vida as C, magia
from pruebas.test_182_trucos import _poner
from pruebas.test_comunidades import elegir, fila
from pruebas.test_historica import partida, pasado


def grimorio(robot, adultos=True):
    p = partida(robot, adultos=adultos)
    pasado(p)
    p.cfg["atraccion"] = "todos"
    robot.tecla(pygame.K_m)
    elegir(robot, "Vida de otras épocas")
    elegir(robot, "Grimorio")
    return p


def tomar_te(robot):
    elegir(robot, "Hablar con Mara")
    elegir(robot, "Quedar con Mara")


def test_amistad_crea_un_solo_contacto_y_nunca_presupone_intimidad(robot):
    p = grimorio(robot)
    tomar_te(robot)
    elegir(robot, "Conservar la amistad")
    vieja = fila(p, "Seguir en contacto").accion
    p.app.voz.registro.clear()
    elegir(robot, "Seguir en contacto")
    vieja()
    assert "intercambiáis números" in robot.dicho() and "a solas" not in robot.dicho()
    assert not C.cuerpo(p).get("magia")
    assert p.persona_social(AM.ID)["nombre"] == "Mara Vidal"
    assert sum(k.get("social_id") == AM.ID for k in p.j.conocidos) == 1
    elegir(robot, "Abrir la ficha de Mara")
    assert p.app.pila[-1].titulo == "Mara Vidal"
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict(), allow_nan=False)))
    q = robot.p
    assert q.persona_social(AM.ID)["nombre"] == "Mara Vidal"
    assert C.adulto(q, C.social(q, AM.ID)["cuerpo"])


@pytest.mark.parametrize("contacto", (True, False))
def test_decide_libremente_despues_de_aceptar_sin_afectar_al_grimorio(robot, contacto):
    p = grimorio(robot)
    _poner(p, "todos_hechizos")
    p.app.pila[-1].refrescar(False)
    tomar_te(robot)
    elegir(robot, "Proponer un momento")
    assert AM.ID not in p.j.relaciones
    elegir(robot, "Aceptar la invitación")
    assert fila(p, "Los dos habéis elegido")
    elegir(robot, "Seguir en contacto" if contacto else "Solo una noche")
    assert (AM.ID in p.j.relaciones) == contacto
    assert not C.cuerpo(p).get("magia") and magia.aprendidos(p) == list(magia.IDS)
    if contacto:
        robot.tecla(pygame.K_ESCAPE)
    elegir(robot, "Aprender Sutura")
    assert "enséñame cómo se hace" in robot.dicho()


def test_puede_retirar_la_invitacion_y_ante_un_cambio_de_edad_o_identidad_no_hay_cita(robot):
    p = grimorio(robot)
    tomar_te(robot)
    elegir(robot, "Proponer un momento")
    anterior = fila(p, "Aceptar la invitación").accion
    elegir(robot, "Conservar la amistad")
    anterior()
    assert fila(p, "Mara te ofrece su amistad")
    guardar = fila(p, "Seguir en contacto").accion
    C.cuerpo(p)["edad_dias"] = 17 * C.ANIO
    guardar()
    assert AM.ID not in p.j.relaciones
    C.cuerpo(p)["edad_dias"] = 21 * C.ANIO
    p.j.agresion_social.muertos[AM.ID] = {"nombre": "Mara Vidal", "dia": p.dia}
    guardar()
    assert AM.ID not in p.j.relaciones


def test_preferencias_y_modo_adulto_se_respetan(robot):
    p = grimorio(robot, adultos=False)
    assert not any("Mara Vidal" in o.texto for o in p.app.pila[-1].opciones)
    elegir(robot, "Practicar como bruja")
    elegir(robot, "Aprender")
    assert magia.aprendidos(p) == [magia.SUTURA]


def test_sin_interes_mutuo_amistad_pero_no_propuesta_y_no_resucita(robot):
    p = grimorio(robot)
    p.cfg["atraccion"] = "hombres"
    tomar_te(robot)
    assert not any("privado" in o.texto for o in p.app.pila[-1].opciones)
    elegir(robot, "Conservar la amistad")
    elegir(robot, "Seguir en contacto")
    abrir = fila(p, "Abrir la ficha de Mara").accion
    social = C.social(p, AM.ID)
    social["cuerpo"]["muerto"] = True
    m = p.app.pila[-1]
    abrir()
    assert p.app.pila[-1] is m
    robot.tecla(pygame.K_ESCAPE)
    assert not any("Mara Vidal" in o.texto for o in p.app.pila[-1].opciones)
    assert C.social(p, AM.ID) is social


def test_amistad_exclusiva_y_miedo_impiden_retocar_la_decision(robot):
    p = grimorio(robot)
    tomar_te(robot)
    elegir(robot, "Conservar la amistad")
    elegir(robot, "Seguir en contacto")
    p.j.relaciones[AM.ID]["solo_amigos"] = True
    elegir(robot, "Quedar con Mara")
    assert not any("privado" in o.texto for o in p.app.pila[-1].opciones)
    robot.tecla(pygame.K_ESCAPE)
    p.j.agresion_social.miedo[AM.ID] = p.dia
    p.app.pila[-1].refrescar(False)
    assert not any("Mara Vidal" in o.texto for o in p.app.pila[-1].opciones)
    elegir(robot, "Practicar como mago")
    elegir(robot, "Aprender")
    assert magia.aprendidos(p) == [magia.SUTURA]
