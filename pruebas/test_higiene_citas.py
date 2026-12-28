"""El aseo no confirma la cita por abrir el menú y no enferma a quien no participó."""
import pygame
import pytest

from ayudas import elegir
from juego import ciclo_vida as C, higiene_citas as H, necesidades_npc as N
from pruebas.test_182_trucos import _poner
from pruebas.test_servicios_calle import _interes, _persona
from pruebas.test_vinculos_encuentros import _club


def pareja(robot, prefiere):
    p, q = _interes(robot)
    C.cuerpo(p, q)["aseo_cuidadoso"] = prefiere
    p.j.suciedad = q.suciedad = 95
    return p, q


def test_ducha_propuesta_cancelada_y_aceptada_una_vez(robot):
    p, q = pareja(robot, True)
    q.ficha["apuro_id"] = "encuentro_de_prueba"
    saldo = p.j.dinero = 200
    assert p.proponer_aventura(q, en_hotel=True)
    assert not any("Seguir sin" in o.texto for o in p.app.pila[-1].opciones)
    robot.tecla(pygame.K_ESCAPE)
    assert p.j.suciedad == q.suciedad == 95 and q in p.personas and p.j.dinero == saldo
    assert p.proponer_aventura(q, en_hotel=True)
    repetir = p.app.pila[-1].opciones[0].accion
    elegir(robot, "Ducharos juntos")
    repetir()
    assert p.j.suciedad == q.suciedad == 0 and p.j.dinero == saldo - p.precio("hotel_cita", 70)
    assert not C.cuerpo(p)["enfermedad"] and not C.cuerpo(p, q)["enfermedad"]
    robot.saltar_dialogos()
    elegir(robot, "Solo una noche")


@pytest.mark.parametrize("inmune", [True, False])
def test_riesgos_independientes_leves_y_aseo_aprendido(robot, monkeypatch, inmune):
    p, q = pareja(robot, False)
    otro = _persona(p)
    if inmune:
        _poner(p, "inmunidad_enfermedades")
    monkeypatch.setattr(H, "random", lambda: 0.)
    continua = []
    assert H.ofrecer(p, q, q.nombre, lambda: True, lambda: continua.append(1))
    elegir(robot, "Seguir sin ducharos")
    assert continua == [1] and not C.cuerpo(p, otro)["enfermedad"]
    for actor in (p.j, q):
        c = C.cuerpo(p, actor)
        if actor is p.j and inmune:
            assert not c["enfermedad"] and not c.get("aseo_cuidadoso")
        else:
            assert c["enfermedad"]["grave"] is False and not c["enfermedad"]["causa_jugador"]
            assert c["aseo_cuidadoso"] is True
    assert not p.j.puntos_busqueda
    N._preparar(p, q)
    q.suciedad = 50
    assert N._planear(p, q) and q.necesidades_npc["necesidad"] == "suciedad"
    N._preparar(p, otro)
    otro.suciedad = 50
    assert not N._planear(p, otro)


def test_invitacion_obsoleta_y_vida_realista_apagada(robot):
    p, q = pareja(robot, True)
    assert p.proponer_aventura(q, aqui=True)
    q.hostil = True
    elegir(robot, "Ducharos juntos")
    assert p.j.suciedad == q.suciedad == 95 and p.app.pila[-1] is p
    p.cfg["vida_realista"] = False
    assert not H.ofrecer(p, q, q.nombre, lambda: True, lambda: None)


def test_sin_suciedad_no_borra_las_necesidades_de_la_pareja(robot):
    p, q = pareja(robot, True)
    _poner(p, "sin_suciedad")
    assert p.proponer_aventura(q, aqui=True)
    assert p.j.suciedad == 0 and q.suciedad == 95
    elegir(robot, "Ducharos juntos")
    assert p.j.suciedad == q.suciedad == 0


def test_vecinos_pueden_asearse_sin_alterar_al_jugador(robot):
    p, q = pareja(robot, True)
    otro = _persona(p)
    otro.suciedad = 80
    H.entre_vecinos(p, q, otro)
    assert q.suciedad == otro.suciedad == 0 and p.j.suciedad == 95


def test_cita_del_club_cancelar_antes_de_pagar(robot):
    p, l = _club(robot)
    p.cfg["vida_realista"] = True
    p.j.suciedad = 95
    antes = p.j.dinero
    elegir(robot, "Pagar por compañía")
    elegir(robot, "Dejarlo para otro día")
    assert p.j.suciedad == 95 and p.j.dinero == antes and not p.j.stats.get("pagos")


def test_sin_saldo_no_hay_cobro_ni_ducha_ni_desaparicion(robot):
    p, q = pareja(robot, True)
    p.j.dinero = 0
    assert p.proponer_aventura(q, en_hotel=True)
    elegir(robot, "Ducharos juntos")
    assert p.j.suciedad == q.suciedad == 95 and not p.j.dinero and q in p.personas
    assert p.app.pila[-1] is p
