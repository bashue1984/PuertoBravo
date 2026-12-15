"""El núcleo conserva los planes reales y busca huecos de calendario sin multas."""
import copy

import pytest

from juego import encuentros as E, nucleo_agenda as A, nucleo_estado as NE
from pruebas.test_nucleo_leal import partida
from pruebas.test_182_trucos import _poner


def preparar(robot, miembro=True):
    p = partida(robot)
    p.dia, p.reloj = 3, 12 * 60
    pers = next(x for x in p.dato_adulto("personas") if p.lug(x.get("lugar")) is not None)
    pid = pers["id"]
    r = p.relacion(pid)
    r["afinidad"] = 100
    if miembro:
        assert p.sis.nucleo.agregar_social(pid)
    act = next(a for a in E.planes(p) if not E.estadio.es_plan(a) and not E.espectaculos.es_plan(a))
    lugar = E.sitio_para(p, act, p.lug(pers["lugar"]))
    plan = {"con": pid, "nombre": pers["nombre"], "lugar": lugar.id, "act": act["id"],
            "min": E.ahora(p) - 60, "estado": "pendiente", "avisado": True}
    return p, pers, r, plan


def test_invitacion_vencida_sigue_pendiente_y_se_puede_aceptar(robot):
    p, pers, r, plan = preparar(robot)
    r["invitacion"] = plan
    antes = r["afinidad"]
    assert E.invitacion_valida(p, r) is plan
    assert plan["min"] > E.ahora(p) and "planton" not in r
    E.responder_invitacion(p, pers, True)
    assert "invitacion" not in r
    assert len([q for q in p.j.quedadas if q["con"] == pers["id"]]) == 1
    assert r["afinidad"] >= antes


def test_plan_perdido_no_desaparece_ni_reduce_afinidad(robot, monkeypatch):
    p, pers, r, plan = preparar(robot)
    p.j.quedadas.append(plan)
    monkeypatch.setattr(p, "lugar_cercano", lambda *a: None)
    antes = copy.deepcopy(r)
    E.actualizar(p, 2)
    assert p.j.quedadas == [plan] and plan["min"] > E.ahora(p)
    assert r == antes
    fecha = plan["min"]
    for _ in range(3):
        E.actualizar(p, 2)
    assert p.j.quedadas == [plan] and plan["min"] == fecha and r == antes


def test_contacto_normal_conserva_caducidad_nativa(robot):
    p, pers, r, plan = preparar(robot, miembro=False)
    r["invitacion"] = plan
    assert E.invitacion_valida(p, r) is None and "invitacion" not in r


def test_hueco_respeta_trabajo_npc_local_y_agenda_personal(robot, monkeypatch):
    p, pers, r, plan = preparar(robot)
    p.cfg["horarios"] = "gente"
    monkeypatch.setattr(E, "horario_persona", lambda *a: (10, 18, -1))
    monkeypatch.setattr(E, "horario_propio", lambda *a: (17, 23, []))
    p.j.agenda.append({"min": p.dia * 1440 + 18 * 60, "repite": "diaria"})
    elegido = A.siguiente(p, pers["id"], plan)
    assert elegido is not None and elegido % 1440 >= 19 * 60
    assert not E._trabaja(p, pers, elegido)
    assert A._abierto(p, p.lug(plan["lugar"]), elegido)


def test_turno_activo_espera_hasta_otro_dia_y_no_desaparece_si_no_hay_huecos(robot, monkeypatch):
    p, pers, r, plan = preparar(robot)
    p.trabajo = {"tipo": "prueba_turno"}
    assert A.reprogramar(p, pers["id"], plan)
    assert plan["min"] // 1440 > p.dia
    p.cfg["horarios"] = "gente"
    monkeypatch.setattr(E, "horario_persona", lambda *a: (0, 24, -1))
    assert A.reprogramar(p, pers["id"], plan)
    assert plan["nucleo_pendiente"]
    r["invitacion"] = plan
    plan["min"] = E.ahora(p) - 1
    assert E.invitacion_valida(p, r) is None
    assert r["invitacion"] is plan and "planton" not in r


def test_marmota_usa_la_proxima_vuelta_del_mismo_dia(robot, monkeypatch):
    p, pers, r, plan = preparar(robot)
    _poner(p, "dia_marmota")
    p.reloj = 23 * 60 + 50
    monkeypatch.setattr(E, "horario_propio", lambda *a: (8, 10, []))
    assert A.reprogramar(p, pers["id"], plan)
    assert plan["min"] // 1440 > p.dia
    p.j.quedadas.append(plan)
    monkeypatch.setattr(p, "lugar_cercano", lambda *a: None)
    # El calendario sigue fijo, pero la hora de mañana vuelve a ser alcanzable.
    dia = p.dia
    p.reloj = 5
    E.actualizar(p, 2)
    assert p.dia == dia and plan["min"] // 1440 == dia
    assert 8 * 60 <= plan["min"] % 1440 < 10 * 60
    assert p.j.quedadas == [plan] and "planton" not in r
    fecha = plan["min"]
    E.actualizar(p, 2)
    assert len(p.j.quedadas) == 1 and plan["min"] == fecha


def test_mundo_detenido_no_vence_plan_ni_cambia_consentimiento(robot, monkeypatch):
    p, pers, r, plan = preparar(robot)
    _poner(p, "velocidad_mundo")
    p.tru()["velocidad"] = 0
    plan["min"] = E.ahora(p) + 10
    p.j.quedadas.append(plan)
    monkeypatch.setattr(p, "lugar_cercano", lambda *a: None)
    antes = copy.deepcopy(plan), copy.deepcopy(r), p.dia, p.reloj
    for _ in range(5):
        p._tiempo(p._paso_lento(10))
        E.actualizar(p, 2)
    assert plan["min"] == antes[0]["min"] and r == antes[1]
    assert (p.dia, p.reloj) == antes[2:] and len(p.j.quedadas) == 1


def test_fecha_futura_aceptada_no_se_adelanta_y_mismo_contacto_no_solapa(robot, monkeypatch):
    p, pers, r, plan = preparar(robot)
    monkeypatch.setattr(E, "horario_propio", lambda *a: None)
    fecha = (p.dia + 1) * 1440 + 19 * 60
    E.quedar(p, pers["id"], pers["nombre"], p.lug(plan["lugar"]), fecha, plan["act"])
    assert len(p.j.quedadas) == 1 and p.j.quedadas[0]["min"] == fecha
    otro = dict(plan, min=fecha)
    assert not A.hueco(p, pers["id"], otro, fecha)
    assert p.j.quedadas[0]["min"] == fecha
