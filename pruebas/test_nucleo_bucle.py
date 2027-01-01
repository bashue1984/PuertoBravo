"""La confianza se recuerda al llamar, bromear, repetir un día y decidir una boda."""
import json

import pygame
import pytest

from juego import bodas_nucleo as BN, charla, ciclo_vida as C, listin_nucleo, marli as MR
from juego import marli_menus as MM, modo_banda, nucleo_estado as NE
from juego import menus_justicia, romance_penal
from pruebas.test_181_justicia_carcel import _elegir, _partida, _textos
from pruebas.test_boda_penal import _iris
from pruebas.test_bodas_nucleo import _alta
from pruebas.test_guardias_nucleo import hablar, invitacion
from pruebas.test_182_trucos import _poner
from pruebas.test_226_marli_curandera import _entrar, _p, elegir
from pruebas.test_nucleo_leal import partida, persona
from pruebas.test_servicios_calle import _interes


def test_presentacion_a_distancia_actualiza_ficha_y_lista_sin_visita(robot, monkeypatch):
    p = partida(robot)
    q = persona(p, nombre="Peatón")
    q.ficha.update(nombre="Julián", presentado=True)
    assert p.sis.nucleo.agregar(q)
    m = NE.ficha(p, q)
    assert m["nombre"] == q.nombre == "Julián"
    q.nombre = m["nombre"] = "Peatón"
    assert "Julián" in listin_nucleo.etiqueta(p, m)
    assert q.nombre == m["nombre"] == "Julián"
    p.j.reputacion = 80
    def elegir_lio(opciones):
        return next((o for o in opciones if isinstance(o, str) and "líos" in o.lower()), opciones[0])
    monkeypatch.setattr(charla.random, "choice", elegir_lio)
    q.nombre = m["nombre"] = "Pedestrian"
    assert "más de los que puedes" in p.responder(q, "rumor")
    assert m["nombre"] == q.nombre == "Julián"
    assert "no quiero líos" in p.rumor()


def test_broma_entre_amigos_no_ofrece_cita_sin_interes(robot):
    p, q = _interes(robot, False)
    p.cfg["cosquillas"], p.cfg["atraccion"], p.cfg["mi_genero"] = True, "mujeres", "h"
    q.ficha.update(nombre="Julián", genero="h", confianza=100)
    assert p.sis.nucleo.agregar(q)
    assert modo_banda.elegir(p, "nucleo")
    robot.tecla(pygame.K_j)
    assert not any("que se una a tu banda" in texto for texto in _textos(robot))
    _elegir(robot, "Entrenar o gastar una broma")
    _elegir(robot, "¿Líos?")
    opciones = _textos(robot)
    assert "Proponer un encuentro privado" not in opciones
    assert "Proponer una palmada de broma" in opciones and "Empezar un combate amistoso" in opciones
    _elegir(robot, "Proponer cosquillas")
    assert "acepta la broma" in robot.dicho()[-450:]


@pytest.mark.parametrize("leal", [True, False])
def test_una_boda_directa_no_exige_salir_de_la_charla(robot, leal):
    p, q = _interes(robot, False)
    p.cfg["adultos"] = True
    q.ficha.update(confianza=100, interes=False)
    if leal:
        assert p.sis.nucleo.agregar(q)
    robot.tecla(pygame.K_j)
    m = p.app.pila[-1]
    _elegir(robot, "Coquetear")
    assert any("juntos aquí" in s for s in _textos(robot))
    _elegir(robot, "Proponer matrimonio a")
    q.ficha["quiere_casarse"] = False
    _elegir(robot, "Sí, acepto")
    assert not p.j.pareja
    q.ficha["quiere_casarse"] = True
    m.refrescar(False)
    _elegir(robot, "Proponer matrimonio a")
    _elegir(robot, "Sí, acepto")
    pid = q.ficha["contacto_id"]
    assert BN.conyuge(p, pid)
    assert not any("Proponer matrimonio" in texto for texto in _textos(robot))
    if leal:
        assert NE.contacto(p, pid) is NE.ficha(p, q)


@pytest.mark.parametrize("primero_nucleo", [True, False])
def test_marli_recuerda_el_bucle_y_solo_hay_una_identidad(robot, primero_nucleo):
    p = _p(robot, adultos=True, atraccion="todos", permitir_trucos=True)
    st = p.j.marli
    st.conocida, st.amistad = True, 100
    _poner(p, "dia_marmota")
    if primero_nucleo:
        assert p.sis.nucleo.agregar_anfitrion("visita:marli", "Marli", None)
    m = _entrar(robot, p)
    st.consulta_dia = p.dia
    assert MM._consulta_hoy(p) is not primero_nucleo
    elegir(robot, "Coquetear con Marli")
    romance = st.romance
    elegir(robot, "Coquetear con Marli")
    assert (st.romance > romance) is primero_nucleo
    assert p.app.pila[-1] is m
    elegir(robot, "Proponer matrimonio a Marli")
    elegir(robot, "Sí, acepto")
    assert BN.conyuge(p, MR.CONTACTO)
    if not primero_nucleo:
        assert p.sis.nucleo.agregar_anfitrion("visita:marli", "Marli", None)
    assert NE.contacto(p, MR.CONTACTO)["vida"] is C.social(p, MR.CONTACTO)["cuerpo"]
    assert not MM._consulta_hoy(p)
    romance = st.romance
    elegir(robot, "Proponer un encuentro privado")
    assert st.romance > romance
    p.cfg["atraccion"] = "hombres"
    m.refrescar(False)
    assert not any("encuentro privado" in o.texto or "Coquetear" in o.texto for o in m.opciones)
    p.truco_alternar("dia_marmota")
    assert MM._consulta_hoy(p)


def test_en_bucle_se_repite_el_trato_con_miembros_pero_no_con_otros(robot):
    p, q = _interes(robot, False)
    p.cfg["permitir_trucos"] = True
    _poner(p, "dia_marmota")
    q.ficha.update(confianza=100, interes=False, favor_dia=p.dia)
    assert p.sis.nucleo.agregar(q)
    antes = p.j.stats.get("favores", 0)
    p.pedir_favor(q)
    assert p.j.stats.get("favores", 0) == antes + 1
    robot.tecla(pygame.K_j)
    _elegir(robot, "Coquetear")
    _elegir(robot, "Coquetear")
    assert q.ficha["coqueteos"] == 2 and q.ficha["interes"]
    _elegir(robot, "Organizar citas en Vida social")
    pid = q.ficha["contacto_id"]
    r = p.relacion(pid)
    visitante = _alta(p, "sin_nucleo", "m", "hm", unirse=False)
    for actividad in ("charla", "deseo", "adic_apoyo"):
        assert not p._hecho_hoy(r, actividad)
        assert not p._hecho_hoy(r, actividad)
        assert not p._hecho_hoy(visitante, actividad)
        assert p._hecho_hoy(visitante, actividad)
    p.truco_alternar("dia_marmota")
    assert p._hecho_hoy(r, "charla")


def test_contacto_de_la_carcel_oculta_y_revalida_reclutar(robot):
    p = _partida(robot, contactos_carcel=True)
    p.jus()["contactos"] = ["rubio"]
    p.j.territorios = ["barrio_viejo"]
    menus_justicia.contactos(p)
    _elegir(robot, "el Rubio")
    m = p.app.pila[-1]
    unir = next(o for o in m.opciones if o.texto == "Pedirle que entre en tu banda")
    assert modo_banda.elegir(p, "nucleo")
    m.refrescar(False)
    assert "Pedirle que entre en tu banda" not in _textos(robot)
    assert "Llamarle para charlar" in _textos(robot)
    unir.accion()
    assert not p.j.banda and p.jus()["contactos"] == ["rubio"]


def test_en_bucle_la_guardia_recuerda_el_paseo_y_puede_repetirlo(robot):
    p, s, q, r = _iris(robot)
    p.cfg["permitir_trucos"] = True
    _poner(p, "dia_marmota")
    hablar(robot, s, q)
    _elegir(robot, invitacion(q))
    assert NE.miembro(p, q)
    r["afinidad"] = 70
    _elegir(robot, "Invitar a dar un paseo")
    assert r["afinidad"] > 70
    p.dia += 1
    while p.dia % 7 != sum(i * ord(c) for i, c in enumerate(q.prision_id, 1)) % 7:
        p.dia += 1
    assert not romance_penal._descansa(p, q)
    p.truco_alternar("dia_marmota")
    assert romance_penal._descansa(p, q)


def test_marli_respeta_la_boda_anterior_y_se_guarda_el_nuevo_vinculo(robot):
    p = _p(robot, adultos=True, atraccion="mujeres", mi_genero="h")
    r = _alta(p, "Aina", "m", "h")
    BN.celebrar(p, r["contacto"], "Boda de Aina")
    st = p.j.marli
    st.conocida, st.amistad, st.romance = True, 100, 50
    m = _entrar(robot, p)
    assert "Proponer matrimonio a Marli" not in _textos(robot)
    assert p.sis.nucleo.agregar_anfitrion("visita:marli", "Marli", None)
    m.refrescar(False)
    elegir(robot, "Proponer matrimonio a Marli")
    r["acepta_otras_bodas"] = False
    elegir(robot, "Sí, acepto")
    assert MR.CONTACTO not in p.j.relaciones
    r["acepta_otras_bodas"] = True
    m.refrescar(False)
    elegir(robot, "Proponer matrimonio a Marli")
    elegir(robot, "Sí, acepto")
    assert BN.conyuge(p, MR.CONTACTO)
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    p = p.app.partida
    assert BN.conyuge(p, "Aina") and BN.conyuge(p, MR.CONTACTO)
    assert p.j.pareja == "Aina" and NE.contacto(p, MR.CONTACTO)["id"] == "visita:marli"
    assert C.social(p, MR.CONTACTO)["cuerpo"]["id"] == "visita:marli"


def test_contacto_social_no_necesita_otro_encuentro_para_saber_su_nombre(robot):
    p = partida(robot)
    _alta(p, "Julián", "h", "m")
    m = NE.contacto(p, "Julián")
    m["nombre"] = "Peatón"
    assert listin_nucleo.etiqueta(p, m) == "Julián"
    assert m["nombre"] == "Julián"
