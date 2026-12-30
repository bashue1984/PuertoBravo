"""Patrocinios del festival desde partidas jugadas con el teclado y sus cuentas guardadas."""
import copy
import json

import pygame

from ayudas import al_juego
from juego import ingresos_juegos as I
from juego.formato import euros
from pruebas.test_comunidades import elegir, fila
from pruebas.test_cronicas_mundo import tomo
from pruebas.test_festival import abrir, aurora, terminar, volver
from pruebas.test_historica import _poner, partida


def _cuentas(p):
    return (p.j.dinero, p.j.stats["dinero_ganado"], p.alc_l("puerto_bravo")["arcas"],
            p.j.cajas.get("pb_emisora"), copy.deepcopy(p.j.redes.datos.get("patrocinios")))


def _jugar_ecos(robot, acertar):
    m = robot.p.app.pila[-1]
    assert m.f["id"] == "plaza_palmas"
    for paso, sonido in enumerate(m.estado["secuencia"]):
        assert m.estado["paso"] == paso and not m.final
        m.i = (sonido + (0 if acertar else 1)) % 3
        ultima = m.opciones[m.i].accion
        robot.tecla(pygame.K_RETURN)
    assert m.final
    return ultima


def test_reparto_real_una_vez_y_consultas_tras_guardar(robot):
    p = partida(robot, patrocinios_juegos="festival")
    p.alc_l("puerto_bravo")["arcas"] = 1200
    p.j.propiedades.append("pb_emisora")
    p.j.cajas["pb_emisora"] = 19
    antes = _cuentas(p)
    sede = abrir(robot)
    elegir(robot, "Ingresos")
    assert fila(p, "Termina una competición patrocinada")
    volver(robot)
    assert _cuentas(p) == antes
    elegir(robot, "Juegos de plaza")
    elegir(robot, "Ecos del refugio")
    m = p.app.pila[-1]
    ultima = _jugar_ecos(robot, True)
    assert "Patrocinio" in m.final and euros(20) in m.final
    saldo = _cuentas(p)
    assert saldo[:4] == (antes[0] + 20, antes[1] + 20, 1216, 31)
    pagos = saldo[4]["noticias"][0]["pagos"]
    assert pagos == dict(jugador=20, local=0, rival=12, personal=8, comunidad=16,
                         radio_noticias=4, tv_noticias=4, radio_juegos=8, tv_juegos=8)
    assert saldo[4]["totales"] == saldo[4]["sedes"]["puerto_bravo"] == dict(pagos, eventos=1)
    ultima()
    m.terminar("victoria")
    elegir(robot, "Escuchar la situación")
    elegir(robot, "Escuchar las reglas")
    elegir(robot, "Jugar de nuevo")
    otra = p.app.pila[-1]
    robot.tecla(pygame.K_RETURN)
    pendiente = otra.opciones[0].accion
    volver(robot, 2)
    pendiente()
    otra.terminar("victoria")
    assert sede.marcas["plaza_palmas"] == {"total": 1, "victoria": 1}
    assert _cuentas(p) == saldo
    al_juego(robot)
    robot.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    p = robot.p
    assert _cuentas(p) == saldo
    abrir(robot, pygame.K_m)
    elegir(robot, "Ingresos")
    assert "Ecos del refugio" in robot.dicho()
    for opcion in ("Último reparto", "Ingresos en Puerto Bravo", "Todas las sedes"):
        elegir(robot, opcion)
        assert euros(80) in fila(p, "Total distribuido").texto
        assert euros(20) in fila(p, "Tu parte").texto
        assert euros(8) in fila(p, "Juegos en televisión").texto
        assert euros(4) in fila(p, "Noticias de radio").texto
        robot.tecla(pygame.K_RETURN)
        volver(robot)
    assert len(I.boletines(p, "noticias")) == len(I.boletines(p, "juegos")) == 1
    assert not I.boletines(p, "deportes")
    assert _cuentas(p) == saldo


def test_perder_normalmente_cobra_pero_la_practica_no_y_ganar_con_el_truco_si(robot):
    p = partida(robot, patrocinios_juegos="todos")
    sede = abrir(robot)
    elegir(robot, "Juegos de plaza")
    elegir(robot, "Ecos del refugio")
    dinero = p.j.dinero
    _jugar_ecos(robot, False)
    assert p.j.dinero == dinero + 12
    antes = _cuentas(p)
    _poner(p, "practicar_al_perder")
    elegir(robot, "Jugar de nuevo")
    final = _jugar_ecos(robot, False)
    final()
    assert "práctica" in robot.dicho() and "Patrocinio" not in p.app.pila[-1].final
    assert _cuentas(p) == antes
    elegir(robot, "Jugar de nuevo")
    _jugar_ecos(robot, True)
    assert sede.marcas["plaza_palmas"] == {"total": 3, "derrota": 1, "practica": 1, "victoria": 1}
    assert p.j.dinero == dinero + 12 + 20
    assert _cuentas(p)[4]["totales"]["eventos"] == 2


def test_desactivar_patrocinios_mantiene_marcadores_y_no_paga(robot):
    p = partida(robot, patrocinios_juegos="no")
    antes = _cuentas(p)
    sede = abrir(robot)
    assert not any(o.texto == "Ingresos" for o in sede.opciones)
    elegir(robot, "Deportes del mundo")
    elegir(robot, "Kabaddi")
    m = terminar(robot)
    assert "Patrocinio" not in m.final
    assert sede.marcas["kabaddi"]["total"] == 1
    assert _cuentas(p) == antes and not I.boletines(p, "noticias")


def test_roma_y_aurora_cobran_sin_tocar_la_caja_ni_las_arcas_de_puerto_bravo(robot):
    p = tomo(robot)
    p.cfg["patrocinios_juegos"] = "festival"
    p.j.propiedades.append("pb_emisora")
    p.j.cajas["pb_emisora"] = 36
    p.alc_l("puerto_bravo")["arcas"] = 7300
    dinero = p.j.dinero
    elegir(robot, "Roma, año")
    elegir(robot, "Deportes, juegos y culturas")
    elegir(robot, "Tableros y juegos")
    elegir(robot, "Juego real de Ur")
    terminar(robot)
    arcas = _cuentas(p)
    assert arcas[2:4] == (7300, 36)
    roma = arcas[4]["sedes"]["410"]
    assert roma["comunidad"] == 16 and roma["radio_juegos"] == 8
    assert roma["jugador"] in (12, 16, 20) and p.j.dinero == dinero + roma["jugador"]
    al_juego(robot)
    aurora(p)
    elegir(robot, "Deportes, juegos y culturas")
    elegir(robot, "Deportes de Aurora")
    elegir(robot, "Remo de las campanas")
    terminar(robot)
    saldo = _cuentas(p)
    assert saldo[2:4] == (7300, 36)
    libro = saldo[4]
    assert set(libro["sedes"]) == {"410", "aurora"} and libro["sedes"]["410"] == roma
    planeta = libro["sedes"]["aurora"]
    assert planeta["comunidad"] == 20 and planeta["tv_deportes"] == 10
    assert planeta["jugador"] in (15, 20, 25)
    assert p.j.dinero == dinero + roma["jugador"] + planeta["jugador"]
    assert libro["totales"]["eventos"] == 2 and libro["totales"]["comunidad"] == 36
    volver(robot, 2)
    elegir(robot, "Ingresos")
    elegir(robot, "Ingresos en Aurora")
    assert euros(100) in fila(p, "Total distribuido").texto
    volver(robot)
    elegir(robot, "Todas las sedes")
    assert euros(180) in fila(p, "Total distribuido").texto
    assert _cuentas(p) == saldo
