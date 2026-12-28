"""La confianza de cada guardia y su lealtad sobreviven a alarmas, reingresos y rupturas."""
import copy

import pygame
import pytest

from juego import identidad_prision as IP, justicia as J, nucleo_estado as NE, pactos_penal
from pruebas.test_181_justicia_carcel import _elegir, _textos
from pruebas.test_pactos_penal import escena, amor
from pruebas.test_poblacion_prision import guardias


def hablar(robot, s, q):
    s.objetivo = q
    robot.tecla(pygame.K_j)
    assert robot.app.pila[-1].titulo == q.nombre


def invitacion(q):
    return "Invitar al núcleo: " + q.nombre


def test_confianza_sin_pareja_una_vez_por_dia(robot):
    p, s, g, otro, i = escena(robot)
    p.cfg["adultos"] = p.cfg["pareja_familiar"] = False
    n = J.AJ.entero("charla_confianza")
    p.jus_sumar_confianza(g.prision_id, 99 - n)
    hablar(robot, s, g)
    for _ in range(2):
        _elegir(robot, "Charlar con")
        assert p.jus_confianza(g.prision_id) == 99
        assert invitacion(g) not in _textos(robot)
    robot.tecla(pygame.K_ESCAPE)
    p.dia += 1
    hablar(robot, s, g)
    _elegir(robot, "Charlar con")
    assert p.jus_confianza(g.prision_id) == 100 and not p.jus_confianza(otro.prision_id)
    assert invitacion(g) in _textos(robot)
    _elegir(robot, invitacion(g))
    assert IP.del_nucleo(p, g.prision_id) and IP.clave(g.prision_id) not in p.j.relaciones
    assert not IP.del_nucleo(p, otro.prision_id) and p.jus_preso() is s.ingreso
    assert invitacion(g) not in _textos(robot)


@pytest.mark.parametrize("campo,valor", [("afinidad", 100), ("amor", 104), ("afecto", 100), ("confianza", 100)])
def test_invitacion_por_un_solo_vinculo_y_revalidacion(robot, campo, valor):
    p, s, g, otro, i = escena(robot)
    r = p.relacion(IP.clave(otro.prision_id))
    r[campo] = valor
    hablar(robot, s, otro)
    assert invitacion(otro) in _textos(robot)
    r[campo] = 99
    _elegir(robot, invitacion(otro))
    assert not IP.del_nucleo(p, otro.prision_id)
    robot.tecla(pygame.K_ESCAPE)
    r[campo] = valor
    hablar(robot, s, otro)
    _elegir(robot, invitacion(otro))
    assert NE.ficha(p, otro)["vida"] is IP.expediente(p, otro.prision_id)["cuerpo"]
    assert NE.ficha(p, otro)["prision_id"] == otro.prision_id and not NE.miembro(p, g)


def test_no_admite_guardia_hostil_caido_o_fuera_del_recinto(robot):
    p, s, g, otro, i = escena(robot)
    amor(p, g, 100)
    assert not p.sis.nucleo.agregar(g)
    with s.contexto():
        g.hostil = True
        assert not p.sis.nucleo.agregar(g)
        g.hostil = False
        g.ko = 20
        assert not p.sis.nucleo.agregar(g)
        g.ko = 0
        assert p.sis.nucleo.agregar(g) and not p.sis.nucleo.agregar(g)
    assert len(NE.miembros(p)) == 1


def test_lealtad_tras_ruptura_alarma_y_carga_con_hostilidad_antigua(robot):
    p, s, g, otro, i = escena(robot)
    p.jus_sumar_confianza(g.prision_id, 100)
    arma, salud = g.arma, g.salud
    hablar(robot, s, g)
    _elegir(robot, invitacion(g))
    robot.tecla(pygame.K_ESCAPE)
    amor(p, g, 10, "despecho")
    p.jus_sumar_confianza(g.prision_id, -100)
    assert pactos_penal.acordar(p) is False
    with s.contexto():
        p.danar_persona(g, 30.)
        assert g.salud == salud and g.arma == arma and not otro.hostil
        s.alertar_guardias(otro, aislamiento=True)
        assert otro.hostil and not g.hostil
        g.hostil = g.agresor = g.provocado = g.prision_aislamiento = True
        g.estado, g.tipo = "ataca", "enemigo"
        s.turno_prision(g, .1)
        assert not (g.hostil or g.agresor or g.provocado or g.prision_aislamiento)
        assert g.tipo == "civil" and g.estado == "quieto"
    g.hostil = g.prision_aislamiento = True
    g.estado = "ataca"
    s.parte = {"guardia": g.prision_id, "aislamiento": True}
    s.guardar_fuera_de_turno()
    p.app.empezar_partida(copy.deepcopy(p.a_dict()))
    nuevo = p.app.partida
    sala = nuevo.app.pila[-1]
    aliado, rival = guardias(sala)
    assert IP.del_nucleo(nuevo, g.prision_id) and NE.miembro(nuevo, aliado)
    assert len(NE.miembros(nuevo)) == 1 and aliado.arma == arma
    assert sala.parte is None and rival.hostil
    assert aliado.tipo == "civil" and aliado.estado == "quieto"
    assert not (aliado.hostil or aliado.provocado or aliado.prision_aislamiento)
    hablar(robot, sala, aliado)
    assert invitacion(aliado) not in _textos(robot)
