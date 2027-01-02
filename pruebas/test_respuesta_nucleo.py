"""El mérito del auxilio pertenece a quien lo prestó, una vez por intervención real."""
import json

import pytest

from juego import auxilio_nucleo as A, ciclo_vida as C, cuidados_nucleo, karma_vidas as K
from juego import nucleo_estado as NE, respuesta_nucleo as R
from pruebas.test_nucleo_leal import miembro, partida, persona


def _escena(robot):
    p = partida(robot, estres="normal")
    p.cfg["crisis_cotidianas"] = p.cfg["influencias_hostiles"] = True
    p.personas.clear()
    p.sis.nucleo.estado()["recibir_ayuda"] = False
    return p, miembro(p, nombre="Iris")


@pytest.mark.parametrize("tipo", ["grito", "fragmentos", "espiritu"])
def test_turno_real_y_una_recompensa(robot, tipo):
    p, a = _escena(robot)
    b = miembro(p, nombre="Pilar")
    m = NE.ficha(p, a)
    b.salud = 5
    b.crisis_cotidiana = {"tipo": tipo}
    b.hambre = 93
    p.sis.nucleo._graves = {NE.identidad(p, b)}
    p.sis.nucleo._tiempo(0.)
    assert b.salud == 5 and not K.balance(p, a)
    p.sis.nucleo._tiempo(2.)
    assert b.salud > 15 and not b.crisis_cotidiana.get("tipo") and not b.hambre
    assert not p.sis.nucleo._graves
    assert K.balance(p, a) == m["vida"]["moralidad"] == 1
    assert not K.balance(p) and not K.balance(p, b)
    assert any("Iris" in t and "Pilar" in t for t in p.sis.nucleo.estado()["telepatia"])
    assert not R.paso(p, 360.)
    assert K.balance(p, a) == 1
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    nuevo = p.app.partida
    c = NE.miembros(nuevo)[m["id"]]["vida"]
    assert c["moralidad"] == K.balance(nuevo, c) == 1


def test_fuera_de_mapa_sin_cambiar_la_escena(robot):
    p, a = _escena(robot)
    b = miembro(p, nombre=a.nombre)
    p.personas.remove(b)
    vida = NE.ficha(p, b)["vida"]
    vida["estres_social"] = {"estres": 84.}
    assert R.paso(p, 2.)
    assert p.personas == [a] and not vida["estres_social"]["estres"]
    assert K.balance(p, a) == 1 and not K.balance(p, b)


def test_solo_si_el_vecino_pide_ayuda_y_alguien_acepta(robot, monkeypatch):
    p, a = _escena(robot)
    b = persona(p, nombre="Luis")
    b.hambre = 91.
    c = C.cuerpo(p, b)
    c["oracion_estrella"] = "ninguna"
    monkeypatch.setattr(R, "_se_ofrece", lambda: True)
    assert not R.paso(p, 2.)
    c["oracion_estrella"] = "practica"
    b.crisis_cotidiana = {"tipo": "grito", "en_silencio": True}
    assert not R.paso(p, 2.)
    b.crisis_cotidiana = {}
    monkeypatch.setattr(R, "_se_ofrece", lambda: False)
    assert not R.paso(p, 2.) and b.hambre == 91.
    monkeypatch.setattr(R, "_se_ofrece", lambda: True)
    b.x += 50
    assert not R.paso(p, 2.)
    b.x = a.x
    assert R.paso(p, 2.)
    assert b.hambre == 0 and K.balance(p, a) == 1 and not K.balance(p)
    assert NE.ficha(p, a)["vida"]["moralidad"] == 1
    assert not R.paso(p, 2.)


def test_vecino_ayuda_a_socio_que_no_puede_ayudarse_solo(robot, monkeypatch):
    p, a = _escena(robot)
    a.salud = 7
    assert not R.paso(p, 2.)
    b = persona(p, nombre="Luz")
    monkeypatch.setattr(R, "_se_ofrece", lambda: True)
    b.dormido = True
    assert not R.paso(p, 2.)
    b.dormido = False
    assert R.paso(p, 2.) and a.salud > 15
    assert K.balance(p, b) == C.cuerpo(p, b)["moralidad"] == 1
    assert K.balance(p, a) == K.balance(p) == 0


def test_el_jugador_y_el_miembro_que_le_ayuda(robot):
    p, a = _escena(robot)
    m = NE.ficha(p, a)
    p.j.ciudadania = 20
    a.salud = 7
    a.hambre = 93
    assert cuidados_nucleo.cuidar(p) == (1, 1)
    assert cuidados_nucleo.cuidar(p) == (1, 0)
    assert K.balance(p) == 1 and p.j.ciudadania == 21
    p.j.salud = 5
    A.ayuda_jugador(p, m)
    A.ayuda_jugador(p, m)
    assert K.balance(p, a) == 1
