"""El juicio y la cárcel (1.8.1): con la opción apagada la detención es la de siempre; encendida, una detención grave va al
juez de guardia (abogado y fianza) con una causa hecha de lo que de verdad pasó, el juicio por partes (testigos comprados o
asustados, culpable o inocente, la sentencia), la rebeldía si no vas, la vida en Monteferro (patio, comedor, taller,
visitas, peleas, redención, días que pasan deprisa), la fuga, la salida con los contactos y las entrevistas de trabajo, el
servidor, las partidas antiguas, los datos con el editor y los sonidos."""
import os
import random

import pygame
import pytest

from juego import catalogo_sonidos, justicia as J, menus_justicia as MJ, menus_juego, mundo as M, rutas, sintesis
from juego.entidades import Jugador
from juego.menus import Dialogo, Menu
from ayudas.menus import cambiar_opcion

NUEVOS = ("carcel_ambiente", "cancela_prision", "mazo_juez", "sala_juicio", "timbre_carcel", "patio_carcel", "comedor_carcel", "taller_carcel",
          "locutorio", "alarma_fuga", "tunel_fuga")


def _partida(robot, justicia=True, **opciones):
    p = robot.nueva_partida()
    for k, v in dict(dict(sucesos=False, patrullas_calle=False, ambulancias=False, charla_peatones="nada", justicia_carcel=justicia), **opciones).items():
        p.cfg[k] = v
    p.t_evento = 1e9
    for v in [v for v in p.vehiculos if v is not p.j.veh]:
        p.quitar_vehiculo(v)
    p.personas = []
    p.t_poblar = 1e9
    return p


def _elegir(robot, empieza):
    m = robot.app.pila[-1]
    assert isinstance(m, Menu), m
    m.i = next(k for k, o in enumerate(m.opciones) if o.texto.startswith(empieza))
    robot.tecla(pygame.K_RETURN)


def _textos(robot):
    return [o.texto for o in robot.app.pila[-1].opciones]


def _hasta_elegir(robot, tope=120):
    """Deja pasar la escena (Intro salta la espera) hasta que pide elegir algo o se acaba; los diálogos, con Intro."""
    for _ in range(tope):
        cima = robot.app.pila[-1]
        if isinstance(cima, Dialogo):
            robot.tecla(pygame.K_RETURN)
            robot.frames(1)
            continue
        if not isinstance(cima, MJ.Escena):
            return cima
        robot.tecla(pygame.K_RETURN)
        robot.frames(1)
    return robot.app.pila[-1]


def _acabar_escenas(robot, tope=30):
    """Escape en cada momento de elegir hasta que no queda ninguna escena: lo de no hacer nada."""
    for _ in range(tope):
        cima = _hasta_elegir(robot)
        if isinstance(cima, Menu) and any(isinstance(s, MJ.Escena) for s in robot.app.pila):
            robot.tecla(pygame.K_ESCAPE)
            continue
        return cima
    return robot.app.pila[-1]


def _detener(robot, p, nivel=3, delitos=(("atropellar a un peatón", 3.0),), armas=("pistola",)):
    p.j.dinero = 3000
    p.j.banco = 0
    for a in armas:
        p.j.armas[a] = 30
    for texto, puntos in delitos:
        p.jus_apuntar(texto, puntos)
    p.j.estrellas = nivel
    p.j.puntos_busqueda = 20.0
    p.detener(sin_trato=True)
    return _hasta_elegir(robot)


def _a_preventiva(robot, p, **kw):
    cima = _detener(robot, p, **kw)
    # el abogado: Escape es el de oficio
    while isinstance(cima, Menu) and cima.titulo.startswith("¿Quién te va a defender"):
        robot.tecla(pygame.K_ESCAPE)
        cima = _hasta_elegir(robot)
    assert isinstance(cima, Menu) and cima.titulo.startswith("Fianza:"), cima
    _elegir(robot, "No pagar")
    return _hasta_elegir(robot)


def _condenar(robot, p, dias=5):
    """Directamente dentro, con una condena de tantos días (lo que deja el juicio)."""
    p.jus_ingresar(dias)
    _hasta_elegir(robot)
    robot.frames(2)
    return robot.app.pila[-1]


# ====================================================================== la opción apagada y el servidor
def test_apagado_la_detencion_es_la_de_siempre(robot):
    p = _partida(robot, justicia=False)
    p.j.dinero = 1000
    p.j.armas["pistola"] = 30
    p.j.estrellas = 4
    p.detener(sin_trato=True)
    cima = robot.app.pila[-1]
    assert isinstance(cima, Dialogo)
    assert "calabozo" in cima.lineas[0][1] or "Te esposan" in cima.lineas[0][1]
    assert "pistola" not in p.j.armas and p.j.dinero < 1000
    assert p.jus_causa() is None and p.jus_preso() is None
    assert not p.j.justicia.get("causa")


def test_en_un_servidor_no_hay_juicio(robot):
    p = _partida(robot)
    p.en_servidor = True
    assert not J.activo(p) and not p.jus_aplica(5)
    assert "servidor" in p.jus_estado_txt()
    p.en_servidor = False


def test_baja_busqueda_sigue_como_antes(robot):
    p = _partida(robot)
    p.j.estrellas = 2
    p.j.dinero = 1000
    p.detener(sin_trato=True)
    cima = robot.app.pila[-1]
    assert isinstance(cima, Dialogo) and "Tras una noche en el calabozo" in cima.lineas[0][1]
    assert p.jus_causa() is None


# ====================================================================== la causa, el abogado y la fianza
def test_la_causa_sale_de_lo_que_paso(robot):
    p = _partida(robot)
    cima = _detener(robot, p, nivel=4, delitos=(("atropellar a un peatón", 3.0), ("robar un coche", 2.0)))
    c = p.jus_causa()
    assert c and c["situacion"] == "guardia" and c["nivel"] == 4
    textos = " ".join(x["t"] for x in c["cargos"])
    assert "nivel 4" in textos and "atropellar a un peatón" in textos and "robar un coche" in textos and "Pistola" in textos
    assert c["testigos"] and all(t["estado"] == "firme" for t in c["testigos"])
    assert any("armas que te requisaron" in x for x in c["pruebas"])
    assert p.j.dinero == 3000, "con juicio no hay multa en comisaría"
    assert "pistola" not in p.j.armas
    assert "Juzgado de guardia" in robot.dicho() or isinstance(cima, Menu)


def test_abogado_y_fianza_pagada_espera_en_libertad(robot):
    p = _partida(robot)
    cima = _detener(robot, p)
    assert cima.titulo.startswith("¿Quién te va a defender")
    textos = _textos(robot)
    assert any(t.startswith("El bufete Salgado") for t in textos) and textos[-2].startswith("La abogada de oficio")
    _elegir(robot, "El bufete Salgado")
    cima = _hasta_elegir(robot)
    c = p.jus_causa()
    assert c["abogado"] == "bufete" and p.j.dinero == 1500
    assert cima.titulo.startswith("Fianza:")
    fianza = c["fianza"]
    _elegir(robot, "Pagar la fianza")
    assert c["situacion"] == "libertad" and c["pagada"] == fianza and p.j.dinero == 1500 - fianza
    assert robot.app.pila[-1] is p and "Estás en libertad hasta el juicio" in robot.dicho()


def test_abogado_de_confianza_de_la_vida_honrada(robot):
    p = _partida(robot)
    p.hon()["abogado"] = p.dia + 7
    _detener(robot, p)
    assert robot.app.pila[-1].opciones[0].texto.startswith("Llamar a tu abogado de confianza")
    _elegir(robot, "Llamar a tu abogado de confianza")
    c = p.jus_causa()
    assert c["abogado"] == "confianza" and p.jus_defensa(c)[0] == J.AJ("confianza_rebaja")
    oficio = dict(c, abogado="oficio")
    assert p.jus_pide(c)[1] < p.jus_pide(oficio)[1], "un abogado mejor, menos pena"


# ====================================================================== el juicio
def _en_libertad(robot, p):
    _detener(robot, p)
    robot.tecla(pygame.K_ESCAPE)                       # abogado de oficio
    _hasta_elegir(robot)
    _elegir(robot, "Pagar la fianza")
    return p.jus_causa()


def _ir_al_juzgado(robot, p):
    z, l = p.jus_juzgado()
    if p.mundo.id != l.mapa:
        p.cambiar_mapa(l.mapa, l.x, l.y)
    p.j.x, p.j.y = l.x, l.y
    menus_juego.lugar(p, l)
    m = robot.app.pila[-1]
    ir = [o for o in getattr(m, "opciones", []) if o.texto == "Ir a los juzgados"]
    if ir:                                    # desde la 1.8.4 el ayuntamiento es un recibidor: la alcaldía, los juzgados...
        ir[0].accion()
    return robot.app.pila[-1]


def test_testigos_comprados_y_asustados(robot):
    p = _partida(robot)
    c = _en_libertad(robot, p)
    while len(c["testigos"]) < 2:
        c["testigos"].append({"n": "Paco Gil", "g": "h", "caracter": "miedoso", "que": "robar un coche", "estado": "firme"})
    t1, t2 = c["testigos"][0], c["testigos"][1]
    p.j.dinero = 5000
    random.seed(3)
    J.AJ.n["soborno_pillado"] = 0
    try:
        assert "no me acuerdo" in p.jus_sobornar(t1).lower() or t1["estado"] == "sobornado"
    finally:
        J.AJ.n["soborno_pillado"] = 20
    assert t1["estado"] == "sobornado"
    p.j.reputacion = 0
    assert "Hace falta más fama" in p.jus_intimidar(t2)
    p.j.reputacion = 60
    t2["caracter"] = "valiente"
    J.AJ.n["intimidar_valiente"] = 0
    try:
        p.jus_intimidar(t2)
    finally:
        J.AJ.n["intimidar_valiente"] = 25
    assert t2["estado"] == "denuncio" and any(x["id"] == "amenazas" for x in c["cargos"]) and p.j.puntos_busqueda > 0


def test_el_juicio_por_partes_culpable_y_condena_a_la_carcel(robot):
    p = _partida(robot)
    c = _en_libertad(robot, p)
    p.limpiar_busqueda(hablar=False)
    p.dia = c["juicio"]
    p.reloj = 9 * 60.0
    m = _ir_al_juzgado(robot, p)
    assert m.titulo.startswith("Ayuntamiento: los juzgados")
    assert _textos(robot)[0].startswith("Entrar a tu juicio")
    _elegir(robot, "Entrar a tu juicio")
    assert p.reloj >= 10 * 60
    cima = _hasta_elegir(robot)
    assert "Se abre la sesión" in robot.dicho() and "Pedimos" in robot.dicho()
    assert cima.titulo.startswith("Acusado, ¿cómo se declara?") or "cómo se declara" in cima.titulo
    textos = _textos(robot)
    assert textos[:2] == ["Declararte culpable", "Declararte inocente"]
    _elegir(robot, "Declararte culpable")
    cima = _hasta_elegir(robot)
    _elegir(robot, "Pedir perdón")
    _hasta_elegir(robot)
    robot.frames(3)
    _hasta_elegir(robot)
    robot.frames(3)
    assert "lee la sentencia" in robot.dicho()
    assert p.j.stats.get("juicios") == 1 and p.jus_causa() is None
    preso = p.jus_preso()
    assert preso and not preso["preventiva"] and preso["dias"] >= 1
    assert p.mundo.id == "monteferro"
    assert any("Condena de" in a["t"] for a in p.j.antecedentes)
    assert isinstance(robot.app.pila[-1], Menu) and robot.app.pila[-1].titulo.startswith("Prisión de Monteferro")


def test_la_sentencia_absuelve_o_condena(robot):
    p = _partida(robot)
    c = _en_libertad(robot, p)
    J.AJ.n["absolucion_max"] = 100
    J.AJ.n["absolucion_base"] = 100
    J.AJ.n["absolucion_prueba"] = 0
    try:
        assert p.jus_sentencia(c, culpable=False) == ("absuelto", 0)
        assert p.jus_sentencia(c, culpable=True)[0] in ("carcel", "multa"), "declarándote culpable no hay absolución"
    finally:
        J.AJ.n["absolucion_max"] = 85
        J.AJ.n["absolucion_base"] = 10
        J.AJ.n["absolucion_prueba"] = 4
    _p, conf = p.jus_pide(c, culpable=True)
    _p, normal = p.jus_pide(c, culpable=False)
    assert conf < normal
    dinero = p.j.dinero
    p.jus_fallo(c, "absuelto", 0, False)
    assert p.j.dinero == dinero + c["fianza"] or p.j.dinero > dinero, "se devuelve la fianza"


def test_escape_en_el_juicio_sigue_sin_ti(robot):
    p = _partida(robot)
    c = _en_libertad(robot, p)
    p.limpiar_busqueda(hablar=False)
    p.dia = c["juicio"]
    p.reloj = 10 * 60.0
    MJ.juicio(p)
    robot.frames(1)
    robot.tecla(pygame.K_ESCAPE)
    robot.frames(2)
    assert "Te levantas y dejas que el juicio siga sin ti" in robot.dicho()
    assert p.jus_causa() is None


def test_si_no_vas_al_juicio_te_buscan(robot):
    p = _partida(robot)
    c = _en_libertad(robot, p)
    p.limpiar_busqueda(hablar=False)
    p.dia = c["juicio"]
    p.reloj = 13 * 60.0
    robot.frames(2)
    assert c["situacion"] == "rebelde" and c["pagada"] == 0
    assert "orden de busca" in robot.dicho() and p.j.puntos_busqueda > 0
    assert any(x["id"] == "rebeldia" for x in c["cargos"])
    assert p.jus_buscado()


def test_detenido_en_rebeldia_va_derecho_a_prision(robot):
    p = _partida(robot)
    c = _en_libertad(robot, p)
    c["situacion"] = "rebelde"
    p.j.estrellas = 1
    p.j.dinero = 5000
    p.detener()                                       # con poca búsqueda tampoco hay multa que lo arregle
    cima = _hasta_elegir(robot)
    robot.frames(2)
    assert p.jus_preso() and p.jus_preso()["preventiva"]
    assert p.jus_causa()["juicio"] == p.dia + J.AJ.entero("rebelde_juicio_dias")


# ====================================================================== la cárcel
def test_prision_provisional_y_juicio_desde_la_carcel(robot):
    p = _partida(robot)
    _a_preventiva(robot, p)
    robot.frames(2)
    preso = p.jus_preso()
    assert preso and preso["preventiva"]
    m = robot.app.pila[-1]
    assert isinstance(m, Menu) and m.titulo.startswith("Prisión de Monteferro. Prisión provisional")
    assert all(o.ayuda for o in m.opciones)
    assert "Ingreso en la Prisión de Monteferro" in robot.dicho() or "cancela" in robot.dicho()
    c = p.jus_causa()
    _elegir(robot, "Dejar pasar los días")
    _elegir(robot, "Hasta el juicio")
    cima = _hasta_elegir(robot)
    assert "Por la mañana te sacan de la celda" in robot.dicho()
    _acabar_escenas(robot)
    robot.frames(3)
    assert p.jus_causa() is None


def test_dani_vuelve_a_monteferro_y_le_reconocen(robot):
    p = _partida(robot)
    assert p.j.personaje == "dani"
    _condenar(robot, p, 5)
    d = robot.dicho()
    assert "Roca. Pensé que no te volvería a ver" in d
    assert "el Abuelo" in d and p.jus_preso()["celda"] == "abuelo"


def test_escape_en_la_carcel_abre_la_pausa_y_vuelve(robot):
    p = _partida(robot)
    _condenar(robot, p, 5)
    m = robot.app.pila[-1]
    assert m.titulo.startswith("Prisión de Monteferro. Te quedan 5 días")
    robot.tecla(pygame.K_ESCAPE)
    assert robot.app.pila[-1].titulo == "Pausa"
    robot.tecla(pygame.K_ESCAPE)
    robot.frames(2)
    assert robot.app.pila[-1].titulo.startswith("Prisión de Monteferro")
    assert p.jus_preso()


def test_taller_comedor_y_dormir(robot):
    p = _partida(robot)
    _condenar(robot, p, 8)
    from juego.encuentros import dia_semana
    while dia_semana(p) >= 5:
        p.dia += 1
    p.reloj = 9 * 60.0
    _elegir(robot, "Trabajar en el taller")
    preso = p.jus_preso()
    assert preso["peculio"] == J.AJ.entero("taller_paga") and preso["taller_dia"] == p.dia
    assert "peculio" in robot.dicho()
    _elegir(robot, "Trabajar en el taller")
    assert "Hoy ya has trabajado" in robot.dicho()
    p.reloj = 12 * 60.0 + 30
    _elegir(robot, "Ir al comedor")
    assert "El comedor está cerrado" in robot.dicho() or "comedor" in robot.dicho().lower()
    while not isinstance(robot.app.pila[-1], Menu) or not robot.app.pila[-1].titulo.startswith("Prisión"):
        robot.tecla(pygame.K_ESCAPE)
    dia = p.dia
    _elegir(robot, "Dormir hasta mañana")
    assert p.dia == dia + 1 and int(p.reloj) == 8 * 60
    assert "recuento" in robot.dicho()


def test_patio_charla_favor_y_banda(robot):
    p = _partida(robot)
    _condenar(robot, p, 8)
    p.reloj = 10 * 60.0
    J.AJ.n["pelea_pct"] = 0
    try:
        _elegir(robot, "Salir al patio")
    finally:
        J.AJ.n["pelea_pct"] = 15
    m = robot.app.pila[-1]
    assert m.titulo.startswith("El patio")
    _elegir(robot, "el Abuelo")
    assert robot.app.pila[-1].titulo.startswith("Hablas con Tomás Ferrán, el Abuelo")
    antes = p.jus_confianza("abuelo")
    _elegir(robot, "Charlar un rato")
    assert p.jus_confianza("abuelo") == antes + J.AJ.entero("charla_confianza")
    _elegir(robot, "Charlar un rato")
    assert "Ya habéis hablado hoy" in robot.dicho()
    rubio = J.preso_def("rubio")
    p.jus()["trato"]["rubio"] = 45
    MJ.hablar_preso(p, rubio)
    _elegir(robot, "Pedirle entrar en La Gente del Puerto")
    assert p.jus_preso()["banda"] == "puerto" and "Desde hoy eres de La Gente del Puerto" in robot.dicho()


def test_una_pelea_en_el_patio(robot):
    p = _partida(robot)
    _condenar(robot, p, 8)
    MJ.pelea(p, J.preso_def("toro"))
    cima = _hasta_elegir(robot)
    assert "el Toro" in robot.dicho()
    _elegir(robot, "Plantar cara")
    for _ in range(3):
        cima = _hasta_elegir(robot)
        assert cima.titulo.startswith("Asalto")
        _elegir(robot, "Golpear")
    _hasta_elegir(robot)
    robot.frames(2)
    assert p.j.stats.get("peleas_carcel") == 1 and p.jus_preso()["conducta"] < J.AJ("conducta_inicial")
    assert "silbato" in robot.dicho()


def test_visitas_de_la_familia(robot):
    p = _partida(robot)
    _condenar(robot, p, 8)
    from juego.encuentros import dia_semana
    while dia_semana(p) != 5:
        p.dia += 1
    p.reloj = 11 * 60.0
    J.AJ.n["visita_pct"] = 100
    try:
        _elegir(robot, "Bajar al locutorio")
        cima = _hasta_elegir(robot)
    finally:
        J.AJ.n["visita_pct"] = 70
    assert "tía Encarna" in robot.dicho()
    _elegir(robot, "Contarle cómo estás de verdad")
    _hasta_elegir(robot)
    robot.frames(2)
    assert p.jus_preso()["peculio"] >= J.AJ.entero("visita_dinero")


def test_redencion_y_salida_con_contactos_y_certificado(robot):
    p = _partida(robot)
    _condenar(robot, p, 12)
    p.jus()["trato"]["abuelo"] = 80
    dinero = p.j.dinero
    _elegir(robot, "Dejar pasar los días")
    _elegir(robot, "Hasta que salgas")
    _hasta_elegir(robot)
    robot.frames(3)
    d = p.jus()
    assert d["preso"] is None and d["salida"] == p.dia
    assert p.dia < 1 + 12 + 1, "la redención adelanta la salida"
    assert "abuelo" in d["contactos"]
    assert d["certificado"] and p.j.dinero > dinero
    assert "Estás en la puerta de la Prisión de Monteferro" in robot.dicho()
    assert robot.app.pila[-1] is p


def test_la_fuga_sale_bien_y_te_buscan(robot):
    p = _partida(robot)
    _condenar(robot, p, 20)
    p.jus()["trato"]["gallego"] = 70
    for pl in J.PLANES:
        for paso in pl["pasos"]:
            for o in paso["opciones"]:
                o["_r"], o["riesgo"] = o["riesgo"], 0
    try:
        MJ.hablar_preso(p, J.preso_def("gallego"))
        _elegir(robot, "Hablar del plan")
        _elegir(robot, "Intentarlo esta noche")
        for _ in range(3):
            cima = _hasta_elegir(robot)
            robot.tecla(pygame.K_RETURN)
        _hasta_elegir(robot)
        robot.frames(3)
    finally:
        for pl in J.PLANES:
            for paso in pl["pasos"]:
                for o in paso["opciones"]:
                    o["riesgo"] = o.pop("_r", o["riesgo"])
    d = p.jus()
    assert d["preso"] is None and d["fugado"] and d["fugado"]["dias"] >= 1
    assert p.j.puntos_busqueda >= 13 and "Estás fuera" in robot.dicho()
    assert p.jus_buscado()
    # te cogen fugado: a cumplir lo que quedaba, y más
    p.j.estrellas = 2
    p.detener(sin_trato=True)
    _hasta_elegir(robot)
    robot.frames(2)
    assert p.jus_preso() and p.jus_preso()["dias"] > J.AJ.entero("fuga_dias_extra")


def test_la_fuga_sale_mal(robot):
    p = _partida(robot)
    _condenar(robot, p, 20)
    preso = p.jus_preso()
    p.jus_fuga_fallida()
    assert preso["aislado"] > p.dia and preso["dias"] == 20 + J.AJ.entero("fuga_dias_extra") and preso["conducta"] == 0
    _elegir(robot, "Salir al patio")
    assert "aislamiento" in robot.dicho()


# ====================================================================== después
def test_entrevistas_de_trabajo_tras_la_carcel(robot):
    p = _partida(robot)
    d = p.jus()
    c = {"id": "x", "empresa": "Prueba", "confianza": True, "puestos": [{"nombre": "a", "prestigio": 0}]}
    assert p.jus_entrevista_motivo(c) == ""
    d["salida"] = p.dia
    assert "Es un empleo de confianza" in p.jus_entrevista_motivo(c)
    c["confianza"] = False
    p.j.ciudadania = 0
    assert "te piden más prestigio" in p.jus_entrevista_motivo(c)
    d["certificado"] = True
    assert p.jus_entrevista_motivo(c) == ""
    d["certificado"] = False
    p.cfg["justicia_carcel"] = False
    assert p.jus_entrevista_motivo(c) == ""


def test_contactos_banda_y_encargo(robot):
    p = _partida(robot)
    d = p.jus()
    d["contactos"] = ["rubio", "chispas"]
    ok, texto = p.jus_contacto_banda("rubio")
    assert not ok and "territorio" in texto
    p.j.territorios = ["barrio_viejo"]
    ok, texto = p.jus_contacto_banda("rubio")
    assert ok and p.j.banda == 1 and "rubio" not in d["contactos"] and p.j.banda_gente[-1]["n"] == "el Rubio"
    l, o = p.jus_contacto_encargo()
    assert l is not None and l.tipo == "taberna" and o and o["paga"] > 0


def test_movil_y_juzgados_sin_causa(robot):
    p = _partida(robot)
    MJ.menu_causa(p)
    assert robot.app.pila[-1].titulo == "El juicio y la cárcel"
    assert "No tienes causas pendientes" in _textos(robot)[0]
    robot.tecla(pygame.K_ESCAPE)
    m = _ir_al_juzgado(robot, p)
    assert any("Hoy no tienes nada pendiente" in t for t in _textos(robot))
    p.cfg["justicia_carcel"] = False
    z, l = p.jus_juzgado()
    assert not J.es_juzgado(p, l)


def test_apagar_la_opcion_con_la_condena_a_medias(robot):
    p = _partida(robot)
    _condenar(robot, p, 8)
    p.cfg["justicia_carcel"] = False
    while robot.app.pila[-1] is not p:
        m = robot.app.pila[-1]
        if isinstance(m, Menu):
            m.al_cerrar = None
        robot.app.cerrar(m)
    robot.frames(2)
    assert p.j.justicia["preso"] is None and "sales de Monteferro" in robot.dicho()


# ====================================================================== guardar, partidas antiguas, datos, editor y sonidos
def test_guardar_y_cargar_en_la_carcel(robot):
    p = _partida(robot)
    _condenar(robot, p, 6)
    d = p.a_dict()
    assert d["jugador"]["justicia"]["preso"]["dias"] == 6
    robot.app.empezar_partida(d)
    q = robot.app.partida
    q.cfg["justicia_carcel"] = True
    robot.frames(3)
    assert q.jus_preso() and isinstance(robot.app.pila[-1], Menu) and robot.app.pila[-1].titulo.startswith("Prisión de Monteferro")


def test_partida_antigua_sin_justicia(robot):
    p = _partida(robot)
    d = p.a_dict()
    d["jugador"].pop("justicia", None)
    robot.app.empezar_partida(d)
    q = robot.app.partida
    q.cfg["justicia_carcel"] = True
    assert not q.j.justicia.get("causa") and not q.j.justicia.get("preso") and q.jus_causa() is None and q.jus_preso() is None
    robot.frames(3)
    assert robot.app.pila[-1] is q


def test_los_datos_y_los_mods(robot):
    d = M.cargar_datos()
    assert d["presos"] and d["abogados"] and d["juzgados"][0]["lugar"] == "ayuntamiento"
    assert J.preso_def("abuelo")["conoce"] == "dani" and len(J.CARGOS) == len(J.TIPOS_CARGO)
    assert any(l["id"] == "mf_prision" for m in d["mapas"] for l in m["lugares"])
    J.configurar({})
    assert J.ABOGADOS and J.JUECES and J.CARGOS["armas"]["dias"] > 0, "sin datos, lo de serie"
    M.cargar_datos()


def test_el_editor_tiene_sus_secciones():
    from editor import esquema
    claves = [s[0] for s in esquema.SECCIONES]
    for k in ("justicia", "cargos_justicia", "abogados", "jueces", "juzgados", "presos", "bandas_carcel", "planes_fuga", "familias_carcel"):
        assert k in claves, k
    campos = {c["k"] for c in esquema.ESQUEMAS["ajuste_justicia"]["campos"]}
    assert set(J.AJ._n) <= campos and set(J.AJ._l) <= campos


def test_los_sonidos_nuevos(robot):
    p = _partida(robot)
    S = sintesis.generar()
    raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    genny = os.path.join(raiz, "componentes_extra", "sonidos_genny", "pack")
    for n in NUEVOS:
        assert n in S and n in p.mez.sonidos and n in catalogo_sonidos.FICHAS and not catalogo_sonidos.es_orientacion(n), n
        for pack in ("por_defecto", "realista", "alternativo", "retro", "envolvente"):
            assert os.path.exists(os.path.join(rutas.PACKS, pack, n + ".flac")), (pack, n)
        assert os.path.exists(os.path.join(genny, n + ".flac")), n
    assert sintesis.es_bucle("carcel_ambiente") and sintesis.es_bucle("sala_juicio") and sintesis.VERSION_CACHE >= 35


def test_teclas_en_la_ayuda(robot):
    from juego import ayuda
    assert ayuda.TECLAS_JUSTICIA
    menus_juego.ayuda_teclas(robot.app, "todo")
    assert any(o.texto.startswith("En el juicio y en las escenas de la cárcel") for o in robot.app.pila[-1].opciones)


def test_la_opcion_esta_en_opciones_y_viene_apagada(robot):
    from juego import config
    assert config.POR_DEFECTO["justicia_carcel"] is False
    r = cambiar_opcion(robot, "justicia_carcel")
    assert r.texto_antes.startswith("El juicio y la cárcel") and r.antes is False and r.despues is True
