"""El personal del núcleo recoge las placas del módulo sin tocar la mochila."""
import copy

import pygame
import pytest

from juego import combate_interiores as CI, identidad_prision as IP, prision_prologo as PP
from juego.entidades import Objeto
from pruebas.test_181_justicia_carcel import _elegir
from pruebas.test_182_trucos import _poner
from pruebas.test_boda_penal import _iris
from pruebas.test_guardias_nucleo import hablar, invitacion
from pruebas.test_poblacion_prision import guardias
from pruebas.test_regreso_monteferro import escapar, visitar


def _invitar(robot, s, q):
    p = s.p
    p.jus_sumar_confianza(q.prision_id, 100)
    hablar(robot, s, q)
    _elegir(robot, invitacion(q))
    assert IP.del_nucleo(p, q.prision_id)
    robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1] is s


def _placa(culpa=False):
    o = Objeto("placa_policia", "Placa del agente", 50., 36.)
    o.tag = {"agente": "Unidad", "g": "m", "culpa": culpa}
    return o


def test_visita_con_placa_antigua_y_dos_guardias(robot):
    p, l = escapar(robot)
    p.cfg["placa_policia"], p.cfg["sin_policia"] = "normal", False
    _poner(p, "recoger_todo", "excluir_placas", "velocidad_mundo")
    p.tru()["velocidad"] = 0
    s = visitar(robot, p, l)
    for q in guardias(s):
        _invitar(robot, s, q)
    assert len(guardias(s)) == 2
    antigua = _placa()
    antigua.tag = None
    s.objetos.append(antigua)
    robot.tecla(pygame.K_ESCAPE)
    p.app.pila[:] = [p]
    s = visitar(robot, p, l)
    assert len(s.objetos) == 1
    o = s.objetos[0]
    assert o.tipo == "placa_policia" and (o.x, o.y) == (50., 36.)
    exterior = _placa()
    # Fuera del módulo también está activa la recogida de dinero del mapa.
    p.objetos[:] = [exterior]
    p.j.estrellas = 2
    antes = copy.deepcopy((p.j.objetos, p.j.armas, p.j.dinero, p.j.estrellas))
    s.actualizar(.01)
    assert o.recogido and o not in s.objetos and exterior in p.objetos
    assert not p.sup_tiene_placa() and not p.jus_preso()
    assert antes == (p.j.objetos, p.j.armas, p.j.dinero, p.j.estrellas)
    assert not CI.guardar(p)[CI._clave(l)]["objetos"]
    assert not p.j.stats.get("placas_robadas", 0)
    assert robot.dicho().count("una placa del suelo") == 1
    s.actualizar(.01)
    assert robot.dicho().count("una placa del suelo") == 1


@pytest.mark.parametrize("culpa", [True, False])
def test_procedencia_licita_o_no_sobrevive_a_la_visita(robot, culpa):
    p, l = escapar(robot)
    s = visitar(robot, p, l)
    o = _placa(culpa)
    o.tag["ignorar"] = {"privado": 1}
    s.objetos.append(o)
    guardado = s.a_dict()
    otra = PP.Visita(p, l, guardado)
    assert len(otra.objetos) == 1
    assert otra.objetos[0].tag == {"agente": "Unidad", "g": "m", "culpa": culpa}
    s.actualizar(.01)
    assert o in s.objetos


def test_guardia_sin_autorrecogida_respeta_eleccion_y_pruebas(robot):
    p, s, q, _ = _iris(robot)
    p.cfg["permitir_trucos"] = True
    p.cfg["placa_policia"], p.cfg["sin_policia"] = "normal", False
    _invitar(robot, s, q)
    _poner(p, "conservar_placas")
    assert not p.truco("recoger_todo")
    robo, suelo, dinero = _placa(True), _placa(), Objeto("dinero", "Efectivo", 50, 36)
    with s.contexto():
        p.objetos.append(robo)
        p.recoger(robo)
    previa = copy.deepcopy(p.sup()["placa"])
    s.objetos.extend([suelo, dinero])
    s.actualizar(.01)
    assert suelo in s.objetos
    p.truco_alternar("conservar_placas")
    q.dormido = True
    s.actualizar(.01)
    assert suelo in s.objetos
    q.dormido = False
    s.actualizar(.01)
    assert suelo not in s.objetos and dinero in s.objetos
    assert p.sup()["placa"] == previa and p.j.stats["placas_robadas"] == 1
    with s.contexto():
        p.recoger(suelo)
    assert p.sup()["placa"] == previa and not p.j.stats.get("placas_devueltas", 0)
