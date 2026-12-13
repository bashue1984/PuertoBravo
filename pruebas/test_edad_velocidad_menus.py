"""Accesos nativos a la velocidad de edad sin adelantar reloj ni condena."""
import copy
import json

import pygame
import pytest

from juego import ciclo_vida as C, edad_velocidad as EV, prision_prologo as PP, menus_justicia as MJ
from juego.menus import Menu
from pruebas.test_ciclo_vida import _base, _persona
from pruebas.test_182_trucos import _poner
from pruebas.test_prision_prologo import entrar as entrar_prologo
from pruebas.test_181_justicia_carcel import _condenar, _elegir


def opcion(robot):
    m = robot.app.pila[-1]
    assert isinstance(m, Menu)
    m.i = next(i for i, o in enumerate(m.opciones) if o.texto.startswith("Velocidad de envejecimiento:"))
    return m, m.opciones[m.i]


def foto(p):
    return (p.dia, p.reloj, C.cuerpo(p)["edad_dias"], copy.deepcopy(p.jus_preso()),
            p.j.infancia.datos.get("prision_rapida"))


@pytest.mark.parametrize("inicio,tecla", [(12., pygame.K_LEFT), (.1, pygame.K_RIGHT)])
def test_escape_prision_fisica_f1_y_flechas_cambian_solo_tasa(robot, inicio, tecla):
    p, escena = entrar_prologo(robot)
    p.cfg["velocidad_edad"] = inicio
    antes = foto(p)
    robot.tecla(pygame.K_ESCAPE)
    m, _ = opcion(robot)
    robot.tecla(pygame.K_F1)
    assert "1.0" in robot.dicho() and "día de calendario" in robot.dicho()
    assert p.cfg["velocidad_edad"] == inicio and foto(p) == antes
    robot.tecla(tecla)
    assert p.cfg["velocidad_edad"] == C.velocidad(p) == 1.0
    assert foto(p) == antes and p.app.pila[-1] is m
    _elegir(robot, "Cumplir la condena más deprisa")
    assert "velocidad de envejecimiento 1.0" in p.app.pila[-1].titulo
    assert "21" in p.app.pila[-1].titulo and not PP.datos(p)["prision_rapida"]
    _elegir(robot, "Seguir jugando")
    assert foto(p) == antes


@pytest.mark.parametrize("sin_cuerpo", [False, True])
def test_menu_prision_ordinaria_comparte_el_ajuste_y_no_cumple_dias(robot, monkeypatch, sin_cuerpo):
    p = _base(robot, monkeypatch)
    if sin_cuerpo:
        p.j.ciclo_vida.clear()
        assert p.j.ciclo_vida.get("jugador") is None
    p.cfg["justicia_carcel"] = True
    _condenar(robot, p, 20)
    assert p.jus_preso() is not None
    p.cfg["velocidad_edad"] = 12.
    antes = foto(p)
    m, _ = opcion(robot)
    assert isinstance(p.j.ciclo_vida.get("jugador"), dict)
    robot.tecla(pygame.K_LEFT)
    assert p.cfg["velocidad_edad"] == C.velocidad(p) == 1.0
    assert foto(p) == antes and p.app.pila[-1] is m


def abrir_telefono(robot, p):
    p.app.pila[:] = [p]
    robot.tecla(pygame.K_m)
    _elegir(robot, "Edad, salud y familia")
    return opcion(robot)


def test_telefono_m_fuera_de_prision_explica_uno_y_no_cambia_edad(robot, monkeypatch):
    p = _base(robot, monkeypatch)
    p.cfg["velocidad_edad"] = 12.
    C.cuerpo(p)
    antes = foto(p)
    m, _ = abrir_telefono(robot, p)
    robot.tecla(pygame.K_F1)
    assert "1.0" in robot.dicho() and "inmortalidad" in robot.dicho()
    assert foto(p) == antes
    robot.tecla(pygame.K_LEFT)
    assert p.cfg["velocidad_edad"] == 1.0 and foto(p) == antes
    assert p.app.pila[-1] is m


@pytest.mark.parametrize("inmortal", [False, True])
def test_un_dia_nativo_con_tasa_uno_suma_un_dia_respetando_inmortalidad(robot, monkeypatch, inmortal):
    p = _base(robot, monkeypatch)
    q = _persona(p)
    p.cfg["velocidad_edad"] = 12.
    if inmortal:
        _poner(p, "inmortal")
    cj, cq = C.cuerpo(p), C.cuerpo(p, q)
    antes_j, antes_q, dia = cj["edad_dias"], cq["edad_dias"], p.dia
    abrir_telefono(robot, p)
    robot.tecla(pygame.K_LEFT)
    while p.app.pila[-1] is not p:
        robot.tecla(pygame.K_ESCAPE)
    p.pasar_horas(24)
    assert p.dia == dia + 1 and cq["edad_dias"] == pytest.approx(antes_q + 1), "CALENDAR_RATE_ONE"
    assert cj["edad_dias"] == pytest.approx(antes_j if inmortal else antes_j + 1)
    assert p.truco("inmortal") is inmortal


def test_callback_de_menu_cerrado_no_cambia_la_tasa(robot, monkeypatch):
    p = _base(robot, monkeypatch)
    p.cfg["velocidad_edad"] = 1.
    m, o = abrir_telefono(robot, p)
    repetir = o.ajuste
    robot.tecla(pygame.K_ESCAPE)
    assert m not in p.app.pila
    repetir(1)
    assert p.cfg["velocidad_edad"] == 1., "AGE_MENU_OWNERSHIP"


@pytest.mark.parametrize("cambio", ["cuerpo", "carga", "posesion", "ingreso"])
def test_callback_de_otro_cuerpo_partida_control_o_condena_no_cambia_ajuste(robot, monkeypatch, cambio):
    p = _base(robot, monkeypatch)
    if cambio == "ingreso":
        p.cfg["justicia_carcel"] = True
        _condenar(robot, p, 20)
        assert p.jus_preso() is not None
        m, o = opcion(robot)
    else:
        m, o = abrir_telefono(robot, p)
    p.cfg["velocidad_edad"] = 1.
    repetir = o.ajuste
    if cambio == "cuerpo":
        C.cuerpo(p)["id"] += "-otro"
    elif cambio == "posesion":
        p.sis.posesion.cambiar_contexto()
    elif cambio == "ingreso":
        p.j.justicia["preso"] = copy.deepcopy(p.jus_preso())
    else:
        p.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    repetir(1)
    assert p.app.cfg["velocidad_edad"] == 1.


def test_funciones_nativas_conservan_sus_preajustes_y_el_guardado(robot, monkeypatch):
    p = _base(robot, monkeypatch)
    p.cfg["velocidad_edad"] = .1
    C.cambiar_velocidad(p.app, 1)
    assert C.velocidad(p) == 1.
    C.cambiar_velocidad(p.app, -1)
    assert C.velocidad(p) == .1
    abrir_telefono(robot, p)
    robot.tecla(pygame.K_RIGHT)
    datos = json.loads(json.dumps(p.a_dict()))
    p.app.empezar_partida(datos)
    nuevo = p.app.partida
    assert nuevo.cfg["velocidad_edad"] == C.velocidad(nuevo) == 1.
    abrir_telefono(robot, nuevo)
    assert "1.0" in opcion(robot)[1].texto
