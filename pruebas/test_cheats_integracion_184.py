"""New police and street systems keep actual community combat/custody semantics."""
import pytest

from juego import caos, defensa_propia, policia_golpes as PG, trucos_robo
from pruebas.test_182_trucos import _partida, _poner
from pruebas.test_184_policia_detiene import _golpe, _agente, _lejos


@pytest.mark.parametrize("distancia", [2., 5., 15.])
@pytest.mark.parametrize("acierta", [False, True])
def test_medios_policiales_registran_y_roban_al_agresor_incluso_si_falla(robot, monkeypatch, distancia, acierta):
    p, lugar = _golpe(robot, defensa_propia=True, invulnerable=True)
    p.cfg["permitir_trucos"] = True
    _poner(p, "robar_agresores")
    p.j.x, p.j.y = _lejos(p, lugar)
    agente = _agente(p, dx=distancia)
    agente.t_disparo = 0
    agente.agresor = agente.provocado = False
    monkeypatch.setattr(PG.random, "random", lambda: 0. if acierta else 1.)
    antes = p.j.puntos_busqueda
    p.pd_agente(agente, distancia, .1)
    assert agente.agresor and not agente.provocado and trucos_robo.tomado(agente)
    assert defensa_propia.legitima(p, agente)
    # Already-scaled area damage reaches the real damage implementation once.
    salud = agente.salud
    p.danar_persona(agente, 7., crecimiento_aplicado=True)
    assert agente.salud == pytest.approx(salud - 7.)
    assert p.j.puntos_busqueda == antes and not p.pd_estado()["letal"]


@pytest.mark.parametrize("juicio", [False, True])
def test_entrega_voluntaria_en_golpe_conserva_custodia_y_rehabilitacion(robot, juicio):
    p, _ = _golpe(robot, justicia_carcel=juicio)
    p.cfg["permitir_trucos"] = True
    _poner(p, "no_detienen")
    p.detener(sin_trato=True, rendicion=True, voluntaria=True)
    robot.saltar_dialogos()
    assert p.j.stats["golpes_detenido"] == 1
    assert p.j.stats["entregas_voluntarias"] == 1
    assert p.truco("no_detienen")
    if juicio:
        assert p.jus_causa()["entrega_voluntaria"]
        assert p.jus_causa()["golpe"]
    else:
        assert p.j.stats["rehabilitaciones_voluntarias"] == 1


def test_arma_contra_coche_de_la_calle_conserva_crecimiento_y_autor(robot):
    p = _partida(robot, sin_policia=True)
    _poner(p, "crecer_con_bajas", "comer_saciado")
    p.tru().update(bajas=5, comidas=9, espiritu=0)
    v = p.crear_vehiculo("sedan", p.j.x + 5, p.j.y, 0, "aparcado")
    v.salud = v.salud_max = 10000.
    arma = p.armas_d["pistola"]
    assert caos.vehiculo_herido(p, v, arma, True)
    assert v.salud == pytest.approx(10000. - float(arma["dano"]) * caos.AJ("factor_bala") - p.truco_bonus()[0])
    assert v._rn_causa_jugador is True and v._rn_autor is None
