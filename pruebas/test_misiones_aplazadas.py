"""Las ofertas que se aplazan en la puerta se retoman desde el móvil."""
import pygame
import pytest

from juego import menus_juego, mision_al_entrar
from pruebas.ayudas.menus import elegir
from pruebas.test_misiones_localidades import _abrir, _preparar


def _puerta(robot, monkeypatch, varias=False):
    p, _, _, _, disponibles = _preparar(robot, monkeypatch)
    l = p.lugares["periodico"]
    if not varias:
        disponibles.pop(3)
    for m in disponibles:
        m["pasos"] = [{"tipo": "ir", "lugar": "banco", "texto": "Ve al banco."}]
    p.cfg["mision_al_entrar"] = "preguntar"
    p.teletransportar(l.x, l.y)
    assert p.lugar_al_alcance() is l
    entradas = []
    monkeypatch.setattr(menus_juego, "lugar", lambda partida, sitio: entradas.append(sitio))
    return p, l, disponibles, entradas


def _aplazar(robot, p):
    p.interactuar()
    elegir(robot, "Entrar y no volver a preguntar aquí hoy")
    assert robot.app.pila[-1] is p and not p.mision


def _invitaciones(robot):
    assert _abrir(robot).opciones[0].texto == "Invitaciones"
    elegir(robot, "Invitaciones")
    return robot.app.pila[-1]


def _pendientes(menu):
    return [o for o in menu.opciones if o.texto.startswith("Aplazada: ")]


def test_silencio_hasta_medianoche_y_mision_recuperable_en_la_puerta(robot, monkeypatch):
    p, l, disponibles, entradas = _puerta(robot, monkeypatch)
    p.interactuar()
    elegir(robot, "Solo entrar en ")
    assert len(_pendientes(_invitaciones(robot))) == 1
    robot.tecla(pygame.K_ESCAPE)
    robot.tecla(pygame.K_ESCAPE)
    robot.tecla(pygame.K_ESCAPE)
    _aplazar(robot, p)
    p.interactuar()
    assert entradas == [l, l, l] and robot.app.pila[-1] is p
    p.dia += 1
    assert not mision_al_entrar.callado_hoy(p, l)
    _aplazar(robot, p)
    menu = _invitaciones(robot)
    assert len(_pendientes(menu)) == 1
    elegir(robot, "Aplazada: Encargo 1")
    assert p.mision["def"] is disponibles[1] and robot.app.pila[-1] is p
    p.abandonar_mision()
    assert "Invitaciones" not in [o.texto for o in _abrir(robot).opciones]


def test_varias_aplazadas_sin_duplicados_y_ruta_a_la_puerta(robot, monkeypatch):
    p, l, disponibles, _ = _puerta(robot, monkeypatch, varias=True)
    _aplazar(robot, p)
    banco = p.lugares["banco"]
    p.teletransportar(banco.x, banco.y)
    menu = _invitaciones(robot)
    assert [o.mision for o in _pendientes(menu)] == [disponibles[1], disponibles[3]]
    robot.tecla(pygame.K_ESCAPE)
    elegir(robot, p.mundo.nombre)
    assert [o.mision for o in robot.app.pila[-1].opciones if getattr(o, "mision", None)] == [disponibles[2]]
    robot.tecla(pygame.K_ESCAPE)
    elegir(robot, "Invitaciones")
    elegir(robot, "Aplazada: Encargo 3")
    assert p.mision is None and p.mision_marcada == "prueba3" and p._lugar_del_gps() is l
    p.teletransportar(l.x, l.y)
    p.interactuar()
    assert p.mision["def"] is disponibles[3]
    assert [o.mision for o in _pendientes(_invitaciones(robot))] == [disponibles[1]]


@pytest.mark.parametrize("cambio", ["retirada", "otra_mision", "otro_lugar"])
def test_fila_aplazada_obsoleta_no_inicia_ni_cambia_el_gps(robot, monkeypatch, cambio):
    p, _, disponibles, _ = _puerta(robot, monkeypatch)
    _aplazar(robot, p)
    menu = _invitaciones(robot)
    accion = _pendientes(menu)[0].accion
    if cambio == "retirada":
        disponibles.pop(1)
    elif cambio == "otro_lugar":
        disponibles[1]["lugar"] = "banco"
    else:
        p.iniciar_mision(disponibles[2])
    mision, gps = p.mision, p.gps
    accion()
    assert p.mision is mision and p.gps is gps and p.app.pila[-1] is menu


def test_mision_aplazada_se_conserva_al_cargar_otro_dia(robot, monkeypatch):
    p, l, disponibles, _ = _puerta(robot, monkeypatch)
    _aplazar(robot, p)
    p.dia += 1
    robot.app.empezar_partida(p.a_dict())
    robot.saltar_dialogos()
    q = robot.p
    assert q is not p and not mision_al_entrar.callado_hoy(q, q.lugares[l.id])
    monkeypatch.setattr(q, "misiones_disponibles", lambda: disponibles[:])
    assert [o.mision for o in _pendientes(_invitaciones(robot))] == [disponibles[1]]
