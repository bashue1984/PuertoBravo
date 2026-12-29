"""Recorrido de las acciones automáticas con el reloj, los menús y los expedientes reales."""
import copy

import pygame
import pytest

from juego import ciclo_vida as C, infancia_rutina as R, universidad as U
from pruebas.test_infancia_integracion import elegir, nueva


def clase(robot, edad=6):
    p = nueva(robot)
    p.cfg["horarios"] = "apagado"
    p.cfg["vida_universidad"] = True
    p.dia, p.reloj = 1, 0
    C.cuerpo(p)["edad_dias"] = edad * C.ANIO
    p.sis.infancia._sincronizar()
    p.app.pila[-1].refrescar(False)
    return p


def alternar(p):
    elegir(p.app, "Acciones automáticas de la infancia")
    elegir(p.app, "Acciones automáticas:")
    p.app.cerrar(p.app.pila[-1])


def terminar(p):
    s = p.sis.infancia
    p.app.pila[-1].refrescar(False)
    elegir(p.app, "Terminar turno")
    assert s.avanzando and s._completar_avance(False)
    assert not s.avanzando
    p.app.pila[-1].refrescar(False)


def test_dos_modalidades_y_salto_sin_ausencia(robot):
    p = clase(robot)
    s = p.sis.infancia
    assert not R.activo(s)
    alternar(p)
    elegir(p.app, "Ir al colegio")
    assert R.ritmo(s) == 1 and not R.adelantar(s)
    elegir(p.app, "Estudiar primaria en casa")
    assert R.ritmo(s) == 2 and s.datos["asistencias"] == 1
    elegir(p.app, "Saltar cursos")
    assert R.ritmo(s) == 4 and s.datos["faltas"] == 0
    assert not R.adelantar(s)
    assert s.avanzar(1440 - p.reloj)
    assert R.cursos(s) == 4
    elegir(p.app, "Acciones automáticas de la infancia")
    elegir(p.app, "Estudiar en casa durante primaria")
    assert R.ritmo(s) == 1
    p.app.cerrar(p.app.pila[-1])
    alternar(p)
    assert s.avanzar(1440)
    assert R.cursos(s) == 4 and not R.activo(s)


def test_preescolar_reanuda_en_primaria_y_se_para_para_elegir_el_salto(robot):
    p = clase(robot)
    s = p.sis.infancia
    C.cuerpo(p)["edad_dias"] -= 1
    p.app.pila[-1].refrescar(False)
    alternar(p)
    elegir(p.app, "Ir a preescolar")
    terminar(p)
    assert s.edad == 6 and R.seleccion(s) == ["centro"]
    elegir(p.app, "Acciones automáticas de la infancia")
    elegir(p.app, "Estudiar en casa durante primaria")
    p.app.cerrar(p.app.pila[-1])
    terminar(p)
    assert p.dia == 2 and R.acelerable(s)
    assert {"preescolar", "colegio", "primaria_casa"} <= set(s.datos["actividades_anuales"])
    assert s.datos["faltas"] == 0


def test_tres_anios_escolares_a_centesima_de_velocidad_real(robot):
    p = clase(robot)
    s = p.sis.infancia
    p.app.pila[-1].velocidad(-1)
    p.app.pila[-1].velocidad(-1)
    assert C.velocidad(p) == .01
    alternar(p)
    elegir(p.app, "Ir al colegio")
    elegir(p.app, "Estudiar primaria en casa")
    elegir(p.app, "Saltar cursos")
    terminar(p)
    opciones = {a["id"] for a in s.opciones()}
    assert "instituto" in opciones and not {"colegio", "paintball", "nota_clase"} & opciones
    assert 6 < s.edad < 7 and p.dia == 549
    terminar(p)
    assert R.terminado(s) and p.dia == 1096
    assert s.edad == pytest.approx(6.03)
    assert s.datos["faltas"] == s.datos["tareas"] == 0
    assert s.datos["actividades_anuales"]["secundaria_casa"] == 3
    assert not {"deberes", "instituto", "faltar_clase"} & {a["id"] for a in s.opciones()}
    assert any(o.texto == "Universidad durante la infancia" for o in p.app.pila[-1].opciones)


def test_actividad_anual_individual_pausa_y_recarga_sin_compras_ni_respuestas(robot):
    p = clase(robot, 10)
    s = p.sis.infancia
    C.cuerpo(p)["edad_dias"] = 12 * C.ANIO - 3
    p.dia = 365
    s._sincronizar()
    alternar(p)
    elegir(p.app, "Acciones automáticas de la infancia")
    elegir(p.app, "Ir al Parque")
    elegir(p.app, "Jugar en la zona infantil")
    for nombre in ("láser", "deberes"):
        assert any(nombre in o.texto and o.texto.endswith(": No") for o in p.app.pila[-1].opciones)
    assert set(R.seleccion(s)) == {"parque", "parque_infantil"}
    assert not any(R.elegible(s, a) for a in s.opciones() if a.get("grupo") == "compras_acompanadas")
    p.app.cerrar(p.app.pila[-1])
    dinero = p.j.dinero
    assert s.programar_rutina() and s.cancelar_avance()
    p.app.empezar_partida(copy.deepcopy(p.a_dict()))
    p = p.app.partida
    s = p.sis.infancia
    assert R.activo(s) and s.avanzando and s.datos["avance"]["pausado"]
    assert not s.paso_avance() and p.dia == 365
    elegir(p.app, "Reanudar el avance")
    assert s._completar_avance(False)
    assert s.edad == 12 and p.dia == 368
    assert s.datos["actividades_anuales"] == {"parque": 2, "parque_infantil": 2}
    assert s.datos["vales"] == 0 and p.j.dinero == dinero


def test_plan_se_detiene_al_cumplir_18_y_respeta_dia_de_la_marmota(robot, monkeypatch):
    p = clase(robot, 17)
    s = p.sis.infancia
    C.cuerpo(p)["edad_dias"] = 18 * C.ANIO - 1
    alternar(p)
    original = p.truco
    with monkeypatch.context() as m:
        m.setattr(p, "truco", lambda ident: ident == "dia_marmota" or original(ident))
        assert not s.programar_rutina() and not s.avanzando
    terminar(p)
    assert s.edad == 18 and p.dia == 2 and s.datos["fase"] == "transicion"


def matricula(robot):
    p = clase(robot, 10)
    s = p.sis.infancia
    alternar(p)
    R.estado(s)["dias"] = R.FINAL
    p.j.ciudadania, p.j.dinero, p.j.banco = 50, 50, 0
    p.app.pila[-1].refrescar(False)
    elegir(p.app, "Universidad durante la infancia")
    c = U.CARRERAS[0]
    elegir(p.app, "Matricularte en " + c["nombre"])
    assert p.uni_actual() is c
    return p, c, p.uni_prog(c["id"])


def responder(p, c, acertar):
    elegir(p.app, "Presentarte al examen")
    for _ in range(min(len(c["preguntas"]), U.AJ.entero("preguntas_examen"))):
        m = p.app.pila[-1]
        pregunta = next(q for q in c["preguntas"] if m.titulo.endswith(q["pregunta"]))
        opciones = pregunta["opciones"]
        respuesta = opciones[(pregunta["correcta"] + int(not acertar)) % len(opciones)]
        m.i = next(i for i, o in enumerate(m.opciones) if o.texto == respuesta)
        m.tecla(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN, mod=0, unicode=""))


def test_beca_exige_asistencia_y_renta_y_se_pierde_al_suspender(robot):
    p, c, pr = matricula(robot)
    m = p.app.pila[-1]
    beca = next(o for o in m.opciones if o.texto.startswith("Solicitar beca de estudios"))
    p.j.banco = U.AJ.entero("beca_renta") - p.j.dinero
    beca.accion()
    assert not pr["beca"]
    p.j.banco = 0
    p.sis.infancia.datos["faltas"] = 1
    m.refrescar(False)
    assert not any(o.texto.startswith("Solicitar beca de estudios") for o in m.opciones)
    p.sis.infancia.datos["faltas"] = 0
    m.refrescar(False)
    elegir(p.app, "Solicitar beca de estudios")
    elegir(p.app, "Pagar la matrícula")
    elegir(p.app, "Asistir a clase")
    assert pr["beca"] and pr["clases"] == c["clases"]
    assert p.reloj == c["clases"] * U.AJ("clase_horas") * 60 and p.dia == 1
    elegir(p.app, "Presentarte al examen")
    antigua = p.app.pila[-1].opciones[0].accion
    robot.tecla(pygame.K_ESCAPE)
    antigua()
    assert pr["beca"] and not pr["notas"] and p.app.pila[-1] is m
    responder(p, c, False)
    assert not pr["beca"] and not pr["notas"] and pr["asig"] == 0
    assert not any(o.texto.startswith("Solicitar beca de estudios") for o in m.opciones)
    responder(p, c, True)
    assert p.dia == 1 and pr["asig"] == 1 and len(pr["notas"]) == 1


def test_asistencia_de_cada_asignatura_examen_manual_y_titulo_real(robot):
    p, c, pr = matricula(robot)
    elegir(p.app, "Solicitar beca de estudios")
    for i in range(len(c["asignaturas"])):
        elegir(p.app, "Pagar la matrícula")
        if i == 0:
            elegir(p.app, "Asistir a clase")
        assert pr["clases"] == c["clases"] and pr["asig"] == i
        assert len(pr["notas"]) == i
        responder(p, c, True)
    assert len(pr["notas"]) == len(c["asignaturas"]) and not p.uni()["graduados"]
    anterior = elegir(p.app, "Graduarte en")
    assert p.j.titulos[c["id"]]["universidad"] and p.uni()["graduados"] == [c["id"]]
    assert p.j.dinero == 50 and p.j.stats["grados"] == 1
    assert not any(o.texto.startswith("Graduarte en") for o in anterior.opciones)


def test_una_clase_sin_plan_y_frontera_de_edad_sin_credito_falso(robot):
    p, c, pr = matricula(robot)
    m = p.app.pila[-1]
    p.j.dinero = c["precio"] + 27
    elegir(p.app, "Pagar la matrícula")
    assert p.j.dinero == 27
    R.activar(p.sis.infancia)
    elegir(p.app, "Asistir a clase")
    assert pr["clases"] == 1
    C.cuerpo(p)["edad_dias"] = 18 * C.ANIO - 1
    p.reloj = 1439
    m.refrescar(False)
    elegir(p.app, "Asistir a clase")
    assert p.app.pila[-1] is not m
    assert p.sis.infancia.edad == 18 and pr["clases"] == 1
