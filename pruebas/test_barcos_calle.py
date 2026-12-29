"""Tráfico del embarcadero. La tripulación y los permisos viajan con el conductor."""
import pytest

from juego import nucleo_estado as NE
from juego.entidades import Persona
from pruebas.test_182_trucos import _partida, _poner
from pruebas.test_agua_libre import _puerto, _junto


def puerto(robot):
    p = _partida(robot)
    l = _puerto(p)
    _junto(p, l)
    p.cfg["sucesos"] = True
    p.vehiculos = []
    return p, l


def test_lancha_con_conductor_aparece_en_el_muelle_sin_duplicarse(robot):
    p, l = puerto(robot)
    for _ in range(25):
        p.actualizar_vehiculos(1.)
    v, = [v for v in p.vehiculos if v.modelo.get("barco")]
    assert v.ia == "trafico" and v.conductor in v.pasajeros
    assert 1 < v.salud < v.salud_max and 0 <= v.vel <= 3.
    assert not p.j.veh and not p.j.barco_actual and not p.j.estrellas


@pytest.mark.parametrize("nucleo,truco,veloz,desgaste", [
    (False, "barcos_en_tierra", False, True),
    (True, "barcos_en_tierra", True, False),
    (True, "vehiculo_indestructible", False, False),
    (True, "", False, True)])
def test_la_proteccion_es_del_conductor(robot, nucleo, truco, veloz, desgaste):
    p, l = puerto(robot)
    p.cfg["sucesos"] = False
    if truco:
        _poner(p, truco)
    v = p.crear_vehiculo("lancha", 50., p.mundo.carril("H", 2, 1), 1, "trafico")
    q = Persona("civil", v.x, v.y, "Piloto")
    v.conductor, v.pasajeros, q.veh = q, [q], v
    q.ficha = {"confianza": 100}
    v.ocupado, v.vel, v.vel_obj = True, 8., 8.
    if nucleo:
        assert p.sis.nucleo.agregar(q) and NE.miembro(p, q)
    x, salud = v.x, v.salud
    p.actualizar_vehiculos(.25)
    assert v.x > x and (v.vel > 3.) == veloz
    assert v.salud == pytest.approx(salud - (v.x - x) if desgaste else salud)
    if desgaste:
        v.salud = 1.05
        p.actualizar_vehiculos(.25)
        assert v.salud == 1 and v.vel == 0 and not v.muerto
