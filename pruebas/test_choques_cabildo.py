"""Los dos destacamentos y los policías toman decisiones durante una guerra municipal."""
import json
import pytest

from juego import cabildos as C, choques_cabildo as G, justicia_npc as J
from juego.entidades import Persona
from pruebas.test_cabildos import ciudad, hacer
from pruebas.test_cheats import _calle_despejada


def preparar(robot):
    p = ciudad(robot)
    x, y = _calle_despejada(p)
    p.personas = []
    hacer(p, "abrir")
    d = C.consultar(p)
    d["guerra"] = True
    def dar(nombre, tipo="civil"):
        q = Persona(tipo, x, y + 1., nombre)
        q.activo, q.hostil, q.estado = True, False, "quieto"
        p.personas.append(q)
        if nombre in ("inquisicion", "psiquiatria"):
            q.tag = "ronda_cabildo"
            q.ronda_cabildo = nombre
        return q
    assert not G.activo(p)
    G.opcion(p).accion()
    assert G.activo(p)
    return p, d, dar


def test_dos_rondas_choque_y_tregua(robot, monkeypatch):
    p, d, dar = preparar(robot)
    a, b = dar("inquisicion"), dar("psiquiatria")
    a.t_disparo = b.t_disparo = 0.
    testigo = dar("Paz")
    salud_a, salud_b, salud_t = a.salud, b.salud, testigo.salud
    monkeypatch.setattr(G.T.random, "random", lambda: 0.)
    assert G.paso(p, d, (a, b), .1) == {a, b}
    assert a.salud < salud_a and b.salud < salud_b
    assert testigo.salud == salud_t
    assert not p.j.estrellas and p.j.puntos_busqueda == 0
    d["tregua"] = True
    assert not G.paso(p, d, (a, b), .1)
    robot.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    assert G.activo(robot.app.partida)


@pytest.mark.parametrize("caso", ["policia", "aliado", "banda", "denuncia", "protesta", "silencio"])
def test_intervencion_real_y_neutralidad(robot, monkeypatch, caso):
    p, d, dar = preparar(robot)
    a = dar("inquisicion")
    q = dar("Paz", "policia" if caso in ("policia", "aliado") else "banda" if caso == "banda" else "civil")
    if caso == "banda":
        q.banda = "Los Calaveras"
    if caso == "denuncia":
        J._estado(q, True)["puntos"] = 100
    if q.tipo == "policia":
        lado = "inquisicion" if caso == "aliado" else "independiente"
        monkeypatch.setattr(G, "_alianza", lambda q, d: lado)
    d["abuso_rondas"] = "previo"
    if caso == "protesta":
        for _ in range(3):
            assert not G.paso(p, d, (a,), .1)
            p.t += 7.
    grupo = G.paso(p, d, (a,), .1)
    if caso not in ("aliado", "silencio"):
        assert grupo == {a, q}
        assert a._tr_conflictos_objetivo is q
        assert q._tr_conflictos_objetivo is a
    else:
        assert not grupo
    assert not p.j.estrellas
    G.opcion(p).accion()
    assert not G.paso(p, d, (a,), .2)


@pytest.mark.parametrize("detencion", [True, False])
def test_abuso_sin_inculpar(robot, monkeypatch, detencion):
    p, d, dar = preparar(robot)
    a = dar("psiquiatria")
    if detencion:
        dar("Agente", "policia")
    monkeypatch.setattr(G, "_alianza", lambda q, d: "psiquiatria")
    monkeypatch.setattr(G.random, "random", lambda: 0.)
    G.paso(p, d, (a,), .1)
    p.t += 4.
    G.paso(p, d, (a,), .1)
    assert not p.j.estrellas and p.j.puntos_busqueda == 0
    if detencion:
        assert d["abuso_rondas"] == "detencion" and p.j.stats["retenciones_por_denuncia"] == 1
    else:
        assert d["abuso_rondas"] == "ataque" and a.hostil
        d["tregua"] = True
        G.paso(p, d, (a,), .1)
        assert not a.hostil


def test_el_agente_defiende_su_ronda_y_no_ataca_a_los_suyos(robot, monkeypatch):
    p, d, dar = preparar(robot)
    a, b, agente = dar("inquisicion"), dar("psiquiatria"), dar("Agente", "policia")
    monkeypatch.setattr(G, "_alianza", lambda q, d: "inquisicion")
    d["abuso_rondas"] = "previo"
    G.paso(p, d, (a, b), .1)
    assert agente._tr_conflictos_objetivo is b and a._tr_conflictos_objetivo is b
    assert b._tr_conflictos_objetivo is agente
    assert p.j.estrellas == 0
