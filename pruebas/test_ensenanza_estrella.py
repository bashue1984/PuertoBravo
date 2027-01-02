"""La enseñanza da karma a quien enseña y respeta cada decisión anterior."""
import copy

import pytest

from juego import aprender_estrella as AE, ciclo_vida as C, estres_personas as EP
from juego import justicia_npc, karma_vidas as K, nucleo_estado as NE
from pruebas.test_181_justicia_carcel import _elegir, _textos
from pruebas.test_invitaciones_nucleo import _encuentro
from pruebas.test_nucleo_leal import miembro, persona


TODOS = "Enseñar las oraciones de la Estrella a todo el núcleo"


def _bien(p, q=None):
    return K._resumen(p, q)[0]


def test_una_orden_por_telefono_solo_para_quienes_faltan(robot):
    p, a, visitante = _encuentro(robot)
    b = miembro(p, nombre=a.nombre)
    c = miembro(p, nombre="Iris")
    d = miembro(p, nombre="Vera")
    NE.ficha(p, d)["vida"]["pendiente"] = True
    p.personas.remove(c)
    assert K.registrar(p, acto="ayuda")
    antes = _bien(p)
    assert AE.ensenar(p, a)
    assert _bien(p) == antes + 1
    p.sis.nucleo.menu()
    assert _textos(robot).count(TODOS) == 1
    _elegir(robot, TODOS)
    for q in (a, b, c):
        assert AE.decision(p, q) == "aprendida"
        assert NE.ficha(p, q)[AE.CLAVE] == "aprendida"
    assert not AE.decision(p, d) and not AE.decision(p, visitante)
    assert _bien(p) == antes + 3
    _elegir(robot, TODOS)
    assert not AE.ensenar(p, b)
    assert _bien(p) == antes + 3
    assert not _bien(p, a)


def test_quien_aprende_puede_ensenar_aun_fuera_del_nucleo(robot, monkeypatch):
    p, a, b = _encuentro(robot)
    monkeypatch.setattr(AE.AZAR, "choice", lambda opciones: "aprendida")
    assert AE.ensenar(p, a)
    antes = _bien(p)
    p.sis.nucleo._tiempo(0)
    assert not AE.decision(p, b)
    p.sis.nucleo._tiempo(15)
    assert AE.decision(p, b) == "aprendida"
    assert _bien(p, a) == 1 and not _bien(p, b)
    p.personas.remove(a)
    c = persona(p, nombre="Luis")
    c.x = b.x + 1
    assert AE.paso(p, 15)
    assert AE.decision(p, c) == "aprendida"
    assert _bien(p, b) == 1 and not _bien(p, c)
    assert not AE.paso(p, 1500) and _bien(p, b) == 1
    assert _bien(p) == antes


@pytest.mark.parametrize("decision", ["practica", "ninguna"])
def test_rechazar_no_da_karma_ni_repite_la_oferta(robot, monkeypatch, decision):
    p, a, b = _encuentro(robot)
    monkeypatch.setattr(AE.AZAR, "choice", lambda opciones: decision)
    assert AE.ensenar(p, a)
    assert not AE.paso(p, 15) and AE.decision(p, b) == decision
    monkeypatch.setattr(AE.AZAR, "choice", lambda opciones: "aprendida")
    assert not AE.paso(p, 15) and not AE.ensenar(p, b)
    assert _bien(p) == 1 and not _bien(p, a)
    assert AE.decision(p, b) == decision


def test_un_encuentro_real_por_turno_y_con_reloj_activo(robot, monkeypatch):
    p, a, b = _encuentro(robot)
    monkeypatch.setattr(AE.AZAR, "choice", lambda opciones: "aprendida")
    assert AE.ensenar(p, a)
    assert not AE.paso(p, 0) and not AE.paso(p, 14)
    with monkeypatch.context() as sim:
        sim.setattr(justicia_npc, "linea_visible", lambda *args: False)
        assert not AE.paso(p, 1)
    a.hostil = True
    assert not AE.paso(p, 15)
    a.hostil = False
    b.x += 5
    assert not AE.paso(p, 15)
    b.x -= 5
    c = persona(p, nombre="Ana")
    c.x = b.x + 1
    assert AE.paso(p, 999)
    assert _bien(p, a) == 1 and AE.decision(p, b) == "aprendida" and not AE.decision(p, c)
    assert C.cuerpo(p, b)[AE.CLAVE] == "aprendida"


def test_la_oracion_compartida_solo_premia_la_ayuda_real(robot):
    p, a, _ = _encuentro(robot)
    p.cfg["estres"] = "fuerte"
    assert AE.ensenar(p, a)
    antes = _bien(p)
    EP.estado(p, a)["estres"] = 80.
    assert AE.juntos(p, a)
    assert _bien(p) == antes + 1
    assert AE.juntos(p, a)
    C.cuerpo(p, a)["consuelo_estrella"] = 60.
    assert AE.juntos(p, a) and _bien(p) == antes + 1


def test_escena_sin_docentes_y_control_del_cuerpo(robot, monkeypatch):
    p, a, b = _encuentro(robot)
    antes = copy.deepcopy(p.sis.nucleo.estado())
    assert not AE.paso(p, 31) and antes == p.sis.nucleo.estado()
    monkeypatch.setattr(AE.AZAR, "choice", lambda opciones: "aprendida")
    assert AE.ensenar(p, a)
    for actor in (a, b):
        with monkeypatch.context() as sim:
            sim.setattr(AE.posesion_estado, "actor", lambda p: actor)
            assert not AE.paso(p, 15)
        for atributo, valor in (("deportivo", True), ("_visita_local", "dentro"),
                                ("crisis_cotidiana", {"tipo": "espiritu"})):
            with monkeypatch.context() as sim:
                sim.setattr(actor, atributo, valor, raising=False)
                assert not AE.paso(p, 15)
    assert not _bien(p, a) and _bien(p) == 1 and not AE.decision(p, b)
    a.crisis_cotidiana = {"via": "estrella", "descanso": 345.}
    assert AE.paso(p, 15) and _bien(p, a) == 1
