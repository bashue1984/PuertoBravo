"""El susto de los transeúntes no interrumpe a una persona sana del núcleo."""

import pytest

from juego import combate_interiores, menus_juego, nucleo_estado as NE, realismo_npc
from pruebas.test_181_justicia_carcel import _elegir
from pruebas.test_182_trucos import _poner
from pruebas.test_nucleo_leal import miembro, partida, persona


def _testigos(p, estado="quieto"):
    # Misma posición, nombre y confianza. Sólo uno aceptó la invitación.
    leal = miembro(p, nombre="Alex")
    civil = persona(p, nombre="Alex")
    assert NE.miembro(p, leal) and not NE.miembro(p, civil)
    for q in (leal, civil):
        q.estado, q.t_estado = estado, 0.
    return leal, civil


@pytest.mark.parametrize("estado", ["quieto", "pasea"])
def test_tiros_en_la_calle_sin_cita_ni_trucos(robot, estado):
    p = partida(robot)
    leal, civil = _testigos(p, estado)
    p.cfg["permitir_trucos"] = False
    p.susto_por_tiros(*p.pos())
    assert civil.estado == "huye" and civil.t_estado > 0
    assert leal.estado == estado and leal.t_estado == 0


def test_disparo_del_jugador_sin_blanco(robot):
    p = partida(robot, testigos="momento")
    _poner(p, "alcance_mapa")
    leal, civil = _testigos(p)
    p.dar_arma("pistola", 10)
    p.j.arma = "pistola"
    arma = p.j.armas["pistola"]
    arma.update(cargador=2, silenciador=False)
    p.objetivo = None
    p.atacar()
    assert arma["cargador"] == 1
    assert civil.estado == "huye" and leal.estado == "quieto"


def test_testigos_fuera_del_radio_de_dano_de_la_explosion(robot):
    p = partida(robot)
    leal, civil = _testigos(p)
    salud = leal.salud, civil.salud
    x, y = p.pos()
    p._estallar(dict(arma="granada", jugador=False, x=x + 20, y=y, radio=4, dano=10))
    assert (leal.salud, civil.salud) == salud
    assert civil.estado == "huye" and leal.estado == "quieto"


def test_incendio_real_con_invencibilidad_compartida(robot):
    p = partida(robot, bomberos_acuden=True)
    _poner(p, "invencible")
    leal, civil = _testigos(p)
    salud = leal.salud
    realismo_npc.fuego(p, {"x": leal.x, "y": leal.y}, 1.)
    assert civil.estado == "huye"
    assert leal.salud == salud and leal.estado == "quieto"


def test_visitas_en_casa_tras_el_saludo(robot):
    p = partida(robot)
    casa = p.lugares["casa_padres"]
    if p.mundo.id != casa.mapa:
        p.cambiar_mapa(casa.mapa, casa.x, casa.y)
    p.j.x, p.j.y = casa.x, casa.y
    menus_juego.lugar(p, casa)
    _elegir(robot, "Combatir dentro del edificio")
    sala = p.app.pila[-1]
    assert isinstance(sala, combate_interiores.Escena)
    leal, civil = _testigos(p)
    visitas = p.sis.interiores_fisicos.visitas
    for q in (leal, civil):
        visitas.recibir_cita(sala, q)
        visitas.pasear_tras_cita(sala, q)
    with sala.contexto():
        assert leal in p.personas and civil in p.personas
        p.susto_por_tiros(*p.pos())
    assert civil.estado == "huye" and leal.estado == "quieto"
    assert leal in sala.visitantes and not visitas.en_cita(sala, leal)
