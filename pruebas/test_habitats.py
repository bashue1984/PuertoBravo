"""Censo con el teclado, trabajos, conservación y persistencia entre días y épocas."""
import json

import pygame

from ayudas import elegir
from juego import ecologia_local as E, estado_redes as ER, habitats
from juego.almacen_industrial import existencias
from juego.entidades import Jugador
from pruebas.test_182_trucos import _partida
from pruebas.test_refugios_epocas import andar


def test_sendas_y_censo(robot):
    p = _partida(robot)
    e = E.Paraje(p)
    planos, puntos = set(), set()
    for k, nombre in habitats.SITIOS.items():
        xy = ER.punto(p, k)
        puntos.add(xy)
        p.teletransportar(*xy)
        origen = p.pos()
        E.abrir(p)
        elegir(robot, str(nombre))
        elegir(robot, "Recorrer la senda")
        ruta = p.app.pila[-1]
        planos.add(tuple(ruta.mapa.items()))
        assert ruta.viajeros.activa()
        robot.tecla(pygame.K_j)
        robot.tecla(pygame.K_F1)
        robot.tecla(pygame.K_TAB)
        for n in range(1, 4):
            assert k not in e.d["censos"]
            andar(robot)
            assert ruta.pos == ruta.puntos[n]
        assert e.d["censos"][k] == p.dia
        antes = e.d["confianza"]
        robot.tecla(pygame.K_RETURN)
        assert e.d["confianza"] == antes
        for _ in range(3):
            robot.tecla(pygame.K_ESCAPE)
        assert p.pos() == origen
    assert len(planos) == len(puntos) == 6


def test_cada_aldea_tiene_su_trabajo(robot):
    p = _partida(robot)
    e = E.Paraje(p)
    saldo = p.j.dinero
    for k in habitats.ALDEAS:
        p.teletransportar(*ER.punto(p, k))
        assert e.cerca_poblado()
        habitats.colaborar(e, k)
        habitats.colaborar(e, k)
    assert e.d["confianza"] == 12
    assert p.j.dinero == saldo + 6 * e.precio("ayuda_poblado")
    p.dia += 1
    habitats.colaborar(e, "volcan")
    assert e.d["confianza"] == 14


def test_reserva_permanente_y_cuadrilla(robot):
    p = _partida(robot)
    p.cfg["fenomenos_locales"] = False
    p.cfg["fauna_poblados"] = False
    e = E.Paraje(p)
    p.j.dinero = 1000
    p.teletransportar(*ER.punto(p, "selva"))
    e.talar(False)
    e.d["poblaciones"]["jaguar"] = 1
    e.contratar()
    assert not habitats.protegida(e, "selva")
    E.abrir(p)
    elegir(robot, "Selva")
    elegir(robot, "Declarar reserva")
    assert not habitats.protegida(e, "selva")
    elegir(robot, "Censar especies")
    saldo = p.j.dinero
    elegir(robot, "Declarar reserva")
    assert habitats.protegida(e, "selva")
    habitats.declarar(e, "selva")
    assert p.j.dinero == saldo - e.precio("reserva_coste")
    antes = dict(existencias(p))
    e.capturar("jaguar", True)
    e.talar(True)
    assert e.actual("jaguar") == 1 and e.d["bosque"] == 96
    p.dia += 1
    E.dia(p)
    E.dia(p)
    assert existencias(p) == antes and e.d["bosque"] == 100
    assert e.actual("jaguar") == 3
    assert not habitats.protegida(E.Paraje(p, 1912), "selva")
    copia = Jugador()
    copia.de_dict(json.loads(json.dumps(p.j.a_dict())))
    assert copia.redes.datos == p.j.redes.datos


def test_epocas_sin_poblados_modernos(robot):
    p = _partida(robot)
    for anio in (-183000000, -150000000, -21000, 1912, 2026, 2300):
        e = E.Paraje(p, anio)
        assert set(e.habitats()) == {f["habitat"] for f in e.fichas.values()}
        if anio < -300000:
            assert not e.cerca_poblado()
            assert not habitats.colaborar(e, "polar")
            assert "poblado" not in e.sitios() and "reserva_natural" not in e.sitios()
        else:
            assert e.cerca_poblado()


def test_centro_de_reservas_dirige_al_lago(robot, monkeypatch):
    p = _partida(robot)
    p.teletransportar(*ER.punto(p, "reserva_natural"))
    destino = []
    monkeypatch.setattr(p, "fijar_gps", lambda x, y, nombre, **args: destino.append((x, y, nombre)))
    monkeypatch.setattr(p, "repetir_gps_suave", lambda: None)
    E.abrir(p)
    elegir(robot, "Centro de reservas naturales")
    elegir(robot, "Zona sin proteger. Lago")
    assert p.app.pila[-1] is p
    assert destino == [(*ER.punto(p, "lago"), habitats.SITIOS["lago"])]


def test_plano_inaccesible_no_impide_el_censo(robot, monkeypatch):
    from juego import rutas_habitat
    p = _partida(robot)
    e = E.Paraje(p)
    ruta = rutas_habitat.plano(e, "cueva")
    monkeypatch.setitem(ruta, "filas", ["0.1#2.3"])
    assert rutas_habitat.plano(e, "cueva") is None
    p.teletransportar(*ER.punto(p, "cueva"))
    E.abrir(p)
    elegir(robot, "Cuevas del Eco")
    elegir(robot, "Censar especies")
    assert e.d["censos"]["cueva"] == p.dia
