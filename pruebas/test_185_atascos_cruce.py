"""PR 111 (1.8.5): el piloto no se queda atrapado dentro de un cruce cuando una patrulla parada lo atraviesa. Rodea
solo si ya está dentro del cruce, la patrulla está quieta y la salida está libre; antes de la línea de parada y en rojo
sigue esperando, y la patrulla no se quita ni se daña."""
import pytest
from juego import atascos, mundo as M

def _cruce(robot, direction=2):
    p = robot.nueva_partida()
    for q in list(p.vehiculos):
        p.quitar_vehiculo(q)
    p.personas[:] = []
    # El bloqueo real de la semilla 21, girado a cada una de las cuatro direcciones.
    def rotate(x, y):
        for _ in range((direction - 2) % 4):
            x, y = y, -x
        return 450 + x, 540 + y
    v = p.crear_vehiculo("sedan", *rotate(-3, .1994666666667), direction, None)
    o = p.crear_vehiculo("sedan", *rotate(-3.2009751844349, -3), (direction - 1) % 4, "policia")
    v.vel = o.vel = 0.0
    p._subir(v, False, callar=True)
    v.dir, v.rumbo = direction, direction * 90.0
    assert v.dir == direction
    return p, v, o

@pytest.mark.parametrize("direction", range(4))
def test_el_piloto_despeja_el_cruce_sin_borrar_la_patrulla(robot, monkeypatch, direction):
    p, v, o = _cruce(robot, direction)
    monkeypatch.setattr(p, "piloto_completo", lambda: True)
    monkeypatch.setattr(p, "_piloto_semaforo", lambda *a: None)
    limit = atascos.umbral(p.cfg)
    start = v.x, v.y
    health = v.salud, o.salud
    assert not atascos.se_puede_quitar(p, o)
    p.t_atasco_piloto = limit - .2
    atascos._tu_coche(p, .1, limit)
    assert (v.x, v.y) == start
    atascos._tu_coche(p, .2, limit)
    dx, dy = M.DIRS[v.dir]
    assert (v.x - o.x) * dx + (v.y - o.y) * dy >= 6.9
    assert o in p.vehiculos and p.j.veh is v
    assert (v.salud, o.salud) == health

@pytest.mark.parametrize("block", ["before_stop_line", "moving_police", "vehicle_in_exit", "person_in_exit", "untraversable"])
def test_no_se_despeja_un_cruce_con_salida_insegura(robot, monkeypatch, block):
    p, v, o = _cruce(robot)
    if block == "before_stop_line":
        v.y = 548.6
    elif block == "moving_police":
        o.vel = 2.0
    elif block == "vehicle_in_exit":
        p.crear_vehiculo("sedan", 447, 532, 2, None)
    elif block == "person_in_exit":
        from juego.entidades import Persona
        q = Persona("civil", 447, 532)
        p.personas.append(q)
    elif block == "untraversable":
        monkeypatch.setattr(p.mundo, "transitable", lambda *a: False)
    start = v.x, v.y
    ahead = atascos._delante(p, v, 40, 2.3)
    assert ahead is not None and ahead[1] is o
    assert not atascos._rodear(p, v, o, ahead[0])
    assert (v.x, v.y) == start and o in p.vehiculos

def test_la_recuperacion_no_salta_un_semaforo_en_rojo(robot, monkeypatch):
    p, v, o = _cruce(robot)
    monkeypatch.setattr(p, "piloto_completo", lambda: True)
    monkeypatch.setattr(p, "_piloto_semaforo", lambda *a: 0.0)
    limit = atascos.umbral(p.cfg)
    start = v.x, v.y
    p.t_atasco_piloto = limit + 1
    atascos._tu_coche(p, .1, limit)
    assert (v.x, v.y) == start and p.t_atasco_piloto == 0


def test_la_ruta_normal_no_caduca_por_la_patrulla_en_el_cruce(robot):
    import random
    from pruebas.test_184_piloto_ruta import test_el_piloto_recorre_la_ruta_sin_pararse
    state = random.getstate()
    try:
        random.seed(21)
        test_el_piloto_recorre_la_ruta_sin_pararse(robot, "cz2")
    finally:
        random.setstate(state)
