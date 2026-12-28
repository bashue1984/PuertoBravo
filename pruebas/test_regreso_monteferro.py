"""Volver por la puerta tras una fuga no equivale a entregarse."""
import copy

import pygame
import pytest

from juego import combate_interiores as CI, encuentros, i18n, identidad_prision as IP, justicia as J, prision_prologo as PP
from juego.menus import Menu
from pruebas.test_181_justicia_carcel import _elegir
from pruebas.test_plano_prision import _adulto
from pruebas.test_poblacion_prision import entrar_modulo, guardias


def escapar(robot, prologo=True):
    p, s = entrar_modulo(robot) if prologo else _adulto(robot)
    p.cfg["permitir_trucos"] = True
    p.cfg["pacifismo"] = False
    p.truco_alternar("proteger_presos")
    s.ingreso.update(puerta_forzada=True, peculio=75, taller_dias=2)
    dinero = p.j.dinero
    p.jus_fuga_hecha()
    CI.antes_transicion(p)
    if prologo:
        p.sis.infancia.bloquear()
    assert p.jus()["fugado"] and not p.jus_preso() and p.j.dinero == dinero + 75
    l = p.lugares[J.PRISION]
    p.teletransportar(l.x, l.y)
    return p, l


def visitar(robot, p, l):
    assert CI.entrada_cercana(p)
    _elegir(robot, "Combatir dentro")
    s = p.app.pila[-1]
    assert isinstance(s, PP.Visita) and not p.jus_preso()
    return s


def hablar(robot, q):
    robot.tecla(pygame.K_l)
    m = robot.app.pila[-1]
    assert isinstance(m, Menu) and "Personas del módulo" in m.titulo
    m.i = next(i for i, o in enumerate(m.opciones) if q.nombre in o.texto)
    robot.tecla(pygame.K_RETURN)
    assert q.nombre in robot.app.pila[-1].titulo


@pytest.mark.parametrize("prologo", [True, False])
def test_volver_charlar_liberar_y_cargar_sin_otra_condena(robot, prologo):
    p, l = escapar(robot, prologo)
    estado = copy.deepcopy(p.jus()["fugado"]), p.jus()["ingresos"], p.j.dinero
    s = visitar(robot, p, l)
    q, otro = [q for q in s.gente if not q.prision_guardia][:2]
    for g in guardias(s):
        g.dormido = True
    hablar(robot, q)
    ident = q.prision_id
    _elegir(robot, "Charlar un rato")
    confianza = p.jus_confianza(ident)
    assert confianza > 0
    boton = next(o for o in p.app.pila[-1].opciones if o.texto.startswith("Ayudar a este preso"))
    _elegir(robot, "Ayudar a este preso")
    assert p.app.pila[-1] is s and q not in s.gente and not q.muerto
    despues = p.jus_confianza(ident)
    assert despues > confianza
    boton.accion()
    assert p.jus_confianza(ident) == despues
    s.objetivo = otro
    robot.tecla(pygame.K_j)
    assert otro.nombre in p.app.pila[-1].titulo
    robot.tecla(pygame.K_ESCAPE)
    robot.tecla(pygame.K_ESCAPE)
    assert s.terminada and not p.jus_preso()
    robot.tecla(pygame.K_ESCAPE)
    assert (p.jus()["fugado"], p.jus()["ingresos"], p.j.dinero) == estado
    p.app.empezar_partida(copy.deepcopy(p.a_dict()))
    p = robot.p
    s = visitar(robot, p, p.lugares[J.PRISION])
    assert ident not in {q.prision_id for q in s.gente}
    assert p.jus_confianza(ident) == despues and not p.jus_preso()
    siguiente = next(q for q in s.gente if q.prision_id == otro.prision_id)
    hablar(robot, siguiente)
    _elegir(robot, "Ayudar a este preso")
    assert siguiente not in s.gente and not p.jus_preso()


def test_taller_y_servicios_sin_duplicar_el_peculio(robot):
    p, l = escapar(robot)
    antes = p.j.dinero
    while encuentros.dia_semana(p) >= 5:
        p.dia += 1
    p.reloj = 9 * 60.
    s = visitar(robot, p, l)
    robot.tecla(pygame.K_g)
    _elegir(robot, "Taller")
    assert s.destino["id"] == "taller"
    s.xy = (60., 50.)
    robot.tecla(pygame.K_RETURN)
    assert IP.actividad(p)["taller_dias"] == 3
    assert not p.jus_preso()
    robot.tecla(pygame.K_RETURN)
    assert "Hoy ya has trabajado" in robot.dicho()
    s.xy = (40., 32.)
    robot.tecla(pygame.K_RETURN)
    assert s.terminada and p.j.dinero == antes + J.AJ.entero("taller_paga")
    _elegir(robot, "Combatir dentro")
    robot.tecla(pygame.K_RETURN)
    _elegir(robot, "Taller")
    assert "Hoy ya has trabajado" in robot.dicho()
    robot.tecla(pygame.K_ESCAPE)
    assert not p.jus_preso() and p.j.dinero == antes + J.AJ.entero("taller_paga")


def test_fuga_anterior_desde_vehiculo_y_boton_caducado(robot):
    p, l = escapar(robot)
    p.jus().pop("visita_monteferro", None)
    v = p.crear_vehiculo("sedan", l.x, l.y, 0, None)
    p._subir(v, False)
    p.truco_alternar("edificios_desde_vehiculo")
    s = visitar(robot, p, l)
    q = next(q for q in s.gente if not q.prision_guardia)
    hablar(robot, q)
    antes = p.jus_confianza(q.prision_id)
    boton = next(o for o in p.app.pila[-1].opciones if o.texto.startswith("Ayudar a este preso"))
    robot.tecla(pygame.K_ESCAPE)
    robot.tecla(pygame.K_ESCAPE)
    boton.accion()
    assert p.j.veh is v and not p.jus_preso()
    assert q.prision_id in {x["id"] for x in p.jus_presos_modulo()}
    assert p.jus_confianza(q.prision_id) == antes


def test_volver_a_la_oficina_y_hacer_un_favor_con_justicia_apagada(robot):
    p, l = escapar(robot)
    s = visitar(robot, p, l)
    condena = copy.deepcopy(p.jus()["fugado"])
    assert not J.activo(p)
    s.xy = (60., 40.)
    robot.tecla(pygame.K_RETURN)
    _elegir(robot, "Tus compañeros")
    m = p.app.pila[-1]
    profe = next(q for q in s.gente if q.prision_id == "profe")
    m.i = next(i for i, o in enumerate(m.opciones) if profe.nombre in o.texto)
    robot.tecla(pygame.K_RETURN)
    _elegir(robot, "Ofrecerte para un favor")
    antes = p.jus_confianza("profe")
    robot.tecla(pygame.K_RETURN)
    _elegir(robot, "Confirmar el favor")
    assert p.jus_confianza("profe") > antes
    assert not p.jus_preso() and p.jus()["fugado"] == condena
    assert IP.actividad(p)["hoy"]["favor:profe"] == p.dia
    robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1] is s


def test_no_es_una_segunda_fuga_y_el_guardia_va_a_por_ti(robot):
    p, l = escapar(robot)
    s = visitar(robot, p, l)
    q = next(q for q in s.gente if not q.prision_guardia)
    g = guardias(s)[0]
    s.posiciones[g] = (s.xy[0], s.xy[1] + 2.)
    for otro in guardias(s)[1:]:
        otro.dormido = True
    p.cfg["pacifismo"] = True
    hablar(robot, q)
    antes = p.jus_confianza(q.prision_id)
    _elegir(robot, "Ayudar a este preso")
    assert q in s.gente and p.jus_confianza(q.prision_id) == antes
    p.cfg["pacifismo"] = False
    _elegir(robot, "Ayudar a este preso")
    assert q not in s.gente and g.hostil and s.objetivo is g
    robot.tecla(pygame.K_j)
    assert g.hostil
    robot.tecla(pygame.K_h, pygame.KMOD_SHIFT)
    assert not g.hostil and not p.jus_preso() and p.j.stats["fugas"] == 1
    robot.tecla(pygame.K_ESCAPE)
    assert s.terminada


def test_visitas_sin_fuga_no_reciben_servicios_y_salen_por_la_cancela(robot):
    p = robot.nueva_partida()
    l = p.lugares[J.PRISION]
    p.cambiar_mapa(l.mapa, l.x, l.y)
    s = visitar(robot, p, l)
    robot.tecla(pygame.K_l)
    assert p.app.pila[-1] is s and not IP.actividad(p)
    s.xy = (60., 32.)
    robot.tecla(pygame.K_RETURN)
    assert s.terminada and not p.jus_preso()


@pytest.mark.parametrize("zona", ["comedor", "patio", "celda", "visitas"])
def test_servicios_tras_volver_sin_cambiar_la_condena(robot, zona):
    p, l = escapar(robot)
    s = visitar(robot, p, l)
    pendiente = copy.deepcopy(p.jus()["fugado"])
    z = s.mundo.plano.por_id[zona]
    s.xy = z["x"], z["y"]
    dia = p.dia
    p.reloj = 12 * 60.
    robot.tecla(pygame.K_RETURN)
    if zona == "patio":
        _elegir(robot, "Hacer ejercicio")
        assert IP.actividad(p)["hoy"]["ejercicio"] == p.dia
    elif zona == "comedor":
        assert any(k.startswith("comedor:") for k in IP.actividad(p)["hoy"])
    elif zona == "visitas":
        assert IP.actividad(p)["visita"] == p.dia
    else:
        assert p.dia == dia + 1
    assert not p.jus_preso() and p.jus()["fugado"] == pendiente


def test_siguiente_ingreso_tiene_identidad_y_confianza_propias(robot):
    p, l = escapar(robot)
    s = visitar(robot, p, l)
    q = next(q for q in s.gente if not q.prision_guardia)
    originales = {o.prision_id for o in s.gente}
    hablar(robot, q)
    _elegir(robot, "Ayudar a este preso")
    confianza = p.jus_confianza(q.prision_id)
    assert confianza > 0
    robot.tecla(pygame.K_ESCAPE)
    _elegir(robot, "Combatir dentro")
    assert {o.prision_id for o in p.app.pila[-1].gente} == originales - {q.prision_id}
    robot.tecla(pygame.K_ESCAPE)
    p.dia += 1
    _elegir(robot, "Combatir dentro")
    s = p.app.pila[-1]
    nuevos = [o for o in s.gente if o.prision_id not in originales]
    assert len(nuevos) == 1
    nuevo = nuevos[0]
    assert nuevo.nombre != q.nombre and not p.jus_confianza(nuevo.prision_id)
    assert nuevo.ciclo_vida["id"] != q.ciclo_vida["id"]
    robot.tecla(pygame.K_ESCAPE)
    robot.tecla(pygame.K_ESCAPE)
    p.app.empezar_partida(copy.deepcopy(p.a_dict()))
    p = robot.p
    s = visitar(robot, p, p.lugares[J.PRISION])
    otro = next(o for o in s.gente if o.prision_id == nuevo.prision_id)
    assert otro.nombre == nuevo.nombre
    hablar(robot, otro)
    _elegir(robot, "Ayudar a este preso")
    assert otro not in s.gente and p.jus_confianza(otro.prision_id) > 0
    assert p.jus_confianza(q.prision_id) == confianza
    assert J.preso_actual(p, q.prision_id)["nombre"] == q.nombre


def test_puerta_y_cancela_reales_bus_aplazado_y_servicios(robot):
    p, s = entrar_modulo(robot, "m")
    p.cfg["permitir_trucos"] = True
    p.cfg["pacifismo"] = False
    p.truco_alternar("sin_busqueda")
    p.truco_alternar("proteger_presos")
    originales = [q.prision_id for q in s.gente if not q.prision_guardia]
    for zona in ("principal", "oeste"):
        z = s.mundo.plano.por_id[zona]
        s.xy = z["x"], z["y"]
        robot.tecla(pygame.K_RETURN)
        _elegir(robot, "Forzar la cerradura")
        robot.frames(75, dt=.1)
    assert s.terminada and not p.jus_preso() and p.jus()["fugado"]
    assert "Autobús a La Gaviota" in p.app.pila[-1].titulo
    robot.tecla(pygame.K_ESCAPE)
    assert originales and all(IP.expediente(p, ident).get("fuga_ayudada") for ident in originales)
    assert not p.jus_presos_modulo()
    p.dia += 1
    l = p.lugares[J.PRISION]
    p.teletransportar(l.x, l.y)
    s = visitar(robot, p, l)
    q = next(q for q in s.gente if not q.prision_guardia)
    assert q.genero == "m" and q.prision_id not in originales
    hablar(robot, q)
    _elegir(robot, "Ayudar a este preso")
    assert q not in s.gente and p.jus_confianza(q.prision_id) > 0
    robot.tecla(pygame.K_ESCAPE)
    robot.tecla(pygame.K_ESCAPE)
    robot.tecla(pygame.K_m)
    _elegir(robot, "Autobús a La Gaviota")
    p.cfg["viajes_trayecto"] = False
    _elegir(robot, "Subir al autobús")
    assert p.mundo.id == p.lugares["bar_gaviota"].mapa and p.jus()["fugado"]
    assert p.j.stats["fugas"] == 1 and p.jus()["ingresos"] == 1


def test_ayuda_del_regreso_en_ingles_y_proteccion_desactivada(robot, monkeypatch):
    p, l = escapar(robot)
    p.truco_alternar("proteger_presos")
    anterior = i18n.actual()
    try:
        monkeypatch.delenv("PUERTOBRAVO_IDIOMA", raising=False)
        assert i18n.cargar("en") == "en"
        assert CI.entrada_cercana(p)
        _elegir(robot, "Fight inside the building")
        s = p.app.pila[-1]
        assert "Back at Monteferro" in robot.dicho()
        robot.tecla(pygame.K_RETURN)
        m = p.app.pila[-1]
        m.i = next(i for i, o in enumerate(m.opciones) if o.texto.startswith("Workshop"))
        robot.tecla(pygame.K_F1)
        assert "Normal prison hours apply" in p.app.voz.registro[-1]
        robot.tecla(pygame.K_ESCAPE)
        robot.tecla(pygame.K_l)
        m = p.app.pila[-1]
        assert "People on the wing" in m.titulo
        q = next(q for q in s.gente if not q.prision_guardia)
        m.i = next(i for i, o in enumerate(m.opciones) if q.nombre in o.texto)
        robot.tecla(pygame.K_RETURN)
        assert not any("Help this prisoner escape" in o.texto for o in p.app.pila[-1].opciones)
        robot.tecla(pygame.K_ESCAPE)
        p.truco_alternar("proteger_presos")
        s.objetivo = q
        robot.tecla(pygame.K_j)
        m = p.app.pila[-1]
        m.i = next(i for i, o in enumerate(m.opciones) if o.texto == "Help this prisoner escape")
        robot.tecla(pygame.K_F1)
        assert "The door is open" in p.app.voz.registro[-1]
        assert q in s.gente and not p.jus_preso()
    finally:
        i18n.cargar(anterior)
