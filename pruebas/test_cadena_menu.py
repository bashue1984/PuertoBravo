"""Escuchar un rescate en el mapa no convierte al testigo en su autor."""
import copy

import pygame
import pytest

from juego import karma_vidas as K, mapas_ultratumba as M, ultratumba as U
from pruebas.test_181_justicia_carcel import _elegir, _textos
from pruebas.test_reproche_guia import _vidas, _despedir
from pruebas.test_ultratumba import _abrir, _ir


OFERTA = "Presenciar cómo Saúl ofrece ayuda a Lara"
NOTICIAS = "Noticias de rescates entre espíritus"


def _encuentro(robot):
    p, s = _abrir(robot)
    alumno, maestro, _ = _vidas(p)
    guia, objetivo = _despedir(p, maestro), _despedir(p, alumno)
    almas = U.consultar(p)["almas"]
    almas[guia].update(repara_ensenanza=True, rebelde=False)
    almas[objetivo].update(rebelde=False, enemiga=False)
    _ir(robot, s, M.ZONAS.index(almas[guia]["zona"]))
    return p, almas, guia, objetivo


def test_ver_la_ayuda_en_el_infierno_una_sola_vez(robot):
    p, almas, guia, objetivo = _encuentro(robot)
    m = p.app.pila[-1]
    assert _textos(robot).count(OFERTA) == 1
    m.i = _textos(robot).index(OFERTA)
    accion = m.opciones[m.i].accion
    balance = K.balance(p)
    robot.tecla(pygame.K_F1)
    assert "decide" in p.app.voz.registro[-1] and almas[objetivo]["reino"] == "infierno"
    _elegir(robot, OFERTA)
    assert "Lara" in p.app.voz.registro[-1] and "Saúl" in p.app.voz.registro[-1]
    assert almas[objetivo]["reino"] == "cielo" and OFERTA not in _textos(robot)
    accion()
    assert almas[guia]["karma_rescates"] == 2 and K.balance(p) == balance


@pytest.mark.parametrize("cambio", ["guia", "objetivo", "traslado"])
def test_una_opcion_antigua_no_ayuda_a_otro_espiritu(robot, cambio):
    p, almas, guia, objetivo = _encuentro(robot)
    accion = next(o.accion for o in p.app.pila[-1].opciones if o.texto == OFERTA)
    if cambio == "traslado":
        almas[objetivo]["reino"] = "cielo"
    else:
        clave = guia if cambio == "guia" else objetivo
        almas[clave] = dict(almas[clave])
    antes = copy.deepcopy(almas)
    accion()
    assert almas == antes
    if cambio == "traslado":
        assert OFERTA not in _textos(robot)


def test_noticias_en_m_de_la_ultima_a_la_primera_con_relectura(robot):
    p, _ = _abrir(robot)
    robot.tecla(pygame.K_m)
    assert NOTICIAS not in _textos(robot)
    robot.tecla(pygame.K_ESCAPE)
    noticias = [f"Rescate número {i}." for i in range(12)]
    U.consultar(p)["noticias_rescate"] = noticias[:]
    robot.tecla(pygame.K_m)
    _elegir(robot, NOTICIAS)
    assert _textos(robot) == [*reversed(noticias[-10:]), "Volver"]
    robot.tecla(pygame.K_RETURN)
    assert noticias[-1] in p.app.voz.registro[-1] and U.consultar(p)["noticias_rescate"] == noticias
