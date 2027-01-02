"""La complicidad se conserva por identidad. El interés de cualquiera de los dos puede faltar."""
import json

import pygame
import pytest

from juego import afinidad_nucleo as AN, bodas_nucleo as B, noches, nucleo_estado as NE
from pruebas.test_181_justicia_carcel import _elegir, _textos
from pruebas.test_bodas_nucleo import _alta
from pruebas.test_servicios_calle import _interes


def _amistad(robot, yo="h", genero="m", gustos="h", leal=True):
    p, q = _interes(robot, False)
    p.cfg["mi_genero"] = yo
    p.cfg["atraccion"] = "mujeres" if genero == "m" else "hombres"
    q.nombre = "Andrea"
    q.genero = genero
    q.ficha.update(nombre=q.nombre, presentado=True, confianza=100, genero=genero,
                   le_atraen=gustos, disponible=True, interes=True)
    if leal:
        assert p.sis.nucleo.agregar(q)
    return p, q


@pytest.mark.parametrize("yo,genero,texto", [
    ("h", "m", "No le atraen los hombres."), ("m", "h", "No le atraen las mujeres.")])
def test_preferencias_en_j_y_agenda_incluso_tras_recargar(robot, yo, genero, texto):
    p, q = _amistad(robot, yo, genero, genero)
    q.ficha["confianza"] = 0
    robot.tecla(pygame.K_j)
    assert "Os conocéis bien." in _textos(robot)[0] and texto in robot.dicho()
    assert not any(t.startswith(("Coquetear", "Proponer matrimonio", "Proponer pasar")) for t in _textos(robot))
    assert any(t.startswith("Pasar tiempo con") for t in _textos(robot))
    antes = dict(q.ficha)
    p.ligar(q)
    assert antes == q.ficha
    robot.tecla(pygame.K_ESCAPE)
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    p = robot.p
    p.sis.nucleo.menu()
    assert any(t.startswith("Andrea, ") and texto in t for t in _textos(robot))


@pytest.mark.parametrize("adultos", [True, False])
def test_repetir_coqueteo_no_convierte_correspondencia_en_rechazo(robot, adultos):
    p, q = _amistad(robot)
    p.cfg["adultos"], p.cfg["pareja_familiar"] = adultos, True
    q.ficha.update(confianza=1, coqueteos=4)
    robot.tecla(pygame.K_j)
    for _ in range(6):
        _elegir(robot, "Coquetear" if adultos else "Mostrar interés en una cita")
    assert q.ficha["interes"] and not q.ficha.get("calabazas") and q.ficha["coqueteos"] == 10


def test_una_amistad_corriente_puede_cambiar_de_parecer(robot):
    p, q = _amistad(robot, leal=False)
    q.ficha.update(confianza=1, coqueteos=4)
    assert "prefiero que seamos amigos" in p.ligar(q)
    assert q.ficha["calabazas"] and not p.puede_proponer(q)
    assert "ya te dijo que no" in p.ligar(q)


def test_un_contacto_social_no_borra_los_gustos_ni_permite_boda_antigua(robot):
    p, q = _amistad(robot)
    _alta(p, "Elena", "m", "h")
    m = NE.contacto(p, "Elena")
    assert B._pretendiente(p, m)
    p.sis.nucleo.menu()
    _elegir(robot, "Matrimonios del núcleo")
    _elegir(robot, "Proponer matrimonio a Elena")
    m["perfil_boda"] = dict(genero="m", le_atraen="m", disponible=True)
    assert not noches.atraccion_contacto(p, p.persona_social("Elena"))
    _elegir(robot, "Sí, acepto")
    assert not p.j.pareja and not B._pretendiente(p, m)


def test_revalidar_ficha_y_no_transferir_interes_a_un_homonimo(robot):
    p, q = _amistad(robot)
    robot.tecla(pygame.K_j)
    m = p.app.pila[-1]
    boton = next(o for o in m.opciones if o.texto == "Coquetear")
    NE.ficha(p, q)["perfil_boda"]["le_atraen"] = "m"
    antes = dict(q.ficha)
    boton.accion()
    m.refrescar(False)
    assert antes == q.ficha and not p.puede_proponer(q)
    assert not any(t.startswith(("Coquetear", "Proponer matrimonio")) for t in _textos(robot))


def test_una_negativa_explicita_y_la_amistad_se_respetan(robot):
    p, q = _amistad(robot)
    q.ficha.update(calabazas=True, solo_amigos=True)
    robot.tecla(pygame.K_j)
    assert "Coquetear" not in _textos(robot)
    assert not B._pretendiente(p, NE.ficha(p, q))
    assert not p.puede_proponer(q)


@pytest.mark.parametrize("yo", ["m", "h"])
def test_atraccion_por_ambos_sin_suponer_gustos_desconocidos(robot, yo):
    p, q = _amistad(robot, yo=yo, gustos="hm")
    m = NE.ficha(p, q)
    assert AN.compatible(p, q) and B._pretendiente(p, m)
    assert AN.preferencia(p, m) == "Le atraen los hombres y las mujeres."
    del m["perfil_boda"]["le_atraen"]
    assert not AN.preferencia(p, m)


def test_el_trato_no_se_sortea_si_vuelve_una_ficha_abreviada(robot):
    p, q = _amistad(robot)
    m = NE.ficha(p, q)
    p.ligar(q)
    q.ficha = dict(m["perfil_boda"], nombre="Andrea", edad=36)
    q.ficha.pop("interes", None)
    AN.recuperar(p, q)
    assert q.ficha["interes"] and q.ficha["coqueteos"] == 1 and q.ficha["confianza"] == 100
    q.ficha["interes"] = False
    AN.recuperar(p, q)
    assert q.ficha["interes"] is False
