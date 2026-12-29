"""El regalo se conduce, se sumerge y se usa sin activar trucos, también en partidas anteriores."""
import json

import pygame
import pytest

from juego import agua_libre as agua, alianza_alienigena as A, nave_alienigena as N
from pruebas.ayudas import elegir
from pruebas.test_agua_libre import _junto, _puerto
from pruebas.test_nave_alienigena import _con_aliados


def recibir(robot, real=True):
    p = _con_aliados(robot)
    p.cfg["vida_realista"] = True
    p.cfg["vuelo_real"] = real
    antes = p.j.dinero
    A.menu(p)
    elegir(robot, "Aceptar el inodoro orbital de regalo")
    v, = p.mis_vivos()
    assert v.modelo["id"] == N.INODORO and v.propio and p.j.dinero == antes
    robot.tecla(pygame.K_f)
    assert p.j.veh is v
    return p, v


def test_alianza_anterior_no_pierde_el_regalo(robot):
    p = _con_aliados(robot)
    p.j.comunidad.nucleo["naves_recibidas"] = [N.ID, N.PLATILLO, N.LANZADERA]
    robot.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    p = robot.p
    A.menu(p)
    elegir(robot, "Aceptar el inodoro orbital de regalo")
    assert p.j.comunidad.nucleo["naves_recibidas"] == list(N.FLOTA)
    assert p.mis_vivos()[0].modelo["id"] == N.INODORO


@pytest.mark.parametrize("real", [True, False])
def test_despegar_amerizar_y_bucear(robot, real):
    p, v = recibir(robot, real)
    puerto = _puerto(p)
    _junto(p, puerto)
    assert "Zarpar con " + v.nombre in p.pista_de_llegada(puerto)
    robot.tecla(pygame.K_RETURN)
    elegir(robot, "Zarpar con")
    assert agua.en_agua(p) and p.j.veh is v and agua.puede_sumergir(p, v)
    robot.tecla(pygame.K_d)
    for _ in range(100):
        robot.frames(1, dt=.1)
        if v.fase == "vuelo":
            break
    assert v.fase == "vuelo" and v.alt > 0 and not agua.en_agua(p)
    robot.tecla(pygame.K_f)
    for _ in range(100):
        robot.frames(1, dt=.1)
        if v.fase == "tierra":
            break
    assert p.j.veh is v and agua.en_agua(p), (v.fase, v.alt, v.vel)
    robot.tecla(pygame.K_x)
    robot.frames(5)
    assert agua.profundidad(v) > 0 and v.alt < 0
    aire = p.aire
    agua.paso(p, 80)
    assert p.aire == aire and agua.profundidad(v) > 0
    assert not p.truco("sumergir_vehiculos") and not p.truco("navegar_con_cualquiera")


def test_bano_sumergido_guardar_y_atracar(robot):
    p, v = recibir(robot)
    puerto = _puerto(p)
    _junto(p, puerto)
    assert agua.zarpar(p, puerto, v)
    robot.tecla(pygame.K_x)
    assert agua.profundidad(v) > 0
    robot.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    p = robot.p
    v = p.j.veh
    assert v.modelo["id"] == N.INODORO and p.es_mio(v) and agua.en_agua(p) and agua.profundidad(v) > 0
    p.j.bano.ganas = 92
    robot.tecla(pygame.K_i)
    elegir(robot, "Baños")
    elegir(robot, "Usar el baño de a bordo")
    assert not p.j.bano.ganas and p.j.veh is v and agua.profundidad(v) > 0
    while p.app.pila[-1] is not p:
        p.app.cerrar(p.app.pila[-1])
    muelle = p.lug(puerto.get("a_lugar"))
    _junto(p, muelle)
    assert not agua.atracar(p, muelle)
    robot.tecla(pygame.K_x)
    assert agua.atracar(p, muelle) and p.j.veh is v and p.mundo.id == puerto.mapa
    assert not agua.en_agua(p) and N.entregar(p, True, N.INODORO)[0] is None
