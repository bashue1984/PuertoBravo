"""La necesidad de apoyo viaja con la persona, incluso entre cuerpos guardados."""
import copy

import pytest

from juego import ciclo_vida as C, discapacidad as D, estres_personas as EP
from juego import familia_cuidados as F, nucleo_espiritu as NS
from pruebas.test_182_trucos import _poner
from pruebas.test_espiritu_core import partida, entrar
from pruebas.test_necesidades_npc import _persona
from pruebas.test_nucleo_espiritu import escenario


def _niveles(p, q=None):
    return D.nivel(p, q, "fisica"), D.nivel(p, q, "mental")


@pytest.mark.parametrize("fisica, mental", [(False, False), (True, False), (False, True), (True, True)])
def test_nacimiento_y_trucos_independientes(robot, monkeypatch, fisica, mental):
    app = robot.app
    app.cfg["vida_realista"] = app.cfg["discapacidades"] = app.cfg["permitir_trucos"] = True
    app.cfg["inicio_sin_discapacidad_fisica"] = fisica
    app.cfg["inicio_sin_discapacidad_mental"] = mental
    monkeypatch.setattr(D, "_sorteo", lambda c, tipo, edad: edad == 0)
    app.empezar_partida(None, infancia=True)
    p = robot.p
    esperado = (0 if fisica else 3, 0 if mental else 3)
    assert _niveles(p) == esperado
    p.cfg["permitir_trucos"] = False
    assert _niveles(p) == esperado
    if any(esperado):
        assert "de nacimiento" in C.descripcion(p)
    p.cfg["permitir_trucos"] = True
    hijo = F._crear(p, "Julia", 0, p.lugares["casa_abuela"], [], "nacimiento")
    assert _niveles(p, hijo) == (3, 3)


def test_carga_antigua_adquisicion_y_pausa(robot, monkeypatch):
    p = partida(robot, vida_realista=True, discapacidades=True, velocidad_edad=1.)
    c = C.cuerpo(p)
    c["edad_dias"] = 40 * C.ANIO - 2
    c.pop("discapacidad", None)
    monkeypatch.setattr(D, "_sorteo", lambda *args: True)
    p.app.empezar_partida(copy.deepcopy(p.a_dict()))
    p = robot.p
    assert _niveles(p) == (0, 0)
    _poner(p, "sin_discapacidad_mental")
    p.dia += 1
    C.dia(p)
    assert _niveles(p) == (0, 0)
    p.dia += 1
    C.dia(p)
    assert _niveles(p) == (3, 0)
    assert "adquirida a los 40" in C.descripcion(p)
    _poner(p, "sin_discapacidad_fisica")
    assert _niveles(p) == (0, 0)
    p.cfg["permitir_trucos"] = False
    assert _niveles(p) == (3, 0)
    p.cfg["discapacidades"] = False
    D.cumplir(p, C.cuerpo(p), 40, 42)
    assert _niveles(p) == (0, 0)
    p.cfg["discapacidades"] = True
    assert _niveles(p) == (3, 0)


def test_entrada_real_una_por_ciclo_y_guardado(robot, monkeypatch):
    p = partida(robot, vida_realista=True, discapacidades=True)
    monkeypatch.setitem(D.AJ.n, "discapacidad_anual_pct", 100.)
    c = C.cuerpo(p)
    D.cumplir(p, c, 20, 21)
    assert not p.sis.espiritu.entrar()
    assert _niveles(p) == (3, 3)
    entrar(p)
    assert _niveles(p) == (0, 2)
    p.app.empezar_partida(copy.deepcopy(p.a_dict()))
    p = robot.p
    assert not p.sis.espiritu.entrar()
    assert _niveles(p) == (0, 2)
    assert p.sis.espiritu.reencarnar()
    for n in (1, 0):
        assert p.sis.espiritu.entrar()
        assert p.sis.espiritu.reencarnar()
        assert _niveles(p) == (0, n)
    monkeypatch.setitem(D.AJ.n, "discapacidad_anual_pct", 100.)
    D.cumplir(p, C.cuerpo(p), 18, 99)
    assert _niveles(p) == (0, 0)
    assert c["discapacidad"]["mental"]["nivel"] == 2


def test_nucleo_conserva_progreso_y_recupera_movilidad(robot, monkeypatch):
    p, q, _ = escenario(robot)
    monkeypatch.setitem(D.AJ.n, "discapacidad_anual_pct", 100.)
    D.cumplir(p, C.cuerpo(p, q), 29, 30)
    q.caida_cotidiana = {"tipo": "torcedura", "resta": 99}
    assert _niveles(p, q) == (3, 3)
    for n in (2, 1, 0):
        assert NS.entrar(p, q)
        assert not NS.entrar(p, q)
        assert not getattr(q, "caida_cotidiana", None)
        assert NS.reencarnar(p, q)
        assert _niveles(p, q) == (0, n)
    D.cumplir(p, C.cuerpo(p, q), 18, 99)
    assert _niveles(p, q) == (0, 0)


def test_apoyo_no_modifica_grado_ni_alivio(robot, monkeypatch):
    p = partida(robot, vida_realista=True, discapacidades=True, estres="fuerte")
    q = _persona(p)
    c = C.cuerpo(p, q)
    monkeypatch.setitem(D.AJ.n, "discapacidad_anual_pct", 100.)
    D.cumplir(p, c, 31, 32)
    assert _niveles(p, q) == (3, 3)
    assert p.sis.apoyos_movilidad.elegible(q)
    paso = p.sis.salud_social.movilidad(q)
    EP.sumar_npc(p, q, 10)
    estres = EP.estado(p, q)["estres"]
    assert estres > 10 * p.mv_factor_estres()
    c["apoyo_comunitario_dia"] = p.dia
    assert paso < p.sis.salud_social.movilidad(q) < 1.
    EP.sumar_npc(p, q, 10)
    despues = EP.estado(p, q)["estres"]
    assert estres < despues < 2 * estres
    EP.sumar_npc(p, q, -1.)
    assert EP.estado(p, q)["estres"] == pytest.approx(despues - 1.)
    p.dia += 1
    assert p.sis.salud_social.movilidad(q) == paso
    assert _niveles(p, q) == (3, 3)


def test_consulta_no_cobra_ni_cura_heridas(robot):
    p = partida(robot, vida_realista=True)
    q = _persona(p)
    q.salud = 37.
    dinero = p.j.dinero
    s = p.sis.salud_social
    assert s.enfermar("asma", q)
    assert C.infectar(p, q)
    assert s.atender_afecciones(q)
    assert not C.cuerpo(p, q)["enfermedad"]
    assert s.afecciones(q)["asma"]["medicada"] > p.dia
    assert q.salud == 37. and p.j.dinero == dinero


def test_hospital_no_cuenta_como_retorno_y_la_proteccion_solo_afecta_al_jugador(robot, monkeypatch):
    p = partida(robot, vida_realista=True, discapacidades=True, estres="fuerte")
    monkeypatch.setitem(D.AJ.n, "discapacidad_anual_pct", 100.)
    D.cumplir(p, C.cuerpo(p), 20, 21)
    assert p.sis.espiritu.renacer_hospital()
    assert _niveles(p) == (3, 3)
    assert p.sis.apoyos_movilidad.factor() < 1.
    p.mv()["estres"] = 0.
    p.mv_estres(10, callar=True)
    antes = p.mv()["estres"]
    _poner(p, "sin_discapacidad_mental", "sin_discapacidad_fisica")
    assert p.sis.apoyos_movilidad.factor() == 1.
    p.mv()["estres"] = 0.
    p.mv_estres(10, callar=True)
    assert 0 < p.mv()["estres"] < antes
    q = _persona(p)
    D.cumplir(p, C.cuerpo(p, q), 20, 21)
    assert _niveles(p, q) == (3, 3)
    assert _niveles(p) == (0, 0)
    p.cfg["permitir_trucos"] = False
    assert _niveles(p) == (3, 3)
