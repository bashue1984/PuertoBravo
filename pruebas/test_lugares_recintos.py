"""El GPS conserva la escena física y recupera una prisión huérfana."""
import copy

import pygame
import pytest

from juego import ciclo_vida as C, menus_juego as MJ, prision_prologo as PP
from juego.menus import Menu
from pruebas.test_prision_prologo import entrar
from pruebas.test_interiores_fisicos import preparar, abrir, elegir


def seleccionar(robot, p, ident):
    robot.tecla(pygame.K_m)
    elegir(robot, "Lugares y GPS")
    elegir(robot, "Todos los lugares")
    menu = p.app.pila[-1]
    menu.i = next(i for i, o in enumerate(menu.opciones)
                  if getattr(getattr(o, "lugar", None), "id", None) == ident)
    accion = menu.opciones[menu.i].accion
    robot.tecla(pygame.K_RETURN)
    return accion


def test_telefono_lugares_prision_conserva_controles_cuerpo_y_condena(robot):
    p, s = entrar(robot)
    antes = copy.deepcopy((p.dia, p.reloj, C.edad(p), p.jus_preso(), p.j.dinero))
    gente, xy = list(s.gente), s.xy
    seleccionar(robot, p, s.l.id)
    assert p.app.pila[-1] is s and p._combate_interior is s, "GPS_PRESERVES_PRISON"
    assert not s.terminada and s.gente == gente and s.xy == xy
    assert (p.dia, p.reloj, C.edad(p), p.jus_preso(), p.j.dinero) == antes
    robot.tecla(pygame.K_UP)
    robot.frames(3, mantener=(pygame.K_UP,), dt=.025)
    assert s.xy != xy
    robot.tecla(pygame.K_ESCAPE)
    assert isinstance(p.app.pila[-1], Menu) and s in p.app.pila
    assert "Tu condena" in p.app.pila[-1].titulo
    robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1] is s
    robot.tecla(pygame.K_m)
    assert any(o.texto == "Lugares y GPS" for o in p.app.pila[-1].opciones)


def test_gps_no_cierra_la_tienda_ni_duplica_dependiente(robot):
    p, l = preparar(robot)
    s = abrir(robot, p, l)
    q, xy = s._dependiente_fisico, s.xy
    bienes = copy.deepcopy((q.tr_bolsillo, p.j.dinero, p.j.encima))
    seleccionar(robot, p, l.id)
    assert p.app.pila[-1] is s and p._combate_interior is s
    assert s._dependiente_fisico is q and s.gente.count(q) == 1
    assert s.xy == xy and not s.terminada
    assert (q.tr_bolsillo, p.j.dinero, p.j.encima) == bienes


def test_callback_gps_caducado_no_cierra_otro_menu(robot):
    p, s = entrar(robot)
    accion = seleccionar(robot, p, s.l.id)
    robot.tecla(pygame.K_ESCAPE)
    menu = p.app.pila[-1]
    antes = copy.deepcopy((p.gps, p.dia, p.reloj, s.xy))
    accion()
    assert p.app.pila[-1] is menu and s in p.app.pila
    assert (p.gps, p.dia, p.reloj, s.xy) == antes


def test_fotograma_recupera_misma_prision_huerfana_sin_repetir_ingreso(robot):
    p, s = entrar(robot)
    s.xy = (48., 47.)
    q = s.gente[0]
    q.salud = 17
    q.tr_bolsillo = {"dinero": 19, "objetos": [{"id": "objeto_propio"}], "municion": 2}
    antes = copy.deepcopy((p.dia, p.reloj, C.edad(p), p.jus_preso(), q.tr_bolsillo))
    # Reproduce el estado publicado: la lista quitaba la escena sin cerrado.
    p.app.pila.remove(s)
    assert p.app.pila[-1] is p and p._combate_interior is s
    robot.frames(1, dt=.025)
    assert p.app.pila[-1] is s, "PRISON_ORPHAN_RECOVERY"
    assert p.app.pila.count(s) == 1 and p._combate_interior is s
    assert s.xy == (48., 47.) and q is s.gente[0] and q.salud == 17
    assert (p.dia, p.reloj, C.edad(p), p.jus_preso(), q.tr_bolsillo) == antes
    robot.tecla(pygame.K_ESCAPE)
    assert isinstance(p.app.pila[-1], Menu)


def test_prision_terminada_no_se_reattacha(robot):
    p, s = entrar(robot)
    p.app.pila.remove(s)
    s.cerrado()
    p._combate_interior = s
    assert PP.abrir(p)
    nueva = p.app.pila[-1]
    assert isinstance(nueva, PP.Escena) and nueva is not s
    assert s not in p.app.pila and s.terminada
    assert not nueva.terminada and p._combate_interior is nueva


def test_control_detecta_prision_huerfana_ignorada(robot, monkeypatch):
    original = PP.abrir
    def roto(p):
        if getattr(p, "_combate_interior", None) is not None:
            return True
        return original(p)
    monkeypatch.setattr(PP, "abrir", roto)
    with pytest.raises(AssertionError, match="PRISON_ORPHAN_RECOVERY"):
        test_fotograma_recupera_misma_prision_huerfana_sin_repetir_ingreso(robot)
