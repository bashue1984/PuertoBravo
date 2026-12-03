"""1.8.4, revisión de las misiones tras el foro: los sitios que quedan lejos de la calle (una escombrera, una cala, una
catedral en mitad de su plaza). Un coche no sale de la calzada: el piloto daba medias vueltas sin fin a treinta o cuarenta
metros, la entrega de rc1 no se podía hacer, la carrera de nca1 no empezaba y en varios «ir» había que bajarse sin aviso.
Ahora, en vehículo, el destino es la calzada de enfrente, y desde ella se cumple el paso."""
import math

import pytest


def _jugar_paso(robot, ident, n, previo=None, segundos=None):
    p = robot.nueva_partida()
    m = next(m for m in p.datos["misiones"] if m["id"] == ident)
    paso = {k: v for k, v in m["pasos"][n].items() if not k.startswith("si_")}
    pasos = ([{k: v for k, v in m["pasos"][previo].items() if not k.startswith("si_")}] if previo is not None else []) + [paso]
    salida = p.lugares[m["lugar"]]
    if salida.mapa != p.mundo.id:
        p.cambiar_mapa(salida.mapa, salida.x, salida.y)
    p.cfg["piloto_gps"] = True
    x, y, _ = p.mundo.plaza_junto_a(salida)
    if previo is None:
        v = p.crear_vehiculo("sedan", x, y, 0, "aparcado")
        p._subir(v, False, callar=True)
    else:
        p.teletransportar(x, y)
    p.iniciar_mision(dict(m, pasos=pasos + [{"tipo": "ir", "texto": "Vuelve.", "lugar": m["lugar"]}], requiere=[]))
    fin = len(pasos)
    for _ in range(int((segundos or paso.get("limite") or 300) * 30)):
        robot.frames(1)
        if robot.app.pila[-1] is not p:
            robot.saltar_dialogos()
        ms = p.mision
        if ms is None or ms["paso"] >= fin:
            break
        if pasos[ms["paso"]]["tipo"] == "robar" and ms.get("veh") is not None and p.j.veh is not ms["veh"]:
            p.teletransportar(ms["veh"].x, ms["veh"].y)
            ms["veh"].cerrado = False
            p._subir(ms["veh"], True, callar=True)
    return p, fin


@pytest.mark.parametrize("ident,n", [("s07", 1), ("och3", 2), ("oc16", 3), ("iv03", 1), ("vo01", 3)])
def test_ir_en_coche_a_un_sitio_lejos_de_la_calle(robot, ident, n):
    p, fin = _jugar_paso(robot, ident, n, segundos=200)
    assert p.mision is not None and p.mision["paso"] == fin, robot.dicho()[-500:]
    assert p.j.veh is not None                                   # sin bajarse del coche


def test_la_entrega_en_la_escombrera_se_puede_hacer(robot):
    p, fin = _jugar_paso(robot, "rc1", 2, previo=1)
    assert p.mision is not None and p.mision["paso"] == fin, robot.dicho()[-500:]


def test_la_carrera_de_la_cala_empieza(robot):
    p, fin = _jugar_paso(robot, "nca1", 1, segundos=120)
    ca = (p.mision or {}).get("carrera") or {}
    assert p.mision is not None and (p.mision["paso"] == fin or ca.get("fase") in ("cuenta", "corre")), robot.dicho()[-500:]


def test_el_piloto_se_para_en_la_calzada_frente_al_sitio(robot):
    """Sin misión: con el GPS a un sitio lejos de la calle, el piloto se detiene enfrente y no da vueltas."""
    p = robot.nueva_partida()
    l = p.lugares["plaza_mayor"]                                 # la Fuente de los Delfines, a cuarenta metros de la calle
    cx, cy, _ = p.mundo.plaza_junto_a(l)
    assert math.hypot(cx - l.x, cy - l.y) > 15
    p.cfg["piloto_gps"] = True
    x, y, _ = p.mundo.plaza_junto_a(p.lugares["ayuntamiento"])
    v = p.crear_vehiculo("sedan", x, y, 0, "aparcado")
    p._subir(v, False, callar=True)
    p.gps_a_lugar(l)
    for _ in range(30 * 90):
        robot.frames(1)
        if robot.app.pila[-1] is not p:
            robot.saltar_dialogos()
        if getattr(p, "_piloto_parado", False):
            break
    assert getattr(p, "_piloto_parado", False), robot.dicho()[-400:]
    assert math.hypot(v.x - cx, v.y - cy) < 16
    assert "has llegado a" in robot.dicho().lower()


def test_un_sitio_junto_a_la_calle_no_cambia(robot):
    p = robot.nueva_partida()
    l = p.lugares["ayuntamiento"]
    x, y, _ = p.mundo.plaza_junto_a(l)
    v = p.crear_vehiculo("sedan", x + 40, y, 0, "aparcado")
    p._subir(v, False, callar=True)
    p.gps_a_lugar(l)
    assert p.destino_en_calzada(p.gps) == tuple(p.gps["dest"])
    p.salir_vehiculo(forzado=True)
    assert p.destino_en_calzada(p.gps) == tuple(p.gps["dest"])  # a pie, siempre el sitio
