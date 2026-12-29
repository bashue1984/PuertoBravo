"""Las dos patrullas solo se oponen a un lanzamiento presenciado."""
import pytest

from juego import reaccion_magia as M, traje_sigilo_estado as TS
from pruebas.test_rondas_cabildo import _armar, _tick


@pytest.mark.parametrize("tipo", ("inquisicion", "psiquiatria"))
def test_la_patrulla_pide_explicaciones_sin_imputar_delitos(robot, tipo, monkeypatch):
    p, d, rondas = _armar(robot)
    agente = rondas.agente(d, tipo)
    p.j.x, p.j.y = agente.x, agente.y
    registro = d["rondas"][tipo]
    inicio = d["revision"]
    monkeypatch.setattr(TS, "activo", lambda p: True)
    assert not M.avisar(p) and d["revision"] == inicio
    monkeypatch.setattr(TS, "activo", lambda p: False)
    assert tipo in M.avisar(p) and registro["busca"] == 30
    assert p.j.estrellas == 0 and not registro["final"] and not registro["vista"]
    n = len(d["cronica"])
    _tick(p)
    assert not M.avisar(p) and len(d["cronica"]) == n
    d["tregua"] = True
    _tick(p)
    assert not registro["busca"] and not M.avisar(p)


def test_pacifismo_y_desactivar_la_magia(robot):
    p, d, rondas = _armar(robot)
    q = rondas.agente(d, "psiquiatria")
    p.j.x, p.j.y = q.x, q.y
    p.cfg["epoca_magia"] = False
    assert not M.avisar(p)
    p.cfg["epoca_magia"] = True
    p.cfg["pacifismo"] = True
    assert "psiquiatria" in M.avisar(p)
    assert not d["rondas"]["psiquiatria"]["busca"]
    assert not M.avisar(p)
