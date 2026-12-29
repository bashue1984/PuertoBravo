"""Las academias enseñan aunque el alumno tenga un grado. Financiación exclusiva de la infancia."""
import copy

import pygame
import pytest

from juego import ciclo_vida as C, credito_estudios as CE, infancia_estudios, infancia_rutina as R
from juego import justicia as J, menus_honrado, menus_vida, prision_prologo as PP, universidad as U
from pruebas.test_182_trucos import _partida
from pruebas.test_infancia_integracion import elegir
from pruebas.test_plan_infancia import alternar, clase, matricula, terminar


def test_el_grado_abre_empleos_pero_no_bloquea_clases_ni_certificados(robot):
    p = _partida(robot, trucos=False, vida_universidad=True)
    j = p.j
    j.hab["conduccion"] = 0
    j.ciudadania, j.dinero = 50, 3000
    p.uni_graduar(U.carrera("grado_ingenieria"), tiempo_contado=True)
    assert "transporte" in p.hon_titulos() and "transporte" not in j.titulos
    t = p.hon_titulo("transporte")
    assert not p.hon_titulo_motivo(t)
    assert p.uni_matricular(U.carrera("grado_turismo"))
    l = p.lug("autoescuela")
    p.teletransportar(l.x, l.y)
    menus_vida.academia(p, l)
    elegir(p.app, "Curso de conducción")
    assert j.hab["conduccion"] > 0 and p.uni_actual()["id"] == "grado_turismo"
    elegir(p.app, "Estudios con título")
    elegir(p.app, t["nombre"])
    assert j.titulos["transporte"]["s"] == 1
    j.titulos["transporte"]["ok"] = p.dia
    assert p.hon_titulo_motivo(t) == "Ya tienes ese título."
    assert not CE.saldo(p)


def test_todos_los_grados_con_deuda_exacta_y_ahorro_al_recargar(robot):
    p = clase(robot, 10)
    s = p.sis.infancia
    p.j.ciudadania, p.j.dinero, p.j.banco = 50, 73, 0
    alternar(p)
    R.estado(s)["dias"] = R.FINAL
    elegir(p.app, "Acciones automáticas de la infancia")
    elegir(p.app, "Todas las carreras pendientes: No")
    assert all("grado:" + c["id"] in R.seleccion(s) for c in U.CARRERAS)
    robot.tecla(pygame.K_ESCAPE)
    terminar(p)
    # El primer título desbloquea las escuelas. El resto sigue programado.
    assert len(p.uni()["graduados"]) == 1
    assert set(R.nuevas(s)) == {"curso:" + h for h in ("conduccion", "punteria", "resistencia", "pesca")}
    assert all("grado:" + c["id"] in R.seleccion(s) for c in U.CARRERAS)
    terminar(p)
    deudas = sum(c["precio"] * len(c["asignaturas"]) for c in U.CARRERAS) - 73
    assert set(p.uni()["graduados"]) == {c["id"] for c in U.CARRERAS}
    assert p.j.stats["grados"] == len(U.CARRERAS) and not p.uni_actual()
    assert p.j.dinero == 0 and CE.saldo(p) == deudas > 0
    p.app.empezar_partida(copy.deepcopy(p.a_dict()))
    q = robot.p
    assert CE.saldo(q) == deudas and not q.j.dinero
    q.dar_dinero(125)
    assert CE.saldo(q) == deudas - 125 and not q.j.dinero
    q.hon_ingresar(deudas)
    assert not CE.saldo(q) and q.j.banco == 125


def test_escuelas_tras_graduarse_incluso_con_la_universidad_desactivada(robot):
    p, c, _ = matricula(robot)
    p.uni_graduar(c, tiempo_contado=True)
    p.j.hab["conduccion"] = p.j.hab["pesca"] = 0
    p.cfg["vida_universidad"] = False
    robot.tecla(pygame.K_ESCAPE)
    elegir(p.app, "Escuelas de habilidades")
    elegir(p.app, "Curso de conducción")
    saldo = CE.saldo(p)
    assert p.j.hab["conduccion"] > 0 and saldo == p.precio("curso", 250) - 50
    elegir(p.app, "Curso de pesca")
    assert CE.saldo(p) == saldo and p.j.hab["pesca"] == 0
    robot.tecla(pygame.K_ESCAPE)
    elegir(p.app, "Acciones automáticas de la infancia")
    elegir(p.app, "Escuela de pesca: No")
    robot.tecla(pygame.K_ESCAPE)
    terminar(p)
    assert p.nivel("pesca") == 10 and CE.saldo(p) > saldo


@pytest.mark.parametrize("accion,cuenta", [("dar_dinero", "dinero"), ("dar_banco", "banco")])
def test_matricula_una_vez_y_pago_con_trucos_sin_tocar_los_ahorros(robot, accion, cuenta):
    p, c, pr = matricula(robot)
    p.cfg["permitir_trucos"] = True
    p.j.banco = 100
    antigua = next(o.accion for o in p.app.pila[-1].opciones if o.texto.startswith("Pagar la matrícula"))
    elegir(p.app, "Pagar la matrícula")
    antigua()
    assert CE.saldo(p) == c["precio"] - 50 and not p.j.dinero and p.j.banco == 100
    assert pr["pagada"] == 0
    antes = getattr(p.j, cuenta)
    p.truco_hacer(accion)
    assert not CE.saldo(p) and getattr(p.j, cuenta) > antes


def test_puedes_hacer_otro_grado_y_conduccion_el_mismo_dia(robot):
    p, c, _ = matricula(robot)
    p.uni_graduar(c, tiempo_contado=True)
    s = p.sis.infancia
    otro = next(g for g in U.CARRERAS if g is not c)
    p.j.hab["conduccion"] = 0
    p.j.dinero = 0
    avance = {"restante": 1440}
    acciones = ["grado:" + otro["id"], "curso:conduccion"]
    assert not infancia_estudios.sesion(s, avance, acciones)
    assert p.uni_actual() is otro and p.uni_prog(otro["id"])["clases"] == 1
    assert p.j.hab["conduccion"] > 0 and p.j.curso_dia == 1
    assert CE.saldo(p) == otro["precio"] + p.precio("curso", 250)


def test_la_deuda_pasa_por_prision_y_se_puede_abonar_desde_estudios(robot):
    p, c, _ = matricula(robot)
    elegir(p.app, "Pagar la matrícula")
    deuda = CE.saldo(p)
    assert deuda == c["precio"] - 50
    C.cuerpo(p)["edad_dias"] = 18 * C.ANIO
    p.sis.infancia._actualizar_etapa()
    assert PP.ingresar(p.sis.infancia)
    p.dia = p.jus_salida_dia()
    p.reloj = J.AJ("salida_hora") * 60 - 1
    C.estado(p)["dia"] = p.dia
    p.jus_preso()["peculio"] = 0
    PP.datos(p)["prision_rapida"] = True
    assert PP.paso_rapido(p)
    robot.tecla(pygame.K_ESCAPE)
    p.sis.infancia.bloquear()
    assert p.sis.infancia.datos["fase"] == "adulta" and CE.saldo(p) == deuda
    p.intro_pendiente = False
    p.app.pila[:] = [p]
    p.j.dinero = 40
    assert not p.curso("conduccion") and CE.saldo(p) == deuda
    menus_honrado.menu_estudios(p, None)
    elegir(p.app, "Deuda por estudios")
    assert CE.saldo(p) == deuda - 40 and not p.j.dinero
    p.dar_dinero(deuda)
    assert not CE.saldo(p) and p.j.dinero == 40
