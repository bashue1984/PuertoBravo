"""La llegada y el golpe letal mueven un único vehículo entre cuerpos reales."""
import copy

import pytest

from juego import causas_combate, vehiculos_inventario as VI
from juego.entidades import Persona
from pruebas.test_182_trucos import _partida


def _llegada(p, modelo="sedan"):
    conductor, pasajero = (Persona("enemigo", *p.pos(), "Matón") for _ in range(2))
    for q in (conductor, pasajero):
        q.hostil, q.estado, q.arma = True, "ataca", "pistola"
    v = p.llegar_en_vehiculo(modelo, [conductor, pasajero])
    assert v is not None
    v.salud -= 7
    v.vel, v.t_llegada = 0, p.t - 1
    return v, conductor, pasajero


def _guardar(p, modelo="sedan"):
    v, conductor, pasajero = _llegada(p, modelo)
    p.actualizar_vehiculos(.05)
    assert v.muerto and v not in p.vehiculos and v.canal is None
    assert conductor in p.personas and pasajero in p.personas
    assert not getattr(pasajero, "ciclo_vida", {}).get("vehiculos_inventario")
    assert _coches(conductor)[modelo]["salud"] == v.salud
    return conductor


def _coches(q):
    return q.ciclo_vida["vehiculos_inventario"]


def test_baja_jugador_entrega_unica_y_dinero_por_repetido(robot):
    p = _partida(robot, trucos=False, vida_realista=False)
    uno, dos = _guardar(p), _guardar(p)
    primero, segundo = copy.deepcopy(_coches(uno)["sedan"]), _coches(dos)["sedan"]
    p.danar_persona(uno, 9999)
    assert VI.registros(p) == {"sedan": primero}
    assert uno.muerto and not _coches(uno)
    dinero = p.j.dinero
    causas_combate.baja(p, uno, True)
    assert p.j.dinero == dinero
    p.danar_persona(dos, 9999)
    assert dos.muerto and not _coches(dos) and p.j.dinero == dinero + VI.valor(p, segundo)
    assert VI.registros(p) == {"sedan": primero}


def test_cadena_real_de_bajas_y_duplicado_del_npc(robot):
    p = _partida(robot, trucos=False)
    uno, dos, tres = _guardar(p), _guardar(p), _guardar(p, "utilitario")
    dos.dinero = 81
    propio, importe = _coches(dos)["sedan"], VI.valor(p, _coches(uno)["sedan"])
    p.herir_por_otro(uno, 9999, dos)
    assert uno.muerto and not _coches(uno)
    assert _coches(dos)["sedan"] is propio
    assert dos.dinero == dos.tr_bolsillo["dinero"] == 81 + importe
    assert not VI.registros(p)
    antes = dos.dinero
    causas_combate.baja(p, uno, False, dos)
    assert dos.dinero == antes
    p.herir_por_otro(tres, 9999, dos)
    assert set(_coches(dos)) == {"utilitario", "sedan"}
    assert not _coches(tres)
    flota = copy.deepcopy(_coches(dos))
    p.danar_persona(dos, 9999)
    assert dos.muerto and not _coches(dos) and VI.registros(p) == flota


def test_guarda_y_carga_del_conductor_y_su_cuerpo(robot):
    p = _partida(robot, trucos=False, vida_realista=False)
    q = _guardar(p)
    ident, coches = q.ciclo_vida["id"], copy.deepcopy(_coches(q))
    robot.app.empezar_partida(copy.deepcopy(p.a_dict()))
    p = robot.p
    [restaurado] = [e for e in p.personas if getattr(e, "ciclo_vida", {}).get("id") == ident]
    assert _coches(restaurado) == coches
    p.danar_persona(restaurado, 9999)
    assert restaurado.muerto and not _coches(restaurado)
    assert VI.registros(p) == coches
    VI._sacar(p, VI.registros(p)["sedan"])
    assert p.j.veh is not None and p.j.veh.salud == coches["sedan"]["salud"]
    assert p.j.veh.nombre == p.modelos["sedan"]["nombre"] and not p.j.veh.hostil


def test_orden_de_ataque_entrega_al_tirador(robot):
    p = _partida(robot)
    q = _guardar(p)
    aliado = Persona("aliado", *p.pos())
    p.personas.append(aliado)
    p._cm_autor_npc = aliado
    try:
        p.danar_persona(q, 9999)
    finally:
        p._cm_autor_npc = None
    assert q.muerto and set(_coches(aliado)) == {"sedan"} and not VI.registros(p)


@pytest.mark.parametrize("caso", ["neutral", "socio", "pareja", "sin_autor", "otro_mapa", "remoto", "ausente", "mismo_cuerpo"])
def test_sin_botin_por_una_persona_ajena_o_no_hostil(robot, caso):
    p = _partida(robot)
    q = _guardar(p)
    otro = Persona("civil", *p.pos(), q.nombre)
    p.personas.append(otro)
    if caso == "neutral":
        q.hostil = False
    elif caso == "socio":
        q.tipo = "aliado"
    elif caso == "pareja":
        q._vida_social_id = p.j.pareja = "contacto_de_prueba"
    elif caso == "mismo_cuerpo":
        otro.ciclo_vida = copy.deepcopy(q.ciclo_vida)
    elif caso == "otro_mapa":
        otro.mapa = "otro_mapa"
    elif caso == "remoto":
        otro.id_red = 0
    elif caso == "ausente":
        p.personas.remove(otro)
    q.muerto = True
    causas_combate.baja(p, q, caso in ("neutral", "socio"), None if caso in ("neutral", "socio", "sin_autor") else otro)
    assert set(_coches(q)) == {"sedan"}
    assert not VI.registros(p) and not hasattr(otro, "dinero")


@pytest.mark.parametrize("caso", ["forzado", "ocupante_muerto", "propio", "red", "incendio"])
def test_no_guarda_un_coche_ajeno_o_que_no_llega(robot, caso):
    p = _partida(robot)
    v, conductor, pasajero = _llegada(p)
    if caso == "propio":
        v.mio = True
    elif caso == "ocupante_muerto":
        conductor.muerto = True
    elif caso == "red":
        v.sv_id = 0
    elif caso == "incendio":
        v.ardiendo = 3
    if caso == "forzado":
        p.bajar_enemigos(v)
    else:
        p.actualizar_vehiculos(.05)
    assert not v.muerto and v in p.vehiculos
    assert not any(getattr(q, "ciclo_vida", {}).get("vehiculos_inventario") for q in (conductor, pasajero))


@pytest.mark.parametrize("responsable", [False, True])
def test_explosion_del_vehiculo_no_crea_otra_unidad(robot, responsable):
    p = _partida(robot)
    guardado = _guardar(p)
    v, conductor, pasajero = _llegada(p, "utilitario")
    v.pasajeros.append(guardado)
    p.personas.remove(guardado)
    p.danar_vehiculo(v, 9999, responsable=responsable)
    assert v.ardiendo > 0
    p.actualizar_vehiculos(v.ardiendo + .05)
    assert conductor.muerto and pasajero.muerto and guardado.muerto
    if responsable:
        assert set(VI.registros(p)) == {"sedan"} and not _coches(guardado)
    else:
        assert not VI.registros(p) and set(_coches(guardado)) == {"sedan"}
