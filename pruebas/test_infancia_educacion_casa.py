"""Las clases en casa cuentan como escuela sin dobles premios ni castigo por ausencia."""
import copy
import json
from pathlib import Path

import pytest

from juego import ciclo_vida as C, i18n
from juego.infancia_actividades import Reglas
from test_infancia_integracion import nueva, elegir


def preparar(robot, edad):
    p = nueva(robot)
    C.cuerpo(p)["edad_dias"] = edad * C.ANIO
    p.cfg["horarios"] = "apagado"
    p.reloj = 8 * 60
    p.j.hab["punteria"] = p.j.hab["conduccion"] = 0
    p.app.pila[-1].refrescar(False)
    return p


@pytest.mark.parametrize("edad,centro,casa,habilidad", [
    (8, "colegio", "primaria_casa", "punteria"),
    (14, "instituto", "secundaria_casa", "conduccion"),
])
@pytest.mark.parametrize("primero", ["casa", "centro"])
def test_casa_y_centro_comparten_una_asistencia_sin_quitar_salidas(
        robot, edad, centro, casa, habilidad, primero):
    p = preparar(robot, edad)
    a, b = (casa, centro) if primero == "casa" else (centro, casa)
    ficha = next(x for x in p.datos["infancia_actividades"] if x["id"] == a)
    elegir(p.app, ficha["nombre"])
    assert p.reloj == 14 * 60
    assert p.j.infancia.datos["asistencias"] == 1
    assert p.j.infancia.datos["faltas"] == 0
    assert p.j.hab[habilidad] == 3
    assert p.j.infancia.datos.get("sin_salidas_dia") != p.dia
    antes = copy.deepcopy((p.j.infancia.datos, p.j.hab)), p.reloj
    assert p.sis.infancia.realizar(b)["motivo"] == "asistencia_realizada"
    assert (p.j.infancia.datos, p.j.hab) == antes[0] and p.reloj == antes[1]
    assert p.sis.infancia.realizar("laser_tag")["premios"] == 4


@pytest.mark.parametrize("edad,centro,casa,habilidad", [
    (8, "colegio", "primaria_casa", "punteria"),
    (14, "instituto", "secundaria_casa", "conduccion"),
])
def test_educacion_en_casa_se_guarda_y_permite_volver_al_centro_manana(
        robot, edad, centro, casa, habilidad):
    p = preparar(robot, edad)
    assert p.sis.infancia.realizar(casa)["ok"]
    p.app.empezar_partida(copy.deepcopy(p.a_dict()))
    q = p.app.partida
    assert q.j.infancia.datos["ultima_actividad"] == casa
    assert q.sis.infancia.realizar(centro)["motivo"] == "asistencia_realizada"
    assert q.sis.infancia.programar_rutina() and q.sis.infancia.paso_avance()
    assert q.j.infancia.datos["asistencias"] == 1
    assert q.sis.infancia.realizar(centro)["ok"]
    assert q.j.infancia.datos["asistencias"] == 2 and q.j.hab[habilidad] == 6


@pytest.mark.parametrize("todos", [False, True])
def test_educacion_en_casa_utiliza_el_tutor_vigente_o_el_servicio_familiar(robot, todos):
    p = preparar(robot, 8)
    anterior = p.j.infancia.datos["guardian_id"]
    familia = C.estado(p)["familia"]
    ids = p.j.infancia.datos["familia_ids"] if todos else [anterior]
    for ident in ids:
        familia[ident]["cuerpo"]["muerto"] = True
    assert p.sis.infancia.realizar("primaria_casa")["ok"]
    assert p.j.infancia.datos["guardian_id"] != anterior
    if todos:
        assert p.j.infancia.datos["guardian_id"] == ""
        assert p.j.infancia.datos["guardian"] == "El servicio de cuidados familiares"
    else:
        assert not familia[p.j.infancia.datos["guardian_id"]]["cuerpo"]["muerto"]
    assert p.j.infancia.datos["asistencias"] == 1


def test_estudiar_en_casa_no_evade_dias_lectivos_ni_borra_una_falta(robot):
    p = preparar(robot, 8)
    p.dia = 6
    assert p.sis.infancia.realizar("primaria_casa")["motivo"] == "no_lectivo"
    p.dia = 8
    C.estado(p)["dia"] = 8
    assert p.sis.infancia.realizar("faltar_clase")["ok"]
    assert p.sis.infancia.realizar("primaria_casa")["motivo"] == "asistencia_realizada"
    assert p.j.infancia.datos["faltas"] == 1
    assert p.j.infancia.datos["asistencias"] == 0


@pytest.mark.parametrize("edad,primaria,secundaria", [
    (0, False, False), (5.99, False, False), (6, True, False),
    (11.99, True, False), (12, False, True), (17.99, False, True), (18, False, False),
])
def test_el_plan_de_casa_respeta_la_etapa(edad, primaria, secundaria):
    datos = json.loads((Path(__file__).resolve().parents[1] / "data/datos/infancia.json").read_text(encoding="utf-8"))
    opciones = {a["id"] for a in Reglas(datos).opciones(edad)}
    assert ("primaria_casa" in opciones) is primaria
    assert ("secundaria_casa" in opciones) is secundaria


def test_educacion_en_casa_y_ausencia_se_distinguen_en_ingles(robot, monkeypatch):
    p = preparar(robot, 8)
    datos = copy.deepcopy(p.a_dict())
    anterior = i18n.actual()
    try:
        monkeypatch.delenv("PUERTOBRAVO_IDIOMA", raising=False)
        assert i18n.cargar("en") == "en"
        p.app.empezar_partida(datos)
        opciones = p.app.pila[-1].opciones
        assert "Study primary lessons at home with your guardian" in [o.texto for o in opciones]
        assert "Miss lessons without studying at home" in [o.texto for o in opciones]
        casa = next(o for o in opciones if o.texto.startswith("Study primary lessons"))
        assert "Home-schooling counts as attendance, not an absence." in casa.ayuda
    finally:
        i18n.cargar(anterior)
