"""La búsqueda del jugador solo cuenta para un agente que pueda perseguirlo."""
import pytest

from juego import policia_personal
from pruebas.test_182_trucos import _enemigo
from pruebas.test_nucleo_leal import miembro, partida, persona


def test_agente_del_nucleo_defiende_aunque_el_jugador_buscado_este_mas_cerca(robot):
    p = partida(robot, trucos=False, defensa_propia=True)
    agente = miembro(p, tipo="policia", nombre="Iris")
    amiga = miembro(p, nombre="Vera")
    p.j.estrellas = 2
    amiga.x += 1
    amiga.agresor = True
    agente.t_disparo = 0
    antes = p.j.salud, amiga.salud, p.j.puntos_busqueda
    assert not p.agente_auxilia(agente, .1)  # Nunca toma por blanco a la amiga.
    _enemigo(p, agente.x + 3, agente.y)
    assert p.agente_auxilia(agente, .1)
    assert agente.ha_dado_alto and agente.tr_bolsillo["municion"] == 3
    assert (p.j.salud, amiga.salud, p.j.puntos_busqueda) == antes


@pytest.mark.parametrize("pacifico_del_nucleo", [False, True])
def test_agente_ordinario_prioriza_al_jugador_y_el_pacifico_del_nucleo_se_abstiene(robot, pacifico_del_nucleo):
    p = partida(robot, trucos=False, defensa_propia=True)
    agente = (miembro if pacifico_del_nucleo else persona)(p, tipo="policia")
    if pacifico_del_nucleo:
        policia_personal.marcar(p, agente)
    _enemigo(p, agente.x + 3, agente.y)
    p.j.estrellas = 2
    agente.t_disparo = 0
    assert not p.agente_auxilia(agente, .1)
    assert agente.tr_bolsillo["municion"] == 4
