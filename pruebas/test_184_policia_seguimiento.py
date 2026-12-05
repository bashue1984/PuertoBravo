"""Police escalation must delegate mission adapters before reading NPC health."""
import pytest

from juego import misiones_seguimiento as S
from juego.entidades import Persona
from pruebas.test_cheats_misiones_seguimiento import _inicio
from pruebas.test_184_policia_detiene import _golpe, _agente


@pytest.mark.parametrize("caducado", [False, True])
@pytest.mark.parametrize("dano", [-1., 0., 1000.])
def test_dano_directo_al_adaptador_real_no_lo_convierte_en_persona(robot, caducado, dano):
    p, ms, objetivo = _inicio(robot)
    assert isinstance(objetivo, S.Objetivo) and not hasattr(objetivo, "salud")
    if caducado:
        p.abandonar_mision()
    personas, puntos = list(p.personas), p.j.puntos_busqueda
    p.danar_persona(objetivo, dano, crecimiento_aplicado=True)
    assert list(p.personas) == personas and p.j.puntos_busqueda == puntos
    assert not hasattr(objetivo, "salud")
    if not caducado and dano > 0:
        assert S.estado(p) and p.mision is ms
    else:
        assert S.estado(p) is None
    assert objetivo.muerto is caducado


@pytest.mark.parametrize("tipo", ["policia", "civil"])
def test_el_dano_normal_conserva_salud_y_escalada_del_agente(robot, tipo):
    p, _ = _golpe(robot, defensa_propia=False)
    if tipo == "policia":
        victima = _agente(p)
    else:
        victima = Persona("civil", p.j.x + 2., p.j.y, "Persona de control")
        p.personas.append(victima)
    salud = victima.salud
    p.danar_persona(victima, 7., crecimiento_aplicado=True)
    assert victima.salud == pytest.approx(salud - 7.) and not victima.muerto
    assert bool(p.pd_estado()["agente"]) is (tipo == "policia")
    assert p.pd_estado()["letal"] == ("herido" if tipo == "policia" else None)
