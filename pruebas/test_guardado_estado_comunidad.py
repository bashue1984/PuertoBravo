"""Round trips preserve the actual position and lazily owned vehicle/rail state."""
import copy

import pytest

from juego import menus_partidas as MP, movilidad_personal as MOV
from juego import realismo_vehiculos as RV, transporte


@pytest.mark.parametrize("en_vehiculo", [False, True])
def test_posicion_guardada_sigue_al_actor_sin_mover_al_caminante(robot, en_vehiculo):
    p = robot.nueva_partida()
    if en_vehiculo:
        v = p.crear_vehiculo("sedan", p.j.x + 3, p.j.y, 0, None)
        p._subir(v, False, callar=True)
    caminante = (p.j.x, p.j.y)
    guardado = MOV.guardar(p)
    assert (guardado["x"], guardado["y"]) == p.pos()
    assert (p.j.x, p.j.y) == caminante
    completo = p.a_dict()
    assert (completo["movilidad_personal"]["x"], completo["movilidad_personal"]["y"]) == (
        completo["jugador"]["x"], completo["jugador"]["y"])


@pytest.mark.parametrize("con_desgaste", [False, True])
def test_coche_nuevo_o_danado_conserva_todos_los_recursos(robot, con_desgaste):
    p = robot.nueva_partida()
    v = p.crear_vehiculo("sedan", p.j.x + 3, p.j.y, 0, None)
    if con_desgaste:
        v.litros, v.km, v.km_revision, v.rv_asistencia = 0., 58.125, 42.5, 17.
        v.pinchada, v.pinchos, v.revision_debida, v.rv_averiado = True, True, True, True
        v._rv_servicio = "mecanica"
    antes = p.averias_a_dict(v, {})
    otro = p.crear_vehiculo("sedan", p.j.x + 6, p.j.y, 0, None)
    p.averias_de_dict(otro, copy.deepcopy(antes))
    assert p.averias_a_dict(otro, {}) == antes
    if con_desgaste:
        assert (otro.litros, otro.km, otro.km_revision, otro.rv_asistencia) == (0., 58.125, 42.5, 17.)
        assert otro.pinchada and otro.pinchos and otro.revision_debida and otro.rv_averiado


def test_desgaste_ferroviario_espera_al_dueno_y_se_aplica_una_sola_vez(robot):
    p = robot.nueva_partida()
    transporte.preparar(p)
    assert p.tranvias
    for t in p.tranvias:
        n = t["numero"]
        t["realismo"] = {"km": n * 10.25, "revision": n * 2.5, "asistencia": float(n)}
    assert transporte.lanzar_tren(p, 1) is not None
    p.tren["realismo"] = {"km": 71., "revision": 62., "asistencia": 8.}
    esperado = copy.deepcopy(RV._guardar_rieles(p))
    # Exercise normal saved railway wear, not a cheat that repairs it on load.
    p.cfg["averias"] = True
    assert MP.escribir_ranura(p, "1")
    assert MP.cargar(robot.app, "1")
    q = robot.app.partida
    assert q.tranvias == [] and q.tren is None and q._transporte_mapa is None
    assert q.a_dict()["realismo_vehiculos"][q.mundo.id]["rieles"] == esperado
    assert MP.escribir_ranura(q, "1")
    assert MP.leer_ranura("1")["realismo_vehiculos"][q.mundo.id]["rieles"] == esperado
    transporte.preparar(q)
    assert RV._guardar_rieles(q) == esperado and q.tren is None
    q.tranvias[0]["realismo"]["km"] += 1.
    actualizado = q.tranvias[0]["realismo"]["km"]
    RV.restaurar_rieles(q)
    assert q.tranvias[0]["realismo"]["km"] == actualizado
    assert transporte.lanzar_tren(q, 1)["realismo"] == esperado["tren"]
    q.tren["realismo"]["km"] = 72.
    RV.restaurar_rieles(q)
    assert q.tren["realismo"]["km"] == 72.
    assert "realismo" not in transporte.lanzar_tren(q, 1)
