"""Una cosecha es la única fuente de raciones para toda la red de restaurantes."""
import json

import pygame

from juego import cuaderno_campo, venta_marisco
from pruebas.test_comunidades import entrar, elegir, fila
from pruebas.test_historica import partida


def test_cosecha_pago_y_menu_caducado(robot):
    p = partida(robot, acuicultura="tranquila", acuicultura_cuidados=False, horarios="nada")
    ac = p.sis.acuicultura
    ac.comprar("gamba")
    assert ac.activo()
    p.j.acuicultura.dia_inicio -= ac.especie("gamba")["dias_engorde"]
    ac.cosechar(restaurantes=True)
    especie, _, raciones, _ = next(venta_marisco.ofertas(p))
    assert especie == "gamba" and raciones > 1
    p.j.salud = 70
    entrar(p, "bar_gaviota")
    elegir(robot, "Pescado y marisco")
    anterior = fila(p, "Arroz con gamba").accion
    saldo = p.j.dinero
    elegir(robot, "Arroz con gamba")
    tras = p.j.dinero
    anterior()
    assert saldo > tras == p.j.dinero and p.j.salud == 82
    assert next(venta_marisco.ofertas(p))[2] == raciones - 1
    robot.tecla(pygame.K_ESCAPE)
    robot.tecla(pygame.K_ESCAPE)
    robot.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    assert next(venta_marisco.ofertas(robot.p))[2] == raciones - 1


def test_ultima_racion_sin_saldo_y_sin_tortugas(robot, monkeypatch):
    p = partida(robot, horarios="nada")
    lonja = cuaderno_campo.archivo(p).setdefault("lonja", {})
    lonja.update(tortuga=1, salmon=1)
    entrar(p, "bar_gaviota")
    elegir(robot, "Pescado y marisco")
    assert not any("tortuga" in o.texto for o in p.app.pila[-1].opciones)
    p.j.salud = 60
    with monkeypatch.context() as m:
        m.setattr(p, "pagar", lambda n: False)
        elegir(robot, "Lomo de salmón")
    assert lonja["salmon"] == 1 and p.j.salud == 60
    elegir(robot, "Lomo de salmón")
    assert lonja == {"tortuga": 1} and p.j.salud == 72
    assert fila(p, "Se ha agotado la cosecha")
