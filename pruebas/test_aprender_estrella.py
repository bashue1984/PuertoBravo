"""Las oraciones se aprenden por persona y no sustituyen la atención sanitaria."""
import json

import pytest

from juego import aprender_estrella as AE, ayuda_cotidiana as AC, ciclo_vida as C, crisis_cotidianas as CC
from juego import estres_personas as EP, necesidades_npc as N
from pruebas.test_ayuda_bano import _calle, _pedir
from pruebas.test_crisis_cotidianas import _activar
from pruebas.test_nucleo_leal import miembro


def _escena(robot):
    p = _calle(robot)
    _activar(p)
    p.cfg["estres"] = "fuerte"
    return p


def test_el_nucleo_aprende_y_rezar_juntos_alivia_sin_sustituir_el_tratamiento(robot, monkeypatch):
    p = _escena(robot)
    q = miembro(p, nombre="Iris")
    monkeypatch.setattr(AE.AZAR, "choice", lambda opciones: "ninguna")
    assert AE.ensenar(p, q)
    c = C.cuerpo(p, q)
    assert c["oracion_estrella"] == "aprendida"
    assert p.sis.salud_social.enfermar("artritis", q)
    EP.estado(p, q).update(animo=20, estres=80.)
    assert CC.iniciar(p, q, "grito")
    assert AE.juntos(p, q)
    assert not CC.tipo(p, q)
    assert EP.estado(p, q)["animo"] == 100 and EP.estado(p, q)["estres"] == 0
    assert ("salud", None) in AC.motivos(p, q, c, 50)
    assert p.sis.salud_social.atender_afecciones(q)
    assert ("salud", None) not in AC.motivos(p, q, c, 50)


@pytest.mark.parametrize("caso", ["grito", "fragmentos"])
def test_recuerda_la_oracion_y_la_usa_sin_intervencion_al_reanudarse_el_reloj(robot, monkeypatch, caso):
    p = _escena(robot)
    q = _pedir(p, "Ana", 0)
    monkeypatch.setattr(AE.AZAR, "choice", lambda opciones: "aprendida")
    assert AE.ensenar(p, q)
    datos = json.loads(json.dumps(N.guardar_persona(q)))
    p.personas.remove(q)
    alumna, vecina = _pedir(p, "Ana", 0), _pedir(p, "Ana", 0)
    N.cargar_persona(alumna, datos)
    assert C.cuerpo(p, alumna)["oracion_estrella"] == "aprendida"
    assert not C.cuerpo(p, vecina).get("oracion_estrella")
    assert CC.iniciar(p, alumna, caso) and CC.iniciar(p, vecina, caso)
    salud = alumna.salud, vecina.salud
    CC.pasar(p, [alumna, vecina], 0)
    assert CC.tipo(p, alumna) == caso
    CC.pasar(p, [alumna, vecina], 1)
    assert not CC.tipo(p, alumna) and CC.tipo(p, vecina) == caso
    assert AE.juntos(p, alumna) and EP.estado(p, alumna)["animo"] == 100
    assert (alumna.salud, vecina.salud) == salud


@pytest.mark.parametrize("decision", ["practica", "ninguna"])
def test_declinar_la_oracion_no_impide_la_atencion_profesional(robot, monkeypatch, decision):
    p = _escena(robot)
    q = _pedir(p, "Lucía", 0)
    monkeypatch.setattr(AE.AZAR, "choice", lambda opciones: decision)
    assert AE.ensenar(p, q)
    c = C.cuerpo(p, q)
    assert c["oracion_estrella"] == decision
    monkeypatch.setattr(AE.AZAR, "choice", lambda opciones: "aprendida")
    assert not AE.ensenar(p, q) and c["oracion_estrella"] == decision
    assert CC.iniciar(p, q, "fragmentos")
    assert p.sis.salud_social.enfermar("artritis", q)
    EP.estado(p, q).update(animo=20, estres=80.)
    AE.juntos(p, q)
    assert not CC.rezar(p, q) and CC.tipo(p, q) == "fragmentos"
    assert EP.estado(p, q)["estres"] == 80.
    motivos = AC.motivos(p, q, c, 50)
    if decision == "practica":
        assert ("salud", None) in motivos and ("fragmentos", None) in motivos
    else:
        assert not motivos
    CC._avanzar(p, q, [q], 30)
    assert not CC.tipo(p, q) and q.crisis_cotidiana["via"] == "profesional"
    assert p.sis.salud_social.atender_afecciones(q)
    assert p.sis.salud_social.afecciones(q)["artritis"]["medicada"] >= p.dia
