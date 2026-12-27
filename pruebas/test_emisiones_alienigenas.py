"""Radio y televisión de la Asamblea Aurora en los receptores locales."""
import copy

import pygame
import pytest

from juego import emisiones_alienigenas as A, inventario, menus_juego, menus_vida_prot, nave_alienigena
from juego import retransmisiones as R, sistemas
from juego.entidades import Persona
from juego.menus import Menu
from pruebas.test_emisoras_locales import base, elegir


def _alianza(p):
    a = dict(v=1, confianza=130, rescatados=["mirador_puerto", "desguace"], entregados=["faro"],
             miembros={"mirador_puerto": "a", "desguace": "b"}, escoltas=["a"],
             asamblea={"jornadas": 4, "sector": "taller"})
    p.j.comunidad.nucleo["alianza_alienigena"] = a
    return a


def test_radio_movil_lee_hechos_del_mapa_y_actualiza_sin_avanzar_dos_veces(robot):
    p = base(robot)
    menus_juego.movil(p)
    elegir(robot, "Emisoras de locales")
    lista = p.app.pila[-1]
    assert all(o.ayuda for o in lista.opciones if "Aurora" in o.texto)
    antes = p.app.radio._pedido
    elegir(robot, "Radio Aurora")
    assert isinstance(p.app.pila[-1], A.Receptor)
    assert p.mundo.nombre in robot.dicho() and "en la calle, 0" in robot.dicho()
    assert "alianza_alienigena" not in p.j.comunidad.nucleo
    xy, t, reloj, balas = p.pos(), p.t, p.reloj, copy.deepcopy(p.j.armas)
    robot.frames(5, mantener=(pygame.K_UP, pygame.K_SPACE, pygame.K_LCTRL), dt=.03)
    assert p.t == pytest.approx(t + .15) and p.reloj == pytest.approx(reloj + .075)
    assert p.pos() == pytest.approx(xy) and p.j.armas == balas
    a = _alianza(p)
    robot.tecla(pygame.K_RIGHT)
    assert "Rescates, 2" in robot.dicho() and "laboratorio, 1" in robot.dicho() and "130" in robot.dicho()
    a["confianza"] = 170
    robot.tecla(pygame.K_RETURN)
    assert "Confianza en ti, 170" in robot.dicho()
    robot.tecla(pygame.K_RIGHT)
    assert "comunidad, 4" in robot.dicho() and "taller" in robot.dicho()
    robot.tecla(pygame.K_F1)
    assert "Las flechas izquierda y derecha" in robot.dicho()
    robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1] is lista and not p.app.teclas and p.app.radio._pedido == antes


def test_las_dos_emisiones_cuentan_solo_guardias_y_naves_reales(robot):
    p = base(robot)
    a = _alianza(p)
    q = Persona("enemigo", *p.pos(), "Guardia")
    q.tag = "guardia_alienigena"
    p.personas.append(q)
    assert "en la calle, 1" in A.programa(p, False, 0)
    q.muerto = True
    assert "en la calle, 0" in A.programa(p, False, 0)
    v = p.crear_vehiculo(nave_alienigena.ID, *p.pos(), 0, None)
    v.alt = 24
    assert "en la zona, 1. En vuelo, 1" in A.programa(p, True, 0)
    v.muerto = True
    assert "en la zona, 0" in A.programa(p, True, 0)
    assert "núcleo leal, 2. De escolta, 1" in A.programa(p, True, 1)
    for sector in ("taller", "salud", "archivo"):
        a["asamblea"]["sector"] = sector
        assert sector in A.programa(p, True, 2)


@pytest.mark.parametrize("aparato,acceso,canal", [
    ("walkman", "Emisoras de locales por auriculares", "Radio Aurora"),
    (R.TELEVISOR, "Emisoras de locales en el televisor portátil", "Televisión Aurora")])
def test_el_equipo_portatil_exige_el_aparato_correcto_y_cierra_al_perderlo(robot, aparato, acceso, canal):
    p = base(robot)
    p.j.objetos[aparato] = 1
    inventario.multimedia(p)
    elegir(robot, acceso)
    menu = p.app.pila[-1]
    assert [o.texto for o in menu.opciones if "Aurora" in o.texto] == [canal]
    elegir(robot, canal)
    receptor = p.app.pila[-1]
    assert isinstance(receptor, A.Receptor)
    del p.j.objetos[aparato]
    robot.frames(1)
    assert receptor not in p.app.pila and p.app.pila[-1] is menu


def test_el_salon_funciona_sin_movil_y_protege_la_ubicacion(robot, monkeypatch):
    p = base(robot)
    casa = p.lugares["casa_abuela"]
    p.teletransportar(casa.x, casa.y)
    p.entrar_interior(casa)
    interior = sistemas.Interior(p, casa, {})
    p.app.abrir(interior)
    p.cfg["movil_bateria"] = "apaga"
    p.j.movil_vivo.bateria = 0
    assert not A.opciones(p)
    menus_vida_prot.salon(p, interior)
    menu = p.app.pila[-1]
    elegir(robot, "Televisión Aurora")
    receptor = p.app.pila[-1]
    assert isinstance(receptor, A.Receptor)
    visto = []
    monkeypatch.setattr(p, "actualizar", lambda dt: visto.append(R.bajo_techo(p)))
    receptor.actualizar(.1)
    assert visto == [True]
    robot.tecla(pygame.K_BACKSPACE)
    assert p.app.pila[-1] is menu


def test_cambio_de_partida_y_opciones_invalidan_menus_anteriores(robot):
    p = base(robot)
    p.cfg["permitir_trucos"] = True
    p.truco_alternar("directos_portatiles")
    R.menu(p)
    assert any(o.texto == "Radio Aurora" for o in p.app.pila[-1].opciones)
    robot.tecla(pygame.K_ESCAPE)
    menu = Menu(p.app, "Contacto", A.opciones(p))
    p.app.abrir(menu)
    antigua = menu.opciones[0].accion
    p.cfg["emisoras_locales"] = False
    antigua()
    assert not A.opciones(p) and p.app.pila[-1] is menu
    p.cfg["emisoras_locales"] = True
    elegir(robot, "Televisión Aurora")
    receptor = p.app.pila[-1]
    assert isinstance(receptor, A.Receptor)
    p.en_servidor = True
    try:
        receptor.actualizar(.1)
        assert receptor not in p.app.pila and not A.opciones(p)
    finally:
        p.en_servidor = False
    robot.tecla(pygame.K_ESCAPE)
    antigua()
    assert p.app.pila[-1] is p
