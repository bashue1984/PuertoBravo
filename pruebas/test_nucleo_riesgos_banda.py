"""Los riesgos fuera de pantalla usan la protección del mismo miembro."""
import copy

import pytest

from juego import banda_tareas as BT, banda_propia as BP, banda_negocios as BN
from juego import nucleo_estado as NE, nucleo_espiritu as NS
from pruebas.test_182_trucos import _poner
from pruebas.test_183_foro856_banda import _partida, _banda, Azar
from pruebas.test_187_banda_negocios import _con_banda
from pruebas.test_nucleo_lealtad_banda import incorporar


@pytest.mark.parametrize("proteccion", ["ninguna", "inmortal", "invencible", "espiritu"])
def test_venganza_fallida_no_mata_con_proteccion_pero_no_regala_victoria(robot, monkeypatch, proteccion):
    p = _partida(robot, permitir_trucos=True)
    f = _banda(p, n=1)[0]
    q = incorporar(p, f)
    if proteccion == "espiritu":
        assert NS.entrar(p, q)
    elif proteccion != "ninguna":
        _poner(p, proteccion)
    monkeypatch.setitem(BT.AJ.n, "venganza_prob", 0)
    monkeypatch.setitem(BT.AJ.n, "venganza_muere", 100)
    caja, dinero = p.bp()["caja"], p.j.dinero
    f["tarea"] = "venganza:rival"
    p.sis.banda_tareas._venganza(f, "Banda rival", Azar(0))
    assert p.bp()["caja"] == caja and p.j.dinero == dinero and not f["tarea"]
    if proteccion == "ninguna":
        assert p.banda_ficha(f["id"]) is None
        assert any(c["n"] == f["n"] for c in p.fun_caidos())
    else:
        assert p.banda_ficha(f["id"]) is f and not p.fun_caidos()
        assert q in p.personas
        if proteccion == "inmortal":
            assert f["baja"] > p.dia
        else:
            assert f["baja"] < p.dia


def test_defensa_abstracta_conserva_recompensa_sin_muerte_ni_lesion(robot, monkeypatch):
    p = _partida(robot, permitir_trucos=True)
    f = _banda(p, n=1)[0]
    incorporar(p, f)
    _poner(p, "invencible")
    f["tarea"] = "defender:" + p.j.territorios[0]
    monkeypatch.setitem(BP.AJ.n, "defender_repele", 100)
    monkeypatch.setitem(BP.AJ.n, "defender_muere", 100)
    meritos = int(f.get("meritos", 0))
    assert p.bp_repele(p.j.territorios[0], "Banda rival", Azar(0))
    assert p.banda_ficha(f["id"]) is f and f["baja"] < p.dia
    assert f["meritos"] > meritos and not p.fun_caidos()
    assert not p.j.stats.get("bajas_banda", 0)


def test_herida_de_golpe_no_retira_actor_ni_reactiva_guardias(robot):
    p = _partida(robot, permitir_trucos=True)
    f = _banda(p, n=1)[0]
    q = incorporar(p, f)
    _poner(p, "invencible")
    g = {"heridos": [], "evitado": {"heroe": True, "alarma": True}}
    r = {"ficha": f, "persona": q, "fuera": False}
    previo = copy.deepcopy(g)
    p._golpe_herido(g, r)
    assert g == previo and not r["fuera"] and q in p.personas and f["baja"] < p.dia
    p.cfg["permitir_trucos"] = False
    p._golpe_herido(g, r)
    assert q not in p.personas and r["fuera"] and g["heridos"] == [f["n"]]
    assert not g["evitado"]["heroe"] and not g["evitado"]["alarma"]


class Atraco(Azar):
    def choices(self, *a, **kw):
        return ["atraco"]


def test_invulnerable_no_se_hiere_en_atraco_pero_el_negocio_pierde_la_caja(robot):
    p, l = _con_banda(robot)
    p.cfg["permitir_trucos"] = True
    f = p.banda_fichas()[0]
    incorporar(p, f)
    _poner(p, "invencible")
    f["nervios"] = f["punteria"] = -1000
    antes = f.get("baja", 0)
    queda, texto = p.sis.banda_negocios._riesgo(l, f, 120, Atraco(0))
    assert queda == 0 and texto and f.get("baja", 0) == antes


def test_seguimiento_fallido_no_inventa_una_lesion_ni_exito(robot, monkeypatch):
    p = _partida(robot, permitir_trucos=True)
    f = _banda(p, n=1)[0]
    incorporar(p, f)
    _poner(p, "invencible")
    monkeypatch.setitem(BT.AJ.n, "seguir_pillado", 100)
    antes = copy.deepcopy(p.j.banda_viva.vigilados)
    texto = p.sis.banda_tareas._seguir(f, "rival|Rivales", Azar(0))
    assert "sin heridas" in texto and f["baja"] < p.dia
    assert p.j.banda_viva.vigilados == antes


def test_olvidar_funeral_no_elimina_lealtad_del_nucleo(robot):
    p = _partida(robot, permitir_trucos=True)
    f, g = _banda(p, n=2)
    incorporar(p, f)
    p.fun_caido(g, avisar=False)
    p.dia += 100
    p.dia_funeraria()
    assert f["lealtad"] == 100 and g["lealtad"] < 70
