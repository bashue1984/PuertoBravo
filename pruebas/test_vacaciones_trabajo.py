"""Las vacaciones pagadas del empleo fijo (vacaciones.py): se ganan con cada periodo y con la antigüedad, hasta un tope; se piden al
jefe, que en temporada alta puede negarse; cubren turnos y se cobra la nómina; trabajar sin descansar cansa; y se pueden apagar."""
import json

import pytest

from ayudas import elegir, partida, texto
from juego import menus_honrado, ocio
from juego.vacaciones import AJ


def _contrato(robot, empleo="comercio", **opciones):
    p = partida(robot, dinero=1000, vida_honrada=True, **opciones)
    assert p.hon_firmar(next(c for c in p.hon_empleos() if c["id"] == empleo))
    p.j.contrato["caracter"] = "normal"
    v = p.sis.vacaciones
    v.azar.seed(3)
    return p, v


def _estacion(p, cual, distinta=False):
    """Adelanta el calendario hasta un día de esa estación (o de otra)."""
    while (ocio.estacion(p, p.dia + 1)[0] == cual) is distinta or (ocio.estacion(p, p.dia + 3)[0] == cual) is distinta:
        p.dia += 1


def _opciones(robot):
    return [texto(o) for o in robot.app.pila[-1].opciones]


def test_cada_periodo_da_dias_mas_con_antiguedad_y_con_tope(robot):
    p, v = _contrato(robot)
    ct = p.j.contrato
    assert v.saldo() == 0
    ct.update(turnos=5, calidad=[80] * 5)
    assert v.evaluar(ct, 3) == (1.0, 80) and v.saldo() == AJ("dias_periodo")
    assert v._por_periodo(AJ.entero("antiguedad_cada") * 2) > v._por_periodo(0)
    ct["periodos"] = 50
    for _ in range(60):
        v.st.seguidos = 0
        v.evaluar(ct, 3)
    assert v.saldo() == AJ("saldo_tope")
    v.st.saldo = 0
    ct.update(turnos=1, calidad=[80])                            # quien no cumple no gana días
    v.evaluar(ct, 3)
    assert v.saldo() == 0


def test_de_vacaciones_no_se_cubren_turnos_y_se_cobra_la_nomina(robot):
    p, v = _contrato(robot)
    ct = p.j.contrato
    dias = ct["fin"] - p.dia
    v.contrato()
    v.conceder(p.dia, dias)
    banco, avisos = p.j.banco + p.j.dinero, ct["avisos"]
    assert v.faltan(ct, 3) <= 0
    p.dia = ct["fin"]
    p._hon_dia_contrato()
    assert p.j.banco + p.j.dinero > banco and ct["avisos"] == avisos and ct["periodos"] == 1


def test_sin_vacaciones_el_mismo_periodo_sin_ir_es_un_aviso(robot):
    p, v = _contrato(robot, vacaciones_trabajo="no")
    ct = p.j.contrato
    assert v.contrato() is None and v.faltan(ct, 3) == 3
    p.dia = ct["fin"]
    p._hon_dia_contrato()
    assert ct["avisos"] >= 1
    menus_honrado.menu_contrato(p)
    assert not any("acaciones" in t for t in _opciones(robot))


def test_si_trabajas_estando_de_vacaciones_el_dia_vuelve(robot):
    p, v = _contrato(robot)
    ct = p.j.contrato
    v.contrato()
    v.st.saldo = 3
    v.conceder(p.dia, 2)
    ct["turnos"] += 1
    p.dia += 1
    v._cerrar(ct)
    assert v.saldo() == 2 and v.st.periodo == 0
    p.dia += 1
    v._cerrar(ct)
    assert v.saldo() == 2 and v.st.periodo == 1 and not v.st.plan


@pytest.mark.parametrize("modo, alta, prob", [("normal", True, None), ("normal", False, 0), ("generosas", True, 0), ("estrictas", True, 100)])
def test_el_jefe_se_niega_en_temporada_alta_segun_la_opcion(robot, modo, alta, prob):
    p, v = _contrato(robot, "hosteleria", vacaciones_trabajo=modo)
    _estacion(p, "verano", distinta=not alta)
    v.contrato()
    assert v.en_alta(p.dia + 1, 3) is alta
    n = v.prob_no(p.dia + 1, 3)[0]
    assert n == prob if prob is not None else 0 < n < 100
    if prob is None:
        p.j.contrato["meritos"] = 3
        assert v.prob_no(p.dia + 1, 3)[0] < n and v.prob_no(p.dia + 1, 1)[0] < n


def test_dice_que_no_ofrece_otra_fecha_y_se_insiste_una_vez(robot, monkeypatch):
    p, v = _contrato(robot, "hosteleria", vacaciones_trabajo="estrictas")
    _estacion(p, "verano")
    v.contrato()
    v.st.saldo = 5
    bien, t = v.pedir(p.dia + 1, 3)
    assert not bien and "{" not in t and v.st.negado["otra"] is not None and not v.en_alta(v.st.negado["otra"], 3)
    monkeypatch.setattr(v.azar, "random", lambda: 0.999)
    assert not v.insistir()[0] and not v.insistir()[0] and v.saldo() == 5
    assert not v.pedir(p.dia + 1, 1)[0]                          # hoy ya ha contestado
    assert v.pedir(v.st.negado["otra"], 3, seguro=True)[0] and v.saldo() == 2
    assert v.anular() == 3 and v.saldo() == 5


def test_se_piden_desde_tu_trabajo_y_salen_en_la_agenda(robot):
    p, v = _contrato(robot, vacaciones_trabajo="generosas")
    v.contrato()
    v.st.saldo = 8
    menus_honrado.menu_contrato(p)
    elegir(robot, "Vacaciones")
    elegir(robot, "Pedir una semana")
    elegir(robot, "Mañana")
    assert v.st.plan == {"ini": p.dia + 1, "fin": p.dia + 7} and v.saldo() == 1
    assert any("vacaciones" in e["texto"] for e in p.agenda_entradas())
    assert v.cubre(p.dia, 3) == 2


def test_trabajar_sin_descansar_baja_la_calidad_y_descansar_lo_arregla(robot):
    p, v = _contrato(robot)
    ct = p.j.contrato
    ct.update(turnos=3, calidad=[80] * 3)
    notas = [v.evaluar(ct, 3)[1] for _ in range(AJ.entero("cansancio_periodos") + 2)]
    assert notas[0] == 80 and notas[-1] < notas[-3] <= 80
    v.descansar()
    assert v.evaluar(ct, 3)[1] == 80


def test_al_irte_te_pagan_los_dias_que_quedan(robot):
    p, v = _contrato(robot)
    v.contrato()
    v.st.saldo = 4
    banco = p.j.banco + p.j.dinero
    v.dejar_contrato(p.j.contrato)
    assert p.j.banco + p.j.dinero > banco and not p.j.contrato and v.st.saldo == 0


def test_se_guarda_y_una_partida_de_antes_empieza_con_los_dias_de_su_antiguedad(robot):
    p, v = _contrato(robot)
    p.j.contrato["periodos"] = 6
    v.contrato()
    assert v.saldo() == 6
    d = json.loads(json.dumps(p.a_dict()))
    for k in [k for k in d["jugador"] if k.startswith("vac_")]:
        del d["jugador"][k]
    robot.app.empezar_partida(d)
    assert robot.p.sis.vacaciones.saldo() == 6


def test_en_un_servidor_se_dice_que_no_hay(robot, monkeypatch):
    p, v = _contrato(robot)
    monkeypatch.setattr(type(p), "en_servidor", property(lambda s: True))
    assert v.contrato() is None and "servidor" in v.motivo() and "servidor" in texto(v.opciones_contrato(lambda: None)[0])
