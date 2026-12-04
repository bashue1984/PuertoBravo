"""La decisión de la detención usa al agente real y entrega su botín antes del combate."""
import copy

import pygame
import pytest

from juego import trucos_robo as R
from juego.combate import UMBRAL
from juego.entidades import Persona
from pruebas.test_182_trucos import _partida, _poner
from pruebas.test_cheats_robo import _bolsillo


TEXTO = "Robar y luchar contra la policía"


def _detencion(robot, activar=True):
    p = _partida(robot, multas=True, sin_policia=False)
    if activar:
        _poner(p, "robar_objetivo")
    p.j.dinero, p.j.estrellas, p.j.arma = 5000, 1, "punos"
    x, y = p.pos()
    q = _bolsillo(Persona("policia", x + 1, y, "Agente que detiene"), dinero=29, objetos=("reloj",))
    q.activo, q.hostil, q.t_arresto = True, True, 2.0
    p.personas.append(q)
    p.detener()
    menu = p.app.pila[-1]
    assert menu is not p and any(o.texto == "Dejar que te detengan" for o in menu.opciones)
    return p, q, menu


def test_robar_y_luchar_justo_debajo_de_esposas_roba_antes_de_combate_una_vez(robot, monkeypatch):
    p, q, menu = _detencion(robot)
    nombres = [o.texto for o in menu.opciones]
    assert nombres.index(TEXTO) == nombres.index("Dejar que te detengan") + 1
    opcion = menu.opciones[nombres.index(TEXTO)]
    assert opcion.ayuda
    saldo, detenciones, salud, armas = p.j.dinero, p.j.stats.get("detenciones", 0), q.salud, copy.deepcopy(p.j.armas)
    original = p._resistir_detencion
    orden = []
    def resistir():
        assert R.tomado(q) and q.dinero == 0 and q.arma is None and not q.muerto
        orden.append("botin_antes_de_combate")
        original()
    monkeypatch.setattr(p, "_resistir_detencion", resistir)
    menu.i = nombres.index(TEXTO)
    robot.tecla(pygame.K_RETURN)
    assert orden == ["botin_antes_de_combate"] and p.app.pila[-1] is p
    assert p.j.dinero == saldo + 29 and q.salud == salud and not q.muerto
    assert p.j.stats.get("detenciones", 0) == detenciones and not p.transicion
    assert p.j.puntos_busqueda >= UMBRAL[1] and q.estado == "ataca" and q.t_arresto == 0
    robot.frames(1)                  # el combate normal sincroniza las estrellas en el siguiente paso del mundo
    assert p.j.estrellas >= 2
    assert p.j.arma == "punos" and all(p.j.armas[k] == v for k, v in armas.items() if k != "pistola")
    inventario = copy.deepcopy((p.j.dinero, p.j.mochila, p.j.armas))
    p._trato_policia()
    m = p.app.pila[-1]
    m.i = next(i for i, o in enumerate(m.opciones) if o.texto == TEXTO)
    robot.tecla(pygame.K_RETURN)
    assert (p.j.dinero, p.j.mochila, p.j.armas) == inventario
    p.danar_persona(q, q.salud + 1)
    assert q.muerto and p.soltar_botin(q) is None and p.j.dinero == inventario[0]


def test_dejar_esposar_conserva_detencion_normal_y_no_roba(robot):
    p, q, menu = _detencion(robot)
    antes = p.j.stats.get("detenciones", 0)
    menu.i = next(i for i, o in enumerate(menu.opciones) if o.texto == "Dejar que te detengan")
    robot.tecla(pygame.K_RETURN)
    assert p.j.stats["detenciones"] == antes + 1 and not R.tomado(q) and q.dinero == 29


@pytest.mark.parametrize("modo", ["apagado", "servidor", "amigos", "anfitrion", "enlace"])
def test_opcion_y_callback_no_roban_tras_apagar_o_entrar_en_red(robot, monkeypatch, modo):
    p, q, menu = _detencion(robot)
    accion = next(o.accion for o in menu.opciones if o.texto == TEXTO)
    if modo == "apagado":
        p.truco_alternar("robar_objetivo")
    elif modo == "servidor":
        p.en_servidor = True
    elif modo == "enlace":
        p.app.enlace = object()
    else:
        monkeypatch.setattr(p, "online_activo" if modo == "amigos" else "es_anfitrion", lambda: True)
    antes = copy.deepcopy((p.j.dinero, p.j.mochila, p.j.armas, p.j.estrellas))
    accion()
    assert p.app.pila[-1] is menu and not R.tomado(q)
    assert (p.j.dinero, p.j.mochila, p.j.armas, p.j.estrellas) == antes
    p.app.cerrar(menu)
    p._trato_policia()
    assert not any(o.texto == TEXTO for o in p.app.pila[-1].opciones)


@pytest.mark.parametrize("distancia", [0.1, 500])
def test_agente_desaparecido_no_roba_otro_objetivo_cercano_o_lejano(robot, distancia):
    p, q, menu = _detencion(robot)
    p.personas.remove(q)
    otro = _bolsillo(Persona("policia", q.x + distancia, q.y, "Otro agente"), dinero=99)
    otro.activo = True
    p.personas.append(otro)
    p.objetivo = otro
    menu.i = next(i for i, o in enumerate(menu.opciones) if o.texto == TEXTO)
    saldo = p.j.dinero
    robot.tecla(pygame.K_RETURN)
    assert p.app.pila[-1] is menu and p.j.dinero == saldo
    assert not R.tomado(q) and not R.tomado(otro) and p.objetivo is otro
