"""La lectura manual de sueños conserva las decisiones y el mundo nativos."""
import random

import pygame
import pytest

from ayudas import partida
from juego import suenos_noche as SN
from juego.suenos_noche_escena import PantallaSueno
from pruebas.test_194_suenos_noche import _foto


def escena(robot, modo="solo", seguida=False, grabadas=True):
    p = partida(robot, voces_seguidas=seguida, voces_grabadas=grabadas,
        suenos_cortes="no", suenos_ruidos=False, suenos_sin_logica=False,
        suenos_huella="nada")
    ficha = dict(next(s for s in SN.catalogo(p) if s["id"] == "tren_mar"))
    ficha["pasos"] = [
        {"texto": "Primera parte."},
        {"texto": "Una bifurcación.", "elegir": [
            {"texto": "Camino sin peso", "ir": "izquierda", "peso_solo": 0},
            {"texto": "Camino con peso", "ir": "derecha", "peso_solo": 1}]},
        {"etiqueta": "izquierda", "texto": "Llegas por la izquierda.", "final": "suave"},
        {"etiqueta": "derecha", "texto": "Llegas por la derecha.", "final": "suave"},
    ]
    ctx = p.sis.suenos_noche.contexto(ficha, "casa", random.Random(2))
    antes = _foto(p.a_dict())
    pantalla = PantallaSueno(p.app, p.sis.suenos_noche, ficha, ctx, modo, random.Random(7))
    p.app.abrir(pantalla)
    return p, pantalla, antes


@pytest.mark.parametrize("grabadas", [False, True])
def test_sueno_manual_espera_sin_avance_ni_corte_y_enter_da_una_parte(robot, grabadas):
    p, s, antes = escena(robot, grabadas=grabadas)
    original = s.i, s.texto, s.t, s.total, s.rng.getstate()
    robot.frames(2, dt=SN.AJ("max_segundos_escena") + 100)
    assert (s.i, s.texto, s.t, s.total, s.rng.getstate()) == original
    assert s in p.app.pila and not s.acabado
    robot.tecla(pygame.K_RETURN)
    assert s.i == 1 and s.opciones and s.solo
    robot.frames(2, dt=SN.AJ("max_segundos_escena") + 100)
    assert s.i == 1 and s.opciones and not s.acabado
    robot.tecla(pygame.K_RETURN)
    assert s.i == 3 and not s.opciones
    assert "En el sueño, eliges: Camino con peso." in s.texto
    robot.frames(2, dt=SN.AJ("max_segundos_escena") + 100)
    assert not s.acabado and s.i == 3
    robot.tecla(pygame.K_RETURN)
    assert s.acabado and s not in p.app.pila and _foto(p.a_dict()) == antes
    assert p.j.suenos_noche.noches == 1


def test_sueno_manual_pausa_y_repetir_no_eligen_ni_adelantan(robot):
    p, s, _ = escena(robot)
    robot.tecla(pygame.K_RETURN)
    foto = s.i, s.texto, s.rng.getstate()
    robot.tecla(pygame.K_F1)
    assert "el sueño decide por ti" in robot.dicho()
    robot.tecla(pygame.K_r)
    assert (s.i, s.texto, s.rng.getstate()) == foto
    robot.tecla(pygame.K_ESCAPE)
    pausa = p.app.pila[-1]
    robot.frames(1, dt=500)
    assert s.i == 1 and not s.acabado
    siguiente = next(i for i, o in enumerate(pausa.opciones) if o.texto == "Seguir soñando")
    pausa.i = siguiente
    robot.tecla(pygame.K_RETURN)
    assert p.app.pila[-1] is s and s.i == 1
    robot.tecla(pygame.K_RETURN)
    assert s.i == 3


def test_sueno_jugado_conserva_eleccion_manual(robot):
    p, s, _ = escena(robot, modo="jugar")
    robot.tecla(pygame.K_RETURN)
    assert s.i == 1 and s.sel == 0
    robot.tecla(pygame.K_RETURN)
    assert s.i == 2 and not s.solo
    assert "En el sueño, eliges:" not in s.texto
    robot.frames(1, dt=500)
    assert s.i == 2 and not s.acabado


def test_sueno_seguido_conserva_tiempo_y_eleccion_ponderada(robot):
    _, s, _ = escena(robot, seguida=True)
    robot.frames(1, dt=s.espera + 1)
    assert s.i == 1 and s.opciones
    robot.frames(1, dt=s.espera + SN.AJ("pausa_eleccion") + 1)
    assert s.i == 3 and not s.opciones
    assert "En el sueño, eliges: Camino con peso." in s.texto
    robot.frames(1, dt=s.espera + 1)
    assert s.acabado


def test_sueno_seguido_conserva_limite_y_cambio_a_manual_lo_pausa(robot):
    p, s, _ = escena(robot, seguida=True)
    robot.frames(1, dt=1)
    p.cfg["voces_seguidas"] = False
    foto = s.i, s.t, s.total
    robot.frames(1, dt=SN.AJ("max_segundos_escena") + 1)
    assert (s.i, s.t, s.total) == foto and not s.acabado
    p.cfg["voces_seguidas"] = True
    robot.frames(1, dt=SN.AJ("max_segundos_escena") + 1)
    assert s.acabado
