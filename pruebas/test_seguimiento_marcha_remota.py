"""Actual following routes keep moving through remote phone observation."""
import copy

import pygame
import pytest

from juego import misiones_seguimiento as S, vigilancia_bugs as B, seguimiento_remoto as R
from juego import combate_interiores as CI
from pruebas.test_182_trucos import _poner
from pruebas.test_cheats_misiones_seguimiento import _inicio


@pytest.mark.parametrize("lugar", ["ciudad", "otra", "interior"])
def test_objetivo_sigue_desde_telefono_sin_perseguir(robot, lugar):
    p, ms, o = _inicio(robot)
    p.atacar()
    ident = S.registro(p)["bug"]
    if lugar == "otra":
        p.cambiar_mapa("monteferro", 100., 100.)
    sitios = [l for l in p.mundo.lugares.values() if CI.es_edificio(l)]
    sede = max(sitios, key=lambda l: (l.x - o.x) ** 2 + (l.y - o.y) ** 2)
    p.j.x, p.j.y = sede.x, sede.y
    escena = None
    if lugar == "interior":
        assert CI.abrir(p, sede)
        escena = p.app.pila[-1]
    posicion = p.pos()
    ruta = copy.deepcopy(ms["movil"]["ruta"])
    antes = (o.x, o.y, ms["movil"]["i"])
    R.abrir(p, ident, escena=escena)
    escucha = p.app.pila[-1]
    assert isinstance(escucha, R.Escucha)
    robot.frames(180, dt=.05)
    assert (o.x, o.y, ms["movil"]["i"]) != antes
    assert ms["movil"]["ruta"] == ruta
    assert p.pos() == pytest.approx(posicion)
    assert p.mision is ms and not escucha.cerrada
    assert B.resolver(p, ident) is o
    assert ms["movil"]["cerca"] == ms["movil"]["lejos"] == 0
    if lugar != "ciudad":
        assert R.oyente(p) is None  # no current-city ambience is relocated to a different map
    p.cfg["permitir_trucos"] = True
    _poner(p, "velocidad_mundo")
    p.tru()["velocidad"] = 0
    detenido = copy.deepcopy(ms["movil"])
    robot.frames(20, dt=.05)
    assert ms["movil"] == detenido
    robot.tecla(pygame.K_ESCAPE)
    assert escucha.cerrada and p.pos() == pytest.approx(posicion)


def test_llegada_real_desde_otra_localidad_completa_y_retira_bug(robot):
    p, ms, o = _inicio(robot)
    p.atacar()
    ident, paso = S.registro(p)["bug"], ms["paso"]
    p.cambiar_mapa("monteferro", 100., 100.)
    posicion, dinero = p.pos(), p.j.dinero
    destino = p.lugares[ms["def"]["pasos"][paso]["destino"]]
    for _ in range(20000):
        if ms["paso"] != paso:
            break
        p.actualizar_mision(.5)
        assert p.j.dinero == dinero
    assert ms["paso"] == paso + 1
    assert (o.x, o.y) == pytest.approx((destino.x, destino.y), abs=3.)
    robot.saltar_dialogos()
    assert p.mision is None and p.completadas.count("eo1") == 1
    assert not any(r["id"] == ident for r in B.dispositivos(p))
    assert p.pos() == posicion


def test_desactivar_bug_ajeno_al_mapa_pausa_sin_duplicar_ruta(robot):
    p, ms, o = _inicio(robot)
    p.atacar()
    ident = S.registro(p)["bug"]
    p.cambiar_mapa("monteferro", 100., 100.)
    assert B.desactivar(p, ident)
    antes = copy.deepcopy(ms["movil"])
    for _ in range(20):
        p.actualizar_mision(.5)
    assert ms["movil"] == antes
