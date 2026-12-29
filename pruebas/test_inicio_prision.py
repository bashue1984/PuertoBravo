"""La partida carcelaria empieza con un plan real y conserva la condena completa."""
import copy
import pygame
import pytest

from juego import ciclo_vida as C, credito_estudios, infancia_diario, menus_infancia as MI
from juego import menus_juego, prision_prologo as PP, universidad, notas_infancia
from juego.vida import HAB_NOMBRE
from pruebas.test_infancia_integracion import elegir


def nueva_prision(robot):
    app = robot.app
    app.cfg["vida_realista"] = False
    app.cfg["brotes_ficticios"] = app.cfg["brotes_delictivos"] = False
    app.cfg["velocidad_edad"] = 1.
    app.empezar_partida(None, infancia="prision")
    p = app.partida
    assert isinstance(app.pila[-1], MI.MenuInfancia) and p.j.infancia.datos.get("inicio_prision")
    return p


def test_nueva_partida_prision_en_menu_y_trucos_desde_cero(robot):
    app = robot.app
    menus_juego.principal(app)
    m = elegir(app, "Nueva partida en prisión")
    assert any(o.texto == "Nueva partida desde el nacimiento" for o in m.opciones)
    app.pila[-1].opciones[0].accion()
    if not isinstance(app.pila[-1], MI.MenuInfancia):
        elegir(app, "En masculino")
    p = app.partida
    assert p.j.infancia.datos["inicio_prision"] and C.edad(p) == 0
    p.cfg["permitir_trucos"] = False
    robot.tecla(pygame.K_m)
    elegir(app, "Permitir trucos y sus preferencias")
    m = app.pila[-1]
    m.i = next(i for i, o in enumerate(m.opciones) if getattr(o, "clave", None) == "permitir_trucos")
    robot.tecla(pygame.K_RIGHT)
    assert p.cfg["permitir_trucos"] and C.edad(p) == 0
    robot.tecla(pygame.K_ESCAPE)
    robot.tecla(pygame.K_ESCAPE)
    elegir(app, "Comer y beber con tu familia")
    assert int(C.edad(p)) == 0


def test_plan_desde_cero_elige_todo_independiente_y_guarda(robot):
    p = nueva_prision(robot)
    p.cfg["vida_universidad"] = False
    elegir(p.app, "Actividades automáticas de la infancia")
    m = p.app.pila[-1]
    assert len({o.texto for o in m.opciones}) == len(m.opciones)
    assert all(o.ayuda for o in m.opciones)
    elegir(p.app, "Seleccionar todas las actividades")
    d = p.j.infancia.datos
    ids = set(d["plan_escolar"]["acciones"])
    assert {f["id"] for f in p.datos["infancia_actividades"]} <= ids
    assert all("grado:" + c["id"] in ids for c in universidad.CARRERAS)
    assert all("curso:" + h in ids for h in HAB_NOMBRE)
    assert {"vales", "invitar_amigo", "visitar_amigo"} <= ids
    elegir(p.app, "Cambiar vales por dinero de bolsillo")
    assert set(d["plan_escolar"]["acciones"]) == ids - {"vales"}
    robot.tecla(pygame.K_ESCAPE)
    p.app.empezar_partida(copy.deepcopy(p.a_dict()))
    p = robot.p
    assert C.edad(p) == 0 and set(p.j.infancia.datos["plan_escolar"]["acciones"]) == ids - {"vales"}
    elegir(p.app, "Actividades automáticas de la infancia")
    elegir(p.app, "Desmarcar todas las actividades")
    assert p.j.infancia.datos["plan_escolar"]["acciones"] == ["alimentacion"]


def verificar_prision(p):
    assert p.j.infancia.datos["fase"] == "prision" and C.edad(p) == 18
    assert p.jus_preso() and p.jus_salida_dia() - p.dia == 3 * C.ANIO
    assert isinstance(p.app.pila[-1], PP.Escena)


@pytest.mark.slow
def test_plan_integral_sin_dinero_con_una_pulsacion(robot):
    p = nueva_prision(robot)
    p.j.dinero = 0
    p.cfg["velocidad_edad"], p.cfg["vida_universidad"] = 3650., False
    s = p.sis.infancia
    elegir(p.app, "Actividades automáticas de la infancia")
    elegir(p.app, "Seleccionar todas las actividades")
    robot.tecla(pygame.K_ESCAPE)
    dia = p.dia
    elegir(p.app, "Terminar turno")
    assert s.avanzando
    assert s._completar_avance(False)
    verificar_prision(p)
    assert p.dia == dia + 18 * C.ANIO and p.cfg["velocidad_edad"] == 3650.
    assert not p.cfg["vida_universidad"]
    d = s.datos
    assert d["dias_cuidados"] == 18 * C.ANIO and d["faltas"] == 0
    hechos = d["actividades_anuales"]
    esperados = {a["id"] for a in p.datos["infancia_actividades"] if not a.get("cuidado") and a["id"] != "faltar_clase"}
    assert esperados <= set(hechos), esperados - set(hechos)
    assert d["tareas"] == 12 and d["asistencias"] >= 3000
    assert d["vales"] == 0 and d["vales_canjeados"] > 0
    assert d["visitas_plan"]["invitar_amigo"] == d["visitas_plan"]["visitar_amigo"] == 18
    assert notas_infancia.pendiente(s) is None
    assert all(p.nivel(h) >= 10 for h in HAB_NOMBRE)
    assert set(p.uni()["graduados"]) >= {c["id"] for c in universidad.CARRERAS}
    assert credito_estudios.saldo(p) > 0 and p.hon()["fiado"] > 0
    entradas = infancia_diario.entradas(d, C.cuerpo(p)["id"])
    assert sum(f["actividad"] == "laser_tag" for f in entradas) == 10
    assert sum(f["actividad"] == "recreativos" for f in entradas) == 12
    p.app.empezar_partida(copy.deepcopy(p.a_dict()))
    verificar_prision(robot.p)
