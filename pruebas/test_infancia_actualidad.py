"""Noticias, ayuda médica y paseos sobre el menú de una partida real."""
import copy

import pygame

from juego import ciclo_vida as C, infancia_actualidad as A, infancia_familia as F
from juego import paseo_familia as PF, menus_infancia
from pruebas.test_infancia_integracion import nueva, elegir


def test_atencion_familiar_previa_a_la_agonia_y_recarga(robot):
    p = nueva(robot)
    s = p.sis.infancia
    adultos = F._registros(s)
    assert len(adultos) >= 3
    saldo = p.j.dinero
    for r in adultos:
        assert C.infectar(p, r, grave=True)
        C._terminal(r["cuerpo"], "enfermedad")
    assert C.infectar(p, grave=True)
    C.paso(p, 120)
    assert not C.cuerpo(p)["enfermedad"]
    assert all(F._vivo(r) and not r["cuerpo"].get("agonia") and not r["cuerpo"]["enfermedad"] for r in adultos)
    assert p.j.dinero == saldo and s.avanzar(1440)
    assert len([e for e in s.datos["sucesos_familia"] if e["clase"] == "consulta"]) == len(adultos)
    antes = A.noticias(s)
    p.app.empezar_partida(copy.deepcopy(p.a_dict()))
    s = robot.p.sis.infancia
    F.actualizar(s)
    assert A.noticias(s) == antes
    r = F._registros(s)[0]
    s.datos["fase"] = "prision"
    assert C.infectar(robot.p, r, grave=True)
    C.paso(robot.p, 1)
    assert r["cuerpo"]["enfermedad"]


def test_no_resucita_ni_anula_la_vejez(robot):
    p = nueva(robot)
    s = p.sis.infancia
    madre, padre = F._registros(s)[:2]
    madre["cuerpo"]["muerto"] = True
    C._terminal(padre["cuerpo"], "vejez")
    F.actualizar(s)
    assert not F._vivo(madre) and padre["cuerpo"]["agonia"]["causa"] == "vejez"
    assert not PF.disponible(s, madre) and not PF.disponible(s, padre)


def test_actualidad_solo_lee_hechos_guardados(robot):
    p = nueva(robot)
    s = p.sis.infancia
    p.j.trucos["noticias"] = [{"dia": p.dia, "texto": "Un titular de la partida"}]
    p.j.mundo_cuenta["diario"] = {"dia": p.dia, "secciones": {"portada": ["Un titular de la partida", "El tiempo"]}}
    C.estado(p)["brote"] = {"inicio": p.dia, "hasta": p.dia + 2, "origen": "natural"}
    F.actualizar(s)
    d = copy.deepcopy(s.datos)
    antes = p.dia, p.reloj, p.j.dinero
    m = elegir(p.app, "Noticias y actualidad")
    filas = [o.texto for o in p.app.pila[-1].opciones]
    assert sum("Un titular" in t for t in filas) == 1 and "fiebre brava" in filas[0]
    assert any("El tiempo" in t for t in filas)
    robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1] is m and s.datos == d
    assert (p.dia, p.reloj, p.j.dinero) == antes


def paseo(p):
    elegir(p.app, "Explorar con un progenitor")
    elegir(p.app, p.app.pila[-1].opciones[0].texto)
    paseo = p.app.pila[-1]
    assert isinstance(paseo, PF.Paseo)
    return paseo


def test_paseo_del_adulto_conserva_al_menor_y_termina_al_cumplir_18(robot):
    p = nueva(robot)
    p.cfg["movimiento"] = "brujula"
    inicio = p.j, p.pos(), p.j.dinero, copy.deepcopy(p.j.mochila)
    a = paseo(p)
    assert a.r in F._registros(a.s) and PF.disponible(a.s, a.r)
    assert C.infectar(p, a.r, grave=True)
    robot.tecla(pygame.K_m)
    assert not a.r["cuerpo"]["enfermedad"]
    robot.tecla(pygame.K_w)
    robot.tecla(pygame.K_l)
    xy = a.x, a.y
    for key in PF.MM.ORDEN:
        robot.tecla(key)
        if xy != (a.x, a.y):
            break
    assert xy != (a.x, a.y)
    assert (p.j, p.pos(), p.j.dinero, p.j.mochila) == inicio
    robot.tecla(pygame.K_ESCAPE)
    assert isinstance(p.app.pila[-1], menus_infancia.MenuInfancia)
    b = paseo(p)
    C.cuerpo(p)["edad_dias"] = 18 * C.ANIO - .25
    p.reloj = 1439.
    assert b.s.avanzar(1.)
    b.actualizar(.01)
    assert not b.vigente() and not a.vigente()
    assert b.s.datos["fase"] == "transicion" and isinstance(p.app.pila[-1], menus_infancia.MenuInfancia)
    assert not any(o.texto.startswith("Explorar con") for o in p.app.pila[-1].opciones)
