"""Una pelea en la calle, de agente, cuando quien patrulla contigo detiene a alguno (issue 345): el juego no se cierra, la
pelea se acaba y el aviso sigue con quien queda o se cierra contando a los detenidos."""
import pytest

from juego import agente as AG
from test_171_tanda5 import _agente, _aviso, _solo_avisos, _todo
from test_190_policia_refuerzos_traslado import datos_de_serie  # noqa: F401


def _pelea(robot):
    p = _agente(robot, policia_companero="companero")
    assert p.ingresar_policia() and p.empezar_turno(p.lugares["comisaria"])
    _solo_avisos(p, "pelea")
    a = _aviso(robot, p)
    l = a["lugar"]
    p.j.x, p.j.y = p.mundo.punto_libre(l.x + 6, l.y)
    robot.frames(2)
    assert a["fase"] == "pelea" and len(a["sospechosos"]) == 2
    return p, a


def _esposa(p, a, s):
    o = p.sis.patrulla_ordenes
    o._esposar(a, type("Q", (), {"nombre": "Compañero", "x": s.x, "y": s.y})(), s)


@pytest.mark.usefixtures("datos_de_serie")
def test_si_se_llevan_a_los_dos_el_aviso_se_cierra_con_dos_detenidos(robot):
    p, a = _pelea(robot)
    hechas, dinero = p.trabajo["hechas"], p.j.dinero
    for s in list(a["sospechosos"]):
        _esposa(p, a, s)
    a["t_golpe"] = 0.0
    robot.frames(3)
    assert a["detenidos"] == 2 and p.trabajo["aviso"] is None
    assert p.trabajo["hechas"] == hechas + 1 and p.j.dinero > dinero and "Aviso resuelto" in _todo(robot)


@pytest.mark.usefixtures("datos_de_serie")
@pytest.mark.parametrize("entrega,huye,plan", [(100, 0, "entrega"), (0, 100, "huye"), (0, 0, "pelea")])
def test_si_se_llevan_a_uno_la_pelea_acaba_y_el_otro_sigue(robot, entrega, huye, plan):
    p, a = _pelea(robot)
    AG.AJ.n.update(pelea_queda_entrega=entrega, pelea_queda_huye=huye)
    _esposa(p, a, a["sospechosos"][0])
    a["t_golpe"] = 0.0
    queda = a["sospechosos"][0]
    robot.frames(2)
    assert a["fase"] == "actuar" and queda.plan == plan and queda.hostil == (plan == "pelea")
    assert any(f in _todo(robot) for f in AG.AJ.lista("frases_pelea_separados"))
    if plan == "entrega":
        assert queda.rendido


@pytest.mark.usefixtures("datos_de_serie")
@pytest.mark.parametrize("obedece", [100, 0])
def test_el_alto_vale_con_una_sola_persona(robot, obedece):
    """La H en el mismo instante en que el compañero se lleva a uno: antes se cerraba el juego."""
    p, a = _pelea(robot)
    AG.AJ.n["pelea_alto_prob"] = obedece
    _esposa(p, a, a["sospechosos"][0])
    p.t_alto = -99
    assert p.dar_alto()
    if obedece:
        assert p.trabajo["aviso"] is None and any(f in _todo(robot) for f in AG.AJ.lista("frases_pelea_calma_uno"))
    else:
        assert a["fase"] == "actuar" and a["sospechosos"][0].hostil
        assert any(f in _todo(robot) for f in AG.AJ.lista("frases_pelea_bronca_uno"))


@pytest.mark.usefixtures("datos_de_serie")
def test_el_alto_sin_nadie_cierra_el_aviso(robot):
    p, a = _pelea(robot)
    for s in list(a["sospechosos"]):
        _esposa(p, a, s)
    p.t_alto = -99
    p.dar_alto()
    robot.frames(2)
    assert p.trabajo["aviso"] is None and "Aviso resuelto" in _todo(robot)


@pytest.mark.usefixtures("datos_de_serie")
def test_si_uno_se_suelta_y_corre_la_pelea_tambien_acaba(robot):
    p, a = _pelea(robot)
    s = a["sospechosos"][0]
    s.estado, s.t_estado, s.plan = "huye", 60.0, "huye"           # patrulla_ordenes: se le suelta
    a["t_golpe"] = 0.0
    robot.frames(2)
    assert a["fase"] == "actuar" and s.plan == "huye"
