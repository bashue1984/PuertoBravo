"""Diferencias entre predicar, intervenir como testigo y atacar por iniciativa propia."""
import pytest

from juego import choques_cabildo as G, posturas_calle as PC
from pruebas.test_cabildos import ciudad, hacer
from pruebas.test_cheats import _calle_despejada
from pruebas.test_predicacion import _paso, _vecino


def _caso(robot):
    p = ciudad(robot)
    x, y = _calle_despejada(p)
    p.cfg["defensa_propia"] = True
    p.personas = []
    r = _paso(p)
    grupo = [q for v in r.equipos.values() for q in v]
    for q in grupo:
        q.postura_ronda = "pacifista"
        q.x, q.y = x, y + 1
        q.t_disparo = 0.
    G.opcion(p).accion()
    G.paso(p, r.caso, grupo, .1)
    assert set(p._rondas_calle) == set(grupo)
    return p, r, grupo


@pytest.mark.parametrize("respuesta", ["callar", "hablar", "alejarse", "pausa", "desactivar", "pacifismo", "huye"])
def test_silencio_solo_de_cerca_y_en_tiempo_del_mundo(robot, respuesta):
    p, r, grupo = _caso(robot)
    q = grupo[0]
    q.postura_ronda = "extrema"
    _paso(p, .1)
    assert q.ronda_aviso[0] is p.j and not q.hostil
    if respuesta == "hablar":
        r.hablar(q)
        assert q.ronda_respuesta and not q.ronda_aviso
        p.app.cerrar(p.app.pila[-1])
    elif respuesta == "huye":
        q.estado = "huye"
    elif respuesta == "alejarse":
        p.j.x += 12.
    elif respuesta == "desactivar":
        G.opcion(p).accion()
    elif respuesta == "pacifismo":
        p.cfg["pacifismo"] = True
    _paso(p, 7.)
    assert not q.hostil
    _paso(p, 0. if respuesta == "pausa" else 1.2)
    assert q.hostil == (respuesta == "callar")
    if q.hostil:
        assert q.estado == "ataca" and not getattr(q, "provocado", False)
        assert q.agresor
        q.t_disparo = 0.
        p.actualizar_personas(.1)
        assert q.agresor
        G.opcion(p).accion()
        assert not q.hostil and not q.agresor
    assert not p.j.estrellas and not p.j.puntos_busqueda


@pytest.mark.parametrize("postura", ["moderada", "pacifista", "defensa"])
def test_ver_caer_y_recibir_un_golpe_no_son_lo_mismo(robot, postura):
    p, r, grupo = _caso(robot)
    q, amigo, rival, _ = grupo
    q.postura_ronda = postura
    p.herir_por_otro(amigo, 1, rival)
    assert not q.ronda_defensa
    p.herir_por_otro(amigo, 500, rival)
    assert amigo.muerto
    _paso(p, .1)
    assert (q.ronda_rival is rival) == (postura == "moderada")
    p.herir_por_otro(q, 1, rival)
    _paso(p, .1)
    assert (q.ronda_rival is rival) == (postura != "pacifista")
    assert not p.j.estrellas and not p.j.puntos_busqueda and not q.hostil


def test_el_moderado_no_adivina_quien_fue(robot):
    p, r, grupo = _caso(robot)
    q, amigo, rival, _ = grupo
    q.postura_ronda = "moderada"
    q.x += 40
    p.herir_por_otro(amigo, 500, rival)
    q.x -= 40
    _paso(p, .1)
    assert amigo.muerto and not q.ronda_defensa and not q.ronda_rival and not q.hostil


@pytest.mark.parametrize("postura", ["pacifista", "defensa"])
def test_reaccion_ante_el_golpe_del_jugador(robot, postura):
    p, r, grupo = _caso(robot)
    q = grupo[0]
    q.postura_ronda = postura
    p.danar_persona(q, 2.)
    _paso(p, .1)
    assert not q.muerto and q.hostil == (postura == "defensa")


def test_rondas_enfrentadas_sin_expediente_hasta_abrir_la_asamblea(robot, monkeypatch):
    p, r, grupo = _caso(robot)
    a, _, b, c = grupo
    a.postura_ronda = "extrema"
    a.ronda_respuesta = True
    c.x += 50
    monkeypatch.setattr(PC.T.random, "random", lambda: 0.)
    antes = a.salud, b.salud
    _paso(p, .1)
    assert a.ronda_rival is b and b.salud < antes[1] and a.salud == antes[0]
    assert not b.ronda_rival and not b.hostil and not p.j.estrellas
    hacer(p, "abrir")
    _paso(p, 10.)
    assert not p._rondas_calle and a not in p.personas
    assert r.caso["activa"] and not r.caso["guerra"]
    assert not any(q.hostil for g in r.equipos.values() for q in g)


def test_vecino_no_es_el_jugador_y_el_menor_no_es_objetivo(robot):
    p, r, grupo = _caso(robot)
    a = grupo[0]
    a.postura_ronda = "extrema"
    a.ronda_respuesta = True
    chico = _vecino(p, a, "Biel")
    chico.ficha["edad"] = 13
    adulta = _vecino(p, a, "Flor")
    G.paso(p, r.caso, [a], 2.)
    assert a.ronda_aviso[0] is adulta
    G.paso(p, r.caso, [a], 8.)
    assert a._tr_conflictos_objetivo is adulta and not a.hostil
    assert not p.j.estrellas and not p.j.puntos_busqueda


def test_no_conserva_el_rotulo_si_sale_del_radio(robot):
    p, r, grupo = _caso(robot)
    q = grupo[0]
    assert q.nombre != q.nombre_ronda
    q.x += 110
    _paso(p, .1)
    assert q.nombre == q.nombre_ronda and q not in p._rondas_calle
    G.opcion(p).accion()
    assert all(a.nombre == a.nombre_ronda for a in grupo)
