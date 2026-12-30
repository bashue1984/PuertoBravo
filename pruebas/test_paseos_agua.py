"""Gente local en el agua y en las embarcaciones de tráfico."""
from juego import agua_libre, paseos_agua as PA, hablar_vehiculos as HV
from pruebas.test_182_trucos import _partida
from pruebas.test_agua_libre import _barco


def test_nadadores_y_barcos(robot):
    p = _partida(robot)
    _, barco = _barco(p)
    assert p.mundo.tipo == "mar"
    for _ in range(20):
        p._poblar()
    qs = [q for q in p.personas if getattr(q, "nadando", False)]
    assert len(qs) == 3
    for q in qs:
        assert agua_libre.agua_real(p, q.x, q.y)
        antes = q.x, q.y
        for _ in range(12):
            assert PA.nadar(p, q, .05)
        assert antes != (q.x, q.y)
        assert agua_libre.agua_real(p, q.x, q.y)
    barcos = [v for v in p.vehiculos if v.ia == "barco"]
    assert barcos and len(barcos) <= p.mundo.trafico
    v = barcos[0]
    assert v is not barco and v.conductor.veh is v
    assert all(q.veh is v and HV.vehiculo(p, q) is v for q in v.pasajeros)
    assert all(q not in p.personas for q in v.pasajeros)
    p.actualizar_vehiculos(.05)
    assert all(q.dist(v.x, v.y) == 0 for q in v.pasajeros)
    barco.x, barco.y, barco.vel = v.x, v.y + 2, 0.
    assert PA.navegantes(p, v, 8) == 0
    assert HV._disponible(p, v.conductor, v)


def test_sin_nuevos_nadadores_en_red(robot, monkeypatch):
    p = _partida(robot)
    _barco(p)
    p.personas.clear()
    monkeypatch.setattr(agua_libre, "local", lambda p: False)
    PA.poblar(p, *p.pos())
    assert not p.personas
    assert not any(getattr(v, "paseo_agua", False) for v in p.vehiculos)
