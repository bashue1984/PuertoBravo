"""Ejecución y protección en el menú vivo de Monteferro."""
import json
import pygame
import pytest

from juego import identidad_prision as IP, tribunal_penal
from pruebas.test_181_justicia_carcel import _partida, _condenar, _hasta_elegir
from pruebas.test_182_trucos import _poner
from pruebas.test_comunidades import elegir, fila


def test_amparo_y_proteccion_si_se_une_durante_la_denuncia(robot):
    p = _partida(robot, permitir_trucos=True)
    foco = p.j.foco
    _condenar(robot, p, 21)
    d = p.jus_preso()
    assert d["interrogatorio"] == {"apartado": True, "herido": True}
    assert p.j.foco == foco
    x, y, z = p.jus_presos_modulo()[:3]
    ident = x["id"]
    p.jus_sumar_confianza(ident, 100)
    assert p.sis.nucleo.agregar_preso(ident)
    assert IP.del_nucleo(p, ident)
    elegir(robot, "Protección de los presos")
    elegir(robot, "Protección de " + x["nombre"])
    assert "muere" in robot.dicho() and d["amparos"][ident]["agresor_muerto"]
    elegir(robot, "Protección de " + y["nombre"])
    p.jus_sumar_confianza(y["id"], 100)
    assert p.sis.nucleo.agregar_preso(y["id"])
    elegir(robot, "Avisar a la inspección")
    assert d["amparos"][y["id"]]["agresor_muerto"] and IP.del_nucleo(p, y["id"])
    antes = p.jus_confianza(z["id"])
    elegir(robot, "Protección de " + z["nombre"])
    vieja = fila(p, "Avisar a la inspección").accion
    elegir(robot, "Avisar a la inspección")
    vieja()
    assert p.jus_confianza(z["id"]) == min(100, antes + 10)
    assert d["amparos"][z["id"]] == {"amparo": True}
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict(), allow_nan=False)))
    assert robot.p.jus_preso()["amparos"] == d["amparos"]


def test_recaptura_y_ejecucion_con_reflejo(robot):
    p = _partida(robot, permitir_trucos=True)
    _poner(p, "invencible")
    _condenar(robot, p, 21)
    p.jus_fuga_hecha()
    assert p.jus()["fugado"]["condena"]
    p.j.estrellas = 2
    p.detener(sin_trato=True)
    _hasta_elegir(robot)
    robot.frames(2)
    assert p.jus_preso()["ejecucion"] and p.app.pila[-1].titulo == "Tribunal de Monteferro"
    assert "verdugo" in robot.dicho()
    orden = fila(p, "Confirmar la ejecución").accion
    robot.tecla(pygame.K_ESCAPE)
    orden()
    assert p.jus_preso() and not p.jus().get("verdugos_muertos")
    elegir(robot, "Revisar la sentencia")
    vida = p.j.salud
    repetir = fila(p, "Confirmar la ejecución").accion
    elegir(robot, "Confirmar la ejecución")
    repetir()
    assert p.j.salud == vida and not p.jus_preso()
    assert p.jus()["verdugos_muertos"] == 1


@pytest.mark.parametrize("motivo", ["apagada", "preventiva", "entrega", "pacifismo", "cumplida"])
def test_excepciones_a_recaptura(robot, motivo):
    p = _partida(robot, ejecucion_fuga=motivo != "apagada", maltrato_prision=False, pacifismo=motivo == "pacifismo")
    _condenar(robot, p, 10)
    preso = p.jus_preso()
    assert not preso.get("interrogatorio")
    if motivo == "preventiva":
        preso["preventiva"] = True
    if motivo == "cumplida":
        preso["desde"] = p.dia - 11
    p.jus_fuga_hecha()
    if motivo == "entrega":
        p.jus_entregarse()
        assert p.jus_preso() and not p.jus_preso().get("ejecucion")
    else:
        assert not tribunal_penal.recaptura(p, p.jus()["fugado"])


def test_cambiar_proteccion_cancela_orden_antigua(robot):
    p = _partida(robot, permitir_trucos=True)
    _poner(p, "invencible")
    _condenar(robot, p, 20)
    elegir(robot, "Solicitar audiencia")
    p.truco_alternar("invencible")
    elegir(robot, "Confirmar la ejecución")
    assert p.jus_preso() and not p.jus().get("verdugos_muertos")
    robot.tecla(pygame.K_ESCAPE)
    assert not p.jus_preso().get("ejecucion")
