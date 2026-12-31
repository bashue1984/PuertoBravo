"""Relaciones y regalos del núcleo sin sustituir a la pareja habitual."""
import json

import pygame
import pytest

from ayudas import elegir
from juego import amistades, bodas_nucleo, conocidos_mas, joyeria, nucleo_estado as NE
from pruebas.test_bodas_nucleo import _alta
from pruebas.test_pareja_viva import _ficha, _pareja
from pruebas.test_vinculos_encuentros import _club, _fila


VERA = "contacto_club_vera"
PEDIR = "Pedirle que sea tu pareja"


def _con_vera(robot, unirse=True):
    p, _ = _club(robot)
    p.cfg["mi_genero"] = "h"
    _alta(p, "Clara", "m", "hm")
    _pareja(p, "Clara", 100)
    assert "Vera" in _fila(p.app.pila[-1], "Invitar a").texto
    robot.tecla(pygame.K_RETURN)
    robot.tecla(pygame.K_ESCAPE)
    assert p.j.conocidos[0]["social_id"] == VERA
    p.relacion(VERA)["afinidad"] = 100
    if unirse:
        assert p.sis.nucleo.agregar_social(VERA)
    lugar = p.lugares[p.persona_social(VERA)["lugar"]]
    p.j.x, p.j.y = lugar.x, lugar.y
    return p


def _propuesta(robot):
    p = _con_vera(robot)
    return p, _fila(_ficha(robot, p, VERA), PEDIR).accion


def _comprobar_parejas(p):
    assert p.j.pareja == "Clara" and amistades.es_pareja(p, "Clara")
    assert p.relacion("Clara")["estado"] == "pareja"
    r = p.relacion(VERA)
    assert r["estado"] == "pareja" and r["pareja_nucleo"] is True
    assert amistades.es_pareja(p, VERA) and not r.get("compromiso")
    assert not p.j.stats.get("bodas")
    assert r["dejo_club"] and "florista" in p.persona_social(VERA)["oficio"].lower()
    assert [k["social_id"] for k in p.j.conocidos].count(VERA) == 1


def test_vera_acepta_sin_otra_boda_ni_perder_a_clara_al_cargar(robot):
    p, pedir = _propuesta(robot)
    p.j.animo = 30
    robot.tecla(pygame.K_RETURN)
    _comprobar_parejas(p)
    animo = p.j.animo
    pedir()
    assert p.j.animo == animo
    _comprobar_parejas(p)
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    p = p.app.partida
    _comprobar_parejas(p)
    assert not any(o.texto.startswith(PEDIR) for o in _ficha(robot, p, VERA).opciones)


@pytest.mark.parametrize("motivo", ["sin_nucleo", "sin_interes", "no_vera", "no_clara", "solo_amigos"])
def test_propuesta_abierta_revalida_los_acuerdos_y_el_interes(robot, motivo):
    p, pedir = _propuesta(robot)
    r = p.relacion(VERA)
    if motivo == "sin_nucleo":
        NE.miembros(p).pop(NE.contacto(p, VERA)["id"])
    elif motivo == "sin_interes":
        r["contacto"]["interes"] = False
    elif motivo == "solo_amigos":
        r["solo_amigos"] = True
    else:
        p.relacion(VERA if motivo == "no_vera" else "Clara")["contacto"]["acepta_otras_bodas"] = False
    pedir()
    assert p.j.pareja == "Clara" and p.relacion("Clara")["estado"] == "pareja"
    assert not amistades.es_pareja(p, VERA) and r["estado"] != "pareja"
    assert not r.get("pareja_nucleo") and not r.get("dejo_club")


def test_afinidad_baja_no_impide_una_relacion_mutua_en_el_nucleo(robot):
    p, pedir = _propuesta(robot)
    r = p.relacion(VERA)
    r["afinidad"] = 59
    r["contacto"]["interes"] = True
    pedir()
    _comprobar_parejas(p)


def test_afinidad_minima_sigue_vigente_fuera_del_nucleo(robot):
    p = _con_vera(robot, unirse=False)
    p.j.pareja = ""
    p.relacion("Clara")["estado"] = "ex"
    r = p.relacion(VERA)
    r["afinidad"] = 59
    r["contacto"]["interes"] = True
    _ficha(robot, p, VERA)
    elegir(robot, PEDIR)
    assert not p.j.pareja and not r.get("dejo_club")
    r["afinidad"] = 60
    elegir(robot, PEDIR)
    assert p.j.pareja == VERA


def test_boda_directa_desde_la_ficha_de_vera_conserva_a_clara(robot):
    p = _con_vera(robot)
    p.relacion(VERA)["afinidad"] = 59
    _ficha(robot, p, VERA)
    elegir(robot, "Pedir matrimonio a Vera en el núcleo")
    assert not p.j.stats.get("bodas")
    elegir(robot, "Sí, acepto")
    assert p.j.pareja == "Clara" and p.relacion("Clara")["estado"] == "pareja"
    assert not bodas_nucleo.conyuge(p, "Clara")
    assert bodas_nucleo.conyuge(p, VERA) and amistades.es_pareja(p, VERA)
    assert p.j.stats["bodas"] == 1 and p.relacion(VERA)["dejo_club"]


def test_encuentro_en_el_lugar_actual_se_puede_proponer_y_cancelar(robot):
    p = _con_vera(robot)
    r = p.relacion(VERA)
    r["afinidad"] = 30
    r["hoy"]["noche"] = p.dia
    ficha = _ficha(robot, p, VERA)
    antes = p.j.dinero, p.pos(), p.dia, p.reloj
    elegir(robot, "Proponer un encuentro íntimo aquí")
    assert p.app.pila[-1].titulo.startswith("La noche con Vera")
    elegir(robot, "Mejor otro día")
    assert p.app.pila[-1] is ficha and not p.j.stats.get("noches")
    assert (p.j.dinero, p.pos(), p.dia, p.reloj) == antes
    assert p.j.pareja == "Clara" and not amistades.es_pareja(p, VERA)


@pytest.mark.parametrize("unirse", [True, False])
def test_regalos_y_joyas_comparten_limite_solo_fuera_del_nucleo(robot, unirse):
    p = _con_vera(robot, unirse)
    p.cfg["gustos_cumples"] = False
    p.j.dinero = 100000
    piezas = [joyeria.comprar_pieza(p, p.lugares["joyeria_pb"], "sortija", "plata") for _ in range(2)]
    assert all(piezas)
    r = p.relacion(VERA)
    r["afinidad"] = 20
    _ficha(robot, p, VERA)
    elegir(robot, "Hacerle un regalo")
    dinero = p.j.dinero
    elegir(robot, "Un ramo de flores")
    primera = r["afinidad"]
    assert p.j.dinero == dinero - 20 and primera > 20
    elegir(robot, "Un ramo de flores")
    assert p.j.dinero == dinero - (40 if unirse else 20)
    assert (r["afinidad"] > primera) == unirse
    entregar = _fila(p.app.pila[-1], "De tu joyero").accion
    robot.tecla(pygame.K_RETURN)
    if unirse:
        assert p.j.stats["joyas_regaladas"] == 1
        entregar()
        assert p.j.stats["joyas_regaladas"] == 1 and r["hoy"]["regalo"] == p.dia
        elegir(robot, "Hacerle un regalo")
        elegir(robot, "De tu joyero")
        assert p.j.stats["joyas_regaladas"] == 2 and not joyeria.estado(p)["piezas"]
    else:
        assert not p.j.stats.get("joyas_regaladas") and joyeria.estado(p)["piezas"] == piezas


@pytest.mark.parametrize("identidad", ["social", "cuerpo", "sin_nucleo"])
def test_conocidos_cobra_cada_envio_y_comprueba_la_identidad(robot, identidad):
    p = _con_vera(robot, identidad != "sin_nucleo")
    k = p.j.conocidos[0]
    if identidad == "cuerpo":
        k["vida_id"] = NE.contacto(p, VERA)["cuerpo"]
        k.pop("social_id")
    k["amistad"] = 30
    conocidos_mas.menu(p, k)
    antes = p.j.dinero
    for _ in range(2):
        elegir(robot, "Mandarle un regalo a domicilio")
        elegir(robot, "Dos entradas para un concierto")
    entregas = 1 if identidad == "sin_nucleo" else 2
    assert k["amistad"] == 30 + 8 * entregas and p.j.dinero == antes - 65 * entregas
    for _ in range(2):
        elegir(robot, "Mandarle un mensaje")
    assert k["amistad"] == 30 + 10 * entregas


def test_sin_limite_de_dinero_comida_y_charla_y_sin_ruptura_por_ausencia(robot):
    p, pedir = _propuesta(robot)
    pedir()
    j = p.j
    j.dinero = 1000
    j.convive = "Clara"
    j.convive_casa = "casa_abuela"
    for _ in range(2):
        assert "Vera" in p.dar_dinero_pareja(p.persona_social(VERA), 50)
        assert "Ya habéis hablado" not in p.charla_en_casa()
        assert "Hoy ya habéis comido" not in p.comer_en_casa()
    assert j.dinero == 900
    r = p.relacion(VERA)
    r.update(ultimo=p.dia - 30, afinidad=20)
    p.dia_adultos()
    _comprobar_parejas(p)
    assert j.convive == "Clara" and r["afinidad"] == 20
