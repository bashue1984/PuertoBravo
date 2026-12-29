"""Los dos paseos del diario con el teclado, en servicio civil y de guardia."""
import json

import pygame
import pytest

from juego import frentes_plano
from pruebas.ayudas import elegir, partida
from pruebas.test_182_trucos import _poner


def abrir(p, turno, fin, rol="civil", mapa="puerto", vigente=lambda: True):
    ficha = {"anio": 1916 if mapa == "puerto" else 1944, "mapa": mapa, "titular": "Convoy",
             "civil": ["recoger las mantas", "repartir las mantas", "Repartidas."],
             "combatiente": ["tomar el relevo", "dar la señal", "A salvo."]}
    frentes_plano.abrir(p, ficha, rol, turno, vigente, lambda: fin.append(p.app.pila[-1]))
    return p.app.pila[-1]


def andar(robot):
    robot.tecla(pygame.K_u)
    robot.frames(30, dt=.1)


@pytest.mark.parametrize("mapa", ("puerto", "via"))
def test_civil_a_pie_pausa_y_reanuda_sin_tocar_la_calle(robot, mapa, monkeypatch):
    p = partida(robot)
    estado = p.pos(), p.j.dinero, p.j.salud, p.dia
    sonidos = []
    monkeypatch.setattr(p.app, "son", lambda nombre, **k: sonidos.append(nombre))
    t, fin = {}, []
    plano = abrir(p, t, fin, mapa=mapa)
    robot.tecla(pygame.K_F1)
    assert "Flechas para andar" in robot.dicho()
    robot.tecla(pygame.K_DOWN)
    assert plano.xy() == plano.puntos["S"]
    robot.tecla(pygame.K_LEFT if mapa == "puerto" else pygame.K_UP)
    assert plano.xy() != plano.puntos["S"]
    robot.tecla(pygame.K_u)
    robot.frames(2)
    robot.tecla(pygame.K_u)
    detenida = plano.xy()
    robot.frames(30, dt=.1)
    assert plano.xy() == detenida
    andar(robot)
    assert plano.xy() == plano.puntos["A"] and "recoger las mantas" in robot.dicho()
    robot.tecla(pygame.K_RETURN)
    assert t["paso"] == 1 and t["destino"] == "B"
    robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1] is p and not fin
    t = json.loads(json.dumps(t))
    segunda = abrir(p, t, fin, mapa=mapa)
    andar(robot)
    assert segunda.xy() == segunda.puntos["B"] and "repartir las mantas" in robot.dicho()
    robot.tecla(pygame.K_z)
    robot.tecla(pygame.K_SPACE)
    assert not t["cubierto"] and t["golpes"] == 0 and not any(s.startswith("disparo") for s in sonidos)
    robot.tecla(pygame.K_KP_ENTER)
    assert t["paso"] == 2 and fin == [p]
    assert abrir(p, t, fin, mapa=mapa) is p
    assert (p.pos(), p.j.dinero, p.j.salud, p.dia) == estado


def test_defensa_sin_plazo_replegar_y_volver_a_intentarlo(robot):
    p = partida(robot)
    t, fin, salud = {}, [], p.j.salud
    escena = abrir(p, t, fin, "combatiente", "via")
    andar(robot)
    robot.tecla(pygame.K_RETURN)
    andar(robot)
    robot.tecla(pygame.K_RETURN)
    assert not fin and escena.en_defensa()
    robot.frames(30, dt=.2)
    assert not t["golpes"]
    robot.tecla(pygame.K_SPACE)
    assert t["golpes"] == 1
    robot.tecla(pygame.K_SPACE)
    assert escena.xy() == escena.puntos["A"] and t["paso"] == 1 and p.j.salud == salud
    andar(robot)
    for i in range(2):
        robot.tecla(pygame.K_z)
        robot.tecla(pygame.K_SPACE)
        assert t["defendidos"] == i + 1 and not t["cubierto"]
    robot.tecla(pygame.K_RETURN)
    escena.tecla(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN))
    assert fin == [p] and p.j.salud == salud


def test_lista_salto_orden_y_eleccion_caducada(robot):
    p = partida(robot, permitir_trucos=True)
    t, fin, valido = {}, [], True
    escena = abrir(p, t, fin, vigente=lambda: valido)
    robot.tecla(pygame.K_g)
    menu = elegir(robot, "Embarcadero")
    robot.tecla(pygame.K_BACKQUOTE)
    assert escena.xy() == escena.puntos["S"]
    _poner(p, "teletransporte_u")
    usos = p.tru()["usos"]
    robot.tecla(pygame.K_BACKQUOTE)
    assert escena.xy() == escena.puntos["B"] and p.tru()["usos"] == usos + 1
    robot.tecla(pygame.K_RETURN)
    assert t["paso"] == 0
    robot.tecla(pygame.K_l)
    elegir(robot, "Tinglado")
    menu.opciones[2].accion()
    assert t["destino"] == "A"
    robot.tecla(pygame.K_u, pygame.KMOD_SHIFT)
    assert escena.xy() == escena.puntos["A"] and p.tru()["usos"] == usos + 2
    robot.tecla(pygame.K_RETURN)
    robot.tecla(pygame.K_f)
    assert p.app.pila[-1] is p
    abrir(p, t, fin, vigente=lambda: valido)
    robot.tecla(pygame.K_BACKQUOTE)
    valido = False
    robot.tecla(pygame.K_RETURN)
    assert p.app.pila[-1] is p and not fin and t["paso"] == 1
