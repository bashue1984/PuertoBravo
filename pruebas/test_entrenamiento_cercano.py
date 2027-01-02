"""Práctica local voluntaria sin convertir a un peatón en blanco de un arma real."""
import copy

import pygame
import pytest

from juego import ciclo_vida as C, entrenamiento_nucleo as EN, nucleo_estado as NE
from juego.entidades import Persona
from pruebas.test_181_justicia_carcel import _elegir, _textos
from pruebas.test_182_trucos import _poner
from pruebas.test_guardias_nucleo import hablar
from pruebas.test_nucleo_leal import miembro, partida, persona
from pruebas.test_pactos_penal import escena


def _calle(robot):
    p = partida(robot, adultos=False)
    p.personas.clear()
    p.j.x, p.j.y = 100., 90.
    q = persona(p, nombre="Rocío", confianza=20)
    q.ficha.update(edad=28, nombre=q.nombre, presentado=True, disponible=False)
    return p, q


def _abrir(robot, p, q):
    p.objetivo = q
    robot.tecla(pygame.K_j)
    assert q.nombre in robot.app.pila[-1].titulo


def _puntos(robot):
    for _ in range(4):
        robot.tecla(pygame.K_SPACE)


def test_amistoso_ordinario_sin_lesiones_municion_ni_alta(robot):
    p, q = _calle(robot)
    p.dar_arma("lanzacohetes", 8)
    p.j.arma = "lanzacohetes"
    salud = p.j.salud, q.salud, p.j.dinero, q.dinero, copy.deepcopy(p.j.armas)
    assert not EN.golpe(p, p.j, q, 100) and not EN.iniciar(p, q)
    _abrir(robot, p, q)
    menu = robot.app.pila[-1]
    _elegir(robot, "Proponer un combate amistoso")
    turno = robot.app.pila[-1]
    assert isinstance(turno, EN.RondaAmistosa) and turno.asalto.pareja == (p.j, q)
    _puntos(robot)
    assert turno.asalto.puntos == [100, 0]
    assert not p.explosiones and not p.j.estrellas and not NE.miembro(p, q)
    assert salud == (p.j.salud, q.salud, p.j.dinero, q.dinero, p.j.armas)
    assert not q.hostil and not q.muerto
    robot.tecla(pygame.K_ESCAPE)
    assert robot.app.pila[-1] is menu and not EN.golpe(p, p.j, q)


def test_grupo_cercano_filtra_rechazos_identidad_y_altura(robot):
    p, a = _calle(robot)
    b = miembro(p, nombre="Pablo")
    b.x += 2.
    for campo, valor in (("hostil", True), ("x", p.j.x + 5.), ("alt", 8.), ("dormido", True), ("mapa", "otro")):
        q = miembro(p)
        setattr(q, campo, valor)
    menor = miembro(p)
    C.cuerpo(p, menor)["edad_dias"] = 17 * C.ANIO
    rechaza = miembro(p)
    rechaza.ficha["acepta_entrenar"] = False
    _abrir(robot, p, a)
    _elegir(robot, "Entrenar por turnos")
    turno = robot.app.pila[-1]
    assert [x for x, _ in turno.rivales] == [a, b]
    _puntos(robot)
    _elegir(robot, "Siguiente rival")
    assert turno.asalto.pareja == (p.j, b)
    robot.frames(3, dt=.08)
    assert turno.asalto.puntos == [0, 100] and not p.j.estrellas
    assert "Siguiente rival" not in _textos(robot)


def test_retirarse_o_rechazar_no_autoriza_ataques(robot):
    p, q = _calle(robot)
    q.ficha["acepta_entrenar"] = False
    _abrir(robot, p, q)
    menu = robot.app.pila[-1]
    _elegir(robot, "Proponer un combate amistoso")
    assert robot.app.pila[-1] is menu and "prefiere no entrenar" in robot.dicho()
    q.ficha["acepta_entrenar"] = True
    _elegir(robot, "Proponer un combate amistoso")
    turno = robot.app.pila[-1]
    assert isinstance(turno, EN.RondaAmistosa)
    p.personas.remove(q)
    persona(p, nombre=q.nombre)
    robot.tecla(pygame.K_SPACE)
    assert turno.asalto.puntos == [100, 100] and robot.app.pila[-1] is menu


@pytest.mark.parametrize("velocidad, restantes", [(0, 100), (5, 100), (100, 0)])
def test_reloj_de_actividad_y_pacifismo(robot, velocidad, restantes):
    p, q = _calle(robot)
    _poner(p, "velocidad_mundo")
    p.tru()["velocidad"] = velocidad
    p.cfg["pacifismo"] = True
    _abrir(robot, p, q)
    assert not any("combate amistoso" in s for s in _textos(robot))
    robot.tecla(pygame.K_ESCAPE)
    p.cfg["pacifismo"] = False
    _abrir(robot, p, q)
    _elegir(robot, "Proponer un combate amistoso")
    turno = robot.app.pila[-1]
    robot.frames(5, dt=.05)
    assert turno.asalto.puntos[0] == restantes
    if restantes:
        _puntos(robot)
        assert turno.asalto.puntos == [100, 0]


def test_interior_penal_guarda_cuerpos_y_restaura_el_mapa(robot):
    p, s, guardia, otra, preso = escena(robot)
    s.posiciones[guardia] = s.posiciones[preso] = s.xy
    calle = p.mundo, p.pos()
    salud = p.j.salud, guardia.salud, preso.salud
    hablar(robot, s, guardia)
    _elegir(robot, "Entrenar por turnos")
    turno = robot.app.pila[-1]
    assert turno.asalto.pareja == (p.j, guardia) and any(q is preso for q, _ in turno.rivales)
    _puntos(robot)
    assert turno.asalto.puntos == [100, 0]
    robot.tecla(pygame.K_ESCAPE)
    robot.tecla(pygame.K_ESCAPE)
    assert robot.app.pila[-1] is s and (p.mundo, p.pos()) == calle
    assert salud == (p.j.salud, guardia.salud, preso.salud)


def test_llegada_al_nucleo_exige_presencia_y_acuerdo(robot):
    p, q = _calle(robot)
    q.ficha["confianza"] = 100
    assert p.sis.nucleo.agregar(q)
    q.x += 5.
    assert not EN.puede_iniciar(p, q) and not EN.iniciar(p, q)
    q.x -= 5.
    q.ficha["acepta_entrenar"] = False
    assert not EN.iniciar(p, q)
    q.ficha["acepta_entrenar"] = True
    assert EN.iniciar(p, q) and p.sis.nucleo.asalto.puntos == [100, 75]


def test_peaton_sin_charla_previa_y_cambio_de_cuerpo(robot):
    p, a = _calle(robot)
    otro = Persona("civil", p.j.x + 1, p.j.y)
    p.personas.append(otro)
    sin_edad = persona(p, nombre="Sin edad conocida")
    salud = otro.salud
    _abrir(robot, p, a)
    _elegir(robot, "Entrenar por turnos")
    turno = robot.app.pila[-1]
    assert [q for q, _ in turno.rivales] == [a, otro]
    assert otro.ficha["edad"] >= 18 and not otro.ficha["presentado"]
    assert not NE.identidad(p, sin_edad)
    _puntos(robot)
    p.j.ciclo_vida["jugador"] = C.nuevo_cuerpo(p, 25)
    assert not turno._vigente()
    robot.frames(1)
    assert turno not in robot.app.pila
    assert not otro.hostil and otro.salud == salud


def test_cambio_de_opciones_detiene_los_dos_lados(robot):
    p, a = _calle(robot)
    _abrir(robot, p, a)
    _elegir(robot, "Proponer un combate amistoso")
    turno = robot.app.pila[-1]
    p.cfg["entrenamiento_nucleo"] = False
    robot.frames(2)
    assert turno not in robot.app.pila and turno.asalto.puntos == [100, 100]
    assert not EN.puede_iniciar(p, a)
