"""Las comidas entre vecinos crean vínculos reales sin consumir tiempo ni dinero del jugador."""
import copy
import json

from juego import aprender_estrella, estres_personas as EP, invitaciones_nucleo as I, nucleo_estado as NE
from pruebas.test_ensenanza_estrella import _bien
from pruebas.test_invitaciones_nucleo import _encuentro
from pruebas.test_nucleo_leal import miembro, persona


def _amistad(robot, monkeypatch, confianza=0):
    p, a, b = _encuentro(robot, confianza)
    monkeypatch.setattr(aprender_estrella.AZAR, "choice", lambda opciones: "aprendida")
    assert aprender_estrella.ensenar(p, b)
    p.cfg["estres"] = "fuerte"
    for q in (a, b):
        q.hambre, q.sed = 84., 52.
        EP.estado(p, q)["estres"] = 98.
    return p, a, b


def test_comida_tiempo_e_invitacion_por_identidad(robot, monkeypatch):
    p, a, b = _amistad(robot, monkeypatch)
    igual = persona(p, nombre=b.nombre)
    igual.x = b.x + 1
    igual.hambre = 84.
    def saldos():
        return copy.deepcopy((p.j.dinero, p.j.relaciones, a.dinero, b.dinero, b.ficha,
                              _bien(p), _bien(p, a), _bien(p, b), p.dia, p.reloj))
    antes = saldos()
    assert not I.paso(p, 0) and not I.paso(p, 4)
    assert I.paso(p, 1) == "Irina y Ciro comparten una comida."
    assert igual.hambre == 84. and not I.confianza(p, a, igual)
    assert I.confianza(p, a, b) == 20
    for q in (a, b):
        assert (q.hambre, q.sed) == (39., 34.)
        assert EP.estado(p, q)["estres"] < 98.
        EP.estado(p, q)["estres"] = 98.
    assert I.paso(p, 1440) == "Irina y Ciro pasan un rato juntos."
    assert I.confianza(p, a, b) == 40 and not NE.miembro(p, b)
    for q in (a, b):
        assert (q.hambre, q.sed) == (39., 34.)
        assert EP.estado(p, q)["estres"] < 98.
    assert not I.paso(p, 5) and not I.paso(p, 5)
    assert I.confianza(p, a, b) == 80 and not NE.miembro(p, b)
    assert I.paso(p, 5) == "Irina invita a Ciro, que acepta unirse al núcleo leal."
    assert NE.miembro(p, b) and not NE.miembro(p, igual)
    assert saldos() == antes


def test_no_sustituye_a_un_companero_ni_omite_su_decision(robot, monkeypatch):
    p, a, b = _amistad(robot, monkeypatch, 100)
    assert I.paso(p, 5) and not NE.miembro(p, b)
    c = miembro(p, nombre=a.nombre)
    c.x, a.x = a.x, p.j.x
    assert "comida" in I.paso(p, 5)
    assert I.confianza(p, c, b) == I.confianza(p, a, b) == 20
    p.personas.remove(a)
    assert "juntos" in I.paso(p, 5)
    with monkeypatch.context() as sim:
        sim.setattr(p.sis.nucleo, "acepta", lambda *args, **kw: False)
        for _ in range(5):
            assert not I.paso(p, 5)
        assert not NE.miembro(p, b)
    assert "invita" in I.paso(p, 5) and NE.miembro(p, b)


def test_sin_premios_durante_el_trabajo_o_tras_recargar(robot, monkeypatch):
    p, a, b = _amistad(robot, monkeypatch)
    for actor in (a, b):
        for campo, valor in (("puesto", "turno"), ("de_mision", True), ("estado", "huye"),
                             ("veh", True), ("mapa", "otra_ciudad"), ("_cuidados_compartidos", True)):
            with monkeypatch.context() as sim:
                sim.setattr(actor, campo, valor, raising=False)
                assert not I.paso(p, 5)
    b.x += 6
    assert not I.paso(p, 5)
    b.x -= 6
    assert a.hambre == b.hambre == 84.
    assert "comida" in I.paso(p, 5)
    ids = NE.identidad(p, a), NE.identidad(p, b)
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict(), allow_nan=False)))
    p = robot.p
    a, b = (next(q for q in p.personas if NE.identidad(p, q) == clave) for clave in ids)
    assert "juntos" in I.paso(p, 5) and I.confianza(p, a, b) == 40
    assert a.hambre == b.hambre == 39.


def test_muchos_anfitriones_no_reinician_las_comidas(robot, monkeypatch):
    p, a, b = _amistad(robot, monkeypatch)
    for _ in range(8):
        otro = miembro(p, nombre=a.nombre)
        otro.x = a.x
    primera = [I.paso(p, 5) for _ in range(9)]
    assert sum("comida" in linea for linea in primera) == 8
    assert len(b.ciclo_vida["amistades_nucleo"]) == 8
    assert "juntos" in I.paso(p, 5)
    for _ in range(27):
        assert "comida" not in I.paso(p, 5)
    assert NE.miembro(p, b)
