"""Conserva la persecución, el resto de los pasos y el pago final."""
import copy

import pygame
import pytest

from juego import misiones_captura as MC
from pruebas.test_182_trucos import _partida, _poner
from pruebas.test_cheats_misiones_captura import _inicio, _puerta, _f, _final


def test_empleo_y_pelea_no_quitan_las_estrellas(robot):
    p = _partida(robot, sin_policia=False)
    p.poner_busqueda(3)
    p.actualizar_policia(0)
    v = p.crear_vehiculo("taxi", *p.pos(), 0)
    p._subir(v, False, callar=True)
    p.alternar_trabajo()
    assert not p.trabajo
    _poner(p, "trabajar_buscado")
    p.alternar_trabajo()
    assert p.trabajo["tipo"] == "taxi"
    p.actualizar_trabajo(.05)
    assert p.trabajo and p.j.estrellas == 3
    p.terminar_trabajo("Fin")
    p.salir_vehiculo(forzado=True)
    p.t_guerra_enfria = -1
    assert not p.pelea_motivo() and p.j.estrellas == 3
    p.truco_alternar("trabajar_buscado")
    assert p.pelea_motivo()


@pytest.mark.parametrize("al_empezar", [True, False])
def test_despistar_no_salta_recoger_ni_limpia_estrellas(robot, al_empezar):
    p = _partida(robot, sin_policia=False)
    m = copy.deepcopy(next(m for m in p.datos["misiones"] if m["id"] == "m10"))
    m["pasos"] = [{"tipo": "policia", "nivel": 2}, {"tipo": "recoger", "objeto": "Documento", "lugar": "periodico"}]
    p.poner_busqueda(2)
    p.actualizar_policia(0)
    if al_empezar:
        _poner(p, "omitir_despiste")
    p.iniciar_mision(m)
    if not al_empezar:
        assert p.mision["paso"] == 0
        _poner(p, "omitir_despiste")
        p.actualizar_mision(.01)
    assert p.mision["paso"] == 1 and p.j.estrellas == 2 and not p.mision["recogido"]


@pytest.mark.parametrize("danos,buscado,prima", [(0, True, 1.25), (1, True, .5), (0, False, 1.)])
def test_prima_real_solo_al_cobrar(robot, danos, buscado, prima):
    p, ms, v, q = _inicio(robot)
    dinero = p.j.dinero
    _f(robot, p, v)
    _puerta(p, v)
    v.salud -= danos
    p.cfg["sin_policia"] = False
    _poner(p, "omitir_despiste")
    if buscado:
        p.poner_busqueda(2)
        p.actualizar_policia(0)
    assert MC.interactuar(p)
    assert ms["captura_prima"] == prima and p.j.dinero == dinero
    assert bool(p.j.estrellas) == buscado
    assert not MC.interactuar(p)
    _final(robot, p)
    assert p.j.dinero == dinero + round(2500 * (1 + prima))


def test_reintentar_desde_control_recuerda_la_entrega_ya_hecha(robot):
    p, ms, v, _ = _inicio(robot)
    _f(robot, p, v)
    _puerta(p, v)
    p.cfg["sin_policia"] = False
    _poner(p, "omitir_despiste")
    p.poner_busqueda(2)
    p.actualizar_policia(0)
    dinero = p.j.dinero
    assert MC.interactuar(p) and ms["captura_prima"] == 1.25
    assert ms["control"]["paso"] == ms["paso"]
    ms["captura_prima"] += .25  # El progreso posterior al control se descarta.
    p.fallar_mision("Se ha acabado el tiempo.")
    menu = robot.app.pila[-1]
    assert menu.opciones[0].texto == "Reintentar desde el último punto de control"
    menu.i = 0
    robot.tecla(pygame.K_RETURN)
    assert p.mision.get("captura_prima") == 1.25 and p.j.dinero == dinero
    _final(robot, p)
    assert p.j.dinero == dinero + round(2500 * 2.25)
