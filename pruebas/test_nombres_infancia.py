"""La misma persona desde el nacimiento hasta los contactos adultos."""
import copy

import pygame

from juego import ciclo_vida as C, familia_origen as FO, nucleo_estado as NE, nombres_infancia as NI
from juego.entidades import Persona
from juego.menus import EntradaTexto
from pruebas.test_infancia_integracion import elegir, nueva
from pruebas.test_familia_contactos_hogares import registros, contactos, adulto


def escribir(robot, fila, valor):
    p = robot.p
    elegir(p.app, fila)
    campo = p.app.pila[-1]
    assert isinstance(campo, EntradaTexto)
    campo.texto = valor
    robot.tecla(pygame.K_RETURN)


def test_mismos_nombres_en_ambos_comienzos_sin_crear_amistad(robot):
    for prision in (False, True):
        robot.app.empezar_partida(None, infancia="prision" if prision else True)
        p = robot.p
        fs = registros(p)
        assert fs["padre"]["nombre"] == "Diego" and fs["madre"]["nombre"] == "Isabel"
        assert fs["madre"]["apellido"] == fs["padre"]["apellido"] == p.j.apellido
        assert FO.nombre(fs["tutora"]) == "Lucía Serrano"
        elegir(p.app, "Nombres a los cero años")
        assert "amistad_persona" not in p.j.infancia.datos
        assert not p.sis.amistad_infancia.registro_actual()
        assert FO.nombre(p.sis.amistad_infancia.preparar()) == "Clara Molina"


def test_nombres_al_nacer_no_cambian_claves_contactos_ni_afecto(robot):
    p = nueva(robot)
    f = registros(p)["madre"]
    k = f["id"]
    f["afecto"] = 100
    assert p.sis.nucleo.agregar_familiar(k)
    elegir(p.app, "Nombres a los cero años")
    escribir(robot, "Madre. Nombre", "Ana")
    escribir(robot, "Madre. Apellido", "López")
    escribir(robot, "Tutora de la familia. Nombre", "Teresa")
    escribir(robot, "Amistad de la infancia. Nombre", "Paula")
    assert "amistad_persona" not in p.j.infancia.datos
    assert p.j.infancia.datos["guardian"] == "Ana López"
    assert NE.miembros(p)[k]["nombre"] == "Ana López"
    robot.tecla(pygame.K_ESCAPE)
    p.app.empezar_partida(copy.deepcopy(p.a_dict()))
    p = robot.p
    assert FO.nombre(p.sis.amistad_infancia.preparar()) == "Paula Molina"
    assert FO.nombre(registros(p)["tutora"]) == "Teresa Serrano"
    assert registros(p)["madre"]["id"] == k and registros(p)["madre"]["afecto"] == 100
    adulto(p)
    FO.preparar(p)
    assert contactos(p)[k]["nombre"] == NE.miembros(p)[k]["nombre"] == "Ana López"


def test_no_cambia_un_nombre_al_cumplir_un_anio(robot):
    p = nueva(robot)
    s = p.sis.infancia
    f = registros(p)["madre"]
    C.cuerpo(p)["edad_dias"] = C.ANIO - 1
    elegir(p.app, "Nombres a los cero años")
    elegir(p.app, "Madre. Nombre")
    p.app.pila[-1].texto = "Otra"
    C.cuerpo(p)["edad_dias"] = C.ANIO
    robot.tecla(pygame.K_RETURN)
    robot.tecla(pygame.K_ESCAPE)
    assert not NI.disponible(s) and f["nombre"] == "Isabel"
    assert not any(o.texto.startswith("Nombres a los") for o in p.app.pila[-1].opciones)


def test_recluta_anonimo_con_nombre_reservado_se_conserva(robot):
    p = nueva(robot)
    elegir(p.app, "Nombres a los cero años")
    escribir(robot, "Reservar nombre", "Julián")
    robot.tecla(pygame.K_ESCAPE)
    q = Persona("civil", *p.pos(), "Peatón")
    q.ficha = {"confianza": 100}
    p.personas.append(q)
    c = C.cuerpo(p, q)
    assert p.sis.nucleo.ultima_decision(c, q=q)
    r = NE.ficha(p, q)
    assert r["alta_infancia"] and r["nombre"] == q.nombre == "Julián"
    p.app.empezar_partida(copy.deepcopy(p.a_dict()))
    assert NE.miembros(robot.p)[r["id"]]["nombre"] == "Julián"
