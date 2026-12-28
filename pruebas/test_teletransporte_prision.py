"""El atajo de la calle actúa solo en el plano de Monteferro."""
import pygame
import pytest

from juego import identidad_prision as IP, seleccion_robo
from pruebas.test_182_trucos import _poner
from pruebas.test_plano_prision import _adulto
from pruebas.test_poblacion_prision import entrar_modulo, guardias
from pruebas.test_regreso_monteferro import escapar, visitar


def preparar(robot, modo):
    if modo == "vehiculo":
        p, l = escapar(robot)
        v = p.crear_vehiculo("sedan", l.x, l.y, 0, None)
        p._subir(v, False)
        _poner(p, "edificios_desde_vehiculo")
        s = visitar(robot, p, l)
    else:
        p, s = entrar_modulo(robot) if modo == "prologo" else _adulto(robot)
    p.cfg["permitir_trucos"] = True
    p.cfg["pacifismo"] = False
    s.ronda = False
    s.xy = (50., 44.)
    for i, g in enumerate(guardias(s)):
        s.posiciones[g] = (52. + i, 47.)
    seleccion_robo.anotar(p, p.j.veh or s.l, "q")
    calle = p._seleccion_explicita
    assert s.alertar_guardias(guardias(s)[0])
    robot.tecla(pygame.K_q)
    assert s.objetivo in guardias(s)
    assert p._seleccion_explicita is calle
    return p, s, s.objetivo


@pytest.mark.parametrize("modo", ["prologo", "adulto", "vehiculo"])
def test_q_y_acento_llegan_al_guardia_sin_mover_la_calle(robot, modo):
    p, s, g = preparar(robot, modo)
    _poner(p, "teletransporte_u")
    calle = p.gps = {"dest": (120., 225.)}
    fuera = p.pos(), p.mundo, p.objetivo, p.j.veh, p.j.dinero
    robot.tecla(pygame.K_BACKQUOTE)
    assert s.xy == s.posiciones[g]
    assert g.nombre in robot.dicho()
    assert p.gps is calle and (p.pos(), p.mundo, p.objetivo, p.j.veh, p.j.dinero) == fuera
    assert p.app.pila[-1] is s and g in s.gente


@pytest.mark.parametrize("modo", ["prologo", "vehiculo"])
def test_mayus_y_acento_convierten_solo_al_guardia_fijado(robot, modo):
    p, s, g = preparar(robot, modo)
    _poner(p, "teletransporte_u", "convertir_vehiculo")
    xy, veh, dinero = s.xy, p.j.veh, p.j.dinero
    radar = p.radar_lista
    robot.tecla(pygame.K_BACKQUOTE, pygame.KMOD_SHIFT, unicode="¬")
    assert g not in s.gente and not g.muerto and not IP.disponible(p, g.prision_id)
    assert p.radar_lista is radar
    assert s.xy == xy and p.j.veh is veh and p.j.dinero > dinero
    despues = p.j.dinero
    robot.tecla(pygame.K_BACKQUOTE, pygame.KMOD_SHIFT, unicode="¬")
    assert p.j.dinero == despues and p.j.veh is veh and s.xy == xy


def test_interno_vivo_atajo_desactivado_puerta_y_objetivo_caducado(robot):
    p, s = entrar_modulo(robot)
    p.cfg["permitir_trucos"] = True
    s.ronda = False
    q = next(q for q in s.gente if not q.prision_guardia)
    s.objetivo = q
    antes = s.xy
    s.posiciones[q] = (60., 50.)
    robot.tecla(pygame.K_BACKQUOTE)
    assert s.xy == antes
    _poner(p, "teletransporte_u")
    robot.tecla(pygame.K_BACKQUOTE, pygame.KMOD_CTRL)
    assert s.xy == antes
    robot.tecla(pygame.K_BACKQUOTE)
    assert s.xy == (60., 50.)
    s.posiciones[q] = (40., 32.)
    robot.tecla(pygame.K_BACKQUOTE)
    assert s.xy == (60., 50.)
    s.ingreso["puerta_forzada"] = True
    robot.tecla(pygame.K_BACKQUOTE)
    assert s.xy == (40., 32.)
    q.muerto = True
    s.posiciones[q] = (50., 42.)
    robot.tecla(pygame.K_BACKQUOTE)
    assert s.xy == (40., 32.)
