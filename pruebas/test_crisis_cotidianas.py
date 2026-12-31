"""La ayuda y las consecuencias de una crisis corresponden a la persona y a su escena."""
import json

import pytest

from juego import crisis_cotidianas as CC, necesidades_npc as N
from pruebas.test_181_justicia_carcel import _elegir, _textos
from pruebas.test_ayuda_bano import _calle, _jugador, _pedir
from pruebas.test_ayuda_cotidiana import _abrir
from pruebas.test_combate_interiores import abrir, ocupante, preparar


def _activar(p):
    p.cfg["vida_realista"] = True
    p.cfg["crisis_cotidianas"] = True
    p.cfg["influencias_hostiles"] = True
    p.cfg["pacifismo"] = False


@pytest.mark.parametrize("opcion,tipo", [
    ("vida_realista", "grito"), ("crisis_cotidianas", "fragmentos"), ("influencias_hostiles", "espiritu")])
def test_respeta_los_interruptores(robot, opcion, tipo):
    p = _calle(robot)
    _activar(p)
    q = _pedir(p, "Lucía", 0)
    p.cfg[opcion] = False
    assert not CC.iniciar(p, q, tipo)
    assert CC.tipo(p, q) == ""
    if opcion == "influencias_hostiles":
        assert CC.iniciar(p, q, "grito")


@pytest.mark.parametrize("tipo", ["grito", "fragmentos"])
def test_ayuda_profesional_automatica_sin_agresion_ni_avance_en_pausa(robot, tipo):
    p = _calle(robot)
    _activar(p)
    q, vecina = _pedir(p, "Inés", 0), _pedir(p, "Luisa", 0)
    antes, salud = _jugador(p), vecina.salud
    assert CC.iniciar(p, q, tipo)
    CC.pasar(p, [q, vecina], 0)
    assert CC.tipo(p, q) == tipo and q.crisis_cotidiana["minutos"] == 0
    CC.pasar(p, [q, vecina], 5)
    CC.pasar(p, [q, vecina], 24)
    assert CC.tipo(p, q) == tipo and q.crisis_cotidiana["minutos"] == 29
    CC.pasar(p, [q, vecina], 1)
    assert CC.tipo(p, q) == ""
    assert q.crisis_cotidiana["via"] == "profesional"
    assert vecina.salud == salud and not q.hostil and not vecina.hostil
    assert _jugador(p) == antes and not p.j.puntos_busqueda


def test_influencia_ataca_una_vez_y_no_inculpa_al_jugador_ni_al_recargar(robot):
    p = _calle(robot)
    _activar(p)
    q, vecino = _pedir(p, "Ana", 0), _pedir(p, "Leo", 0)
    antes, salud = _jugador(p), vecino.salud
    assert CC.iniciar(p, q, "espiritu")
    CC.pasar(p, [q, vecino], 4)
    assert vecino.salud == salud
    CC.pasar(p, [q, vecino], 1)
    assert 0 < vecino.salud < salud
    despues = vecino.salud
    datos = json.loads(json.dumps(N.guardar_persona(q)))
    p.personas.remove(q)
    otra = _pedir(p, q.nombre, 0)
    N.cargar_persona(otra, datos)
    assert CC.tipo(p, otra) == "espiritu" and otra.crisis_cotidiana["minutos"] == 5
    CC.pasar(p, [otra, vecino], 5)
    assert vecino.salud == despues
    assert _jugador(p) == antes and not p.j.puntos_busqueda
    N.cargar_persona(otra, {})
    assert CC.tipo(p, otra) == ""


def test_oraciones_desde_el_inventario_evitan_la_agresion(robot):
    p = _calle(robot)
    _activar(p)
    q, vecina = _pedir(p, "Rosa", 0), _pedir(p, "Alba", 0)
    salud = vecina.salud
    assert CC.iniciar(p, q, "espiritu")
    _abrir(robot)
    oracion = "Rezar las oraciones de la Estrella por Rosa"
    _elegir(robot, oracion)
    assert CC.tipo(p, q) == "" and q.crisis_cotidiana["via"] == "estrella"
    CC.pasar(p, [q, vecina], 5)
    assert vecina.salud == salud


def test_guardar_el_mapa_con_la_vida_realista_recien_desactivada(robot):
    p = _calle(robot)
    _activar(p)
    q = _pedir(p, "Noelia", 0)
    assert CC.iniciar(p, q, "grito")
    p.cfg["vida_realista"] = False
    p._necesidades_npc = None
    assert not CC.tipo(p, q)
    mapa = N.guardar(p)["mapas"][p.mundo.id]
    assert mapa[0]["cuerpo"]["crisis_cotidiana"]["tipo"] == "grito"


def test_atender_dentro_no_resuelve_el_caso_de_la_calle(robot):
    p, local = preparar(robot)
    _activar(p)
    dentro = ocupante(p, local, "civil")
    dentro.nombre, dentro.arma = "Nora", None
    fuera = _pedir(p, "Gema", 0)
    assert CC.iniciar(p, fuera, "grito")
    escena = abrir(p, local)
    assert dentro in escena.gente and fuera not in escena.gente
    escena.posiciones[dentro] = escena.xy
    assert CC.iniciar(p, dentro, "fragmentos")
    _abrir(robot)
    assert not any(t.startswith(fuera.nombre) for t in _textos(robot))
    _elegir(robot, dentro.nombre)
    assert CC.tipo(p, dentro) == "" and CC.tipo(p, fuera) == "grito"
    assert dentro.crisis_cotidiana["via"] == "profesional"


def test_sorteo_en_la_calle_respeta_pacifismo_y_solo_inicia_un_caso(robot, monkeypatch):
    p = _calle(robot)
    _activar(p)
    p.cfg["pacifismo"] = True
    gente = [_pedir(p, n, 0) for n in ("Lola", "Saúl", "Ángel")]
    monkeypatch.setattr(CC._AZAR, "random", lambda: 0.)
    assert not CC.iniciar(p, gente[0], "espiritu")
    CC.pasar(p, gente, 0)
    assert not any(CC.tipo(p, q) for q in gente)
    CC.pasar(p, gente, 10)
    casos = [CC.tipo(p, q) for q in gente if CC.tipo(p, q)]
    assert casos in (["grito"], ["fragmentos"])
