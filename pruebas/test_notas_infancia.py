"""Notas en clase: corrección real, persistencia y límites del mismo cuerpo."""
import copy
import json
import random

import pygame
import pytest

from juego import ciclo_vida as C, infancia_autonomia as A, infancia_diario as D
from juego import infancia_familia as F, i18n, menus_infancia as MI, menus_infancia_diario as MD
from juego import notas_infancia as N, retos_deberes as R, prision_prologo as PP
from juego.menus import Menu, Opcion
from pruebas.test_infancia_asistencia_autonomia import preparar, actividad, demostrar
from pruebas.test_infancia_integracion import elegir


def nota(p, monkeypatch):
    actividad(p, "nota_clase", monkeypatch)


def reto(p):
    menu = p.app.pila[-1]
    elegir(p.app, "Retomar los deberes para corregir el incidente")
    assert p.app.pila[-1] is not menu
    return p.app.pila[-1]


def responder(p, correcta):
    q = N.pendiente(p.sis.infancia)["pregunta"]
    total = q["a"] + q["b"]
    valor = total if correcta else next(n for n in q["valores"] if n != total)
    m = p.app.pila[-1]
    m.i = next(i for i, o in enumerate(m.opciones) if o.texto == str(valor))
    m.tecla(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN, mod=0, unicode=""))


def evidencia(p):
    return copy.deepcopy((p.j.hab, p.j.dinero, p.j.infancia.datos["vales"],
                          D.entradas(p.j.infancia.datos, C.cuerpo(p)["id"]),
                          p.dia, p.reloj))


def test_primera_nota_con_hechos_ejemplares_solo_recuerda_sin_castigo(robot, monkeypatch):
    p = preparar(robot)
    demostrar(p, monkeypatch)
    assert A.ejemplar(p)
    antes = A.expediente(p), p.j.infancia.datos["avisos"]
    nota(p, monkeypatch)
    s = p.sis.infancia
    assert N.pendiente(s) is None
    assert N.datos(s)["veces"] == 1
    assert N.datos(s)["incidentes"][0]["estado"] == "recordatorio"
    assert A.expediente(p) == antes[0] and s.datos["avisos"] == antes[1]
    assert "sin_salidas_dia" not in s.datos and A.demostrada(p)
    assert any("no des mal ejemplo" in t for t in p.app.voz.registro)
    assert s.realizar("parque")["ok"]


@pytest.mark.parametrize("edad", [12, 15, 16, 17])
def test_nota_sin_expediente_positivo_crea_tarea_pero_no_prohibe_actividades(robot, monkeypatch, edad):
    p = preparar(robot, edad)
    assert not A.ejemplar(p)
    nota(p, monkeypatch)
    s = p.sis.infancia
    assert N.pendiente(s) is not None and s.datos["avisos"] == 1
    assert "sin_salidas_dia" not in s.datos
    assert s.realizar("manos")["ok"] and s.realizar("parque")["ok"]
    assert A.demostrada(p) is (edad >= 16)


def test_repetir_deja_un_incidente_real_y_los_errores_ensenan_sin_falsear_notas(robot, monkeypatch):
    p = preparar(robot)
    demostrar(p, monkeypatch)
    nota(p, monkeypatch)
    nota(p, monkeypatch)
    s, original = p.sis.infancia, p.app.pila[-1]
    incidente = N.pendiente(s)
    assert incidente and s.datos["avisos"] == 1 and N.datos(s)["veces"] == 2
    antes = evidencia(p)
    m = reto(p)
    for _ in range(3):
        pregunta = copy.deepcopy(incidente["pregunta"])
        vieja = next(o.accion for o in m.opciones if o.texto == str(pregunta["a"] + pregunta["b"]))
        generacion = incidente["generacion"]
        responder(p, False)
        assert p.app.pila[-1] is not m and p.app.pila[-1] is not original
        assert incidente["estado"] == "pendiente" and incidente["generacion"] == generacion + 1
        assert incidente["explicacion"] == pregunta
        assert (incidente["pregunta"]["a"], incidente["pregunta"]["b"]) != (pregunta["a"], pregunta["b"])
        explicacion = R.explicar(pregunta)
        assert f'{pregunta["a"] + pregunta["b"]}' in explicacion
        assert "añade" in explicacion and any(explicacion in t for t in p.app.voz.registro)
        estado = copy.deepcopy(incidente)
        vieja()
        assert incidente == estado and evidencia(p) == antes
        m = p.app.pila[-1]
    p.app.voz.registro.clear()
    m.tecla(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_F1, mod=0, unicode=""))
    assert any("método" in t and "Escape" in t for t in p.app.voz.registro)
    responder(p, True)
    assert p.app.pila[-1] is original and N.pendiente(s) is None
    assert incidente["estado"] == "resuelto" and incidente["intentos"] == 4
    assert evidencia(p) == antes and A.demostrada(p)
    assert not any(o.texto.startswith("Retomar los deberes") for o in original.opciones)


def test_nueva_nota_no_duplica_la_tarea_pendiente_y_un_recibo_no_se_repite(robot, monkeypatch):
    p = preparar(robot)
    nota(p, monkeypatch)
    s = p.sis.infancia
    incidente = N.pendiente(s)
    nota(p, monkeypatch)
    assert N.pendiente(s) is incidente and incidente["notas"] == 2
    assert len(N.datos(s)["incidentes"]) == 1 and N.datos(s)["veces"] == 2
    plan = {"id": incidente["notas_recibos"][0], "persona": C.cuerpo(p)["id"], "estado": "pendiente"}
    antes = copy.deepcopy(N.datos(s))
    N.confirmar(s, plan)
    assert N.datos(s) == antes


def test_escape_guardado_y_terminar_turno_conservan_pregunta_y_consecuencia(robot, monkeypatch):
    p = preparar(robot)
    p.dia, p.reloj = 365, 60
    C.estado(p)["dia"] = 365
    nota(p, monkeypatch)
    m = reto(p)
    incidente = copy.deepcopy(N.pendiente(p.sis.infancia))
    antigua = m.opciones[0].accion
    m.tecla(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE, mod=0, unicode=""))
    assert N.pendiente(p.sis.infancia) == incidente
    elegir(p.app, "Terminar turno")
    assert p.sis.infancia.avanzando
    for _ in range(3):
        p.app.pila[-1].actualizar(.05)
        if not p.sis.infancia.avanzando:
            break
    assert p.dia == 366 and not p.sis.infancia.avanzando
    assert N.pendiente(p.sis.infancia) == incidente
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    p = robot.p
    assert N.pendiente(p.sis.infancia) == incidente
    antes = copy.deepcopy(p.j.infancia.datos)
    antigua()
    assert p.j.infancia.datos == antes
    reto(p)
    assert N.pendiente(p.sis.infancia)["pregunta"] == incidente["pregunta"]
    responder(p, True)
    assert N.pendiente(p.sis.infancia) is None and A.demostrada(p)


@pytest.mark.parametrize("cambio", ["pantalla", "cuerpo", "identidad", "partida", "registro", "muerto"])
def test_respuestas_antiguas_no_resuelven_otro_cuerpo_o_incidente(robot, monkeypatch, cambio):
    p = preparar(robot)
    nota(p, monkeypatch)
    s = p.sis.infancia
    m = reto(p)
    q = N.pendiente(s)["pregunta"]
    accion = next(o.accion for o in m.opciones if o.texto == str(q["a"] + q["b"]))
    antiguo = N.pendiente(s)
    if cambio == "pantalla":
        p.app.abrir(Menu(p.app, "Otra pantalla", [Opcion("Sin cambios")]))
    elif cambio == "cuerpo":
        C.estado(p)["jugador"] = C.nuevo_cuerpo(p, edad=16)
    elif cambio == "identidad":
        C.cuerpo(p)["id"] = "otra-identidad"
    elif cambio == "partida":
        p.app.empezar_partida(None, infancia=True)
    elif cambio == "registro":
        p.j.infancia.datos = copy.deepcopy(p.j.infancia.datos)
    else:
        C.cuerpo(p)["muerto"] = True
    antes = copy.deepcopy(antiguo)
    pila = list(p.app.pila)
    accion()
    assert antiguo == antes and p.app.pila == pila
    assert antiguo["estado"] == "pendiente"


def test_llegar_a_prision_no_borra_tarea_y_se_resuelve_desde_expediente_actual(robot, monkeypatch):
    p = preparar(robot, 17)
    nota(p, monkeypatch)
    ident = C.cuerpo(p)["id"]
    C.cuerpo(p)["edad_dias"] = 18 * C.ANIO
    p.sis.infancia._actualizar_etapa()
    assert PP.ingresar(p.sis.infancia)
    robot.tecla(pygame.K_ESCAPE)
    p.sis.infancia.bloquear()
    escena = p.app.pila[-1]
    assert isinstance(escena, PP.Escena)
    escena.menu_estado(p)
    elegir(p.app, MD.titulo())
    archivo = p.app.pila[-1]
    assert C.cuerpo(p)["id"] == ident and N.pendiente(p.sis.infancia)
    reto(p)
    responder(p, True)
    assert N.pendiente(p.sis.infancia) is None and p.app.pila[-1] is archivo
    assert not any(o.texto.startswith("Retomar los deberes") for o in archivo.opciones)


def test_correccion_no_borra_una_ausencia_ni_su_restriccion_separada(robot, monkeypatch):
    p = preparar(robot, 14)
    assert p.sis.infancia.realizar("faltar_clase")["ok"]
    nota(p, monkeypatch)
    s = p.sis.infancia
    assert s.datos["sin_salidas_dia"] == p.dia and s.datos["faltas"] == 1
    reto(p)
    responder(p, True)
    assert s.datos["sin_salidas_dia"] == p.dia and s.datos["faltas"] == 1
    assert s.realizar("parque")["motivo"] == "sin_salidas"


@pytest.mark.parametrize("ident,frase", [("alimentacion", "Comes y bebes por tu cuenta"),
                                       ("descanso", "Descansas por tu cuenta")])
def test_cuidado_de_joven_sin_tutores_no_inventa_ayuda_familiar(robot, monkeypatch, ident, frase):
    p = preparar(robot)
    for r in F._registros(p.sis.infancia):
        r["cuerpo"]["muerto"] = True
    F.actualizar(p.sis.infancia)
    inicio = len(p.app.voz.registro)
    actividad(p, ident, monkeypatch)
    assert any(frase in t for t in p.app.voz.registro[inicio:])
    if ident == "alimentacion":
        assert p.j.hambre == p.j.sed == 0
    else:
        assert p.j.sueno == 0


def test_mismo_generador_nativo_y_preguntas_guardadas_validas():
    for semilla in range(20):
        q = R.crear(random.Random(semilla))
        assert R.valido(q)
        assert MI.pregunta("deberes", random.Random(semilla)) == R.presentar(q)
        nueva = R.crear(random.Random(semilla), anterior=q)
        assert R.valido(nueva) and (nueva["a"], nueva["b"]) != (q["a"], q["b"])
    assert not R.valido({"a": True, "b": 2, "valores": [2, 3, 4]})


def test_error_guardado_se_explica_en_ingles_al_reanudar(robot, monkeypatch):
    p = preparar(robot)
    nota(p, monkeypatch)
    m = reto(p)
    responder(p, False)
    p.app.cerrar(p.app.pila[-1])
    guardado = json.loads(json.dumps(p.a_dict()))
    anterior = i18n.actual()
    try:
        monkeypatch.delenv("PUERTOBRAVO_IDIOMA", raising=False)
        assert i18n.cargar("en") == "en"
        p.app.empezar_partida(guardado)
        p = robot.p
        elegir(p.app, "Resume the corrective homework")
        assert p.app.pila[-1].titulo.startswith("Corrective homework.")
        assert any("Start at" in t and "The correct answer is" in t for t in p.app.voz.registro)
        p.app.pila[-1].tecla(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_F1, mod=0, unicode=""))
        assert any("Escape" in t and "method" in t for t in p.app.voz.registro)
        responder(p, True)
        assert N.pendiente(p.sis.infancia) is None
    finally:
        i18n.cargar(anterior)


@pytest.mark.parametrize("cambio", ["cuerpo", "registro", "incidente"])
def test_opcion_retomar_antigua_no_abre_otra_tarea_desde_expediente(robot, monkeypatch, cambio):
    p = preparar(robot)
    nota(p, monkeypatch)
    elegir(p.app, "Teléfono (M)")
    elegir(p.app, MD.titulo())
    menu = p.app.pila[-1]
    accion = next(o.accion for o in menu.opciones if o.texto.startswith("Retomar los deberes"))
    s = p.sis.infancia
    if cambio == "cuerpo":
        C.estado(p)["jugador"] = C.nuevo_cuerpo(p, edad=16)
        assert s.realizar("nota_clase")["ok"]
    elif cambio == "registro":
        p.j.infancia.datos = copy.deepcopy(p.j.infancia.datos)
    else:
        primero = N.pendiente(s)
        primero["estado"] = "resuelto"
        assert s.realizar("nota_clase")["ok"]
        assert N.pendiente(s) is not primero
    antes = copy.deepcopy(N.pendiente(s))
    assert antes is not None
    accion()
    assert p.app.pila[-1] is menu and N.pendiente(s) == antes
