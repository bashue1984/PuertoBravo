"""El núcleo recuerda una invitación voluntaria al descubrir una aventura, sin castigarla."""
import json

import pygame
import pytest

from juego import amistades, bodas_nucleo, nucleo_estado as NE, pareja_se_entera as PE
from pruebas.test_183_foro856_banda import Azar, _banda
from pruebas.test_bodas_nucleo import _alta
from pruebas.test_nucleo_leal import partida
from pruebas.test_nucleo_lealtad_banda import incorporar
from pruebas.test_pareja_viva import _pareja
from pruebas.test_servicios_calle import _interes


def _unir(p):
    p.cfg["celos_pareja"], p.cfg["atraccion"] = "normales", "todos"
    _alta(p, "Clara", "m", "hm")
    _alta(p, "Eva", "m", "hm", unirse=False)
    return _pareja(p, "Clara", 100)


@pytest.mark.parametrize("modo", ["al_momento", "realista", "dificil"])
def test_solo_si_se_entera_sin_reproches_ni_altas(robot, monkeypatch, modo):
    p = partida(robot, pareja_familiar=True, pareja_se_entera=modo)
    r = _unir(p)
    animo = p.j.animo
    monkeypatch.setattr(PE, "_te_ve", lambda *_: True)
    monkeypatch.setattr(PE, "_azar", lambda n: False)
    assert not p.celos("Eva", "gesto")
    assert "invitar a Eva" not in robot.dicho()
    monkeypatch.setattr(PE, "_azar", lambda n: True)
    assert p.celos("Eva", "gesto")
    assert "Clara te recuerda que puedes invitar a Eva" in robot.dicho()
    assert p.j.pareja == "Clara" and r["afinidad"] == 100 and p.j.animo == animo
    assert not p.j.stats.get("pillado_pareja") and not r.get("secretos")
    assert not r.get("desconfia_hasta") and not NE.contacto(p, "Eva")


def test_pistas_persisten_pero_sin_vigilancia_ni_celos(robot, monkeypatch):
    p = partida(robot, pareja_familiar=True, pareja_se_entera="realista")
    r = _unir(p)
    r.update(afinidad=15, sospecha=60, detective_hasta=p.dia + 8, desconfia_hasta=p.dia + 2)
    monkeypatch.setattr(PE, "_azar", lambda n: False)
    assert not p.celos("Eva", "noche") and r["secretos"]
    assert not r.get("sospecha") and not r.get("desconfia_hasta") and not r.get("detective_hasta")
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    p = p.app.partida
    p.dia += 1
    monkeypatch.setattr(PE, "_azar", lambda n: True)
    PE.dia(p)
    PE.dia(p)
    assert robot.dicho().count("Clara te recuerda que puedes invitar a Eva") == 1
    r = p.relacion("Clara")
    assert not r.get("secretos") and not r.get("detective_hasta") and r["afinidad"] == 15


def test_sin_aviso_por_amistad_club_celos_desactivados_o_ingreso_antes_del_rumor(robot, monkeypatch):
    p = partida(robot, pareja_familiar=True, pareja_se_entera="al_momento")
    _unir(p)
    monkeypatch.setattr(PE, "_azar", lambda n: True)
    p.cfg["celos_pareja"] = "nunca"
    assert not p.celos("Eva", "noche")
    p.cfg["celos_pareja"] = "normales"
    p.relacion("Eva")["solo_amigos"] = True
    assert not p.celos("Eva", "cita") and not p.celos(tipo="club")
    p.relacion("Eva")["solo_amigos"] = False
    assert p.sis.nucleo.agregar_social("Eva")
    assert not PE.descubrir(p, {"tipo": "gesto", "pid": "Eva"}, "prensa")
    assert not p.celos("Eva", "noche") and not p.celos("Clara")
    assert "invitar a Eva" not in robot.dicho()


def test_en_casa_antes_de_decidir_y_una_vez(robot, monkeypatch):
    p, q = _interes(robot)
    r = _unir(p)
    r["afinidad"] = 24
    casa = p.lugares["casa_abuela"]
    p.j.convive, p.j.convive_casa = "Clara", casa.id
    p.j.propiedades.append(casa.id)
    monkeypatch.setattr(p, "pareja_en_casa", lambda: True)
    monkeypatch.setattr(p, "lugar_cercano", lambda *a, **kw: casa)
    monkeypatch.setattr("juego.mudanza.es_hogar", lambda *args: True)
    monkeypatch.setattr(PE, "_azar", lambda n: False)
    terminar = []
    monkeypatch.setattr(p, "encuentro", lambda *a, **kw: terminar.append(kw["al_terminar"]) or True)
    assert p.proponer_aventura(q)
    assert not terminar and "Oyes a Clara en tu mente" in robot.dicho()
    assert "invitar a " + q.ficha["nombre"] in robot.dicho()
    robot.tecla(pygame.K_RETURN)
    assert len(terminar) == 1
    terminar[0]()
    assert robot.dicho().count("invitar a " + q.ficha["nombre"]) == 1
    assert p.j.convive == p.j.pareja == "Clara" and r["afinidad"] == 24


@pytest.mark.parametrize("matrimonio", [False, True])
def test_al_enterarse_de_la_aventura_de_otra_persona_del_nucleo(robot, matrimonio):
    p = partida(robot, pareja_familiar=True, pareja_infiel="a_veces")
    r = _unir(p)
    pa = p.sis.pareja_altibajos
    pers = p.persona_social("Clara")
    if matrimonio:
        _alta(p, "Iris", "m", "hm")
        assert bodas_nucleo._registrar(p, NE.contacto(p, "Clara"), NE.contacto(p, "Iris"))
    antes = (p.j.animo, pa.chispa("Clara"), r["afinidad"], tuple(NE.miembros(p)))
    pa.st.aventuras["Clara"] = {"otro": "Rosa", "dia": p.dia, "sigue": True, "sabida": False}
    pa.st.detective = {"pid": "Clara", "hasta": p.dia}
    pa._detective_dia()
    aviso = "Iris le recuerda a Clara" if matrimonio else "Le recuerdas a Clara"
    assert aviso + " que puede invitar a Rosa" in robot.dicho()
    assert not pa.aventura("Clara") and not pa.st.detective and not p.j.stats.get("pareja_infiel")
    assert (p.j.animo, pa.chispa("Clara"), r["afinidad"], tuple(NE.miembros(p))) == antes
    assert p.j.pareja == "Clara" and not p.j.relaciones.get("Rosa")
    assert not pa.descubrir("Clara", pers, "cuenta")


def test_decision_antigua_no_rompe_ni_disminuye_la_chispa(robot):
    p = partida(robot, pareja_familiar=True, pareja_infiel="a_veces")
    r = _unir(p)
    pa = p.sis.pareja_altibajos
    pers = p.persona_social("Clara")
    pa.st.aventuras["Clara"] = {"otro": "Rosa", "decidir": True, "sabida": True}
    antes = pa.chispa("Clara")
    avisos = []
    pa._infiel_dia("Clara", pers, r, avisos)
    assert len(avisos) == 1 and "invitar a Rosa" in avisos[0]
    pa.decidir("Clara", pers, "dejar")
    assert p.j.pareja == "Clara" and pa.chispa("Clara") == antes


def test_ficha_de_banda_enlazada_recuerda_sin_perder_lealtad(robot):
    p = partida(robot, pareja_familiar=True, adultos=True, parte_noche="uno_a_uno", atraccion="todos")
    p.app.aplicar_adultos()
    observador, invitado = _banda(p, n=2)
    incorporar(p, observador)
    assert amistades.miembro_nucleo(p, p.sis.banda_romance.pid(observador))
    p.j.banda_viva.romance[str(invitado["id"])] = {"desde": p.dia, "estado": "conocida"}
    p.sis.banda_romance._al_dia(p.dia, Azar())
    assert observador["n"] + " te recuerda que puedes invitar a " + invitado["n"] in robot.dicho()
    assert observador["lealtad"] == 100 and not NE.banda(p, invitado)
