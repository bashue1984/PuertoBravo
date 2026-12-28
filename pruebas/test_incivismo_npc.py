"""Decisiones de los peatones y atribución de faltas sin confundir un accidente."""
import pytest

from juego import bano, equipo_especial, estres_personas, incivismo_npc as I, justicia_npc as J, justicia_npc_disciplina
from juego import necesidades_npc
from pruebas.test_182_trucos import _poner
from pruebas.test_cheats_justicia_npc import _base, _actor


def _escena(robot, monkeypatch, tipo="civil", dx=1):
    p = _base(robot)
    p.cfg["vida_realista"] = p.cfg["sucesos"] = p.cfg["caos_peatones"] = True
    p.cfg["ir_al_bano"] = "realista"
    q = _actor(p, tipo, dx)
    q.ganas_bano = bano.AJ("urge")
    estres_personas.estado(p, q)["actitud_delito"] = "disfruta"
    monkeypatch.setattr(I, "random", lambda: 0.)
    return p, q


@pytest.mark.parametrize("visto", [True, False])
def test_en_la_calle_solo_cuenta_con_testigo(robot, monkeypatch, visto):
    p, q = _escena(robot, monkeypatch, dx=5)
    p._riesgo_sin_testigo = not visto
    assert I.decidir(p, q) and not q.ganas_bano and not I.decidir(p, q)
    assert J.denunciado(p, q) == visto
    assert not p.j.estrellas and not p.j.puntos_busqueda and not p.j.suciedad


@pytest.mark.parametrize("limpio", [False, True])
def test_acoso_al_jugador_no_le_imputa_nada(robot, monkeypatch, limpio):
    p, q = _escena(robot, monkeypatch)
    if limpio:
        p.cfg["permitir_trucos"] = True
        _poner(p, "sin_suciedad")
    salud = p.j.salud
    assert I.decidir(p, q) and J._estado(q)["ultimo"]["tipo"] == "acoso"
    assert (p.j.suciedad == 0.) == limpio and p.j.salud == salud
    assert not p.j.puntos_busqueda and not p.j.estrellas


@pytest.mark.parametrize("tipo", ["civil", "banda", "policia"])
def test_otros_adultos_y_solo_policia_rebelde(robot, monkeypatch, tipo):
    p, q = _escena(robot, monkeypatch, tipo, dx=5)
    v = _actor(p, dx=6)
    if tipo == "policia":
        assert not I.decidir(p, q)
        justicia_npc_disciplina._estado(p, True)[equipo_especial.fuente_id(q)] = {"estado": "rebelde"}
    assert I.decidir(p, q) and J._estado(q)["ultimo"]["tipo"] == "acoso"
    assert v.suciedad and v.salud == 100 and not J.denunciado(p, v)
    assert not p.j.suciedad and not p.j.puntos_busqueda


@pytest.mark.parametrize("caso", ["sin_urgencia", "no", "accidente", "sucesos", "caos_peatones",
                                 "vida_realista", "menor", "aliado", "dormido", "tarea", "interior", "pared"])
def test_accidentes_protecciones_y_opciones(robot, monkeypatch, caso):
    p, q = _escena(robot, monkeypatch)
    if caso == "sin_urgencia":
        q.ganas_bano -= 1
    elif caso == "no":
        p.cfg["ir_al_bano"] = "no"
    elif caso == "accidente":
        q.ganas_bano = 100
        estres_personas.estado(p, q)["actitud_delito"] = "rechaza"
    elif caso == "menor":
        q.edad = 17
    elif caso == "aliado":
        q.tipo = "aliado"
    elif caso == "dormido":
        q.dormido = True
    elif caso == "tarea":
        q.tag = "mision"
    elif caso == "interior":
        p.interior = True
    elif caso == "pared":
        monkeypatch.setattr(J, "linea_visible", lambda *a: False)
    else:
        p.cfg[caso] = False
    assert I.decidir(p, q) == (caso == "pared")
    assert not J.denunciado(p, q) and not p.j.puntos_busqueda and not p.j.suciedad


def test_no_elige_un_menor_ni_un_companero(robot, monkeypatch):
    p, q = _escena(robot, monkeypatch, dx=6)
    v = _actor(p, dx=7)
    v.edad = 15
    otro = _actor(p, "aliado", dx=5)
    assert I.decidir(p, q) and J._estado(q)["ultimo"]["tipo"] == "incivismo"
    assert not v.suciedad and not otro.suciedad


def test_una_invitacion_atendida_no_causa_acoso_ni_suciedad(robot, monkeypatch):
    p, q = _escena(robot, monkeypatch)

    def invitacion(partida, actor, persona):
        assert partida is p and actor is q and persona is p.j
        assert q.ganas_bano == bano.AJ("urge")
        q.ganas_bano = 0.
        return True

    monkeypatch.setattr(I.trato_privado, "iniciativa_npc", invitacion)
    assert I.decidir(p, q) and not q.ganas_bano
    assert not J.denunciado(p, q) and not p.j.puntos_busqueda and not p.j.suciedad


def test_el_reloj_solo_decide_al_cruzar_y_los_accidentes_son_inocentes(robot, monkeypatch):
    p, q = _escena(robot, monkeypatch, dx=4)
    q.ganas_bano -= .001
    necesidades_npc._cuerpo(p, q, 5)
    assert q.ganas_bano == 0 and J._estado(q)["ultimo"]["tipo"] == "incivismo"
    otro = _actor(p, dx=7)
    estres_personas.estado(p, otro)["actitud_delito"] = "disfruta"
    otro.ganas_bano = 99.999
    necesidades_npc._cuerpo(p, otro, 5)
    assert otro.ganas_bano == 0 and otro.suciedad == 100
    assert not J.denunciado(p, otro) and not p.j.puntos_busqueda


def test_decide_antes_de_ponerse_en_camino(robot, monkeypatch):
    p, q = _escena(robot, monkeypatch, dx=4)
    q.ganas_bano = bano.AJ("aviso") - .001
    necesidades_npc._cuerpo(p, q, 2)
    assert not q.ganas_bano and J._estado(q)["ultimo"]["tipo"] == "incivismo"
    assert not necesidades_npc._planear(p, q)
