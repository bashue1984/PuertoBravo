"""La invitación a salir no cambia el contrato del guardia ni duplica su cuerpo."""
import json

import pygame
import pytest

from juego import combate_interiores as CI, identidad_prision as IP, visita_guardia as VG
from pruebas.test_181_justicia_carcel import _elegir, _textos
from pruebas.test_guardias_nucleo import hablar
from pruebas.test_mensajes_pareja import _casar
from pruebas.test_poblacion_prision import guardias
from pruebas.test_regreso_monteferro import visitar
from pruebas.test_visita_guardia import _iris, _llamar, _unica


INVITAR = "Pedirle que salga contigo fuera de servicio"
CANCELAR = "Cancelar la salida fuera de servicio"


def _preguntar(robot, p, ident):
    l = p.lugares["mf_prision"]
    p.teletransportar(l.x, l.y)
    s = visitar(robot, p, l)
    iris, = [q for q in guardias(s) if q.prision_id == ident]
    hablar(robot, s, iris)
    boton, = [op for op in p.app.pila[-1].opciones if op.texto == INVITAR]
    _elegir(robot, INVITAR)
    assert CANCELAR in _textos(robot) and INVITAR not in _textos(robot)
    assert IP.expediente(p, ident)["decision_guardia"] == "se_queda"
    assert iris in s.gente and iris not in p.personas
    return boton


def _salir(robot):
    robot.tecla(pygame.K_ESCAPE)
    robot.tecla(pygame.K_ESCAPE)


def test_repetir_la_salida_sin_dejar_el_puesto_ni_duplicar_el_cuerpo(robot):
    p, ident = _iris(robot)
    for _ in range(2):
        p.reloj = 19 * 60
        boton = _preguntar(robot, p, ident)
        _salir(robot)
        q = _unica(p, ident)
        assert q.dinero == 1234
        boton.accion()
        VG.relevo(p, 0)
        assert _unica(p, ident) is q
        p.reloj = 6 * 60
        VG.relevo(p, 1)
        assert q not in p.personas and IP.expediente(p, ident)["decision_guardia"] == "se_queda"
        assert "un beso y un abrazo" not in robot.dicho()


def test_espera_al_fin_del_turno_tras_recargar_y_no_descuenta_el_tiempo_anterior(robot):
    p, ident = _iris(robot)
    p.reloj = 9 * 60
    _preguntar(robot, p, ident)
    _salir(robot)
    assert IP.disponible(p, ident)
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    p = p.app.partida
    p.reloj = 18 * 60
    p.eventos.emitir("tiempo", minutos=9 * 60, dt=0.)
    q = _unica(p, ident)
    p.reloj = 5 * 60
    VG.relevo(p, 11 * 60)
    assert _unica(p, ident) is q
    p.reloj = 6 * 60
    VG.relevo(p, 60)
    assert q not in p.personas and IP.disponible(p, ident)


def test_invitar_a_la_esposa_durante_la_condena_respeta_el_ingreso_y_la_salida(robot):
    p, s, iris = _casar(robot)
    ident, p.j.semilla = iris.prision_id, 1
    hablar(robot, s, iris)
    _elegir(robot, "Pedirle que salga contigo de la prisión")
    _elegir(robot, INVITAR)
    robot.tecla(pygame.K_ESCAPE)
    VG.relevo(p, 0)
    assert p.jus_preso() and iris in s.gente and IP.disponible(p, ident)
    p.jus_fuga_hecha()
    CI.antes_transicion(p)
    p.sis.infancia.bloquear()
    assert not p.jus_preso()
    q = _unica(p, ident)
    assert q._vida_social_id == p.j.pareja == IP.clave(ident)
    p.reloj = 6 * 60
    VG.relevo(p, 1)
    assert q not in p.personas and IP.disponible(p, ident)
    assert IP.expediente(p, ident)["decision_guardia"] == "se_queda"
    assert "un beso y un abrazo" in robot.dicho()


def test_cancelar_por_telefono_no_anula_el_empleo(robot):
    p, ident = _iris(robot)
    p.reloj = 12 * 60
    _preguntar(robot, p, ident)
    _salir(robot)
    _llamar(robot, p)
    _elegir(robot, CANCELAR)
    assert CANCELAR not in _textos(robot)
    p.reloj = 19 * 60
    VG.relevo(p, 420)
    assert IP.disponible(p, ident) and IP.expediente(p, ident)["decision_guardia"] == "se_queda"


@pytest.mark.parametrize("animo,amistad", [(25, False), (75, False), (25, True)])
def test_despedida_de_iris_reconoce_a_su_pareja_y_sus_limites(robot, animo, amistad):
    p, s, iris = _casar(robot)
    ident = iris.prision_id
    IP.expediente(p, ident)["decision_guardia"] = "se_queda"
    p.jus_fuga_hecha()
    CI.antes_transicion(p)
    p.sis.infancia.bloquear()
    p.reloj = 19 * 60
    _llamar(robot, p)
    _elegir(robot, "Invitar a pasar el rato")
    q = _unica(p, ident)
    q.ficha["solo_amigos"] = amistad
    p.j.animo = animo
    p.reloj = 6 * 60
    VG.relevo(p, 1)
    assert q not in p.personas
    assert ("un beso y un abrazo" in robot.dicho()) == (not amistad)
    consuelo = animo < 40 and not amistad
    assert ("te recuerda por telepatía" in robot.dicho()) == consuelo
    assert (p.j.animo > animo) == consuelo
    assert p.j.pareja == IP.clave(ident) and IP.expediente(p, ident)["decision_guardia"] == "se_queda"


def test_llamar_antes_del_relevo_permite_reservar_sin_renuncia(robot):
    p, ident = _iris(robot)
    p.reloj = 8 * 60
    _llamar(robot, p)
    _elegir(robot, INVITAR)
    assert CANCELAR in _textos(robot) and IP.disponible(p, ident)
    assert IP.expediente(p, ident)["decision_guardia"] == "se_queda"
    p.reloj = 19 * 60
    VG.relevo(p, 0)
    assert _unica(p, ident).dinero == 1234
