"""Un destacamento real puede obstaculizar la ayuda, sin criminalizar a la víctima."""
import pygame
import pytest

from juego import crisis_cotidianas as CC, choques_cabildo as G, estres_personas as EP
from pruebas.test_181_justicia_carcel import _elegir
from pruebas.test_ayuda_bano import _pedir, _jugador
from pruebas.test_rondas_cabildo import _armar


def _caso(robot, grupo):
    p, d, r = _armar(robot)
    p.cfg["vida_realista"], p.cfg["crisis_cotidianas"], p.cfg["estres"] = True, True, "fuerte"
    a = r.agente(d, grupo)
    p.j.x, p.j.y = a.x, a.y
    for otra in set(r.equipos) - {grupo}:
        for miembro in r.equipos[otra]:
            miembro.x += 50
    d["guerra"] = True
    G.opcion(p).accion()
    q = _pedir(p, "Silvia", 0)
    EP.estado(p, q)["estres"] = 4
    assert CC.iniciar(p, q, "fragmentos")
    return p, d, q


@pytest.mark.parametrize("grupo", ["inquisicion", "psiquiatria"])
def test_revisar_expediente_sin_generar_delito(robot, grupo, monkeypatch):
    p, d, q = _caso(robot, grupo)
    monkeypatch.setattr(CC._AZAR, "random", lambda: .15)
    antes = _jugador(p)
    CC.pasar(p, [q], 10)
    assert CC.tipo(p, q) == "revision"
    assert q.crisis_cotidiana["via"] == grupo and q.crisis_cotidiana["pagada"]
    assert EP.estado(p, q)["estres"] > 4 and not q.hostil
    robot.tecla(pygame.K_i)
    _elegir(robot, "Peticiones de ayuda")
    _elegir(robot, "Rezar las oraciones de la Estrella por Silvia")
    assert CC.tipo(p, q) == "revision" and q.crisis_cotidiana["acompanada"]
    _elegir(robot, "Silvia")
    assert not CC.tipo(p, q) and q.crisis_cotidiana["via"] == "profesional"
    assert _jugador(p) == antes


@pytest.mark.parametrize("motivo", ["tregua", "opcion", "ausente", "fin", "intervencion"])
def test_tregua_o_ronda_ausente_no_impide_terapia(robot, motivo):
    p, d, q = _caso(robot, "inquisicion")
    if motivo == "tregua":
        d["tregua"] = True
    elif motivo == "opcion":
        G.opcion(p).accion()
    elif motivo == "intervencion":
        p.cfg["intervencion_patrullas"] = False
    elif motivo == "ausente":
        p.sis.cabildos.rondas.retirar("inquisicion")
    else:
        d["rondas"]["inquisicion"]["final"] = True
    CC.pasar(p, [q], 10)
    assert CC.tipo(p, q) == "fragmentos"
    CC.pasar(p, [q], 20)
    assert q.crisis_cotidiana["via"] == "profesional"


def test_revision_automatica_y_sin_avisos(robot, monkeypatch):
    p, d, q = _caso(robot, "psiquiatria")
    p.cfg["avisos_ayuda"] = False
    avisos = []
    monkeypatch.setattr(p, "decir", lambda texto, *a, **k: avisos.append(texto))
    CC.pasar(p, [q], 10)
    assert CC.tipo(p, q) == "revision"
    CC.pasar(p, [q], 120)
    assert q.crisis_cotidiana["via"] == "profesional" and not avisos
