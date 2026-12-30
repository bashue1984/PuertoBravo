"""Recuperación automática del lote inocente, sin decomisos ni perdón de delitos."""
import copy

import pygame

from juego import placas_recuperadas as PR, romance_penal as RP, identidad_prision as IP, bodas_nucleo as B
from juego.entidades import Objeto
from pruebas.test_nucleo_leal import partida, miembro
from pruebas.test_181_justicia_carcel import _elegir, _textos
from pruebas.test_guardias_nucleo import hablar, invitacion
from pruebas.test_boda_penal import PEDIR, _iris
from pruebas.test_bodas_nucleo import _alta
from pruebas.test_romance_penal import _inicio


def recoger(p, culpa=False):
    o = Objeto("placa_policia", "Placa", *p.pos())
    o.tag = {"agente": "Otra persona", "g": "m", "culpa": culpa}
    p.objetos.append(o)
    p.recoger(o)
    return o


def test_retorno_a_distancia_con_y_sin_trucos(robot):
    p = partida(robot, trucos=False, placa_policia="normal", sin_policia=False)
    p.j.objetos["guitarra"] = 1
    q = miembro(p, tipo="policia")
    p.personas.remove(q)
    p.j.estrellas = 2
    antes = copy.deepcopy((p.j.objetos, p.j.dinero, p.j.banco, p.j.estrellas, p.j.armas))
    o = recoger(p)
    p.sup_coger_placa(o)
    p._sup_placa(.2)
    assert p.sup()["placa"] is None and p.j.stats["placas_devueltas"] == 1
    assert p.j.stats["confianza_policia"] == 1
    assert (p.j.objetos, p.j.dinero, p.j.banco, p.j.estrellas, p.j.armas) == antes


def test_truco_lote_pendiente_persona_homonima_y_agente_antiguo(robot):
    p = partida(robot, placa_policia="normal", sin_policia=False)
    miembro(p, nombre="Agente")
    recoger(p)
    assert p.sup_tiene_placa()
    p.truco_alternar("conservar_placas")
    assert p.truco("conservar_placas")
    q = miembro(p, tipo="policia", nombre="Agente")
    p.sis.nucleo.estado()["miembros"][q.ciclo_vida["id"]].pop("recoge_placas")
    recoger(p)
    pl = p.sup()["placa"]
    assert pl["cantidad"] == 2
    p.truco_alternar("conservar_placas")
    p._sup_placa(.1)
    assert not PR.devolver_nucleo(p, pl)
    assert not p.sup_tiene_placa() and p.j.stats["placas_devueltas"] == 2
    p.personas.remove(q)
    recoger(p)
    assert p.j.stats["placas_devueltas"] == 3


def test_placa_robada_no_se_entrega_ni_desaparece(robot):
    p = partida(robot, placa_policia="normal", sin_policia=False)
    miembro(p, tipo="policia")
    recoger(p, True)
    antes = copy.deepcopy(p.sup()["placa"])
    assert not PR.encontrada(antes)
    recoger(p)
    assert p.sup()["placa"] == antes and p.j.stats["placas_devueltas"] == 1
    assert p.j.stats["placas_robadas"] == 1


def test_guardia_y_lote_en_prision(robot):
    p, s, q, r = _iris(robot)
    p.cfg["placa_policia"], p.cfg["sin_policia"] = "normal", False
    recoger(p)
    assert p.sup_tiene_placa()
    hablar(robot, s, q)
    _elegir(robot, invitacion(q))
    assert IP.del_nucleo(p, q.prision_id)
    p._sup_placa(.1)
    assert not p.sup_tiene_placa() and p.j.stats["placas_devueltas"] == 1
    assert p.j.estrellas == 5 and p.jus_preso()


def test_boda_con_interno_como_segundo_conyuge(robot):
    p, s, q = _inicio(robot)
    if RP._descansa(p, q):
        p.dia += 1
    previo = _alta(p, "Alex", "m", "x", unirse=False)
    p.j.pareja = "Alex"
    previo.update(estado="pareja", compromiso="casados", boda_dia=1)
    pid = IP.clave(q.prision_id)
    p.relacion(pid).update(afinidad=100, vinculo_penal="amor")
    s.objetivo = q
    robot.tecla(pygame.K_j)
    assert not any(t.startswith(PEDIR) for t in _textos(robot))
    p.app.cerrar(p.app.pila[-1])
    p.jus_sumar_confianza(q.prision_id, 100)
    assert p.sis.nucleo.agregar_preso(q.prision_id, q)
    s.objetivo = q
    robot.tecla(pygame.K_j)
    _elegir(robot, PEDIR)
    _elegir(robot, "Sí, acepto")
    assert B.conyuge(p, "Alex") and B.conyuge(p, pid) and p.j.pareja == "Alex"
    assert p.jus_preso() and p.persona_social(pid)["nombre"] == q.nombre
