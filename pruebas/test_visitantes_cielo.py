"""Las visitas del Cielo son voluntarias y no ocupan el vínculo de un atacante."""
import json

import pygame

from juego import armonia_espiritus as A, charla, crisis_cotidianas as CC, heridas, karma_vidas as K, magia
from juego import menus_juego, ultratumba as U, visitantes_cielo as V
from juego.entidades import Persona
from pruebas.test_181_justicia_carcel import _elegir
from pruebas.test_armonia_espiritus import _calle, _elegida, _menu


def _visita(robot, monkeypatch, *, abrir=True):
    p = _calle(robot)
    monkeypatch.setattr(V.AZAR, "random", lambda: .99)
    if abrir:
        _menu(p, robot)
        _elegir(robot, "Invitar a Elio desde el Cielo")
    else:
        V.preparar(p)
        a = dict(V.opciones(p))["cielo:elio"]
        assert V.invitar(p, "cielo:elio", a)
    assert V.visita(p)["nombre"] == "Elio" and not A.activa(p)
    return p


def test_la_estrella_no_exige_ataques_ni_crea_a_un_difunto_al_consultar(robot, monkeypatch):
    p = _calle(robot)
    p.cfg["influencias_hostiles"] = False
    p.cfg["pacifismo"] = True
    menus_juego.menu_armas(p)
    _elegir(robot, "Hechizos")
    assert not U.consultar(p)
    _elegir(robot, "Invocar espíritus")
    assert not A.opciones(p)
    assert all(a["reino"] == "cielo" for a in U.consultar(p)["almas"].values())
    monkeypatch.setattr(V.AZAR, "random", lambda: .99)
    accion = next(o.accion for o in p.app.pila[-1].opciones if o.texto.startswith("Invitar a Luz "))
    _elegir(robot, "Invitar a Luz desde el Cielo")
    assert "Madre/Padre Dios nos espera" in robot.dicho()
    accion()
    assert magia.dominio(p, magia.INVOCAR) == 5 and not V.opciones(p)
    _elegir(robot, "Pedir noticias del Cielo a Luz")
    assert "cúspide" in robot.dicho()
    _elegir(robot, "Pedir consejo a Luz")
    assert "escuchar" in robot.dicho()
    _elegir(robot, "Pedir a Luz que rece")
    assert "Recuperas la calma" in robot.dicho()
    p.cfg["epoca_magia"] = False
    _elegir(robot, "Despedirse de Luz")
    assert not V.visita(p) and U.consultar(p)["almas"]["cielo:luz"]["reino"] == "cielo"


def test_el_rechazo_vuelve_a_la_luz_sin_karma_experiencia_ni_castigo(robot, monkeypatch):
    p = _calle(robot)
    _menu(p, robot)
    antes = K._resumen(p, None)
    monkeypatch.setattr(V.AZAR, "random", lambda: .0)
    _elegir(robot, "Invitar a Elio ")
    assert "Poder Soberano de la Luz" in robot.dicho() and "Puedes ir y venir" in robot.dicho()
    monkeypatch.setattr(V.AZAR, "random", lambda: .99)
    assert not V.visita(p)
    assert U.consultar(p)["almas"]["cielo:elio"]["reino"] == "cielo"
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    p = robot.p
    p.app.pila[:] = [p]
    _menu(p, robot)
    p.eventos.emitir("tiempo", dt=0., minutos=59)
    _elegir(robot, "Invitar a Elio ")
    assert not V.visita(p) and K._resumen(p, None) == antes and magia.dominio(p, magia.INVOCAR) == 0
    p.eventos.emitir("tiempo", dt=0., minutos=1)
    _elegir(robot, "Invitar a Elio ")
    assert V.visita(p)["nombre"] == "Elio"


def test_se_puede_rezar_por_una_posesion_sin_entregar_al_visitante(robot, monkeypatch):
    p = _visita(robot, monkeypatch)
    clave, alma = _elegida(p, True)
    q = Persona("civil", 103., 90.)
    p.personas.append(q)
    assert A.enlazar(p, clave) and A.poseer(p, clave, q)
    _elegir(robot, "Pedir a Elio que rece")
    assert CC.tipo(p, q) != "espiritu" and not A.activa(p)
    assert alma["reino"] == "custodia" and not A.atacantes(p)
    assert V.visita(p)["nombre"] == "Elio" and not A.armonizar(p, "cielo:elio")
    _elegir(robot, "Despedirse de Elio")
    assert clave not in dict(V.opciones(p)) and not V.visita(p)


def test_acompanar_y_elegir_vida_sin_duplicar_el_cuerpo(robot, monkeypatch):
    p = _visita(robot, monkeypatch)
    a = V.visita(p)
    monkeypatch.setattr(V.AZAR, "choice", lambda ops: "quedarse")
    _elegir(robot, "Preguntar a Elio")
    assert a is V.visita(p) and "quedarse" in robot.dicho()
    robot.tecla(pygame.K_ESCAPE)
    robot.tecla(pygame.K_ESCAPE)
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    p = robot.p
    p.app.pila[:] = [p]
    a = V.visita(p)
    assert a["nombre"] == "Elio"
    monkeypatch.setattr(V.AZAR, "choice", lambda ops: "encarnar")
    p.eventos.emitir("tiempo", dt=0., minutos=0)
    assert V.visita(p) is a
    p.eventos.emitir("tiempo", dt=0., minutos=60)
    assert not V.visita(p) and a["reino"] == "espera"
    p.transicion = True
    U.retornos(p)
    assert a["reino"] == "espera"
    p.transicion = False
    U.retornos(p)
    U.retornos(p)
    q, = [q for q in p.personas if (getattr(q, "ciclo_vida", None) or {}).get("id") == a["cuerpo"]]
    assert charla.ficha(q)["nombre"] == q.nombre == "Elio" and q.ficha["edad"] == 18
    assert a["reino"] == "mortal" and "cielo:elio" not in dict(V.opciones(p))
    V.preparar(p)
    assert a["reino"] == "mortal" and not V.hablar(p, a, "volver")


def test_visita_autonoma_ayuda_y_oracion_y_despedida(robot, monkeypatch):
    p = _visita(robot, monkeypatch, abrir=False)
    p.personas[:] = []
    q = Persona("civil", 102., 90., "Nora")
    p.personas.append(q)
    assert CC.iniciar(p, q, "grito")
    monkeypatch.setattr(V.AZAR, "choice", lambda ops: "ayuda")
    p.eventos.emitir("tiempo", dt=0., minutos=60)
    assert not CC.tipo(p, q) and "Nora" in robot.dicho() and "Estrella" in robot.dicho()
    p.eventos.emitir("tiempo", dt=0., minutos=60)
    assert "comparte noticias del Cielo con Nora" in robot.dicho()
    monkeypatch.setattr(V.AZAR, "choice", lambda ops: "volver")
    p.eventos.emitir("tiempo", dt=0., minutos=60)
    assert not V.visita(p) and "regresa al Cielo" in robot.dicho()


def test_un_alma_reformada_puede_visitar_pero_no_reabrir_un_pacto(robot, monkeypatch):
    p = _calle(robot)
    _menu(p, robot)
    k, a = _elegida(p, False)
    assert A.enlazar(p, k) and A.armonizar(p, k) == "cielo" and not A.enlazar(p, k)
    monkeypatch.setattr(V.AZAR, "random", lambda: .99)
    assert V.invitar(p, k, a) and V.visita(p) is a
    assert not A.enlazar(p, k) and not A.armonizar(p, k)
    assert V.hablar(p, a, "volver")
    assert a["reino"] == "cielo" and a["reformada"] and U.consultar(p)["auxilios"] == 1
    p.en_servidor = True
    assert not V.invitar(p, k, a)


def test_la_oracion_detiene_el_ataque_sin_dejar_una_herida_fisica(robot, monkeypatch):
    p = _visita(robot, monkeypatch)
    k, a = _elegida(p, True)
    p.cfg["hemorragia"] = "normal"
    monkeypatch.setattr(heridas._AZAR, "random", lambda: 0.)
    assert A.enlazar(p, k) and A.soltar(p, k)
    dt = magia.ficha(p, magia.GUARDIA)["intervalo"]
    salud = p.j.salud
    p.eventos.emitir("tiempo", minutos=0., dt=dt)
    assert p.j.salud < salud
    _elegir(robot, "Pedir a Elio que rece")
    assert a["reino"] == "custodia" and not p.sis.heridas.st().sangra and not p.sis.heridas.st().zonas
    actual = p.j.salud
    p.eventos.emitir("tiempo", minutos=0., dt=dt)
    assert p.j.salud == actual
