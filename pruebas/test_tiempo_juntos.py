"""Compañía repetible sin forzar una cita, un turno ni el avance del reloj detenido."""
import pygame
import pytest

from juego import identidad_prision as IP
from pruebas.test_180_noches import _adultos, _lucia
from pruebas.test_181_justicia_carcel import _elegir, _textos
from pruebas.test_182_trucos import _poner
from pruebas.test_guardias_nucleo import hablar, invitacion
from pruebas.test_pactos_penal import escena


def detener(p):
    p.cfg["permitir_trucos"] = True
    _poner(p, "velocidad_mundo")
    p.tru()["velocidad"] = 0


@pytest.mark.parametrize("guardia", [False, True])
def test_comida_y_compania_hasta_el_nucleo_con_reloj_parado(robot, guardia):
    p, s, g, otro, i = escena(robot)
    p.cfg["adultos"] = p.cfg["pareja_familiar"] = False
    p.cfg["vida_realista"] = True
    detener(p)
    q = g if guardia else i
    pid = IP.clave(q.prision_id)
    inicial = p.jus_confianza(q.prision_id)
    p.j.hambre = q.hambre = 60
    s.objetivo = q
    robot.tecla(pygame.K_j)
    menu = p.app.pila[-1]
    antes = p.dia, p.reloj, p.jus_salida_dia()
    for n in range(1, 11):
        _elegir(robot, "Comer con " if n % 2 else "Pasar tiempo con ")
        assert p.app.pila[-1] is menu
        r = p.j.relaciones[pid]
        assert r["afinidad"] == n * 10 and "vinculo_penal" not in r
        assert p.jus_confianza(q.prision_id) == min(100, inicial + n * 10)
    assert not r["hoy"] and "charla_guardia" not in IP.expediente(p, q.prision_id)
    assert p.j.hambre < 60 and q.hambre < 60
    assert (p.dia, p.reloj, p.jus_salida_dia()) == antes
    assert not p.jus_confianza(otro.prision_id) and invitacion(q) in _textos(robot)
    _elegir(robot, invitacion(q))
    assert IP.del_nucleo(p, q.prision_id)


def test_sin_trucos_toma_tiempo_y_respeta_la_baja_del_guardia(robot):
    p, s, g, otro, i = escena(robot)
    hablar(robot, s, g)
    reloj = p.reloj
    _elegir(robot, "Pasar tiempo con ")
    assert p.reloj == reloj + 15 and p.jus_confianza(g.prision_id) == 10
    g.ko = 20
    _elegir(robot, "Comer con ")
    assert p.reloj == reloj + 15 and p.jus_confianza(g.prision_id) == 10


def test_compania_con_pareja_presente_sin_bajar_afinidad_alta(robot):
    with _adultos(robot, vida_en_persona=True, horarios="apagado") as p:
        detener(p)
        p.j.pareja = "lucia"
        p.relacion("lucia")["estado"] = "pareja"
        r = _lucia(robot, p, 80)
        antes = p.dia, p.reloj
        _elegir(robot, "Comer con Lucía")
        assert r["afinidad"] == 90
        _elegir(robot, "Pasar tiempo con Lucía")
        assert r["afinidad"] == 100
        r["afinidad"] = 115
        _elegir(robot, "Comer con Lucía")
        assert r["afinidad"] == 115 and (p.dia, p.reloj) == antes
        r["afinidad"] = 70
        p.j.x += 100
        _elegir(robot, "Pasar tiempo con Lucía")
        assert r["afinidad"] == 70 and (p.dia, p.reloj) == antes
