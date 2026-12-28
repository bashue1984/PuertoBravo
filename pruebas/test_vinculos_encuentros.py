"""Continuidad social después de un suceso y citas fuera del horario del club."""
import json

import pygame
import pytest

from ayudas import elegir, partida
from juego import charla, contactos_vivos, menus_adultos, menus_charla
from juego.menus import Menu
from pruebas.test_apuros_bano import _calle


def _social(p):
    for k, valor in dict(adultos=True, atraccion="todos", pareja_familiar=True, noche_por_pasos=False,
                         escenas_directas=False, horarios="apagado").items():
        p.cfg[k] = valor
    p.app.aplicar_adultos()


def _vecino(robot):
    p = _calle(robot)
    _social(p)
    p.t_evento = 0
    p._eventos(0.1)
    p.j.x, p.j.y = p.evento["xy"]
    robot.frames(2)
    elegir(robot, "Prestar tu abrigo")
    q = p.persona_para_hablar()
    assert q is not None and not p.j.conocidos and not charla.ficha(q).get("contacto_id")
    charla.ficha(q).update(interes=True, confianza=95, disponible=True, le_atraen="hm")
    return p, q


@pytest.mark.parametrize("aqui", [True, False])
def test_intercambio_tras_el_encuentro_en_los_dos_directorios(robot, aqui):
    p, q = _vecino(robot)
    f = charla.ficha(q)
    assert p.proponer_aventura(q, en_hotel=not aqui, aqui=aqui)
    assert not p.j.conocidos
    robot.saltar_dialogos()
    m = p.app.pila[-1]
    assert isinstance(m, Menu) and m.opciones[0].texto.startswith("Seguir en contacto")
    accion = m.opciones[0].accion
    robot.tecla(pygame.K_RETURN)
    accion()
    pid = f["contacto_id"]
    assert p.app.pila[-1] is p and p.persona_social(pid)["edad"] == f["edad"]
    assert len(p.j.conocidos) == 1 and p.j.conocidos[0]["social_id"] == pid
    assert p.j.conocidos[0]["nombre"] == p.persona_social(pid)["nombre"]
    menus_charla.conocidos(p)
    assert any(f["nombre"] in o.texto for o in p.app.pila[-1].opciones)
    robot.tecla(pygame.K_ESCAPE)
    p.cargar_dict(json.loads(json.dumps(p.a_dict())))
    assert p.persona_social(pid) and contactos_vivos.conocidos(p)[0]["social_id"] == pid


@pytest.mark.parametrize("final", ["una", "escape", "fallece", "desactivado"])
def test_respetar_la_eleccion_y_revalidar_al_responder(robot, final):
    p, q = _vecino(robot)
    assert p.proponer_aventura(q, aqui=True)
    robot.saltar_dialogos()
    assert isinstance(p.app.pila[-1], Menu)
    if final == "una":
        elegir(robot, "Solo una noche")
    elif final == "escape":
        robot.tecla(pygame.K_ESCAPE)
    else:
        if final == "fallece":
            q.muerto = True
        else:
            p.cfg["adultos"] = False
        elegir(robot, "Seguir en contacto")
    assert not p.j.conocidos and not charla.ficha(q).get("contacto_id")
    assert p.app.pila[-1] is p


def test_no_duplica_un_numero_de_amistad(robot):
    p, q = _vecino(robot)
    p.responder(q, "amistad")
    assert len(p.j.conocidos) == 1
    p.j.conocidos[0]["amistad"] = 77
    assert p.proponer_aventura(q, aqui=True)
    robot.saltar_dialogos()
    elegir(robot, "Seguir en contacto")
    assert len(p.j.conocidos) == 1 and p.j.conocidos[0]["amistad"] == 77
    assert p.j.conocidos[0]["social_id"] == charla.ficha(q)["contacto_id"]


def _club(robot):
    p = partida(robot, dinero=5000)
    _social(p)
    l = p.lugares["club_paraiso"]
    p.j.x, p.j.y = l.x, l.y
    menus_adultos.club(p, l)
    return p, l


def _fila(m, inicio):
    m.i = next(i for i, o in enumerate(m.opciones) if o.texto.startswith(inicio))
    return m.opciones[m.i]


def test_cita_ajena_al_pago_y_decision_de_cambiar_de_oficio(robot):
    p, l = _club(robot)
    m = p.app.pila[-1]
    assert "Vera" in _fila(m, "Invitar a").texto
    antes = p.j.dinero
    robot.tecla(pygame.K_RETURN)
    assert p.j.dinero == antes and not p.j.stats.get("pagos") and not p.j.pareja
    k, = p.j.conocidos
    pid = k["social_id"]
    assert "Vera" in p.persona_social(pid)["nombre"]
    assert "Vera" in _fila(m, "Pagar por compañía").texto
    robot.tecla(pygame.K_ESCAPE)
    lugar = p.lugares[p.persona_social(pid)["lugar"]]
    p.j.x, p.j.y = lugar.x, lugar.y
    menus_adultos.vida_social(p, directo=pid)
    elegir(robot, "Pedirle que sea tu pareja", refrescar=True)
    assert not p.j.pareja
    p.relacion(pid)["afinidad"] = 100
    elegir(robot, "Pedirle que sea tu pareja", refrescar=True)
    assert p.j.pareja == pid and "florista" in k["oficio"].lower()
    assert p.persona_social(pid)["oficio"] == k["oficio"]
    robot.tecla(pygame.K_ESCAPE)
    p.j.pareja = ""
    p.relacion(pid)["estado"] = "ex"
    p.cargar_dict(json.loads(json.dumps(p.a_dict())))
    menus_adultos.club(p, l)
    pago = _fila(p.app.pila[-1], "Pagar por compañía")
    for _ in range(4):
        assert "Vera" not in pago.texto
        robot.tecla(pygame.K_RIGHT)


def test_una_invitacion_no_compra_el_interes_y_hay_quien_declina(robot):
    p, l = _club(robot)
    m = p.app.pila[-1]
    oferta = _fila(m, "Invitar a")
    robot.tecla(pygame.K_LEFT)
    assert "Mar" in oferta.texto and "Mar" in _fila(m, "Pagar por compañía").texto
    inicial = p.j.dinero
    oferta.accion()
    oferta.accion()
    assert p.j.dinero == inicial and not p.j.conocidos
    assert not p.j.pareja and "trabajo" in robot.dicho().lower()


def test_ni_cobro_ni_una_segunda_identidad_si_fallece(robot):
    p, l = _club(robot)
    m = p.app.pila[-1]
    oferta = _fila(m, "Invitar a")
    oferta.accion()
    pid = p.j.conocidos[0]["social_id"]
    p.j.agresion_social.muertos[pid] = {"dia": p.dia}
    antes = p.j.dinero
    _fila(m, "Pagar por compañía").accion()
    oferta.accion()
    assert p.j.dinero == antes and len(p.j.conocidos) == 1 and not contactos_vivos.conocidos(p)
    robot.tecla(pygame.K_ESCAPE)
    menus_adultos.club(p, l)
    assert "Vera" not in _fila(p.app.pila[-1], "Pagar por compañía").texto
