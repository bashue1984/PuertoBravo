"""Aplazar por la policía no equivale a aceptar. Una propuesta posterior se comprueba de nuevo."""
import pytest

from ayudas import elegir
from juego import charla, inventario, justicia_npc as justicia, menus_charla, seleccion_robo, trato_privado as T
from pruebas.test_necesidades_npc import _persona
from pruebas.test_servicios_calle import _interes


def buscado(p, q):
    justicia._estado(q, True)["puntos"] = justicia.limite_puntos()
    assert justicia.denunciado(p, q)


@pytest.mark.parametrize("quien", ["yo", "otra", "ambos"])
def test_bano_invitar_al_terminar_sin_gastar_ni_forzar(robot, quien):
    p, q = _interes(robot)
    if quien != "yo":
        buscado(p, q)
    if quien != "otra":
        p.j.estrellas = 3
    antes = p.j.dinero, p.j.estrellas, p.dia, p.reloj, q.ficha["confianza"]
    seleccion_robo.anotar(p, q, "q")
    inventario.abrir(p)
    elegir(robot, "Baños")
    assert p.j.bano.ganas == 70 and not p.j.stats.get("banos")
    elegir(robot, "Proponer una cita en privado")
    assert T.pendiente_de_retomar(p, q) and "despistamos" in robot.dicho() and "abrazo" in robot.dicho()
    assert antes == (p.j.dinero, p.j.estrellas, p.dia, p.reloj, q.ficha["confianza"])
    assert p.j.bano.ganas == 0 and p.j.stats["banos"] == 1
    assert q in p.personas and not p.j.conocidos
    p.j.estrellas = 0
    justicia._estado(q, True)["puntos"] = 0
    if quien == "ambos":
        p.j.bano.ganas = 35
    elegir(robot, "Baños")
    elegir(robot, "Retomar la invitación")
    assert not T.pendiente_de_retomar(p, q)
    usos = 2 if quien == "ambos" else 1
    assert p.j.bano.ganas == 0 and p.j.stats["banos"] == usos
    robot.saltar_dialogos()
    elegir(robot, "Solo una noche")
    assert not p.j.conocidos and p.j.bano.ganas == 0 and p.j.stats["banos"] == usos


def test_propuesta_por_charla_no_cobra_hotel(robot):
    p, q = _interes(robot)
    buscado(p, q)
    dinero = p.j.dinero
    menus_charla.conversar(p, q)
    elegir(robot, "Proponerle ir a un hotel")
    assert p.j.dinero == dinero and q in p.personas and T.pendiente_de_retomar(p, q)
    assert p.j.bano.ganas == 70 and not p.j.stats.get("banos")


@pytest.mark.parametrize("acepta", [True, False])
def test_la_otra_persona_invita_y_se_puede_rechazar(robot, acepta):
    p, q = _interes(robot, False)
    p.j.estrellas = 2
    assert T.iniciativa_npc(p, q, p.j)
    p.j.bano.ganas = 50
    antes = p.dia, p.reloj, p.j.dinero
    inventario.abrir(p)
    elegir(robot, "Baños")
    assert p.j.bano.ganas == 50 and not p.j.stats.get("banos")
    elegir(robot, "Aceptar la invitación" if acepta else "Rechazar la invitación")
    assert p.j.bano.ganas == 0 and p.j.stats["banos"] == 1
    assert (p.dia, p.reloj, p.j.dinero) == antes
    assert T.pendiente_de_retomar(p, q) == acepta
    assert not p.j.conocidos and not T._vigente(p, q) and q in p.personas


@pytest.mark.parametrize("motivo", ["no", "lejos", "familia", "sin_consentimiento", "hostil", "menor"])
def test_la_persecucion_no_sustituye_el_consentimiento(robot, monkeypatch, motivo):
    p, q = _interes(robot)
    p.j.estrellas = 3
    if motivo == "no":
        q.ficha["calabazas"] = True
    elif motivo == "lejos":
        q.x += 50
    elif motivo == "familia":
        q._familia_id = "madre"
    elif motivo == "hostil":
        q.hostil = True
    elif motivo == "menor":
        q.ficha["edad"] = 17
    else:
        monkeypatch.setattr(p, "sin_consentimiento", lambda n: True)
    assert not p.proponer_aventura(q, en_hotel=True)
    assert not T.pendiente_de_retomar(p, q) and not p.j.conocidos


def test_vecinos_aplazan_solo_si_buscan_a_uno_de_ellos(robot, monkeypatch):
    p, q = _interes(robot)
    v = _persona(p)
    charla.ficha(v).update(edad=35, disponible=True, le_atraen="hm")
    buscado(p, v)
    monkeypatch.setattr(T, "random", type("Azar", (), {"random": iter([0., 0.]).__next__}))
    monkeypatch.setattr(T.higiene_citas, "entre_vecinos", lambda *a: pytest.fail("La cita se adelantó"))
    assert T.iniciativa_npc(p, q, v) and not p.j.estrellas


def test_si_los_buscan_mientras_eligen_la_ducha_no_se_reserva_hotel(robot):
    p, q = _interes(robot)
    p.j.suciedad = 100
    dinero = p.j.dinero
    assert p.proponer_aventura(q, en_hotel=True)
    buscado(p, q)
    elegir(robot, "Ducharos juntos")
    assert p.j.dinero == dinero and p.j.suciedad == 100 and T.pendiente_de_retomar(p, q)
