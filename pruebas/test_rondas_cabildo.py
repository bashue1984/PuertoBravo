"""Patrullas del cabildo, presencia física y resultados independientes por época."""
import json

import pygame

from juego import cabildos as C, choques_cabildo as G, i18n, rondas_cabildo as R, reloj_epocas as RE, traje_sigilo_estado as TS
from pruebas.test_agenda_municipal import elegir
from pruebas.test_cabildos import hacer, ciudad
from pruebas.test_historica import ir, pasado


def _armar(robot):
    p = ciudad(robot)
    hacer(p, "abrir")
    return p, C.consultar(p), p.sis.cabildos.rondas


def _tick(p):
    p.eventos.emitir("tiempo", minutos=.1, dt=.2)


def _hablar(robot, q):
    p = robot.app.partida
    p.j.x, p.j.y = q.x, q.y
    assert p.persona_para_hablar() is q
    robot.tecla(pygame.K_j)
    return elegir(robot, "Examinar la orden")


def test_patrullas_calle_movil_conversacion_y_resolucion(robot):
    p, d, r = _armar(robot)
    assert set(r.equipos) == set(R.TIPOS)
    assert sum(q.tag == R.TAG for q in p.personas) == 4
    q = r.agente(d, "inquisicion")
    assert q and p.mundo.transitable(q.x, q.y)
    antes = [(o.x, o.y) for g in r.equipos.values() for o in g]
    _tick(p)
    assert [(o.x, o.y) for g in r.equipos.values() for o in g] != antes
    assert hacer(p, ("ronda", "inquisicion"))
    assert p.gps["sigue"] is q
    _hablar(robot, q)
    assert d["rondas"]["inquisicion"]["vista"]
    elegir(robot, "Acompañar a las familias")
    assert d["ayuda"] and d["activa"]
    assert not r.agente(d, "inquisicion") and q not in p.personas
    s = r.agente(d, "psiquiatria")
    _hablar(robot, s)
    elegir(robot, "Impugnar la orden")
    assert d["rondas"]["psiquiatria"]["final"] == "impugnar"
    assert not any(q.tag == R.TAG for q in p.personas)
    _tick(p)
    assert not r.equipos
    for accion in ("a", "b", "paz"):
        hacer(p, accion)
    assert d["paz"] == 1


def test_seguimiento_con_testigos_y_limites(robot, monkeypatch):
    p, d, r = _armar(robot)
    q = r.agente(d, "psiquiatria")
    _hablar(robot, q)
    elegir(robot, "Rechazar la citación")
    s = d["rondas"]["psiquiatria"]
    assert s["busca"] == 30.
    # Usa un punto visible de la misma acera.
    for dx, dy in ((7, 0), (-7, 0), (0, 7), (0, -7)):
        p.j.x, p.j.y = q.x + dx, q.y + dy
        if R._visible(p, q):
            break
    assert R._visible(p, q)
    inicial = q.dist(*p.pos())
    _tick(p)
    assert q.dist(*p.pos()) < inicial
    monkeypatch.setattr(TS, "activo", lambda p: True)
    assert not R._visible(p, q)
    p.cfg["pacifismo"] = True
    _tick(p)
    assert s["busca"] == 0
    p.en_servidor = True
    try:
        _tick(p)
        assert not r.equipos and not any(x.tag == R.TAG for x in p.personas)
        assert not C.resolver(p, C.ficha(p), ("ronda", "psiquiatria"))
    finally:
        p.en_servidor = False


def test_archivo_del_sello_1929_y_recurso_presente(robot):
    p = ciudad(robot)
    pasado(p)
    for i in range(2):
        hacer(p, "abrir")
        assert C.consultar(p)["caso"] == i
        hacer(p, "salir")
        RE.avanzar(p, 1440)
    hacer(p, "abrir")
    d = C.consultar(p)
    r = p.sis.cabildos.rondas
    assert d["caso"] == 2
    _hablar(robot, r.agente(d, "inquisicion"))
    elegir(robot, "Acompañar a las familias")
    assert d["archivo_abierto"]
    ir(p, "casa_abuela")
    hacer(p, "abrir")
    d2 = C.consultar(p)
    _hablar(robot, r.agente(d2, "inquisicion"))
    elegir(robot, "Presentar los documentos")
    assert d2["rondas"]["inquisicion"]["final"] == "archivo" and d["activa"]
    assert p.j.estrellas == 0


def test_oyente_no_desplaza_la_percepcion_ni_revela_al_jugador(robot, monkeypatch):
    p, d, r = _armar(robot)
    q = r.agente(d, "inquisicion")
    p.j.x, p.j.y = q.x, q.y
    pasos = []
    monkeypatch.setattr(p, "son", lambda clave, *a, **k: pasos.append((clave, k.get("xy"))))
    monkeypatch.setattr(TS, "activo", lambda p: True)
    monkeypatch.setattr(R.seguimiento_remoto, "distancia_audio", lambda *a: 1000.)
    _tick(p)
    assert not r.avisos and not pasos
    monkeypatch.setattr(R.seguimiento_remoto, "distancia_audio", lambda *a: 0.)
    for _ in range(5):
        _tick(p)
    assert not r.avisos
    assert any(clave == "paso_npc" and xy is not None for clave, xy in pasos)
    assert d["activa"]


def test_bajas_guardadas_y_sin_duplicar(robot):
    p, d, r = _armar(robot)
    q = r.agente(d, "inquisicion")
    q.muerto = True
    guardado = json.loads(json.dumps(p.a_dict()))
    assert d["rondas"]["inquisicion"]["bajas"] == [0]
    robot.app.empezar_partida(guardado)
    p = robot.app.partida
    r = p.sis.cabildos.rondas
    _tick(p)
    _tick(p)
    assert len(r.equipos["inquisicion"]) == 1
    assert sum(q.tag == R.TAG and not q.muerto for q in p.personas) == 3
    hacer(p, "salir")
    assert not any(q.tag == R.TAG and not q.muerto for q in p.personas)


def test_pacifismo_sin_persecucion_y_cancelacion_de_cita(robot):
    p, d, r = _armar(robot)
    p.cfg["pacifismo"] = True
    q = r.agente(d, "inquisicion")
    _hablar(robot, q)
    ops = robot.app.pila[-1].opciones
    assert not any(o.texto.startswith("Rechazar la citación") for o in ops)
    accion = next(o.accion for o in ops if o.texto.startswith("Acompañar"))
    p.j.x += 15
    accion()
    assert not d["ayuda"] and r.agente(d, "inquisicion") is q
    p.cfg["politica_municipal"] = "noticias"
    _tick(p)
    assert not r.equipos and q not in p.personas


def test_rondas_reales_y_tregua_en_la_calle(robot, monkeypatch):
    p, d, r = _armar(robot)
    a, b = r.agente(d, "inquisicion"), r.agente(d, "psiquiatria")
    p.j.x, p.j.y = b.x, b.y
    a.x, a.y = b.x, b.y
    a.t_disparo = b.t_disparo = 0.
    vitales = (a.salud, b.salud)
    d["guerra"] = True
    _tick(p)
    assert not G.activo(p) and vitales == (a.salud, b.salud)
    C.menu(p)
    elegir(robot, "Guerra religiosa,")
    assert G.activo(p)
    monkeypatch.setattr(G.T.random, "random", lambda: 0.)
    _tick(p)
    assert a.salud < vitales[0] and b.salud < vitales[1]
    assert not p.j.estrellas and not p.j.puntos_busqueda
    vitales = (a.salud, b.salud)
    hacer(p, "ayuda")
    hacer(p, "tregua")
    a.t_disparo = b.t_disparo = 0.
    _tick(p)
    assert (a.salud, b.salud) == vitales and not a.hostil and not b.hostil


def test_ruta_por_menu_y_etiquetas_en_ingles(robot, monkeypatch):
    p, d, r = _armar(robot)
    monkeypatch.setenv("PUERTOBRAVO_IDIOMA", "en")
    monkeypatch.setattr(i18n, "_estado", dict(i18n._estado))
    assert i18n.cargar() == "en"
    m = C.menu(p)
    etiquetas = [o.texto for o in m.opciones]
    assert "Religious warfare, off" in etiquetas
    assert any(o.startswith("Locate patrol. Inquisitorial Patrol") for o in etiquetas)
    elegir(robot, "Locate patrol. Threshold Psychiatric Squad")
    assert p.gps["sigue"] is r.agente(d, "psiquiatria")
    robot.tecla(pygame.K_ESCAPE)
    q = p.gps["sigue"]
    p.j.x, p.j.y = q.x, q.y
    robot.tecla(pygame.K_j)
    elegir(robot, "Read the investigation order")
    elegir(robot, "Accompany the families to mediation")
    assert d["rondas"]["psiquiatria"]["final"] == "mediar"
