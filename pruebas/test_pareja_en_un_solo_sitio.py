"""Tu pareja está en un solo sitio a la vez (encuentros.donde_esta): en casa, en su trabajo, contigo o en vuestra cita, con los
horarios encendidos o apagados, y en su negocio nuevo desde que se lo regalas, esté en la localidad que esté."""
import math

import pytest

from ayudas import partida
from juego import encuentros, sistemas


def _convive(p, pid="lucia"):
    j = p.j
    r = p.relacion(pid)
    r.update(estado="pareja", afinidad=80, citas=5, ultimo=p.dia)
    j.pareja = j.convive = pid
    j.convive_casa, j.convive_desde, j.convive_hoy = "casa_abuela", p.dia, {"visto": p.dia}
    return p.persona_social(pid)


def _regala(p, pers, l):
    p.ced()["cedidos"][l.id] = {"dia": p.dia, "marca": 0.0, "a": pers["nombre"], "tipo": "sueno", "pid": pers["id"], "era": "tomado"}


def _sitios(p, pers):
    """Los sitios en los que el juego dice que está, preguntando como lo hacen la casa, el local y la ficha."""
    trabajo = encuentros.base(p, pers)
    out = set()
    if p.pareja_en_casa():
        out.add(p.j.convive_casa)
    if encuentros.presente(p, pers):
        out.add(trabajo.id)
    out |= {l.id for l in p.lugares.values() if pers in sistemas.personas_aqui(p, l)}
    return out


@pytest.mark.parametrize("horarios", ["apagado", "gente", "todo"])
def test_nunca_esta_en_casa_y_en_su_trabajo_a_la_vez(robot, horarios):
    p = partida(robot, horarios=horarios, adultos=True)
    pers = _convive(p)
    vistos = set()
    for dia in range(1, 5):
        for minuto in range(0, 1440, 60):
            p.dia, p.reloj = dia, float(minuto)
            donde = _sitios(p, pers)
            assert len(donde) <= 1, (dia, minuto, donde)
            ficha = encuentros.donde_txt(p, pers)
            assert ("Ahora está en vuestra casa" in ficha) == (p.j.convive_casa in donde), (dia, minuto, ficha)
            vistos |= donde
    assert vistos == {p.j.convive_casa, encuentros.base(p, pers).id}      # y pasa por los dos a lo largo de la semana


@pytest.mark.parametrize("otra_localidad", [False, True])
def test_con_su_negocio_nuevo_deja_el_de_antes(robot, otra_localidad):
    p = partida(robot, horarios="apagado", adultos=True)
    pers = p.persona_social("lucia")
    antes = p.lug(pers["lugar"])
    bar = next(l for m in p.mapas.values() for l in m.lugares.values()
               if l.tipo in ("bar", "comida", "ropa") and l.id != antes.id and (l.mapa != antes.mapa) == otra_localidad)
    assert pers in sistemas.personas_aqui(p, antes)
    _regala(p, pers, bar)
    assert encuentros.base(p, pers) is bar
    assert pers in sistemas.personas_aqui(p, bar) and pers not in sistemas.personas_aqui(p, antes)
    assert p.nombre_lugar(bar) in encuentros.donde_txt(p, pers)


def test_en_su_negocio_nuevo_manda_el_horario_del_negocio(robot):
    p = partida(robot, horarios="todo", adultos=True)
    pers = dict(p.persona_social("lucia"), desde=6, hasta=7, libre="lunes")
    bar = next(l for l in p.lugares.values() if l.tipo == "bar" and l.id != pers["lugar"])
    assert encuentros.horario_persona(p, pers)[:2] == (6, 7)
    _regala(p, pers, bar)
    abre, _, cierra_dias = encuentros.horario_local(p, bar)
    desde, hasta, libre = encuentros.horario_persona(p, pers)
    assert abre <= desde <= abre + 2 and hasta != 7
    assert not cierra_dias or libre == cierra_dias[0]


def test_si_va_contigo_no_esta_en_casa_ni_en_su_trabajo(robot):
    p = partida(robot, horarios="apagado", adultos=True)
    pers = _convive(p)
    trabajo = encuentros.base(p, pers)
    p.reloj = 22 * 60.0
    lejos = next(l for l in p.mundo.lugares.values() if l.id not in ("casa_abuela", trabajo.id) and math.hypot(l.x - p.lug("casa_abuela").x, l.y - p.lug("casa_abuela").y) > 300)
    p.j.x, p.j.y = lejos.x, lejos.y
    assert p.pareja_en_casa()
    assert sistemas.empezar_paseo(p, pers)
    assert encuentros.donde_esta(p, pers)[0] == "contigo" and "Ahora va contigo" in encuentros.donde_txt(p, pers)
    assert not p.pareja_en_casa() and not encuentros.presente(p, pers) and encuentros.juntos(p, pers)
