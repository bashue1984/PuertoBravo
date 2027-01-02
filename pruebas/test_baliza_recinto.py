"""La guía interior conserva la identidad y nunca toca la ruta de la calle."""
import math

import pygame

from juego.entidades import Objeto
from pruebas.test_182_trucos import _poner
from pruebas.test_combate_interiores import abrir, ocupante, preparar
from pruebas.test_paseo_recinto import recorrer
from pruebas.test_radar_recinto import _tab


def _sala(robot):
    p, _ = preparar(robot)
    l = next(l for l in p.mundo.lugares.values()
             if l.tipo in ("bar", "comida", "tienda") and not p.sis.interiores_fisicos.tiene_plano(l))
    # Un mod que declara un plano incompleto conserva la sala sin mobiliario ni puntos.
    p.datos = dict(p.datos, interiores_fisicos=[{"lugar": l.id, "mapa": l.mapa}])
    p.j.x, p.j.y = l.x, l.y
    q = ocupante(p, l, "civil")
    s = abrir(p, l)
    assert s.mundo.plano is None
    return p, s, q


def _marcar(robot, s, objeto):
    for _ in range(50):
        if _tab(robot, s) is objeto:
            break
    robot.tecla(pygame.K_b)
    assert s.paseo.baliza is objeto
    assert s._eleccion["origen"] == "b"


def test_sala_sin_plano_b_y_u_hasta_objeto_sin_trucos(robot):
    p, s, q = _sala(robot)
    fuera = p.gps = {"dest": (777., 222.)}
    suelto = Objeto("dinero", "Ficha del club", 58., 53.)
    s.objetos.append(suelto)
    p.cfg["permitir_trucos"] = False
    _marcar(robot, s, suelto)
    inicio = s.xy
    robot.tecla(pygame.K_BACKQUOTE)
    assert s.xy == inicio
    recorrer(robot, s, (suelto.x, suelto.y))
    assert not s.paseo.activo
    assert suelto in s.objetos and p.gps is fuera
    robot.tecla(pygame.K_RETURN)
    assert suelto not in s.objetos


def test_sala_con_persona_sigue_y_salta_a_la_posicion_actual(robot):
    p, s, q = _sala(robot)
    _poner(p, "teletransporte_u")
    s.posiciones[q] = 58., 48.
    _marcar(robot, s, q)
    robot.tecla(pygame.K_u)
    robot.frames(2)
    assert s.paseo.activo
    s.posiciones[q] = 40., 51.
    robot.frames(2)
    assert math.dist(s.paseo.ruta[-1], s.posiciones[q]) < .5
    destino = s.posiciones[q]
    robot.tecla(pygame.K_BACKQUOTE)
    assert s.xy == destino and not s.paseo.activo
    with s.contexto():
        assert s.objetivo_radar() == (True, q)


def test_ningun_homonimo_reemplaza_un_objeto_que_desaparece(robot):
    p, s, _ = _sala(robot)
    _poner(p, "teletransporte_u")
    a = Objeto("dinero", "Ficha", 57., 53.)
    b = Objeto("dinero", "Ficha", 46., 59.)
    s.objetos.extend([a, b])
    _marcar(robot, s, a)
    robot.tecla(pygame.K_u)
    assert s.paseo.activo
    s.objetos.remove(a)
    antes = s.xy
    robot.frames(2)
    robot.tecla(pygame.K_BACKQUOTE)
    assert not s.paseo.activo and s.xy == antes
    _marcar(robot, s, b)
    robot.tecla(pygame.K_u, pygame.KMOD_SHIFT)
    assert s.xy == (b.x, b.y) and b in s.objetos


def test_sin_destino_y_con_q_en_sala_sin_plano(robot):
    p, s, _ = _sala(robot)
    _poner(p, "teletransporte_u")
    for tecla in (pygame.K_b, pygame.K_u, pygame.K_BACKQUOTE):
        p.app.voz.registro.clear()
        robot.tecla(tecla)
        assert "Tabulador" in robot.dicho()
    robot.tecla(pygame.K_q, pygame.KMOD_SHIFT)
    assert s.objetivo is not None
    robot.tecla(pygame.K_b)
    assert s.paseo.baliza is s.objetivo
    robot.tecla(pygame.K_BACKQUOTE)
    assert s.xy == s.posiciones[s.objetivo]
