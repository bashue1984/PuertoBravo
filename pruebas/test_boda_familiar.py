"""Bodas en la casa de los padres con la familia canónica del prólogo."""
import copy

import pygame
import pytest

from juego import bodas_nucleo, charla, ciclo_vida as C, combate_interiores as CI, menus_juego, nucleo_estado as NE
from pruebas.test_181_justicia_carcel import _elegir
from pruebas.test_bodas_nucleo import _alta
from pruebas.test_infancia_integracion import nueva
from pruebas.test_nucleo_leal import persona
from pruebas.test_infancia_familia_adulta import terminar_familia


def _familia(robot):
    p = nueva(robot)
    terminar_familia(p)
    p.cfg["permitir_trucos"], p.cfg["pareja_familiar"] = True, True
    p.cfg["mi_genero"], p.cfg["atraccion"], p.cfg["horarios"] = "h", "mujeres", "apagado"
    casa = p.lugares["casa_padres"]
    p.j.x, p.j.y = casa.x, casa.y
    p.reloj = 12 * 60
    miembros = C.estado(p)["familia"]
    familia = [miembros[k] for k in p.j.infancia.datos["familia_ids"]]
    assert len(familia) == 3 and p.mundo.id == casa.mapa
    for f in familia:
        f["bienestar"] = 50.
    return p, casa, familia


def _entrar(p, casa, robot):
    menus_juego.lugar(p, casa)
    _elegir(robot, "Combatir dentro del edificio")
    s = p.app.pila[-1]
    assert isinstance(s, CI.Escena) and s.l is casa
    return s


@pytest.mark.parametrize("llamada", [True, False])
def test_boda_en_casa_por_telefono_o_en_el_registro(robot, llamada):
    p, casa, familia = _familia(robot)
    r = _alta(p, "Aina", "m", "h")
    s = _entrar(p, casa, robot)
    personas = list(p.personas)
    hogares = [f["lugar"] for f in familia]
    familia[0]["bienestar"] = 98.
    if llamada:
        robot.tecla(pygame.K_m)
        _elegir(robot, "Núcleo leal")
        _elegir(robot, "Aina")
    else:
        bodas_nucleo.menu(p)
    _elegir(robot, "Proponer matrimonio a Aina")
    _elegir(robot, "No, volver")
    assert not r.get("asistentes_boda") and familia[1]["bienestar"] == 50.
    _elegir(robot, "Proponer matrimonio a Aina")
    si = next(o.accion for o in p.app.pila[-1].opciones if o.texto == "Sí, acepto")
    _elegir(robot, "Sí, acepto")
    si()
    assert s in p.app.pila and r["compromiso"] == "casados"
    assert p.j.stats["bodas"] == 1 and p.personas == personas
    assert set(r["asistentes_boda"]) == {f["id"] for f in familia}
    assert all(f["nombre"] in robot.dicho() for f in familia)
    assert [f["lugar"] for f in familia] == hogares
    assert [f["bienestar"] for f in familia] == [100., 75., 75.]
    p.app.empezar_partida(copy.deepcopy(p.a_dict()))
    j = robot.p.j
    assert j.relaciones["Aina"]["asistentes_boda"] == r["asistentes_boda"]
    assert [j.ciclo_vida["familia"][f["id"]]["cuerpo"]["cuidados_personales"]["bienestar"]
            for f in familia] == [100., 75., 75.]


def test_no_traslada_a_un_familiar_ausente_ni_cuenta_a_un_fallecido(robot):
    p, casa, familia = _familia(robot)
    _entrar(p, casa, robot)
    familia[0]["cuerpo"]["muerto"] = True
    familia[2]["traslado"] = {"destino": "hospital"}
    r = _alta(p, "Lina", "m", "h", unirse=False)
    p.hon_boda_celebrar(p.persona_social("Lina"), horas=0)
    assert r["asistentes_boda"] == [familia[1]["id"]]
    assert [f["bienestar"] for f in familia] == [50., 75., 50.]


def test_no_basta_con_pasar_por_la_puerta(robot):
    p, casa, familia = _familia(robot)
    r = _alta(p, "Lina", "m", "h", unirse=False)
    p.hon_boda_celebrar(p.persona_social("Lina"), horas=0)
    assert not r.get("asistentes_boda") and all(f["bienestar"] == 50. for f in familia)


def test_j_tras_pedir_una_cita_en_el_salon(robot):
    p, casa, familia = _familia(robot)
    q = persona(p, nombre="Lina")
    charla.ficha(q).update(nombre="Lina", apellido="Ramos", genero="m", edad=31, le_atraen="h",
                           confianza=100, disponible=True, interes=True, caracter="amable", presentado=True)
    assert p.sis.nucleo.agregar(q)
    m = NE.ficha(p, q)
    s = _entrar(p, casa, robot)
    robot.tecla(pygame.K_m)
    _elegir(robot, "Núcleo leal")
    _elegir(robot, "Lina")
    _elegir(robot, "Pedir una cita en persona")
    assert p.app.pila[-1] is s and q in s.visitantes
    robot.tecla(pygame.K_j)
    _elegir(robot, "Proponer matrimonio a Lina")
    _elegir(robot, "Sí, acepto")
    assert bodas_nucleo.conyuge(p, m["social"])
    assert set(p.relacion(m["social"])["asistentes_boda"]) == {f["id"] for f in familia}
    assert all(f["bienestar"] == 75. for f in familia)
