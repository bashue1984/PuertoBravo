"""Los atajos reales comparten Q, Tab y B sin adivinar otra identidad."""
import copy
import math

import pygame
import pytest

from juego import seleccion_robo as S, target_conversion as T, vehicle_conversion as V
from juego import teclado, trucos_mundo as TM
from juego.entidades import Objeto, Persona
from juego.pantallas import Viaje
from pruebas.test_182_trucos import _partida, _poner
from pruebas.test_cheats_conversion import _subir
from pruebas.test_robo_seleccion import elegir


def inicio(robot, montado=False):
    p = _partida(robot, sin_policia=True, vida_realista=False)
    _poner(p, "convertir_vehiculo", "teletransporte_u", "categorias_objetivo")
    p.objetos.clear()
    propio = _subir(p) if montado else None
    return p, propio


def vender(robot):
    robot.tecla(pygame.K_BACKQUOTE, pygame.KMOD_SHIFT, unicode="¬")


@pytest.mark.parametrize("via", ["q", "tab", "b"])
@pytest.mark.parametrize("clase", ["persona", "vehiculo", "objeto"])
@pytest.mark.parametrize("montado", [False, True])
def test_conversion_sigue_eleccion_real_a_pie_o_a_bordo(robot, via, clase, montado):
    p, propio = inicio(robot, montado)
    x, y = p.pos()
    if clase == "persona":
        o = Persona("civil", x + 15, y, "Elegido")
        p.personas.append(o)
    elif clase == "vehiculo":
        o = p.crear_vehiculo("furgoneta", x + 15, y, 0, "aparcado")
    else:
        o = Objeto("dinero", "Elegido", x + 15, y)
        o.valor = 31
        p.objetos.append(o)
    automatico = Persona("civil", x + 35, y, "Objetivo automático")
    p.personas.append(automatico)
    elegir(robot, o, via)
    # Los subsistemas pueden cambiar objetivo/GPS sin una nueva elección.
    p.objetivo = automatico
    p.fijar_gps(automatico.x, automatico.y, automatico.nombre,
                cosa=automatico, sigue=automatico, callar=True)
    saldo, precio = p.j.dinero, T.valor(p, o)
    vender(robot)
    assert getattr(o, "_convertido", False) and automatico in p.personas
    assert not getattr(automatico, "_convertido", False)
    assert p.j.veh is propio and p.j.dinero == saldo + precio
    if propio is not None:
        assert propio in p.vehiculos and not propio.muerto
    vender(robot)
    assert p.j.veh is propio and p.j.dinero == saldo + precio
    if propio is not None:
        assert not propio.muerto


@pytest.mark.parametrize("via", ["q", "tab", "b"])
@pytest.mark.parametrize("montado", [False, True])
@pytest.mark.parametrize("alias", [False, True])
def test_teletransporte_sigue_eleccion_y_conserva_motor_y_ocupante(robot, via, montado, alias):
    p, propio = inicio(robot, montado)
    x, y = p.pos()
    o = Persona("civil", *p.mundo.punto_libre(x + 40, y), "Destino elegido")
    automatico = Persona("civil", *p.mundo.punto_libre(x - 40, y), "Automático")
    p.personas += [o, automatico]
    elegir(robot, o, via)
    p.objetivo = automatico
    p.fijar_gps(automatico.x, automatico.y, automatico.nombre, cosa=automatico, callar=True)
    if propio is not None:
        propio.motor_apagado = True
    saldo = p.j.dinero
    robot.tecla(pygame.K_u if alias else pygame.K_BACKQUOTE,
                 pygame.KMOD_SHIFT if alias else 0)
    assert math.dist(p.pos(), (o.x, o.y)) < 2
    assert math.dist(p.pos(), (automatico.x, automatico.y)) > 10
    assert p.j.veh is propio and p.j.dinero == saldo and not o.muerto
    if propio is not None:
        assert propio.motor_apagado and not propio.muerto


@pytest.mark.parametrize("accion", ["venta", "teletransporte"])
@pytest.mark.parametrize("cambio", ["retirado", "cuerpo", "mapa"])
def test_seleccion_caducada_nunca_usa_vehiculo_ni_gps_alternativos(robot, accion, cambio):
    p, propio = inicio(robot, True)
    o = Persona("civil", propio.x + 10, propio.y, "Anterior")
    p.personas.append(o)
    elegir(robot, o, "tab")
    p.objetivo = None
    p.fijar_gps(*p.mundo.punto_libre(propio.x + 80, propio.y), "Otro destino", callar=True)
    if cambio == "retirado":
        p.personas.remove(o)
    elif cambio == "cuerpo":
        p.j.comunidad.ciclo_vida["jugador"] = copy.deepcopy(p.j.comunidad.ciclo_vida["jugador"])
    else:
        p.eventos.emitir("antes_cambiar_mapa")
    assert S.estado(p) == (True, None)
    saldo, pos = p.j.dinero, p.pos()
    vender(robot) if accion == "venta" else robot.tecla(pygame.K_BACKQUOTE)
    assert p.j.dinero == saldo and p.pos() == pos and p.j.veh is propio and not propio.muerto


def test_sin_eleccion_conversion_ignora_objetivo_automatico_y_teletransporte_usa_gps(robot):
    p, propio = inicio(robot, True)
    o = Persona("civil", *p.mundo.punto_libre(propio.x + 40, propio.y), "GPS")
    p.personas.append(o)
    p.objetivo = o
    p.fijar_gps(o.x, o.y, o.nombre, cosa=o, callar=True)
    assert S.estado(p) == (False, None)
    robot.tecla(pygame.K_BACKQUOTE)
    assert p.j.veh is propio and math.dist(p.pos(), (o.x, o.y)) < 2
    saldo, precio = p.j.dinero, V.quote(p, propio)
    vender(robot)
    assert propio.muerto and p.j.veh is None and p.j.dinero == saldo + precio
    assert o in p.personas and not getattr(o, "desaparecido", False)


def test_sin_eleccion_a_pie_no_convierte_objetivo_automatico(robot):
    p, _ = inicio(robot)
    o = Persona("civil", p.j.x + 3, p.j.y, "No elegido")
    p.personas.append(o)
    p.objetivo = o
    p.fijar_gps(o.x, o.y, o.nombre, cosa=o, callar=True)
    saldo = p.j.dinero
    vender(robot)
    assert o in p.personas and not getattr(o, "desaparecido", False) and p.j.dinero == saldo


@pytest.mark.parametrize("caducado", [False, True])
def test_eleccion_antes_de_viaje_publico_no_convierte_el_viaje(robot, caducado):
    p, _ = inicio(robot)
    o = Objeto("dinero", "Paquete", p.j.x + 4, p.j.y)
    o.valor = 19
    p.objetos.append(o)
    elegir(robot, o, "tab")
    if caducado:
        p.objetos.remove(o)
    llegadas = []
    pantalla = Viaje(p.app, 30, lambda: llegadas.append(True), destino="Destino", medio="tren")
    p.app.abrir(pantalla)
    saldo = p.j.dinero
    vender(robot)
    assert not pantalla.hecho and p.app.pila[-1] is pantalla and not llegadas
    assert p.j.dinero == saldo + (0 if caducado else 19)


@pytest.mark.parametrize("volador", [False, True])
def test_backtick_reasignado_y_tab_conservan_altura_fase_y_motor(robot, volador):
    p, _ = inicio(robot)
    v = _subir(p, "sedan" if volador else "helicoptero")
    if volador:
        _poner(p, "volar_con_cualquiera")
        TM.volar_sincronizar(p)
    p.vuelo_prep(v)
    v.motor_apagado = True
    v.fase, v.alt = "vuelo", 88.
    o = Objeto("dinero", "Boya elegida", v.x + 35, v.y + 20)
    p.objetos.append(o)
    elegir(robot, o, "tab")
    teclado.cambiar(p.cfg, pygame.K_BACKQUOTE, pygame.K_F8)
    robot.tecla(pygame.K_F8)
    assert p.pos() == (o.x, o.y) and p.j.veh is v
    assert (v.motor_apagado, v.fase, v.alt) == (True, "vuelo", 88.)
    antes = p.pos()
    o.x += 20
    p.app.evento_tecla(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_F8, mod=0, repeat=True))
    assert p.pos() == antes


@pytest.mark.parametrize("caducado", [False, True])
@pytest.mark.parametrize("tipo", ["publico", "tranvia", "crucero", "cabina"])
def test_seleccion_explicita_en_trayecto_no_llega_al_destino_anterior(robot, tipo, caducado):
    from juego import transporte
    from juego.pantallas import LineaTranvia
    from juego.vuelo_pantalla import Crucero
    from pruebas.test_cheats_ferrocarril import _servicio
    if tipo == "cabina":
        p, pantalla = _servicio(robot, "pasajeros")
        _poner(p, "teletransporte_u", "categorias_objetivo")
        propio = p.j.veh
    else:
        p, propio = inicio(robot)
    x, y = p.pos()
    o = Persona("civil", *p.mundo.punto_libre(x + 30, y), "Selección anterior al viaje")
    p.personas.append(o)
    if tipo == "cabina":
        # La cabina no tiene selector Q: preparar la misma elección nativa que
        # se conserva cuando se entra desde la calle, sin reemplazar la cabina.
        p.tru()["cat_objetivo"] = "personas"
        for _ in range(100):
            p.fijar(any_=True)
            if S.obtener_seleccion(p) is o:
                break
        assert S.obtener_seleccion(p) is o
    else:
        elegir(robot, o, "tab")
    llegadas, tranvia = [], None
    if tipo == "publico":
        pantalla = Viaje(p.app, 30, lambda: llegadas.append(True), destino="Destino antiguo", medio="tren")
    elif tipo == "tranvia":
        paradas = p.mundo.linea_tranvia()
        transporte.preparar(p)
        tranvia = transporte.subir(p, paradas[0])
        pantalla = LineaTranvia(p.app, paradas, lambda *a: llegadas.append(a))
    elif tipo == "crucero":
        p.cfg["vuelo_real"] = True
        p.app.vuelo_en_pruebas = True
        propio = _subir(p, "helicoptero")
        destino = next(d for d in p.vuelo_destinos(propio) if d["mapa"].id != p.mundo.id)
        pantalla = Crucero(p, propio, destino)
    if tipo != "cabina":
        p.app.abrir(pantalla)
    if caducado:
        p.personas.remove(o)
    pos, saldo, mapa = p.pos(), p.j.dinero, p.mundo
    servicios, travesias = p.j.stats.get("servicios", 0), p.j.stats.get("travesias", 0)
    robot.tecla(pygame.K_BACKQUOTE)
    assert not llegadas and p.j.dinero == saldo and p.mundo is mapa and p.j.veh is propio
    assert p.j.stats.get("servicios", 0) == servicios and p.j.stats.get("travesias", 0) == travesias
    if caducado:
        assert not pantalla.hecho and p.app.pila[-1] is pantalla and p.pos() == pos
        if tranvia is not None:
            assert tranvia["a_bordo"]
    else:
        assert pantalla.hecho and pantalla not in p.app.pila and math.dist(p.pos(), (o.x, o.y)) < 2
        if tranvia is not None:
            assert not tranvia["a_bordo"] and tranvia in p.tranvias
        pantalla.cerrado()
        assert not llegadas and p.j.dinero == saldo and math.dist(p.pos(), (o.x, o.y)) < 2
