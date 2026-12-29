"""El plan del prólogo cursa las materias elegidas sin regalar títulos ni adelantar el reloj."""
import math

import pytest

from juego import credito_estudios as CE, infancia_estudios as estudios, universidad as U
from juego.vida import HAB_NOMBRE
from pruebas.test_plan_infancia import clase


def _preparar(robot, edad):
    p = clase(robot, edad)
    s = p.sis.infancia
    s.datos["inicio_prision"] = True
    p.cfg["vida_universidad"] = False
    p.cfg["ritmo_experiencia"] = "normal"
    for k in ("mod_enemigos", "mod_policia", "mod_dinero"):
        p.cfg[k] = False
    p.j.ciudadania, p.j.dinero, p.j.banco = 0, 0, 90
    p.j.hab.update({h: 0 for h in HAB_NOMBRE})
    return p, s


def _dias(s, avance, acciones, n):
    p = s.p
    for _ in range(n):
        dia = p.dia
        assert not estudios.sesion_prision(s, avance, acciones)
        assert p.dia == dia and not avance.get("pausado")
        assert s._avanzar_reloj(1440 - p.reloj, cuidado=True, avance=avance)
        assert p.dia == dia + 1


@pytest.mark.parametrize("edad,prision", [(0, True), (8.99, True), (10, False), (18, True)])
def test_no_se_cobra_ni_se_cursa_fuera_de_la_etapa_programada(robot, edad, prision):
    p, s = _preparar(robot, edad)
    s.datos["inicio_prision"] = prision
    acciones = ["grado:grado_derecho", "curso:conduccion"]
    avance = {"restante": 1440}
    estudios.sesion_prision(s, avance, acciones)
    assert not p.uni_actual() and not CE.saldo(p) and p.reloj == 0
    assert not p.j.hab["conduccion"] and avance["restante"] == 1440


def test_faltan_minutos_y_al_dia_siguiente_solo_hay_una_sesion_de_cada_tipo(robot):
    p, s = _preparar(robot, 9)
    c = U.carrera("grado_derecho")
    acciones = ["grado:" + c["id"], "curso:conduccion"]
    p.reloj = 1440 - U.AJ("clase_horas") * 60
    avance = {"restante": 2000}
    estudios.sesion_prision(s, avance, acciones)
    assert p.dia == 1 and not CE.saldo(p) and avance["restante"] == 2000
    s._avanzar_reloj(1440 - p.reloj, cuidado=True, avance=avance)
    for _ in range(2):
        estudios.sesion_prision(s, avance, acciones)
    assert p.dia == 2 and p.reloj == U.AJ("clase_horas") * 60 + 240
    assert p.uni_actual() is c and p.uni_prog(c["id"])["clases"] == 1
    assert p.j.hab["conduccion"] == 320 and p.j.curso_dia == 2
    assert CE.saldo(p) == c["precio"] + p.precio("curso", 250)
    assert not p.cfg["vida_universidad"] and c["prestigio"] > p.j.ciudadania


@pytest.mark.parametrize("accion", ["grado:grado_enfermeria", "curso:pesca"])
def test_se_estudia_solo_lo_elegido_sin_depender_de_otras_actividades(robot, accion):
    p, s = _preparar(robot, 10)
    p.cfg["ritmo_experiencia"] = "lento"
    avance = {"restante": 36 * 1440}
    _dias(s, avance, [accion], 35)
    if accion.startswith("grado:"):
        assert p.uni()["graduados"] == ["grado_enfermeria"] and not any(p.j.hab[h] for h in HAB_NOMBRE)
    else:
        assert p.nivel("pesca") == 10 and not p.uni()["graduados"] and not p.uni_actual()
        assert not any(p.j.hab[h] for h in HAB_NOMBRE if h != "pesca")
    assert CE.saldo(p) > 0 and avance["restante"] == 1440


def test_todos_los_grados_y_escuelas_con_apuntes_y_deuda_exacta(robot):
    p, s = _preparar(robot, 9)
    p.j.dinero = 73
    acciones = ["grado:" + c["id"] for c in U.CARRERAS] + ["curso:" + h for h in HAB_NOMBRE]
    clases = sum(c["clases"] * len(c["asignaturas"]) for c in U.CARRERAS)
    examenes = sum(len(c["asignaturas"]) for c in U.CARRERAS)
    dias = clases + examenes + len(U.CARRERAS) + 5
    avance = {"restante": dias * 1440}
    _dias(s, avance, acciones, dias)
    assert not avance["restante"] and s.edad < 10 and not p.uni_actual()
    assert set(p.uni()["graduados"]) == {c["id"] for c in U.CARRERAS}
    assert p.j.stats["grados"] == len(U.CARRERAS) and p.j.stats["clases_universidad"] == clases
    assert p.j.stats["examenes_aprobados"] == examenes
    for c in U.CARRERAS:
        pr = p.uni_prog(c["id"])
        assert len(pr["notas"]) == len(c["asignaturas"]) and pr["apuntes_infancia"]
        assert p.j.titulos[c["id"]]["universidad"]
    assert all(p.nivel(h) == 10 for h in HAB_NOMBRE)
    deuda = sum(c["precio"] * len(c["asignaturas"]) for c in U.CARRERAS)
    deuda += math.ceil(6000 / 320) * len(HAB_NOMBRE) * p.precio("curso", 250)
    assert not p.j.dinero and p.j.banco == 90 and CE.saldo(p) == deuda - 73
    assert not p.cfg["vida_universidad"]
