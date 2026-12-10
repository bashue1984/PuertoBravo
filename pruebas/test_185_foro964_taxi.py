"""Foro 964 (1.8.5): desde una grúa (o cualquier vehículo) se podía pedir un taxi, y te llevaba a ti y dejaba el vehículo
atrás. Ahora el taxi no te recoge si vas en un vehículo: hay que bajarse antes."""
from juego import menus_movil


def _abiertos(p, monkeypatch):
    menus = []
    monkeypatch.setattr(p.app, "abrir", lambda m, *a, **k: menus.append(m))
    return menus


def test_en_un_vehiculo_el_taxi_no_te_recoge(robot, monkeypatch):
    p = robot.nueva_partida()
    menus = _abiertos(p, monkeypatch)
    x, y = p.pos()
    v = p.crear_vehiculo("sedan", x, y, 0, None)
    p._subir(v, False, callar=True)
    assert p.j.veh is v
    menus_movil.menu_viaje(p)
    assert "bájate antes del vehículo" in robot.dicho() and not menus and p.j.veh is v


def test_a_pie_el_taxi_sigue_igual(robot, monkeypatch):
    p = robot.nueva_partida()
    menus = _abiertos(p, monkeypatch)
    assert p.j.veh is None
    menus_movil.menu_viaje(p)
    assert len(menus) == 1
