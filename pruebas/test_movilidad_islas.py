"""El cuerpo pisa las islas sin cambiar las colisiones marinas de los barcos."""
import copy
import json

import pygame
import pytest

from juego import agua_libre as A, movilidad_personal as MP
from pruebas.test_182_trucos import _partida, _poner


def _isla(robot, **cfg):
    p = _partida(robot, movimiento="brujula", **cfg)
    mar = p.mapas["mar"]
    isla = mar.islas[0]
    xy = float(isla["x"]) + min(7., float(isla["r"]) / 4), float(isla["y"]) + 1.
    assert mar.superficie(*xy) == "arena"
    p.cambiar_mapa(mar.id, *xy)
    assert p.pos() == xy and p.j.veh is None
    for v in list(p.vehiculos):
        p.quitar_vehiculo(v)
    p.personas = []
    p.t_poblar = p.t_evento = 1e9
    return p, isla, xy


@pytest.mark.parametrize("parado", [False, True])
def test_isla_seca_permanece_y_caminar_usa_tiempo_jugador_sin_naufragar(robot, monkeypatch, parado):
    p, isla, xy = _isla(robot)
    mundo = p.mundo
    islas = copy.deepcopy(mundo.islas)
    mapa_transitable = type(mundo).transitable
    assert not mundo.transitable(*xy)  # El mismo punto sigue bloqueando barcos.
    if parado:
        _poner(p, "velocidad_mundo")
        p.tru()["velocidad"] = 0
    t = p.t
    p.aire, p.aguante = 37., 0.
    monkeypatch.setattr(p, "naufragar", lambda *a, **k: pytest.fail("La isla seca no provoca rescate"))
    robot.frames(3, dt=.05)
    assert p.pos() == xy and p.mundo is mundo and p.j.veh is None
    assert not p.nadando and not p.buceando and (p.aire, p.aguante) == (37., 0.)
    metros = p.j.stats["metros_pie"]
    robot.frames(12, mantener=(pygame.K_RIGHT,), dt=.05)
    assert p.j.x > xy[0] and p.j.y == pytest.approx(xy[1])
    assert p.j.stats["metros_pie"] > metros and not p.nadando
    assert p.mundo is mundo and mundo.islas == islas and type(mundo).transitable is mapa_transitable
    assert not mundo.transitable(*p.pos())
    if parado:
        assert p.t == t


def test_pulsacion_manual_en_isla_sigue_reglas_de_caminar(robot):
    p, _, xy = _isla(robot)
    _poner(p, "pasos_manuales_libres")
    robot.tecla(pygame.K_RIGHT)
    assert p.j.x > xy[0] and p.j.y == pytest.approx(xy[1])
    assert not p.nadando and A.tierra_firme(p)
    antes = p.pos()
    robot.frames(2, dt=.05)
    assert p.pos() == antes  # Soltar no deja movimiento ni nado residual.


@pytest.mark.parametrize("infinito", [False, True])
def test_cruzar_orilla_nadar_bucear_y_salir_en_misma_isla(robot, infinito):
    p, isla, _ = _isla(robot)
    if infinito:
        _poner(p, "aire_infinito")
    cx, cy, radio = float(isla["x"]), float(isla["y"]), float(isla["r"])
    mapa = p.mundo
    p.j.x, p.j.y = cx + radio - .04, cy
    assert A.tierra_firme(p)
    robot.frames(2, mantener=(pygame.K_RIGHT,), dt=.05)
    assert p.mundo is mapa and p.j.veh is None and p.nadando and A.agua_real(p)
    assert cx + radio < p.j.x < cx + radio + .5
    p.aire, p.aguante = 37., 80.
    robot.tecla(pygame.K_x)
    assert p.buceando and A.profundidad_jugador(p) == A.PROFUNDIDAD
    robot.frames(3, dt=.05)
    if infinito:
        assert p.aire == 100.
    else:
        assert p.aire < 37.
    assert p.aguante < 80.  # Aire infinito no concede fuerzas infinitas.
    robot.tecla(pygame.K_x)
    assert not p.buceando
    robot.frames(12, mantener=(pygame.K_LEFT,), dt=.05)
    assert p.mundo is mapa and p.j.veh is None and A.tierra_firme(p)
    assert not p.nadando and not p.buceando and A.profundidad_jugador(p) == 0
    assert p.j.x < cx + radio and p.j.y == pytest.approx(cy)
    assert p.agua_canal is None


def test_buceador_no_atraviesa_suelo_de_isla_hasta_salir_a_superficie(robot):
    p, isla, _ = _isla(robot)
    cx, cy, radio = float(isla["x"]), float(isla["y"]), float(isla["r"])
    p.j.x, p.j.y = cx + radio + .01, cy
    assert A.caer_al_agua(p, *p.pos())
    robot.tecla(pygame.K_x)
    xy = p.pos()
    robot.frames(3, mantener=(pygame.K_LEFT,), dt=.05)
    assert p.pos() == xy and p.nadando and p.buceando and A.agua_real(p)
    robot.tecla(pygame.K_x)
    robot.frames(3, mantener=(pygame.K_LEFT,), dt=.05)
    assert A.tierra_firme(p) and not p.nadando and not p.buceando


@pytest.mark.parametrize("agua_obsoleta", [False, True])
def test_guardado_en_isla_conserva_xy_y_no_reanuda_nado_incluso_con_ficha_vieja(robot, agua_obsoleta):
    p, _, xy = _isla(robot, trucos=False)
    d = json.loads(json.dumps(p.a_dict()))
    assert d["jugador"]["x"] == xy[0] and d["jugador"]["y"] == xy[1]
    if agua_obsoleta:
        d["agua_jugador"] = dict(v=1, mapa=p.mundo.id, nadando=True, buceando=True,
                                  profundidad=9., aire=37., aguante=42.)
    robot.app.empezar_partida(d)
    p = robot.p
    assert p.pos() == xy and p.mundo.id == d["jugador"]["mapa"]
    assert not p.nadando and not p.buceando and A.profundidad_jugador(p) == 0
    assert not MP.activo(p) and p.j.veh is None and not p.cfg["permitir_trucos"]
    robot.frames(3, dt=.05)
    assert p.pos() == xy and not p.nadando and not p.mundo.transitable(*xy)


def test_vender_vehiculo_en_arena_de_isla_deja_cuerpo_seco_en_xy(robot):
    p, _, xy = _isla(robot)
    _poner(p, "convertir_vehiculo")
    v = p.crear_vehiculo("sedan", *xy, 0, None)
    p._subir(v, False, callar=True)
    v.x, v.y = xy
    saldo, mapa = p.j.dinero, p.mundo
    robot.tecla(pygame.K_BACKQUOTE, pygame.KMOD_SHIFT)
    assert v.muerto and v not in p.vehiculos and p.j.dinero > saldo
    assert p.mundo is mapa and p.j.veh is None and p.pos() == xy
    assert not p.nadando and not p.buceando
    robot.frames(3, dt=.05)
    assert p.pos() == xy and not p.nadando and not mapa.transitable(*xy)
