"""Pagas por empleado, con el efectivo del titular y el ánimo persistente de cada negocio."""
import pytest

from juego import negocios_vida as NV
from juego.bonos_titular import bonos
from pruebas.test_182_trucos import _partida
from pruebas.test_rehabilitacion import _fabrica


def _plantilla(p, l, *animos):
    p.hon_emp(l).update(emp=len(animos), nivel=3)
    equipo = p.sis.negocios.plantilla(l)
    for persona, animo in zip(equipo, animos, strict=True):
        persona["animo"] = animo
    return equipo


def test_solo_las_pagas_necesarias_por_persona_y_titulo(robot):
    p = _partida(robot, negocios_vida=True)
    a, b, vendido = [l for l in p.lugares.values() if l.tipo == "negocio"][:3]
    p.j.propiedades = [a.id, b.id, a.id]
    uno = _plantilla(p, a, 70, 99, 100)
    dos = _plantilla(p, b, 0, 80)
    fuera = _plantilla(p, vendido, 60)
    p.j.negocios_vida.faltan[a.id] = 1
    precio = NV.AJ.entero("paga_precio")
    p.j.dinero = 20 * precio
    assert bonos(p) == 9
    assert all(e["animo"] == 100 for e in uno + dos)
    assert fuera[0]["animo"] == 60 and p.j.negocios_vida.faltan[a.id] == 1
    assert bonos(p) == 0 and p.j.dinero == 11 * precio
    uno[0]["animo"] = 99
    assert bonos(p) == 1 and uno[0]["animo"] == 100 and p.j.dinero == 10 * precio


def test_dinero_justo_reparte_por_rondas_y_no_pide_fiado(robot, monkeypatch):
    p = _partida(robot, negocios_vida=True)
    l = p.lugares["mf_ferreteria"]
    p.j.propiedades = [l.id]
    equipo = _plantilla(p, l, 10, 70, 100)
    p.j.dinero, p.j.banco, p.j.cajas[l.id] = 125, 5000, 3000
    monkeypatch.setattr(p, "hon_fiar", lambda n: pytest.fail("No se piden pagas a crédito"))
    assert bonos(p) == 2
    assert [e["animo"] for e in equipo] == [30, 90, 100]
    assert bonos(p) == 0 and p.j.dinero == 5
    p.j.dinero = 300
    assert bonos(p) == 5 and all(e["animo"] == 100 for e in equipo)
    assert (p.j.dinero, p.j.banco, p.j.cajas[l.id]) == (0, 5000, 3000)


def test_restauracion_contratacion_y_bajada_diaria_con_tarifa_modificada(robot, monkeypatch):
    p, l = _fabrica(robot)
    p.cfg["negocios_vida"] = True
    p.j.propiedades = [l.id]
    p.j.dinero = 1000
    monkeypatch.setitem(NV.AJ.n, "paga_precio", 9)
    monkeypatch.setitem(NV.AJ.n, "paga_animo", 17)
    anterior = _plantilla(p, l, 100)[0]
    p.hon_emp(l)["emp"] = 2
    assert bonos(p) == 2 and p.j.dinero == 982
    equipo = p.sis.negocios.plantilla(l)
    assert equipo[0] is anterior and equipo[1]["animo"] == 100
    p.sis.negocios._al_dia(p.dia + 1)
    assert all(e["animo"] < 100 for e in equipo)
    assert bonos(p) == 2 and p.j.dinero == 964
    assert all(e["animo"] == 100 for e in equipo)


def test_sin_plantillas_en_red_o_con_cobro_rechazado_no_se_paga(robot, monkeypatch):
    p = _partida(robot, negocios_vida=False)
    l = p.lugares["mf_ferreteria"]
    p.j.propiedades = [l.id]
    p.j.dinero = 500
    persona = _plantilla(p, l, 70)[0]
    assert bonos(p) == 0
    p.cfg["negocios_vida"] = True
    monkeypatch.setattr(p, "en_servidor", True)
    assert bonos(p) == 0
    monkeypatch.setattr(p, "en_servidor", False)
    cobros = []
    monkeypatch.setattr(p, "pagar", lambda n: cobros.append(n) or False)
    assert bonos(p) == 0 and cobros == [120]
    assert persona["animo"] == 70 and p.j.dinero == 500
