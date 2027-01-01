"""La grúa del tráfico usa el mismo enganche físico que la del jugador."""
import pytest

from juego import vehiculos_calle as VC
from pruebas.test_181_vehiculos_calle import _oir
from pruebas.test_nucleo_leal import partida, miembro, persona, _poner


def _pareja(robot, jugador=True, modelo="grua"):
    p = partida(robot)
    x, y = p.mundo.carril("V", 2, 0), 150.
    p.j.x, p.j.y = x + 4., y
    g = p.crear_vehiculo(modelo, x, y + 6, 0, "trafico")
    g.ocupado, g.vel_obj = True, 9.
    o = p.crear_vehiculo("utilitario", x, y, 0)
    if jugador:
        p._subir(o, False)
        assert p.j.veh is o
    return p, g, o


def _sentar(p, v, q):
    p.personas.remove(q)
    v.conductor, v.pasajeros, v.ocupado, v.ia = q, [q], True, "trafico"
    q.veh, q.x, q.y = v, v.x, v.y


def _libres(g, o):
    assert getattr(o, "remolcado_por", None) is None
    assert getattr(g, "remolque", None) is None


def test_remolca_al_jugador_y_suelta_sin_multas_ni_reenganche(robot):
    p, g, o = _pareja(robot)
    antes = p.j.dinero, p.j.estrellas, o.salud
    sonidos = _oir(p)
    robot.frames(2)
    assert g.remolque is o and o.remolcado_por is g
    assert "grua_cabrestante" in sonidos and "cadenas_grua" in sonidos
    y = o.y
    robot.frames(15, dt=.05)
    assert o.y > y and o.dist(g.x, g.y) == pytest.approx(VC.AJ("grua_distancia"))
    assert p.pos() == (o.x, o.y)
    p.actualizar_vehiculos_calle(8)
    p.actualizar_vehiculos_calle(.05)
    _libres(g, o)
    assert p.j.veh is o and antes == (p.j.dinero, p.j.estrellas, o.salud)


def test_otro_conductor_sigue_en_su_coche_y_reanuda_el_trafico(robot):
    p, g, o = _pareja(robot, False, "fl_rueda")
    q = persona(p)
    _sentar(p, o, q)
    _poner(p, "vehiculo_indestructible", "choque_explosivo")
    p.actualizar_vehiculos_calle(.05)
    assert g.remolque is o
    g.y += 4
    p.actualizar_vehiculos_calle(.05)
    assert (q.x, q.y) == (o.x, o.y)
    assert not g.muerto and q.veh is o and o.conductor is q
    p.actualizar_vehiculos_calle(8)
    _libres(g, o)
    assert o.ia == "trafico" and o.pasajeros == [q] and q not in p.personas


@pytest.mark.parametrize("jugador", [True, False])
def test_broma_del_nucleo_tiene_prioridad_y_no_hace_dano(robot, jugador):
    p, g, o = _pareja(robot, jugador)
    _sentar(p, g, miembro(p, nombre="Bea"))
    if not jugador:
        _sentar(p, o, miembro(p, nombre="Pablo"))
    _poner(p, "vehiculo_indestructible", "choque_explosivo")
    antes = p.j.salud, p.j.dinero, p.j.estrellas, g.salud, o.salud
    sonidos = _oir(p)
    p.actualizar_vehiculos_calle(.05)
    assert g.remolque is o and o.remolcado_por is g
    y = o.y
    g.y += 2
    p.actualizar_vehiculos_calle(.5)
    assert o.y > y
    p.actualizar_vehiculos_calle(2)
    _libres(g, o)
    assert "risa" in sonidos and not o.muerto and not g.muerto
    assert antes == (p.j.salud, p.j.dinero, p.j.estrellas, g.salud, o.salud)


@pytest.mark.parametrize("aparcado", [True, False])
def test_invencible_no_se_mueve_y_choque_explosivo_solo_revienta_la_grua(robot, aparcado):
    p, g, o = _pareja(robot, not aparcado)
    o.mio = True
    antes = o.x, o.y, o.salud, p.j.salud
    _poner(p, "vehiculo_indestructible")
    p.actualizar_vehiculos_calle(.05)
    _libres(g, o)
    assert not g.muerto and antes == (o.x, o.y, o.salud, p.j.salud)
    _poner(p, "choque_explosivo")
    p.actualizar_vehiculos_calle(.05)
    _libres(g, o)
    assert g.muerto and not o.muerto and antes == (o.x, o.y, o.salud, p.j.salud)


def test_sin_enganche_lejano_ni_en_red_ni_de_mision_ni_a_velocidad(robot):
    p, g, o = _pareja(robot)
    for obj, campo, valor in ((p, "en_servidor", True), (o, "tag", "mision"), (o, "vel", 18.),
                              (g, "y", g.y + 20), (g, "ocupado", False), (o, "alt", 6.)):
        anterior = getattr(obj, campo, None)
        setattr(obj, campo, valor)
        p.actualizar_vehiculos_calle(.05)
        _libres(g, o)
        setattr(obj, campo, anterior)
    p.actualizar_vehiculos_calle(.05)
    assert g.remolque is o
    p.quitar_vehiculo(g)
    p.actualizar_vehiculos_calle(.05)
    _libres(g, o)


def test_salir_y_cambiar_de_localidad_sueltan_el_coche(robot):
    p, g, o = _pareja(robot)
    p.actualizar_vehiculos_calle(.05)
    assert o.remolcado_por is g
    p.salir_vehiculo()
    _libres(g, o)
    p.t += 90.
    p._subir(o, False)
    p.actualizar_vehiculos_calle(.05)
    assert o.remolcado_por is g
    p.vc_cambio_mapa()
    _libres(g, o)


def test_explosion_sin_invencibilidad_no_dana_el_coche_ni_al_jugador(robot):
    p, g, o = _pareja(robot)
    _poner(p, "choque_explosivo")
    antes = p.j.salud, o.salud
    p.actualizar_vehiculos_calle(.05)
    assert g.muerto and antes == (p.j.salud, o.salud)
    assert not o.muerto and p.j.veh is o
    _libres(g, o)


def test_aparcado_libera_la_plaza_y_se_detiene_antes_de_un_obstaculo(robot):
    p, g, o = _pareja(robot, False)
    o.plaza = "plaza_grua"
    p.plazas_activas[o.plaza] = o
    p.actualizar_vehiculos_calle(.05)
    assert g.remolque is o and o.plaza is None
    assert "plaza_grua" in p.plazas_usadas and "plaza_grua" not in p.plazas_activas
    inicio = o.x, o.y
    g.y += 5.
    p.crear_vehiculo("sedan", o.x, o.y + 5., 0)
    p.actualizar_vehiculos_calle(.05)
    _libres(g, o)
    assert (o.x, o.y) == inicio
    assert not o.ocupado and o.ia == "aparcado" and not p.es_mio(o)
