"""La pulsación activa el combate de práctica una vez, sin desviar el ataque a terceros."""
import copy

import pygame
import pytest

from juego import entrenamiento_nucleo
from pruebas.test_182_trucos import _poner
from pruebas.test_nucleo_leal import miembro, partida, persona
from pruebas.test_pactos_penal import amor, escena


@pytest.fixture
def golpes(monkeypatch):
    recibidos = []

    def registrar(p, autor, victima, dano, arma):
        recibidos.append((autor, victima, dano, arma))
        return True

    monkeypatch.setattr(entrenamiento_nucleo, "golpe", registrar)
    return recibidos


@pytest.mark.parametrize("arma", ["punos", "pistola", "lanzacohetes", "granada", "navaja"])
def test_espacio_identifica_arma_sin_dano_municion_ni_desvio(robot, golpes, arma):
    p = partida(robot, trucos=False)
    amigo = miembro(p)
    otro = persona(p, nombre=amigo.nombre)
    if arma != "punos":
        p.dar_arma(arma, 4)
    p.objetivo, p.j.arma, p.j.t_ataque = amigo, arma, 0
    antes = p.j.salud, amigo.salud, otro.salud, copy.deepcopy(p.j.armas)
    robot.tecla(pygame.K_SPACE)
    assert golpes == [(p.j, amigo, p.arma()["dano"], arma)]
    assert antes == (p.j.salud, amigo.salud, otro.salud, p.j.armas)
    assert not p.explosiones and p.objetivo is amigo
    assert not amigo.hostil and not otro.hostil


def test_sostenido_respeta_cadencia_incluso_con_ataques_manuales(robot, golpes):
    p = partida(robot)
    _poner(p, "ataques_manuales_libres")
    p.objetivo, p.j.arma, p.j.t_ataque = miembro(p), "punos", 0
    robot.tecla(pygame.K_SPACE)
    robot.tecla(pygame.K_SPACE)
    assert len(golpes) == 2
    p.app.teclas.add(pygame.K_SPACE)
    try:
        p.actualizar_combate(p.arma()["cadencia"] * .5)
        assert len(golpes) == 2
        p.actualizar_combate(p.arma()["cadencia"] * .6)
        assert len(golpes) == 3
    finally:
        p.app.teclas.discard(pygame.K_SPACE)


def test_q_selecciona_por_cuerpo_y_no_dispara_si_no_hay_asalto(robot):
    p = partida(robot)
    _poner(p, "categorias_objetivo")
    p.tru()["cat_objetivo"] = "personas"
    q = miembro(p)
    tercero = persona(p, nombre=q.nombre)
    tercero.x += 1.
    p.dar_arma("lanzacohetes", 4)
    p.j.arma = "lanzacohetes"
    robot.tecla(pygame.K_q)
    assert p.objetivo is q
    antes = copy.deepcopy(p.j.armas), p.j.salud, q.salud, tercero.salud
    p.cfg["entrenamiento_nucleo"] = False
    robot.tecla(pygame.K_SPACE)
    assert not getattr(p.sis.nucleo, "asalto", None) and not p.explosiones
    p.cfg["entrenamiento_nucleo"] = True
    robot.tecla(pygame.K_SPACE)
    r = p.sis.nucleo.asalto
    assert r.pareja == (p.j, q) and r.puntos[1] == 55
    assert p.objetivo is q and not p.explosiones
    assert antes == (p.j.armas, p.j.salud, q.salud, tercero.salud)
    assert not tercero.hostil and not q.hostil


def test_automatica_con_control_no_duplica_el_golpe_en_vehiculo(robot, golpes):
    p = partida(robot, disparo_alterno=False)
    _poner(p, "ataques_manuales_libres", "velocidad_mundo")
    p.tru()["velocidad"] = 0
    v = p.crear_vehiculo("sedan", *p.pos(), 0)
    p._subir(v, False, callar=True)
    p.cfg["ventanillas"] = "realista"
    p.dar_arma("uzi", 80)
    p.objetivo, p.j.arma, p.j.t_ataque = miembro(p), "uzi", 0
    antes = p.j.armas["uzi"]["cargador"]
    robot.tecla(pygame.K_RCTRL)
    assert v.ventanillas and not golpes
    robot.tecla(pygame.K_LCTRL)
    robot.tecla(pygame.K_RCTRL)
    assert golpes == [(p.j, p.objetivo, p.arma()["dano"], "uzi")]
    robot.frames(20, mantener=(pygame.K_RCTRL,), dt=.02)
    assert 5 <= len(golpes) <= 6
    assert p.j.armas["uzi"]["cargador"] == antes


def test_solo_ataque_deliberado_con_blanco_vivo_visible_y_al_alcance(robot, golpes):
    p = partida(robot)
    q = miembro(p)
    p.objetivo, p.j.arma, p.j.t_ataque = q, "punos", 0
    p.danar_persona(q, 40.)
    p.herir_por_otro(q, 40., miembro(p))
    p.danar_jugador(40., (q.x, q.y), atacante=q)
    p.cfg["pacifismo"] = True
    p.atacar()
    p.cfg["pacifismo"] = False
    p.personas.remove(q)
    p.atacar()
    p.personas.append(q)
    q._visita_local = "dentro"
    p.atacar()
    q._visita_local = ""
    q.x += 40.
    p.atacar()
    assert not golpes
    _poner(p, "alcance_mapa")
    p.atacar()
    assert golpes == [(p.j, q, p.arma()["dano"], "punos")]


def test_pareja_penal_protegida_solo_entrena_si_es_del_nucleo(robot):
    p, s, g, otra, interno = escena(robot)
    amor(p, g, 100)
    p.j.arma, p.j.t_ataque = "punos", 0
    with s.contexto():
        sitio = p.pos()
    s.objetivo, s.posiciones[g] = g, sitio
    robot.tecla(pygame.K_SPACE)
    assert not getattr(p.sis.nucleo, "asalto", None)
    with s.contexto():
        assert p.sis.nucleo.agregar(g)
    robot.tecla(pygame.K_SPACE)
    assert p.sis.nucleo.asalto.pareja == (p.j, g)
    assert not g.hostil and not otra.hostil and not interno.muerto
