"""Las decisiones de otras parejas no pasan por la agenda ni por las preferencias del jugador."""
import json

import pytest

from juego import bodas_nucleo as B, nucleo_estado as NE
from pruebas.test_bodas_nucleo import _alta
from pruebas.test_nucleo_leal import partida


def _dos(robot):
    p = partida(robot, pareja_familiar=True, mi_genero="h", atraccion="hombres")
    _alta(p, "Clara", "m", "hm")
    _alta(p, "Teresa", "m", "m")
    p.personas.clear()
    return p


def test_consultar_bodas_al_cargar_no_crea_miembros(robot):
    p = partida(robot)
    p.j.comunidad.nucleo = {}
    p.sis.nucleo.al_cargar()
    assert not p.sis.nucleo._boda_pendiente
    assert p.j.comunidad.nucleo == {}
    bodas = [{"invitacion": True}]
    p.j.comunidad.nucleo["matrimonios"] = bodas
    p.sis.nucleo.al_cargar()
    assert p.sis.nucleo._boda_pendiente
    assert p.j.comunidad.nucleo == {"matrimonios": bodas}


def test_pareja_autonoma_con_dia_repetido_y_recarga(robot):
    p = _dos(robot)
    dia = p.dia
    saldo = p.j.dinero
    p.sis.nucleo._tiempo(1439)
    p.sis.nucleo._tiempo(0)
    assert not list(B._noviazgos(p))
    p.sis.nucleo._tiempo(1)
    a, = B._noviazgos(p)
    assert not B._uniones(p)
    assert "deciden empezar a salir" in p.sis.nucleo.estado()["telepatia"][-1]
    assert {a["a"], a["b"]} == {NE.contacto(p, k)["id"] for k in ("Clara", "Teresa")}
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    p = robot.p
    p.app.pila[:] = [p]
    p.sis.nucleo._tiempo(1440)
    assert "celebran su boda" in p.sis.nucleo.estado()["telepatia"][-1]
    p.sis.nucleo._tiempo(1440)
    assert not list(B._noviazgos(p)) and len(B._uniones(p)) == 1
    assert not p.j.pareja and p.j.dinero == saldo and p.dia == dia and p.app.pila == [p]


@pytest.mark.parametrize("cambio", ["quiere_casarse", "interes", "disponible", "le_atraen", "edad"])
def test_no_hay_boda_si_cambian_las_circunstancias(robot, cambio):
    p = _dos(robot)
    assert B.iniciativas(p, 1440)
    perfil = p.j.relaciones["Teresa"]["contacto"]
    perfil[cambio] = {"edad": 17, "le_atraen": "h"}.get(cambio, False)
    assert not B.iniciativas(p, 1440) and not B._uniones(p)


def test_el_tiempo_detenido_y_la_partida_en_red_no_emparejan(robot):
    p = _dos(robot)
    assert not B.iniciativas(p, 0)
    p.en_servidor = True
    assert not B.iniciativas(p, 1440)
    p.en_servidor = False
    p.cfg["pareja_familiar"] = p.cfg["adultos"] = False
    assert not B.iniciativas(p, 1440)
    assert not list(B._noviazgos(p)) and not B._uniones(p)
