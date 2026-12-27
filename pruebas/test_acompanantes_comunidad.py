"""La escolta de Tomás, la compañía al viajar y las llaves de vehículos de oficio."""
import pygame
import pytest

from juego import menus_juego, menus_trucos
from juego.entidades import Persona
from juego.menus import Menu
from pruebas.test_182_trucos import _partida, _poner, _elegir
from pruebas.test_240_fallos_foro_1810 import _ante, _texto


def _tomas(p):
    m, paso = next((m, s) for m in p.datos["misiones"] for s in m["pasos"]
                   if s.get("tipo") == "escoltar" and s.get("lugar") == "mirador_puerto" and s.get("destino") == "hospital")
    p.iniciar_mision(dict(m, pasos=[dict(paso), {"tipo": "ir", "lugar": "mirador_puerto"}], requiere=[]))
    e = p.mision["escolta"]
    assert not e["contigo"]
    return e


def _recoger(p, e):
    p.teletransportar(e["x"] + 2, e["y"])
    p.actualizar_mision(.03)
    assert e["contigo"] and p.gps


@pytest.mark.parametrize("activado", [False, True])
def test_teletransporte_hospital_solo_con_una_escolta_que_ya_te_sigue(robot, activado):
    p = _partida(robot)
    _poner(p, "teletransporte_u")
    if activado:
        _poner(p, "teletransporte_acompanantes")
    e = _tomas(p)
    inicio = e["x"], e["y"]
    hospital = p.lugares["hospital"]
    p.gps_a_lugar(hospital, callar=True)
    robot.tecla(pygame.K_BACKQUOTE)
    assert (e["x"], e["y"]) == inicio and not e["contigo"]
    _recoger(p, e)
    robot.tecla(pygame.K_BACKQUOTE)
    assert p._cerca_lugar(hospital, *p.pos(), 9)
    assert (e["x"], e["y"]) == (p.pos() if activado else inicio)
    assert p.mision["paso"] == 0
    p.actualizar_mision(.03)
    assert p.mision["paso"] == int(activado)


def test_cambio_de_localidad_conserva_la_escolta_y_el_destino(robot, monkeypatch):
    p = _partida(robot)
    _poner(p, "teletransporte_acompanantes")
    e = _tomas(p)
    _recoger(p, e)
    destino = p.lugares["mf_desguace"]
    monkeypatch.setattr(menus_juego, "lista_lugares", lambda partida, ir, titulo: ir(destino))
    menus_trucos._ir_a_lugar(p, {})
    assert p.mundo.id == destino.mapa
    assert p.mision["escolta"] is e and e["contigo"] and not p.mision["pendiente"]
    assert (e["x"], e["y"]) == p.pos() and p.gps["final"] == "hospital"
    p.actualizar_mision(.03)
    assert p.mision["paso"] == 0


def test_el_paseo_no_da_metros_ni_recluta_a_quienes_esperan(robot):
    p = _partida(robot)
    _poner(p, "teletransporte_u", "teletransporte_acompanantes")
    antes = p.pos()
    p.acompanante = a = dict(x=antes[0], y=antes[1], px=antes[0], py=antes[1], metros=22)
    aliado, perro, espera, civil = [Persona(t, *antes, "Persona") for t in ("aliado", "perro", "aliado", "civil")]
    espera.espera = antes
    p.personas.extend([aliado, perro, espera, civil])
    p.gps_a_lugar(p.lugares["hospital"], callar=True)
    robot.tecla(pygame.K_BACKQUOTE)
    assert p.pos() != antes and (a["x"], a["y"]) == (a["px"], a["py"]) == p.pos() and a["metros"] == 22
    assert (aliado.x, aliado.y) == (perro.x, perro.y) == p.pos()
    assert (espera.x, espera.y) == (civil.x, civil.y) == antes


@pytest.mark.parametrize("primera", [True, False])
def test_f_a_distancia_pide_el_camion_del_desguace_para_trabajar(robot, primera):
    p = _partida(robot)
    _poner(p, "entrar_en_cualquiera", "trabajar_buscado")
    p.cfg["pacifismo"] = True
    v = _ante(p, p.lugares["desguace"])
    p.j.estrellas = 1
    p.j.stats["serv_camion"] = 0 if primera else 1
    p.j.x, p.j.y = p.mundo.punto_libre(v.x + 50, v.y)
    p.objetivo = v
    robados = p.j.stats["vehiculos_robados"]
    robot.tecla(pygame.K_f)
    if primera:
        assert isinstance(p.app.pila[-1], Menu) and p.j.veh is None and v.cerrado
        _texto(robot, "Empezar un turno").accion()
        assert p.trabajo["veh"] is v and p.trabajo["tipo"] == "camion"
    assert p.j.veh is v and v.de_trabajo and not v.cerrado and not getattr(v, "robado", False)
    assert p.j.stats["vehiculos_robados"] == robados and not p.forzando and p.j.estrellas == 1


@pytest.mark.parametrize("destino", ["local", "banco"])
def test_los_atajos_a_sucesos_reunen_al_acompanante(robot, destino):
    p = _partida(robot)
    _poner(p, "teletransporte_acompanantes")
    antes = p.pos()
    p.acompanante = a = dict(x=antes[0], y=antes[1], px=antes[0], py=antes[1], metros=0)
    menus_trucos._provocar_suceso(p, {})
    _elegir(robot, "Atracar el " + destino)
    assert p.pos() != antes and (a["x"], a["y"]) == p.pos() and a["metros"] == 0
