"""Cada plaza corresponde a una persona. Los vehículos libres no la consumen."""
from types import SimpleNamespace

import pytest

from juego import cupo_vecinos as CV, gente, policia_personal as PP, trato_universal
from juego.entidades import Vehiculo
from pruebas.test_180_policia import _buscado, _comisaria
from pruebas.test_182_trucos import _partida
from pruebas.test_policia_personal import _agente, _patrulla, _reclutar


def _p(robot, plazas):
    p = _partida(robot)
    p.j.comunidad.nucleo["cupo_agentes"] = plazas
    return p


def _coche(p, n=2):
    v = Vehiculo(p.modelos["patrulla"], *p.pos(), ia="policia")
    v.agentes = dict(gente.agentes_nivel(1), ocupantes=n)
    v.ocupado = True
    p.vehiculos.append(v)
    PP.marcar(p, v)
    return v


def _puesto(p, l):
    return trato_universal._persona(p, l, "personal", "Policía", None)


def test_una_plaza_anuncia_y_despliega_una_sola_persona(robot):
    p = _p(robot, 1)
    _buscado(p, 3)
    normal, primero, otro, ultimo = [_patrulla(p) for _ in range(4)]
    assert not PP.con_agentes(normal) and PP.con_agentes(primero)
    assert not PP.con_agentes(otro) and not PP.con_agentes(ultimo)
    assert primero.agentes["ocupantes"] == 1
    assert CV.disponibles(p, "agentes") == 1
    assert all(q.hostil for q in p.agentes_a_pie(*p.pos(), ultimo))
    q, = p.agentes_a_pie(*p.pos(), primero)
    assert PP.pacifico(p, q) and not q.hostil and CV.inscrito(p, q, "agentes")
    assert not CV.disponibles(p, "agentes")
    q.muerto = True
    p.personas.remove(q)
    assert not PP.pacifico(p, _agente(p))


def test_se_libera_la_reserva_de_una_patrulla_que_no_llego(robot):
    p = _p(robot, 2)
    v = _coche(p, 4)
    assert v.agentes["ocupantes"] == 2 and PP.con_agentes(v)
    assert not PP.con_agentes(_coche(p))
    p.quitar_vehiculo(v)
    assert PP.con_agentes(_coche(p))


@pytest.mark.parametrize("auxilio", [False, True])
def test_mismos_agentes_en_ronda_y_auxilio_sin_duplicar_reclutas(robot, auxilio):
    p = _p(robot, 2)
    v = _coche(p)
    if auxilio:
        p._desplegar_auxilio(v)
        grupo = list(p.personas)
    else:
        grupo = p.agentes_a_pie(*p.pos(), v)
    a, b = grupo
    assert all(PP.pacifico(p, q) for q in grupo)
    assert CV.disponibles(p, "agentes") == 0
    assert a.ciclo_vida["id"] != b.ciclo_vida["id"]
    _reclutar(p, a)
    b.nombre, b.salud = "Alba", 25.
    p._recoger_agentes(v)
    assert PP.con_agentes(v) and a in p.personas and b not in p.personas
    p.j.comunidad.nucleo["cupo_agentes"] = 0
    if auxilio:
        p.agentes_a_pie(*p.pos(), v)
    else:
        p._desplegar_auxilio(v)
    assert len(p.personas) == 2 and p.personas.count(a) == 1
    q, = [q for q in p.personas if q is not a]
    assert q.ciclo_vida["id"] == b.ciclo_vida["id"]
    assert (q.nombre, q.salud) == ("Alba", 25.)
    assert not q.hostil and PP.pacifico(p, q)
    assert not PP.con_agentes(_coche(p))


def test_no_resucita_a_la_dotacion_ni_la_sustituye_por_otra_pacifica(robot):
    p = _p(robot, 1)
    v = _coche(p, 1)
    p._desplegar_auxilio(v)
    q, = p.personas
    q.muerto = True
    p._recoger_agentes(v)
    assert not PP.con_agentes(v) and not CV.disponibles(p, "agentes")
    assert not PP.con_agentes(_coche(p))


def test_puesto_del_otro_mapa_respeta_reservas_y_conserva_al_titular(robot):
    p = _p(robot, 2)
    l = _comisaria(p)
    lejos = SimpleNamespace(id=l.id, mapa="otra_ciudad", x=l.x, y=l.y, tipo="comisaria")
    primero = _puesto(p, l)
    assert PP.pacifico(p, primero) and CV.disponibles(p, "agentes") == 1
    v = _coche(p)
    segunda = _puesto(p, lejos)
    assert not PP.pacifico(p, segunda)
    mismo = _puesto(p, l)
    assert mismo.ciclo_vida["id"] == primero.ciclo_vida["id"] and PP.pacifico(p, mismo)
    q, = p.agentes_a_pie(*p.pos(), v)
    assert PP.pacifico(p, q) and CV.disponibles(p, "agentes") == 0
    p.j.comunidad.nucleo["cupo_agentes"] = 8
    otra = _puesto(p, lejos)
    assert otra.ciclo_vida["id"] == segunda.ciclo_vida["id"] and not PP.pacifico(p, otra)
    assert CV.disponibles(p, "agentes") == 6
