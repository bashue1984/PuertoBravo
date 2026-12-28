"""Los implementos de obra desde el asiento del conductor y en la mano."""
import copy

import pygame
import pytest

from juego import puesto_fijo
from pruebas.test_182_trucos import _enemigo, _partida, _poner


EQUIPO = (("fl_topadora", "obra_bola"), ("fl_excavadora", "obra_cazo"),
          ("fl_grua_obra", "obra_gancho"), ("fl_cargadora", "obra_horquilla"))


def _subir(p, modelo):
    p.app.pila[:] = [p]
    v = p.crear_vehiculo(modelo, *p.pos(), 0, None)
    p._subir(v, False)
    assert p.j.veh is v
    return v


@pytest.mark.parametrize("modelo,ident", EQUIPO)
@pytest.mark.parametrize("tecla", [pygame.K_LCTRL, pygame.K_RCTRL])
def test_implemento_de_serie_con_las_manos_libres(robot, modelo, ident, tecla):
    p = _partida(robot, trucos=False)
    p.j.arma = "punos"
    inventario = copy.deepcopy(p.j.armas)
    v = _subir(p, modelo)
    assert "Control" in robot.dicho()
    q = _enemigo(p, v.x + 2, v.y, salud=1000)
    robot.tecla(pygame.K_q)
    assert p.objetivo is q
    p.j.t_ataque = 0
    robot.tecla(tecla)
    assert p.j.t_ataque == p.armas_d[ident]["cadencia"]
    assert q.salud < 1000 and not p.j.estrellas
    salud = q.salud
    robot.tecla(tecla)
    assert q.salud == salud
    assert ident not in p.j.armas and p.j.armas == inventario and p.j.arma == "punos"


@pytest.mark.parametrize("modelo", ["sedan", "lancha", "avioneta", "ferro_tranvia", "fl_topadora"])
def test_portatil_pasa_del_inventario_al_vehiculo_y_vuelve(robot, modelo):
    p = _partida(robot)
    _poner(p, "armas_arrojadizas")
    p.dar_arma("obra_gancho")
    p.elegir_arma("obra_gancho")
    inventario = copy.deepcopy(p.j.armas)
    v = _subir(p, modelo)
    assert "enganchado" in robot.dicho()
    q = _enemigo(p, v.x + 2, v.y, salud=1000)
    p.objetivo = q
    p.j.t_ataque = 0
    robot.tecla(pygame.K_RCTRL)
    assert q.salud < 1000 and p.j.t_ataque == p.armas_d["obra_gancho"]["cadencia"]
    assert p.j.armas == inventario and not p.tru().get("arrojadas")
    p.salir_vehiculo()
    assert p.j.arma == "obra_gancho" and p.j.armas == inventario and "en la mano" in robot.dicho()
    assert p.j.veh is None and not getattr(v, "implemento", None)
    p.cfg["permitir_trucos"] = False
    p.j.t_ataque = 0
    q.x, q.y = p.pos()
    antes = q.salud
    robot.tecla(pygame.K_SPACE)
    assert q.salud < antes and p.j.armas == inventario


def test_el_techo_y_las_armas_normales_conservan_control(robot, monkeypatch):
    p = _partida(robot, trucos=False)
    _subir(p, "fl_topadora")
    p.dar_arma("obra_cazo")
    p.elegir_arma("obra_cazo")
    assert "enganchado" in robot.dicho()
    robot.tecla(pygame.K_0)
    perfil = puesto_fijo.perfil(p)
    assert perfil and perfil["tipo"] == "fuego"
    p.j.t_ataque = 0
    robot.tecla(pygame.K_LCTRL)
    assert p.j.t_ataque == perfil["cadencia"]
    robot.tecla(pygame.K_0)
    assert not puesto_fijo.techo(p)
    p.j.t_ataque = 0
    robot.tecla(pygame.K_RCTRL)
    assert p.j.t_ataque == p.armas_d["obra_cazo"]["cadencia"]
    p.dar_arma("pistola", 10)
    p.elegir_arma("pistola")
    monkeypatch.setattr(p.sis.ventanillas, "antes_de_disparar", lambda: True)
    antes = p.j.armas["pistola"]["cargador"]
    p.j.t_ataque = 0
    robot.tecla(pygame.K_LCTRL)
    assert p.j.armas["pistola"]["cargador"] == antes - 1


def test_se_respeta_el_blanco_la_altura_y_el_vehiculo_propio(robot):
    p = _partida(robot)
    p.j.arma = "punos"
    v = _subir(p, "fl_topadora")
    objetivo = p.crear_vehiculo("sedan", v.x + 40, v.y, 0, None)
    objetivo.hostil = True
    q = _enemigo(p, v.x, v.y)
    suya, mia = objetivo.salud, v.salud
    for blanco in (objetivo, v):
        p.objetivo = blanco
        p.j.t_ataque = 0
        robot.tecla(pygame.K_RCTRL)
        assert q.salud == 60 and objetivo.salud == suya and v.salud == mia
    p.objetivo = objetivo
    _poner(p, "alcance_mapa")
    p.j.t_ataque = 0
    robot.tecla(pygame.K_LCTRL)
    assert objetivo.salud < suya and v.salud == mia and q.salud == 60


@pytest.mark.parametrize("motivo", ("pacifismo", "pasajero", "averia", "servidor", "desarmado", "ajeno"))
def test_no_se_preste_el_implemento_a_otro_actor(robot, motivo):
    p = _partida(robot, trucos=False)
    p.dar_arma("obra_horquilla")
    p.elegir_arma("obra_horquilla")
    v = _subir(p, "sedan")
    q = _enemigo(p, v.x, v.y, salud=1000)
    p.objetivo = q
    p.j.t_ataque = 0
    if motivo == "pacifismo":
        p.cfg["pacifismo"] = True
    elif motivo == "pasajero":
        p.pasajero = object()
    elif motivo == "averia":
        v.salud = 0
    elif motivo == "servidor":
        p.en_servidor = True
    elif motivo == "desarmado":
        del p.j.armas["obra_horquilla"]
    else:
        p._cm_autor_npc = q
    try:
        p.atacar()
        assert q.salud == 1000 and p.j.t_ataque == 0 and not getattr(q, "provocado", False)
    finally:
        p.en_servidor, p.pasajero, p._cm_autor_npc = False, None, None
