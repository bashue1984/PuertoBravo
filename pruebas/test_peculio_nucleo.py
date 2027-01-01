"""El efectivo y el peculio no se mezclan. Las confirmaciones solo se cobran una vez."""
import json

import pygame

from juego import identidad_prision as IP, inventario_npc, menus_charla
from juego.menus import EntradaTexto
from pruebas.test_181_justicia_carcel import _partida, _condenar, _elegir
from pruebas.test_guardias_nucleo import hablar
from pruebas.test_pactos_penal import escena


def anotar(robot, prefijo, cifra, fuente="Efectivo"):
    _elegir(robot, prefijo)
    _elegir(robot, fuente)
    pantalla = robot.app.pila[-1]
    assert isinstance(pantalla, EntradaTexto)
    pantalla.texto = cifra
    robot.tecla(pygame.K_RETURN)


def aceptar(robot):
    m = robot.app.pila[-1]
    assert m.opciones[0].texto.startswith("Cancelar")
    accion = m.opciones[1].accion
    _elegir(robot, "Confirmar")
    accion()


def test_peculio_del_jugador_sin_credito_ni_cargo_doble(robot):
    p = _partida(robot)
    _condenar(robot, p, 40)
    p.j.dinero, p.j.banco = 150, 200
    cuenta = p.jus_preso()
    cuenta["peculio"] = 3
    anotar(robot, "Ingresar en tu peculio", "125")
    robot.tecla(pygame.K_ESCAPE)
    assert (p.j.dinero, p.j.banco, cuenta["peculio"]) == (150, 200, 3)
    anotar(robot, "Ingresar en tu peculio", "100")
    aceptar(robot)
    assert (p.j.dinero, p.j.banco, cuenta["peculio"]) == (50, 200, 103)
    anotar(robot, "Ingresar en tu peculio", "200", "Banco")
    aceptar(robot)
    assert (p.j.dinero, p.j.banco, cuenta["peculio"]) == (50, 0, 303)
    anotar(robot, "Ingresar en tu peculio", "51")
    assert (p.j.dinero, p.j.banco, cuenta["peculio"]) == (50, 0, 303)
    p.jus_liberar(silencio=True)
    assert p.j.dinero == 353


def test_peculio_de_otro_preso_no_compra_libertad(robot):
    p, s, g, otro, q = escena(robot)
    p.j.dinero = 1000400
    dia = p.jus_salida_dia()
    propio = s.ingreso["peculio"]
    ident = q.prision_id
    s.objetivo = q
    robot.tecla(pygame.K_j)
    anotar(robot, "Ingresar en el peculio", "1,000,000")
    aceptar(robot)
    r = IP.expediente(p, ident)
    assert r["peculio"] == 1000000 and p.j.dinero == 400
    assert r["cuerpo"]["estres_social"]["animo"] == 100 and p.jus_confianza(ident) == 100
    assert p.jus_salida_dia() == dia and s.ingreso["peculio"] == propio
    assert not IP.expediente(p, otro.prision_id).get("peculio")
    robot.tecla(pygame.K_ESCAPE)
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    assert IP.expediente(p.app.partida, ident)["peculio"] == 1000000


def test_regalo_en_mano_y_retiro_una_sola_vez(robot):
    p, s, q, otro, _ = escena(robot)
    p.j.dinero, p.j.banco = 1000000, 200
    ident = q.prision_id
    with s.contexto():
        saldo = inventario_npc.preparar(p, q)["dinero"]
    hablar(robot, s, q)
    anotar(robot, "Dar dinero en mano", "999999")
    aceptar(robot)
    r = IP.expediente(p, ident)
    assert not r.get("retiro_cubierto")
    assert p.j.dinero == 1 and q.dinero == saldo + 999999
    anotar(robot, "Dar dinero en mano", "1")
    aceptar(robot)
    assert q.tr_bolsillo["dinero"] == q.dinero == saldo + 1000000
    assert p.j.dinero == 0 and p.j.banco == 200
    assert r["retiro_cubierto"] and not r.get("decision_guardia")
    assert not IP.expediente(p, otro.prision_id).get("regalos_efectivo")
    robot.tecla(pygame.K_ESCAPE)
    datos = json.loads(json.dumps(p.a_dict()))
    p.app.empezar_partida(datos)
    r = IP.expediente(p.app.partida, ident)
    assert r["fisico"]["dinero"] == saldo + 1000000 and r["retiro_cubierto"]


def test_no_cobrar_si_faltan_fondos_o_el_destinatario_se_retira(robot):
    p, s, q, _, interno = escena(robot)
    p.j.dinero = 1000
    hablar(robot, s, q)
    anotar(robot, "Dar dinero en mano", "500")
    p.j.dinero = 499
    aceptar(robot)
    assert p.j.dinero == 499
    anotar(robot, "Dar dinero en mano", "100")
    s.gente.remove(q)
    aceptar(robot)
    assert p.j.dinero == 499 and not IP.expediente(p, q.prision_id).get("regalos_efectivo")


def test_ingreso_por_telefono(robot):
    p, s, g, otro, q = escena(robot)
    p.jus_sumar_confianza(q.prision_id, 100)
    with s.contexto():
        assert p.sis.nucleo.agregar_preso(q.prision_id, q)
    p.j.banco = 405
    menus_charla.conocidos(p)
    _elegir(robot, "Llamar a " + q.nombre)
    anotar(robot, "Ingresar en el peculio", "400", "Banco")
    aceptar(robot)
    assert IP.expediente(p, q.prision_id)["peculio"] == 400
    assert p.j.banco == 5
