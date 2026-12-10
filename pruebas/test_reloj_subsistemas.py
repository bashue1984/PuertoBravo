"""El calendario y la presentación conservan sus ritmos al dormir y al parar el mundo."""
import pygame
import pytest

from juego import loteria, ventanillas
from juego.entidades import Persona
from pruebas.test_180_vehiculos import _coche
from pruebas.test_182_trucos import _partida, _poner


@pytest.mark.parametrize("vida_realista", [False, True])
@pytest.mark.parametrize("marmota", [False, True])
def test_los_sorteos_se_actualizan_al_terminar_un_salto_de_varios_dias(robot, vida_realista, marmota):
    p = _partida(robot, vida_realista=vida_realista, brotes_ficticios=False, brotes_delictivos=False,
                 invulnerable=True, impuestos_facturas=False)
    p.dia, p.reloj = 10, 9 * 60
    p.j.loteria.ultimo = p.dia - 1
    p.j.loteria.botes.clear()
    if marmota:
        _poner(p, "dia_marmota")
    pasos = []
    p.eventos.escuchar("tiempo", lambda minutos, dt: pasos.append((p.dia, p.reloj, minutos, dt)))
    p.pasar_horas(36, dormir=True)
    final = 10 if marmota else 11
    assert (p.dia, p.reloj, p.j.loteria.ultimo) == (final, 21 * 60, final)
    assert pasos == [(10, 1440, 900, 0.0), (final, 1260, 1260, 0.0)]
    assert set(p.j.loteria.botes) == ({"10"} if marmota else {"10", "11"})
    if marmota:
        bote = p.j.loteria.bote
        premios = dict(p.j.loteria.botes)
        ganador = loteria.premiado(p, p.dia)
        p.pasar_horas(24)
        assert (p.dia, p.reloj, p.j.loteria.ultimo) == (10, 1260, 10)
        assert p.j.loteria.bote == bote and p.j.loteria.botes == premios
        assert loteria.premiado(p, p.dia) == ganador


@pytest.mark.parametrize("velocidad", [0, 5])
def test_los_avisos_y_la_cabina_siguen_al_jugador_sin_adelantar_el_mundo(robot, velocidad):
    p = _partida(robot, invulnerable=True, ventanillas="realista", ventanillas_amortiguar="normal")
    _coche(robot, p)
    _poner(p, "velocidad_mundo")
    p.tru()["velocidad"] = velocidad
    p.sis.ventanillas.t_exige = p.sis.ventanillas.t_control = 100.0
    mundo, jugador = [], []
    p.eventos.escuchar("tiempo", lambda minutos, dt: mundo.append(dt))
    p.eventos.escuchar("jugador", lambda dt: jugador.append(dt))
    dicho = []
    p.decir = lambda texto, *a, **kw: dicho.append(texto)
    p.sis.avisos.sonar_y_decir("logro", "Aviso con tiempo propio")
    robot.frames(1, dt=.05)
    assert p.mez.cabina == ventanillas.AJ("amortiguar_normal")
    robot.tecla(pygame.K_p, pygame.KMOD_SHIFT)
    robot.frames(40, dt=.05)
    assert p.mez.cabina == 0.0
    assert dicho.count("Aviso con tiempo propio") == 1
    assert sum(jugador) >= 2.0
    assert sum(mundo) == pytest.approx(sum(jugador) * velocidad / 100)
    assert p.sis.ventanillas.t_control == pytest.approx(100.0 - sum(mundo))
    assert p.sis.ventanillas.control is None and p.sis.ventanillas.exige is None
    robot.tecla(pygame.K_p, pygame.KMOD_SHIFT)
    robot.frames(1, dt=.05)
    assert p.mez.cabina == ventanillas.AJ("amortiguar_normal")
    del p.decir


@pytest.mark.parametrize("velocidad", [0, 5])
def test_desarmar_se_recupera_al_ritmo_del_jugador(robot, monkeypatch, velocidad):
    p = _partida(robot, invulnerable=True)
    _poner(p, "velocidad_mundo")
    p.tru()["velocidad"] = velocidad
    q = Persona("enemigo", p.j.x + 1.5, p.j.y, "Atracador")
    q.arma, q.hostil, q.estado = "pistola", True, "ataca"
    p.personas.append(q)
    p.j.arma = "punos"
    monkeypatch.setattr(p.sis.desarme, "probabilidad", lambda objetivo: 100)
    robot.tecla(pygame.K_e)
    assert p.j.stats.get("desarmes") == 1 and q.arma == "punos"
    q.arma, q.hostil, q.estado = "pistola", True, "ataca"
    p.j.arma = "punos"
    robot.tecla(pygame.K_e)
    assert p.j.stats.get("desarmes") == 1 and q.arma == "pistola"
    robot.frames(40, dt=.05)
    robot.tecla(pygame.K_e)
    assert p.j.stats.get("desarmes") == 2 and q.arma == "punos"
