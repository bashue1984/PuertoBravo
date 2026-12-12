"""Los cursos sin título respetan el truco de estudiar y los límites restantes."""
import copy

import pygame
import pytest

from juego import menus_vida
from juego.vida import HAB_NOMBRE
from pruebas.ayudas.menus import elegir
from pruebas.test_182_trucos import _partida, _poner


def preparar(robot, hab, activar=True):
    p = _partida(robot)
    p.reloj = 8 * 60
    p.j.dinero = 5000
    p.j.banco = 0
    p.j.hab[hab] = 0
    p.j.curso_dia = p.dia - 1
    p.cfg["ritmo_experiencia"] = "normal"
    for clave in ("mod_enemigos", "mod_policia", "mod_dinero"):
        p.cfg[clave] = False
    if activar:
        _poner(p, "estudiar_sin_espera")
    return p


def estado(p, hab):
    return (p.dia, p.reloj, p.j.dinero, p.j.hab[hab], p.j.curso_dia)


@pytest.mark.parametrize("hab", list(HAB_NOMBRE))
def test_dos_cursos_de_habilidad_seguidos_y_apagar_restaura_limite(robot, hab):
    p = preparar(robot, hab)
    dia, hora, dinero, xp, _ = estado(p, hab)
    precio = p.precio("curso", 250)
    p.curso(hab)
    p.curso(hab)
    assert p.dia == dia
    assert p.reloj == pytest.approx(hora + 8 * 60)
    assert p.j.dinero == dinero - 2 * precio
    assert p.j.hab[hab] == xp + 640
    assert p.j.curso_dia == dia
    p.truco_alternar("estudiar_sin_espera")
    antes = estado(p, hab)
    p.curso(hab)
    assert estado(p, hab) == antes
    assert "Ya has ido a clase hoy" in robot.dicho()


@pytest.mark.parametrize("hab", list(HAB_NOMBRE))
def test_sin_truco_solo_un_curso_diario_de_cualquier_habilidad(robot, hab):
    p = preparar(robot, hab, activar=False)
    p.curso(hab)
    antes = estado(p, hab)
    p.curso(hab)
    assert estado(p, hab) == antes
    assert "Ya has ido a clase hoy" in robot.dicho()


@pytest.mark.parametrize("limite", ["dinero", "nivel"])
def test_repetir_cursos_conserva_precio_y_nivel_maximo(robot, limite):
    p = preparar(robot, "conduccion")
    p.j.curso_dia = p.dia
    if limite == "dinero":
        p.j.dinero = 0
    else:
        p.j.hab["conduccion"] = 6000
    antes = estado(p, "conduccion")
    p.curso("conduccion")
    assert estado(p, "conduccion") == antes
    if limite == "nivel":
        assert "nivel máximo" in robot.dicho()


@pytest.mark.parametrize("hab", ["conduccion", "punteria"])
def test_menu_academia_admite_dos_clases_por_teclado(robot, hab):
    p = preparar(robot, hab)
    l = next(l for l in p.lugares.values() if hab in (l.get("cursos") or []))
    menus_vida.academia(p, l)
    prefijo = "Curso de " + HAB_NOMBRE[hab] + ":"
    elegir(robot, prefijo, tecla=pygame.K_F1)
    assert "Estudiar sin esperar" in robot.dicho()
    elegir(robot, prefijo)
    elegir(robot, prefijo)
    assert p.j.hab[hab] == 640
    assert p.reloj == pytest.approx(16 * 60)


def test_cargar_y_dia_marmota_no_reponen_espera_con_truco(robot):
    p = preparar(robot, "conduccion")
    _poner(p, "dia_marmota")
    p.reloj = 22 * 60
    dia = p.dia
    p.curso("conduccion")
    assert p.dia == dia
    guardado = copy.deepcopy(p.a_dict())
    p.app.empezar_partida(guardado)
    p = p.app.partida
    assert p.truco_estudiar()
    xp, dinero = p.j.hab["conduccion"], p.j.dinero
    p.curso("conduccion")
    assert p.dia == dia
    assert p.j.hab["conduccion"] == xp + 320
    assert p.j.dinero == dinero - p.precio("curso", 250)
