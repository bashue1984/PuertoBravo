"""Recorridos hablados, conservación y cartelas. El progreso pertenece al municipio."""
import json

import pygame

from ayudas import elegir
from juego import colecciones_vivas as CV, estado_redes as ER, ecologia_local, inventario
from juego.entidades import Jugador
from pruebas.test_182_trucos import _partida
from pruebas.test_refugios_epocas import andar


def _llegar(robot, p, clave):
    p.teletransportar(*ER.punto(p, clave))
    CV.abrir(p)
    elegir(robot, CV.destinos(p)[clave]["nombre"])


def _visitar(robot, p):
    elegir(robot, "Recorrer la exposición")
    senda = p.app.pila[-1]
    robot.tecla(pygame.K_F1)
    robot.tecla(pygame.K_j)
    for n in range(1, 5):
        andar(robot)
        assert senda.pos == senda.puntos[n]
    robot.tecla(pygame.K_ESCAPE)


def test_siete_planos_y_pasaporte(robot):
    p = _partida(robot)
    lugares = CV.destinos(p)
    assert len(lugares) == 7
    for clave in lugares:
        _llegar(robot, p, clave)
        xy = p.pos()
        _visitar(robot, p)
        assert len(ER.zona(p)["colecciones"][clave]["vistas"]) == 4
        robot.tecla(pygame.K_ESCAPE)
        robot.tecla(pygame.K_ESCAPE)
        assert p.pos() == xy
    assert p.j.stats["visitas_museo"] == 4
    copia = Jugador()
    copia.de_dict(json.loads(json.dumps(p.j.a_dict())))
    assert p.j.redes.datos == copia.redes.datos


def test_concurso_y_reintento(robot):
    p = _partida(robot)
    _llegar(robot, p, "museo_extincion")
    _visitar(robot, p)
    f = CV.destinos(p)["museo_extincion"]
    dinero = p.j.dinero
    elegir(robot, "Concurso de cartelas")
    i = p.dia % 4
    elegir(robot, f["muestras"][(i+1) % 4]["nombre"])
    assert p.j.dinero == dinero
    elegir(robot, f["muestras"][i]["nombre"])
    assert p.j.dinero == dinero + f["paga"]
    assert not any(o.texto.startswith("Concurso") for o in p.app.pila[-1].opciones)
    _visitar(robot, p)
    assert p.j.stats["visitas_museo"] == 1


def test_cuidado_y_retorno(robot):
    p = _partida(robot)
    e = ecologia_local.Paraje(p)
    n = e.actual("delfin")
    e.d["poblaciones"]["delfin"] = n - 1
    e.d["poblaciones"]["tortuga"] = 0
    _llegar(robot, p, "parque_marino")
    _visitar(robot, p)
    elegir(robot, "Ayudar al equipo")
    elegir(robot, "Canal de los delfines")
    assert e.actual("delfin") == n and e.d["refugio"]["delfin"] == p.dia
    assert not any(o.texto.startswith("Ayudar al equipo") for o in p.app.pila[-1].opciones)
    p.dia += 1
    p.app.pila[-1].refrescar(False)
    elegir(robot, "Ayudar al equipo")
    elegir(robot, "Hospital de tortugas")
    assert e.actual("tortuga") == 0


def test_averia_y_cierre_durante_la_visita(robot, monkeypatch):
    p = _partida(robot)
    _llegar(robot, p, "zoo_safari")
    elegir(robot, "Recorrer la exposición")
    mapa = p.app.pila[-1]
    monkeypatch.setattr(CV.conservacion_urbana, "abierto", lambda p, k: False)
    robot.tecla(pygame.K_u)
    assert mapa not in p.app.pila
    assert not ER.zona(p)["colecciones"]["zoo_safari"]["vistas"]


def test_directorio_y_gps(robot):
    p = _partida(robot)
    p.teletransportar(*ER.punto(p, "lago"))
    inventario.abrir(p)
    elegir(robot, "Servicios urbanos, agua")
    elegir(robot, "Museos y parques de fauna")
    elegir(robot, "Museo de Tecnología")
    assert p.gps and p.app.pila[-1] is p
    p.cfg["colecciones_vivas"] = False
    CV.abrir(p)
    assert p.app.pila[-1] is p


def test_ingles_y_planos_modificados(robot, monkeypatch):
    from juego import i18n
    p = _partida(robot)
    monkeypatch.setattr(i18n, "_estado", i18n._estado.copy())
    monkeypatch.setenv("PUERTOBRAVO_IDIOMA", "en")
    assert i18n.cargar("en") == "en"
    p.teletransportar(*ER.punto(p, "zoo_montana"))
    f = CV.destinos(p)["museo_tecnologia"]
    monkeypatch.setitem(f, "filas", ["01#234"])
    assert len(CV.destinos(p)) == 6
    CV.abrir(p)
    elegir(robot, "Summit Zoo")
    elegir(robot, "Walk the exhibits")
    ruta = p.app.pila[-1]
    assert ruta.paradas[0][0] == "Ibex rock"
    andar(robot)
    assert "Stone steps" in robot.dicho()
