"""Rondas por calle, cortes locales y turnos independientes del capítulo."""
import json

import pygame

from juego import alumbrado as L, ecologia_local as EL, redes_urbanas as R
from pruebas.test_182_trucos import _poner
from pruebas.test_comunidades import elegir, fila
from pruebas.test_cronicas_mundo import tomo
from pruebas.test_historica import partida, pasado


def test_la_luz_publica_y_el_suministro_privado(robot):
    p = partida(robot, apagones=True)
    p.reloj = 12 * 60
    assert L.ronda(p) and all(not f["encendida"] for f in L.ronda(p))
    p.reloj = 23 * 60
    assert all(f["encendida"] and f["ficha"]["id"] == "led" for f in L.ronda(p))
    a = p.j.apagones
    a.barrio = p.mundo.barrio(*L.ronda(p)[0]["xy"])["id"]
    a.mapa = p.mundo.id
    a.desde = p.dia * 1440 + p.reloj
    a.hasta = a.desde + 10
    luces = L.ronda(p)
    assert luces[0]["corte"] and not luces[0]["encendida"]
    assert any(f["encendida"] for f in luces)
    p.reloj += 11
    _poner(p, "electricidad_infinita")
    R.averias(p)[:] = ["linea"]
    assert all(f["corte"] and not f["encendida"] for f in L.ronda(p))
    R.averias(p).clear()
    assert all(f["encendida"] for f in L.ronda(p))
    p.cfg["alumbrado"] = False
    assert not L.cerca(p) and not L.opcion(p, lambda: True)


def test_dos_rondas_pago_unico_y_persistencia(robot):
    p = partida(robot)
    pasado(p)
    p.reloj = 18 * 60
    luces = L.ronda(p)
    puesto = L._puesto(luces)
    assert puesto and not puesto["encendida"] and puesto["ficha"]["id"] == "gas"
    assert any(f["ficha"]["id"] == "electrica" for f in luces)
    p.j.x, p.j.y = puesto["xy"]
    p.donde()
    assert "farolero" in robot.dicho()
    robot.tecla(pygame.K_i)
    elegir(robot, "Servicios urbanos, agua")
    elegir(robot, "Alumbrado de las calles")
    anterior = fila(p, "Ayudar al farolero").accion
    saldo = p.j.dinero
    elegir(robot, "Ayudar al farolero")
    anterior()
    assert p.j.dinero == saldo + 8 and L.ronda(p)[0]["encendida"]
    robot.tecla(pygame.K_ESCAPE)
    robot.tecla(pygame.K_ESCAPE)
    robot.tecla(pygame.K_ESCAPE)
    robot.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    p = robot.p
    assert L.ronda(p)[0]["encendida"] and not L._trabajar(p, None, puesto)
    p.reloj = 23 * 60
    R.averias(p)[:] = ["linea"]
    assert all(f["encendida"] == (f["ficha"]["id"] == "gas") for f in L.ronda(p))
    p.dia += 1
    p.reloj = 6 * 60
    punto = L._puesto(L.ronda(p))
    assert punto["encendida"] and not punto["noche"]
    p.j.x, p.j.y = punto["xy"]
    assert L._trabajar(p, None, punto) and not L.ronda(p)[0]["encendida"]
    p.reloj = 9 * 60
    assert not any(f["encendida"] for f in L.ronda(p))


def test_aceite_en_roma_y_turnos_independientes(robot):
    p = tomo(robot)
    antes = p.dia, p.reloj, p.pos()
    elegir(robot, "Roma, año")
    elegir(robot, "Servicios de la época")
    e = EL.Paraje(p, 410)
    elegir(robot, "Alumbrado de las calles")
    assert L._puesto(L.ronda(p, e))["ficha"]["id"] == "aceite"
    elegir(robot, "Ayudar al farolero")
    assert L.ronda(p, e)[0]["encendida"]
    robot.tecla(pygame.K_ESCAPE)
    for _ in range(4):
        elegir(robot, "Esperar un turno local")
    assert not L._puesto(L.ronda(p, e))
    assert antes == (p.dia, p.reloj, p.pos())


def test_todas_las_localidades_tienen_luz_en_tierra(robot):
    p = partida(robot)
    for m in p.mapas.values():
        p.mundo = m
        if m.tipo not in ("mar", "interior", "recinto"):
            assert L.ronda(p) and L.opcion(p, lambda: True)
        else:
            assert not L.ronda(p)


def test_gps_del_farolero_y_distancia_real(robot):
    p = partida(robot)
    pasado(p)
    p.reloj = 18 * 60
    puesto = L._puesto(L.ronda(p))
    destino = puesto["xy"]
    p.j.x, p.j.y = destino[0], destino[1] + 16
    robot.tecla(pygame.K_i)
    elegir(robot, "Servicios urbanos, agua")
    elegir(robot, "Alumbrado de las calles")
    saldo = p.j.dinero
    elegir(robot, "Ayudar al farolero")
    assert p.j.dinero == saldo and "doce metros" in robot.dicho()
    elegir(robot, puesto["lugar"] + ". ")
    assert p.gps["dest"] == destino
    p.teletransportar(*p.gps["dest"])
    elegir(robot, "Ayudar al farolero")
    assert p.j.dinero == saldo + 8
