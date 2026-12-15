"""La búsqueda de una sola identidad no da vidas a los demás transeúntes."""
import copy

import pytest

from juego import ciclo_vida as C, nucleo_espiritu as NS, sucesion_laboral as SL
from juego.entidades import Persona, Vehiculo
from pruebas.test_nucleo_leal import partida, miembro
from pruebas.test_sucesion_laboral import _empleado
from pruebas.test_ultima_decision_fisica import madre, comprobar


def test_ultima_decision_no_inicializa_al_peaton_ni_al_pasajero(robot):
    p, q, f = madre(robot)
    vecino = Persona("civil", *p.pos(), q.nombre)
    pasajero = Persona("civil", *p.pos(), q.nombre)
    p.personas.append(vecino)
    v = Vehiculo(p.modelos["sedan"], *p.pos(), 0)
    v.pasajeros = [pasajero]
    p.vehiculos.append(v)
    p.danar_persona(q, q.salud, atropello=True)
    comprobar(p, q, f)
    assert not hasattr(vecino, "ciclo_vida") and not hasattr(pasajero, "ciclo_vida")


@pytest.mark.parametrize("clave", ["_vida_social_id", "contacto_id"])
def test_vincula_el_cuerpo_social_actual_sin_crear_otro_contacto(robot, clave):
    p = partida(robot)
    pid, segundo = [f["id"] for f in p.dato_adulto("personas")[:2]]
    r = C.social(p, pid)
    c = r["cuerpo"] = C.nuevo_cuerpo(p, edad=24)
    q = Persona("civil", *p.pos(), r["nombre"])
    if clave == "_vida_social_id":
        q._vida_social_id = pid
    else:
        q.ficha = {"contacto_id": pid}
    otro = Persona("civil", *p.pos(), q.nombre)
    otro._vida_social_id = segundo
    p.personas.extend([q, otro])
    sociales = copy.deepcopy(C.estado(p)["sociales"])
    assert NS._actores(p, c["id"]) == [q]
    assert q.ciclo_vida is c and not hasattr(otro, "ciclo_vida")
    assert C.estado(p)["sociales"] == sociales


@pytest.mark.parametrize("empleado", [False, True])
def test_reconoce_la_ficha_laboral_y_no_al_homonimo(robot, empleado):
    p, _, jefe = _empleado(robot)
    q = next(iter(p._sucesion_empleados)) if empleado else jefe
    c = C.cuerpo(p, q)
    assert SL.registro_actor(p, q)["cuerpo"]["ciclo_vida"] is c
    del q.ciclo_vida
    otro = Persona("civil", *p.pos(), q.nombre)
    otro.tag = SL.TAG
    p.personas.append(otro)
    assert NS._actores(p, c["id"]) == [q]
    assert q.ciclo_vida is c and not hasattr(otro, "ciclo_vida")


def test_detecta_dos_actores_del_mismo_cuerpo_y_no_concede_dos_formas(robot):
    p = partida(robot)
    q = miembro(p)
    c = q.ciclo_vida
    copia = Persona("civil", *p.pos(), "Otro nombre")
    copia.ciclo_vida = copy.deepcopy(c)
    p.personas.append(copia)
    assert not NS.entrar(p, c)
    assert copia.ciclo_vida is c
