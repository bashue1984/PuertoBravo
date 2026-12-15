"""El último instante es una elección individual, no un alta tras la muerte."""
import copy

import pytest

from juego import ciclo_vida as C, nucleo_estado as NE
from juego.entidades import Persona
from pruebas.test_herencias_hogares import preparar
from pruebas.test_infancia_familia_adulta import terminar_familia


def _final(p, r):
    p.cfg["vida_realista"] = True
    C._terminal(r["cuerpo"], "vejez")
    C.paso(p, C.AGONIA_MINUTOS)


@pytest.mark.parametrize("atributo", ["afecto", "confianza", "amor", "amistad"])
def test_ultima_eleccion_en_la_infancia_protege_casa_y_pertenencias(robot, atributo):
    p, fs = preparar(robot)
    f = fs["tutora"]
    antes = copy.deepcopy(f["fisico"]["tr_bolsillo"])
    f[atributo] = 100
    _final(p, f)
    c = f["cuerpo"]
    assert c["ultima_decision"] == "acepta" and NE.espiritual(p, c)
    assert not f["muerto"] and not c.get("muerto") and not c.get("agonia")
    assert NE.ficha(p, c)["familia"] == f["id"]
    assert f["fisico"]["tr_bolsillo"] == antes
    assert "casa_tutora_familia" not in p.j.propiedades
    assert "casa_tutora_familia" in f["propiedades"]
    assert not p.sis.nucleo.ultima_decision(c, f) and len(NE.miembros(p)) == 1


def test_amistad_no_necesita_esperar_a_la_salida_de_prision(robot):
    p, _ = preparar(robot)
    f = p.sis.amistad_infancia.preparar()
    p.j.infancia.datos["amistad"] = 100
    _final(p, f)
    assert NE.espiritual(p, f) and not f["muerto"]
    assert NE.ficha(p, f)["social"] == p.j.infancia.datos["amistad_persona"]["id"]


@pytest.mark.parametrize("acepta", [True, False])
def test_elegir_sin_llegar_a_cien_y_no_repetir_la_decision(robot, monkeypatch, acepta):
    p, fs = preparar(robot)
    f = fs["tutora"]
    vistos = []
    monkeypatch.setattr(p.sis.nucleo, "_elige_nucleo", lambda c, a: vistos.append(c["id"]) or acepta)
    _final(p, f)
    assert vistos == [f["cuerpo"]["id"]]
    assert bool(NE.espiritual(p, f)) == acepta
    assert bool(f["muerto"]) != acepta
    assert ("casa_tutora_familia" in p.j.propiedades) != acepta
    assert not p.sis.nucleo.ultima_decision(f["cuerpo"], f)
    assert len(vistos) == 1


def test_persona_sin_parentesco_decide_solo_durante_infancia(robot):
    p, fs = preparar(robot)
    q = Persona("civil", *p.pos(), "Amistad")
    q.ficha = {"confianza": 100}
    p.personas.append(q)
    c = C.cuerpo(p, q)
    assert p.sis.nucleo.ultima_decision(c, q=q) and NE.espiritual(p, q)
    terminar_familia(p)
    q = Persona("civil", *p.pos(), "Otra persona")
    q.ficha = {"confianza": 100}
    p.personas.append(q)
    assert not p.sis.nucleo.ultima_decision(C.cuerpo(p, q), q=q)
    assert not NE.miembro(p, q)


def test_respuesta_estable_y_aceptacion_segura_al_llegar_a_cien(robot):
    p, _ = preparar(robot)
    n = p.sis.nucleo
    cuerpos = [{"id": str(i)} for i in range(64)]
    respuestas = [n._elige_nucleo(c, 0) for c in cuerpos]
    assert set(respuestas) == {True, False}
    assert respuestas == [n._elige_nucleo(c, 0) for c in copy.deepcopy(cuerpos)]
    assert all(n._elige_nucleo(c, 100) for c in cuerpos)
