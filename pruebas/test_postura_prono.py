"""La misma tecla física gobierna las posturas y la cobertura a pie."""
import pygame
import pytest

from juego import ayuda_teclas, teclado
from pruebas.test_182_trucos import _partida


def test_posturas_y_cobertura_con_la_tecla_reasignada(robot):
    p = _partida(robot, False)
    j = p.j
    teclado.cambiar(p.cfg, pygame.K_x, pygame.K_F11)
    try:
        ayuda = [t for k, _, t in ayuda_teclas.lineas(p.cfg, ("pie",)) if k == pygame.K_x]
        assert any("Control F11" in t for t in ayuda) and any("Mayúsculas F11" in t for t in ayuda)
        assert teclado.textos(p.cfg, "Cúbrete con Control X.") == "Cúbrete con Control F11."
        normal = p._velocidad_pie(False)
        robot.tecla(pygame.K_F11)
        assert j.agachado and not j.tumbado
        assert p._velocidad_pie(False) == pytest.approx(normal / 2)
        robot.tecla(pygame.K_F11, mod=pygame.KMOD_LSHIFT)
        assert j.tumbado and not p.cubierto and not p.corriendo_ahora()
        assert p._velocidad_pie(False) == pytest.approx(normal / 4)
        robot.tecla(pygame.K_F11, mod=pygame.KMOD_RSHIFT)
        assert not j.agachado and not j.tumbado
        p.crear_vehiculo("sedan", j.x + 2, j.y, 0, "aparcado")
        robot.tecla(pygame.K_F11, mod=pygame.KMOD_LCTRL)
        assert p.cubierto and j.agachado and not j.tumbado
        robot.tecla(pygame.K_F11, mod=pygame.KMOD_LSHIFT)
        assert not p.cubierto and j.tumbado
        robot.tecla(pygame.K_F11)
        assert not j.agachado and not j.tumbado
    finally:
        teclado.restablecer(p.cfg)


def test_cuerpo_a_tierra_reduce_aciertos_y_no_se_activa_en_el_agua(robot, monkeypatch):
    p = _partida(robot, False)
    heli = p.sis.helicoptero_ataque
    monkeypatch.setattr(heli, "a_salvo", lambda: False)
    monkeypatch.setattr("juego.helicoptero_ataque.random.random", lambda: .11)
    heli.tiros = 3
    robot.tecla(pygame.K_x)
    heli._tiro("normal", p.j)
    assert heli.dados == 1
    robot.tecla(pygame.K_x, mod=pygame.KMOD_LSHIFT)
    heli._tiro("normal", p.j)
    assert heli.dados == 1 and p.j.tumbado
    p.j.agachado = False
    p.nadando = True
    llamadas = []
    monkeypatch.setattr(p, "alternar_buceo", lambda: llamadas.append(1))
    robot.tecla(pygame.K_x, mod=pygame.KMOD_LSHIFT)
    assert llamadas == [1] and not p.j.agachado


def test_un_vigilante_a_dos_metros_oye_agacharse_pero_no_arrastrarse(robot):
    p = _partida(robot, False)
    x, y = p.pos()
    g = dict(x=x + 2, y=y, x0=x + 2, y0=y, a=0, fase=0, t_paso=1)
    robot.tecla(pygame.K_x)
    ms = dict(guardias=[dict(g)])
    p._paso_sigilo(ms, {}, None, x, y, .1)
    assert ms["sospecha"] > 0
    robot.tecla(pygame.K_x, mod=pygame.KMOD_LSHIFT)
    ms = dict(guardias=[dict(g)])
    p._paso_sigilo(ms, {}, None, x, y, .1)
    assert not ms.get("sospecha")
