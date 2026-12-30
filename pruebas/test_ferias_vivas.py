"""Fichas y premios, orientación, juegos de tres decisiones y gira por los tres solares."""
import json

import pygame

from ayudas import elegir
from juego import conservacion_urbana as CU, estado_redes as ER, ferias_vivas as F
from juego.entidades import Jugador
from pruebas.test_182_trucos import _partida


def llegar(robot, k):
    p = _partida(robot)
    p.j.dinero = 250
    p.reloj = 590
    p.teletransportar(*ER.punto(p, F.solar(p.dia, k)))
    F.opcion(p).accion()
    elegir(robot, F.cartelera(p)[k]["nombre"])
    return p


def test_gira_y_gps(robot):
    p = _partida(robot)
    fichas = F.cartelera(p)
    assert len(fichas) == 7 and sum(len(f["atracciones"]) for f in fichas.values()) == 25
    for dia in range(1, 10):
        assert {F.solar(dia, k) for k in F.GIRA} == set(F.GIRA)
        assert F.solar(dia, "circo") == "circo"
        assert F.solar(dia, "caravanas") != F.solar(dia + 3, "caravanas")
        assert F.solar(dia, "caravanas") == F.solar(dia + 9, "caravanas")
    p.teletransportar(*ER.punto(p, "atracciones"))
    F.opcion(p).accion()
    elegir(robot, "Feria ambulante")
    assert p.app.pila[-1] is p
    assert p.gps is not None


def test_turno_puesto_y_premios(robot):
    p = llegar(robot, "caravanas")
    elegir(robot, "Reparar una rueda")
    d = F.estado(p)
    assert p.j.dinero == 275
    elegir(robot, "Comprar una ficha")
    assert p.j.dinero == 273
    elegir(robot, "Paseo en caravana")
    robot.tecla(pygame.K_F1)
    for lado in ("Izquierda", "Centro", "Derecha"):
        elegir(robot, lado)
    assert d["cupones"] == 4 and d["fichas"] == 0
    elegir(robot, "Canjear")
    assert d["recuerdos"] == ["caravanas"] and d["cupones"] == 0
    elegir(robot, "Comprar una ficha")
    elegir(robot, "Puesto de comida")
    assert d["fichas"] == 0
    j = Jugador()
    j.de_dict(json.loads(json.dumps(p.j.a_dict())))
    assert j.redes.datos == p.j.redes.datos


def test_equilibrio_memoria_punteria_y_abandono(robot):
    p = llegar(robot, "recinto_ferial")
    elegir(robot, "Comprar cinco")
    d = F.estado(p)
    elegir(robot, "Pesca de patitos")
    robot.tecla(pygame.K_ESCAPE)
    assert d["fichas"] == 5
    elegir(robot, "Pesca de patitos")
    elegir(robot, "Izquierda")
    robot.tecla(pygame.K_ESCAPE)
    assert d["fichas"] == 4 and d["cupones"] == 0
    for nombre in ("Pesca de patitos", "Laberinto de espejos"):
        elegir(robot, nombre)
        juego = p.app.pila[-1]
        antes = d["cupones"]
        for i in juego.serie:
            elegir(robot, F.lados()[i])
        assert d["cupones"] == antes + 4
    robot.tecla(pygame.K_ESCAPE)
    p.teletransportar(*ER.punto(p, "atracciones"))
    elegir(robot, "Parque de atracciones")
    elegir(robot, "Montaña rusa")
    antes = d["cupones"]
    for i in p.app.pila[-1].serie:
        elegir(robot, F.lados()[2 - i])
    assert d["cupones"] == antes + 4


def test_cierre_y_sesion_caducada(robot, monkeypatch):
    p = llegar(robot, "circo_itinerante")
    d = F.estado(p)
    elegir(robot, "Comprar una ficha")
    elegir(robot, "Equilibrio en monociclo")
    p.dia += 3
    robot.tecla(pygame.K_RETURN)
    assert d["fichas"] == 1
    robot.tecla(pygame.K_ESCAPE)
    robot.tecla(pygame.K_ESCAPE)
    p.teletransportar(*ER.punto(p, "circo"))
    monkeypatch.setattr(CU, "abierto", lambda p, k: False)
    elegir(robot, "Circo permanente")
    assert "cerrado" in robot.dicho().lower()
    assert d["fichas"] == 1


def test_excursiones_sin_gastar_tiempo_ni_dinero(robot, monkeypatch):
    p = _partida(robot)
    d = F.estado(p)
    antes = p.j.dinero, p.dia, p.reloj, p.pos(), tuple(p.app.pila)
    n = 0
    for k, ficha in F.cartelera(p).items():
        for a in ficha["atracciones"]:
            texto = F.infancia(p, k)
            assert a["nombre"] in texto and a["escenas"][0] in texto
            n += 1
    assert antes == (p.j.dinero, p.dia, p.reloj, p.pos(), tuple(p.app.pila))
    assert d["fichas"] == n and d["cupones"] == 2*n and not d["puestos"]
    p.cfg["ferias_vivas"] = False
    assert F.infancia(p, "atracciones") == ""
    p.cfg["ferias_vivas"] = True
    monkeypatch.setattr(CU, "abierto", lambda p, k: False)
    assert F.infancia(p, "parque_tematico") == ""
    assert d["fichas"] == n and d["cupones"] == 2*n


def test_taquilla_en_inventario_y_una_paga_al_dia(robot):
    from juego import inventario
    p = _partida(robot)
    p.reloj = 540
    p.teletransportar(*ER.punto(p, "parque_tematico"))
    antes = p.j.dinero
    inventario.abrir(p)
    elegir(robot, "Servicios urbanos, agua")
    elegir(robot, "Parques, ferias y circos")
    elegir(robot, "Parque temático")
    visita = p.app.pila[-1]
    elegir(robot, "Probar los frenos")
    assert p.j.dinero == antes + 30
    visita.turno()
    assert p.j.dinero == antes + 30
    elegir(robot, "Comprar una ficha")
    elegir(robot, "Tren de la mina")
    actividad = p.app.pila[-1]
    atrasada = actividad.opciones[0].accion
    atrasada()
    atrasada()
    assert actividad.n == 1
    assert F.estado(p)["partidas"] == 1
    robot.tecla(pygame.K_ESCAPE)
    robot.tecla(pygame.K_ESCAPE)
    visita.turno()
    assert p.j.dinero == antes + 25
