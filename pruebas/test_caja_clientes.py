"""Cobros en la caja real: cuerpo, reloj, cancelación y una sola transacción."""
import copy
import json
import math

import pytest

from juego import ciclo_vida as C, necesidades_npc as N
from pruebas.test_interiores_fisicos import preparar, abrir
from pruebas.test_necesidades_npc import _persona
from pruebas.test_182_trucos import _poner


def cliente(robot):
    p, l = preparar(robot)
    p.cfg["vida_realista"] = True
    p.cfg["permitir_trucos"] = False
    q = _persona(p, lugar=l, dinero=100)
    q.estado, q.arma, q.hostil, q.activo = "quieto", None, False, False
    N._preparar(p, q)
    q.hambre = 90
    oferta = next(o for o in N._ofertas(p, l, "hambre") if o.get("producto"))
    retorno = {"xy": [l.x, l.y], "bloque": q.bloque, "u": q.u, "estado": "quieto"}
    q.necesidades_npc = {"fase": "camino", "mapa": l.mapa, "lugar": l.id, "necesidad": "hambre",
                        "oferta": oferta, "ruta": [], "retorno": copy.deepcopy(retorno)}
    s = abrir(robot, p, l)
    robot.frames(2, dt=.05)
    caja = p.sis.interiores_fisicos.caja
    assert caja.esperando(q) and q in s.gente
    assert q.dinero == q.tr_bolsillo["dinero"] == 100 and not q.necesidades_npc.get("pagado")
    return p, l, s, q, caja, retorno


def llegar(robot, s, q, caja):
    for _ in range(700):
        robot.frames(1, dt=.05)
        if not caja.esperando(q):
            return
    pytest.fail("La cola no alcanzó una transacción o salida.")


def test_sin_trucos_cuerpo_real_camino_hasta_caja_y_cobra_una_vez(robot):
    p, l, s, q, caja, _ = cliente(robot)
    ident = C.cuerpo(p, q)["id"]
    p.j.hambre = p.j.sed = 60
    fuente = copy.deepcopy((p.j.dinero, p.j.encima))
    assert not caja.cobrar(s)  # La puerta no es el mostrador.
    llegar(robot, s, q, caja)
    assert q.necesidades_npc["fase"] == "cuidado"
    assert math.dist(s.posiciones[q], (s.plano.mostrador["x"], s.plano.mostrador["y"])) <= 2.1
    coste = q.necesidades_npc["pagado"]
    assert q.dinero == q.tr_bolsillo["dinero"] == 100 - coste and coste > 0
    assert q.necesidades_compras == 1 and C.cuerpo(p, q)["id"] == ident
    despues = copy.deepcopy((q.dinero, q.tr_bolsillo, q.necesidades_npc))
    assert not caja.cobrar(s)
    assert (q.dinero, q.tr_bolsillo, q.necesidades_npc) == despues
    assert (p.j.dinero, p.j.encima) == fuente
    assert p.j.hambre >= 60 and p.j.sed >= 60


def test_reloj_mundo_parado_no_mueve_cola_ni_cobra_al_npc(robot):
    p, _, s, q, caja, _ = cliente(robot)
    p.cfg["permitir_trucos"] = True
    _poner(p, "velocidad_mundo")
    p.tru()["velocidad"] = 0
    antes = copy.deepcopy((s.posiciones[q], q.dinero, q.tr_bolsillo, p.reloj, q.hambre))
    robot.frames(25, dt=.05)
    assert (s.posiciones[q], q.dinero, q.tr_bolsillo, p.reloj, q.hambre) == antes
    assert caja.esperando(q) and getattr(q, "necesidades_compras", 0) == 0
    p.tru()["velocidad"] = 100
    llegar(robot, s, q, caja)
    assert q.necesidades_npc["fase"] == "cuidado" and q.necesidades_compras == 1


@pytest.mark.parametrize("accion", ["guardar", "cerrar"])
def test_cancelar_cola_conserva_dinero_y_retorno_sin_pago_ni_efecto(robot, accion):
    p, l, s, q, caja, retorno = cliente(robot)
    antes = copy.deepcopy((q.dinero, q.tr_bolsillo, q.hambre, q.sed))
    if accion == "guardar":
        d = json.loads(json.dumps(p.a_dict()))
        filas = d["necesidades_npc"]["mapas"][l.mapa]
        fila = next(f for f in filas if f["cuerpo"]["ciclo_vida"]["id"] == C.cuerpo(p, q)["id"])
        assert fila["cuerpo"]["necesidades_npc"]["retorno"] == retorno
        assert not fila["cuerpo"]["necesidades_npc"].get("pagado")
    else:
        p.app.cerrar(s)
    assert not caja.pendientes and q.necesidades_npc["fase"] == "volver"
    assert q.necesidades_npc["retorno"] == retorno and q.necesidades_lugar is None
    assert (q.dinero, q.tr_bolsillo, q.hambre, q.sed) == antes


@pytest.mark.parametrize("interrupcion", ["hostil", "cajero_muerto", "cierre", "sin_dinero"])
def test_interrupcion_de_caja_no_cobra_ni_fabrica_una_comida(robot, interrupcion):
    p, l, s, q, caja, retorno = cliente(robot)
    if interrupcion in ("cajero_muerto", "cierre"):
        for _ in range(200):
            robot.frames(1, dt=.05)
            if math.dist(s.posiciones[q], s.plano.entrada) > 4:
                break
        else:
            pytest.fail("El cliente no se alejó de la puerta antes de la interrupción.")
        assert caja.esperando(q) and not q.necesidades_npc.get("pagado")
    if interrupcion == "hostil":
        q.hostil, q.activo, q.estado = True, True, "ataca"
    elif interrupcion == "cajero_muerto":
        s._dependiente_fisico.muerto, s._dependiente_fisico.salud = True, 0
    elif interrupcion == "cierre":
        p.cfg["horarios"], p.reloj = "todo", 3 * 60
        assert not N._abierto(p, l)
    else:
        q.dinero = q.tr_bolsillo["dinero"] = 0
    dinero, hambre = q.dinero, q.hambre
    if interrupcion == "sin_dinero":
        llegar(robot, s, q, caja)
    else:
        robot.frames(1, dt=.05)
    assert not caja.esperando(q) and q.dinero == q.tr_bolsillo["dinero"] == dinero
    assert getattr(q, "necesidades_compras", 0) == 0 and not q.necesidades_npc.get("pagado")
    assert q.hambre >= hambre
    if interrupcion == "hostil":
        assert q in s.gente and q.necesidades_lugar == l.id and q.hostil
    else:
        assert q.necesidades_npc["fase"] == "salir" and q.necesidades_npc["retorno"] == retorno
        for _ in range(500):
            robot.frames(1, dt=.05)
            if q.necesidades_npc.get("fase") == "volver":
                break
        else:
            pytest.fail("El cliente no salió por la puerta después de cancelar el servicio.")
        assert math.dist(s.posiciones[q], s.plano.entrada) <= .6
        assert q.necesidades_lugar is None and q.necesidades_npc["retorno"] == retorno
        assert q.dinero == q.tr_bolsillo["dinero"] == dinero and getattr(q, "necesidades_compras", 0) == 0


def test_veto_personal_del_jugador_no_veta_la_compra_de_un_cliente(robot):
    p, l, s, q, caja, _ = cliente(robot)
    p.j.locales_vetados[l.id] = {"hasta": p.dia + 1}
    assert N._abierto(p, l) and not p.sis.interiores_fisicos.abierto(l)
    llegar(robot, s, q, caja)
    assert q.necesidades_npc["fase"] == "cuidado" and q.necesidades_compras == 1
