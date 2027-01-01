"""Desenlaces del archivo sumergido, combate opcional y regreso a Cénit."""
import json

import pygame
import pytest

from juego import rompeolas, senderos
from pruebas.test_cenit import _abrir, _entrar, _saldos, _viajar
from pruebas.test_comunidades import elegir, fila
from pruebas.test_orbita import telefono, visitar


def _enlace(robot, s):
    visitar(robot, s, 4)
    elegir(robot, "Explorar el rompeolas")
    a = s.app.pila[-1]
    assert isinstance(a, rompeolas.Archivo)
    return a


def _ciudad(robot, cafes=False):
    p, s = _abrir(robot)
    visitar(robot, s, 4)
    assert not any("rompeolas" in o.texto for o in s.app.pila[-1].opciones)
    robot.tecla(pygame.K_ESCAPE)
    for k in s.sectores:
        if k != s.clave:
            _viajar(robot, s, k)
        visitar(robot, s, 1)
        if cafes:
            visitar(robot, s, 3)
    return p, s


@pytest.mark.parametrize("accion,clave,materiales,piezas", [
    ("Emitir desde", "puerto", 0, 6), ("Plantar en", "jardin", 6, 0), ("Compartir con", "ambos", 6, 6)])
def test_tres_finales_con_tregua_y_un_solo_pago(robot, accion, clave, materiales, piezas):
    p, s = _ciudad(robot, clave == "ambos")
    a = _enlace(robot, s)
    assert senderos.plano_valido(a.mapas[a.clave]["filas"], 4) and len(a.patrulla) == 2
    robot.tecla(pygame.K_t)
    assert not a.patrulla
    visitar(robot, a, 3)
    assert not a.d.get("cintas")
    visitar(robot, a, 1)
    visitar(robot, a, 3)
    assert a.d["cintas"]
    visitar(robot, a, 4)
    assert any("Compartir con" in o.texto for o in s.app.pila[-1].opciones) == (clave == "ambos")
    obsoleta = fila(p, accion).accion
    dinero, agua, m, v = _saldos(p)
    elegir(robot, accion)
    obsoleta()
    assert s.app.pila[-1] is s and s.d["archivo"] == clave
    assert _saldos(p) == (dinero, agua, m + materiales, v + piezas)
    visitar(robot, s, 4)
    assert not any("Explorar el rompeolas" in o.texto for o in s.app.pila[-1].opciones)


def test_volver_con_las_cintas_y_la_tregua_intacta(robot):
    p, s = _ciudad(robot)
    a = _enlace(robot, s)
    robot.tecla(pygame.K_q)
    assert a.blanco in a.patrulla
    robot.tecla(pygame.K_t)
    visitar(robot, a, 1)
    visitar(robot, a, 3)
    a.d["energia"] = 21
    robot.tecla(pygame.K_ESCAPE)
    assert s.app.pila[-1] is s and s.d["energia"] == 21
    robot.tecla(pygame.K_ESCAPE)
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict(), allow_nan=False)))
    p = robot.p
    p.app.pila[:] = [p]
    telefono(robot)
    s = _entrar(robot)
    a = _enlace(robot, s)
    assert not a.patrulla and a.d["cintas"] and a.destino == 4 and a.d["energia"] == 21
    visitar(robot, a, 2)
    assert a.d["energia"] == 100
    visitar(robot, a, 4)
    elegir(robot, "Emitir desde")
    assert s.d["archivo"] == "puerto"


def test_combate_del_archivo_no_reabre_la_guerra_de_aurora(robot):
    p, s = _ciudad(robot)
    a = _enlace(robot, s)
    for _ in range(100):
        if not a.patrulla:
            break
        if not a.blanco:
            robot.tecla(pygame.K_q)
        pasos = a.ruta(a.blanco)
        robot.tecla(pasos[0] if len(pasos) > a.alcance("distancia") else pygame.K_SPACE)
    assert not a.patrulla and a.d.get("baja")
    robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1] is s and not s.patrulla and not s.siguiente_obra()
    vuelta = _enlace(robot, s)
    assert not vuelta.patrulla
