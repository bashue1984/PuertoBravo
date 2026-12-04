"""Physical contact must use flight height and depth, independently of range cheats."""
import pygame
import pytest

from juego import movilidad_personal as MP, trucos_contacto as C
from pruebas.test_182_trucos import _partida, _poner
from pruebas.test_cheats import _calle_despejada


def test_contacto_a_pie_en_vuelo_exige_altura_real_aunque_el_arma_tenga_alcance_mapa(robot):
    p = _partida(robot, sin_policia=True, invulnerable=True)
    _calle_despejada(p)
    _poner(p, MP.CHEAT, "detonar_vehiculo_al_tocar", "alcance_mapa")
    assert MP.despegar(p, "libre")
    robot.frames(70, dt=.05)
    x, y = p.pos()
    v = p.crear_vehiculo("sedan", x, y, 0, None)
    v.salud = v.salud_max = 500  # secondary blast damage is not the contact under test
    ev = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_SPACE, mod=0, repeat=False)
    assert C.altura(p) == MP.CLEARANCE
    assert not C.espacio(p, ev) and not v.muerto
    alto = p.crear_vehiculo("helicoptero", x, y, 0, None)
    alto.alt, alto.fase = MP.altura(p), "vuelo"
    assert C.espacio(p, ev) and alto.muerto and not v.muerto
    assert MP.aterrizar(p)
    robot.frames(110, dt=.05)
    assert not MP.activo(p) and C.altura(p) == 0
    assert C.espacio(p, ev) and v.muerto


@pytest.mark.parametrize("profundidad", [5., 12.])
def test_contacto_sumergido_no_confunde_superficie_con_profundidad(robot, profundidad):
    from juego import agua_libre as A
    from pruebas.test_agua_libre import _puerto
    p = _partida(robot, sin_policia=True)
    puerto = _puerto(p)
    p.j.x, p.j.y = puerto.x, puerto.y
    assert A.nadar_desde(p, puerto)
    _poner(p, "detonar_vehiculo_al_tocar", "alcance_mapa", "aire_infinito")
    p.buceando, p._agua_profundidad = True, profundidad
    x, y = p.pos()
    v = p.crear_vehiculo("lancha", x, y, 0, None)
    ev = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_SPACE, mod=0, repeat=False)
    assert C.altura(p) == -profundidad and C.altura(p, v) == 0
    assert not C.espacio(p, ev) and not v.muerto
    v.profundidad, v.alt, v._agua_libre = profundidad, -profundidad, True
    assert C.espacio(p, ev) and v.muerto
