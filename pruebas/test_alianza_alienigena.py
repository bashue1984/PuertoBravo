"""Contacto y decisiones por teléfono o en el lugar. Sin confundir confianza, rescate y escolta."""
import json

import pygame
import pytest

from juego import alianza_alienigena as A, menus_juego, nucleo_estado as NE
from juego import seleccion_robo, trucos_conflictos
from juego.entidades import Persona
from pruebas.test_182_trucos import _partida, _poner, _elegir
from pruebas.test_cheats_target_conversion import _tecla


def _a_pie(p, clave="mirador_puerto"):
    l = p.lugares[clave]
    assert l.mapa == p.mundo.id
    p.teletransportar(l.x, l.y)
    assert A._cerca(p, clave)


def _convertir(robot, p):
    if not p.truco_guardado("convertir_vehiculo"):
        _poner(p, "convertir_vehiculo")
    v = p.crear_vehiculo("sedan", p.j.x + 2, p.j.y, 0)
    p.objetivo = v
    seleccion_robo.anotar(p, v, "q")
    _tecla(robot)
    assert v not in p.vehiculos


def test_conversion_con_tecla_suma_una_vez_y_no_recluta_sin_rescate(robot):
    p = _partida(robot)
    _convertir(robot, p)
    a = A.estado(p)
    assert a["confianza"] == 100 and not a["miembros"]
    _tecla(robot)
    assert a["confianza"] == 100
    _convertir(robot, p)
    assert a["confianza"] == 200 and not a["escoltas"]


def test_gps_aviso_rescate_y_escolta_en_persona_y_por_movil(robot):
    p = _partida(robot)
    _convertir(robot, p)
    menus_juego.movil(p)
    _elegir(robot, "Contacto alienígena")
    robot.tecla(pygame.K_F1)
    assert "cincuenta" in robot.dicho()
    _elegir(robot, "GPS a la señal de Iriax")
    assert A.estado(p)["baliza"] == "mirador_puerto" and p.gps
    robot.tecla(pygame.K_ESCAPE)
    _a_pie(p)
    A.paso(p, .1)
    assert "Iriax" in robot.dicho()
    p.interactuar()
    _elegir(robot, "Liberar a Iriax")
    a = A.estado(p)
    assert a["confianza"] == 150 and len(a["miembros"]) == 1 and not a["escoltas"]
    assert not A.rescatar(p, "mirador_puerto")
    q = next(q for q in p.personas if q.nombre == "Iriax")
    assert NE.miembro(p, q)
    robot.tecla(pygame.K_ESCAPE)
    p.objetivo = q
    p.interactuar()
    assert q.nombre in p.app.pila[-1].titulo
    _elegir(robot, "Pedir escolta")
    assert a["escoltas"] == [q._aliado_alienigena]
    menus_juego.movil(p)
    _elegir(robot, "Contacto alienígena")
    _elegir(robot, "Despedir a la escolta")
    assert not a["escoltas"] and q not in p.personas and NE.miembro(p, q)
    _elegir(robot, "Contacto alienígena")
    _elegir(robot, "Pedir escolta")
    assert len(a["escoltas"]) == 1 and len([x for x in p.personas if x.nombre == "Iriax"]) == 1


def test_dos_rescates_sin_trucos_y_guardado_conservan_identidades(robot):
    p = _partida(robot, trucos=False)
    assert not A.rescatar(p, "mirador_puerto")
    for k in ("mirador_puerto", "desguace"):
        _a_pie(p, k)
        assert A.rescatar(p, k)
    a = A.estado(p)
    assert len(a["miembros"]) == 2 and a["confianza"] == 100
    A.pedir(p)
    assert len(a["escoltas"]) == 2
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    p = robot.p
    assert A.estado(p) == a
    A.paso(p, .1)
    A.paso(p, .1)
    assert sorted(q.nombre for q in p.personas if getattr(q, "_aliado_alienigena", None)) == ["Iriax", "Oru"]


def test_confirmar_o_no_y_guardia_sin_estrellas(robot):
    p = _partida(robot)
    _a_pie(p)
    A.menu(p)
    _elegir(robot, "Ayudar a los captores")
    robot.tecla(pygame.K_RETURN)
    assert not A.estado(p)
    _elegir(robot, "Ayudar a los captores")
    _elegir(robot, "Sí, colaborar")
    a = A.estado(p)
    assert a["entregados"] == ["mirador_puerto"] and not A.rescatar(p, "mirador_puerto")
    A.paso(p, .1)
    guardias = [q for q in p.personas if q.tag == "guardia_alienigena"]
    assert len(guardias) == 2 and p.j.estrellas == 0
    assert all(q.hostil and q.agresor and q.activo and q.salud > 100 for q in guardias)
    g = guardias[0]
    g.x, g.y, g.t_disparo = p.j.x + 4, p.j.y, 0.
    p.actualizar_personas(.1)
    assert g.ha_resistido and g.t_disparo > 0
    _poner(p, "enemigos_priorizan_policia")
    p.personas.append(Persona("policia", guardias[0].x, guardias[0].y))
    assert trucos_conflictos.objetivo(p, guardias[0]) is None
    A.paso(p, 140)
    assert [q for q in p.personas if q.tag == "guardia_alienigena"] == guardias
    for q in guardias:
        q.muerto = True
    A.paso(p, 10)
    assert len([q for q in p.personas if q.tag == "guardia_alienigena" and not q.muerto]) == 2


def test_pacifismo_permite_rescatar_y_bloquea_entrega(robot):
    p = _partida(robot, pacifismo=True)
    _a_pie(p)
    A.menu(p)
    assert not any(op.texto.startswith("Ayudar a los captores") for op in p.app.pila[-1].opciones)
    assert not A._entregar(p, "mirador_puerto")
    _elegir(robot, "Liberar a Iriax")
    assert A.estado(p)["confianza"] == 50


@pytest.mark.parametrize("impedimento", ["servidor", "interior", "lejos"])
def test_rescate_comprueba_el_estado_al_ejecutar(robot, impedimento):
    p = _partida(robot)
    _a_pie(p)
    A.menu(p)
    accion = next(o.accion for o in p.app.pila[-1].opciones if o.texto.startswith("Liberar"))
    if impedimento == "servidor":
        p.en_servidor = True
    elif impedimento == "interior":
        p.interior = p.lugares["mirador_puerto"]
    else:
        _a_pie(p, "desguace")
    accion()
    assert not A.estado(p)


def test_la_otra_ruta_no_revoca_la_lealtad_ni_anula_la_persecucion(robot):
    p = _partida(robot)
    _convertir(robot, p)
    _a_pie(p)
    A.rescatar(p, "mirador_puerto")
    _a_pie(p, "faro")
    assert A._entregar(p, "faro")
    a = A.estado(p)
    assert a["confianza"] == 50 and len(a["miembros"]) == 1
    assert A.pedir(p) and len(a["escoltas"]) == 1
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    p = robot.p
    a = A.estado(p)
    assert a["entregados"] == ["faro"] and a["rescatados"] == ["mirador_puerto"]
    A.paso(p, .1)
    assert any(q.tag == "guardia_alienigena" for q in p.personas)
    assert any(q.nombre == "Iriax" and NE.miembro(p, q) for q in p.personas)
