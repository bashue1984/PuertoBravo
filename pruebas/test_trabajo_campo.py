"""Del encuentro a la emisión, incluido el viaje entre cuerpos, destinos y épocas."""
import json

import pygame

from juego import cuaderno_campo as C, emisiones_campo as TV, menus_juego, estado_redes as ER
from juego import trabajo_campo as T, estudio_natural
from juego.entidades import Persona
from pruebas.test_arena_aurora import _entrar, _pulsar
from pruebas.test_comunidades import elegir, fila
from pruebas.test_cronicas_mundo import tomo
from pruebas.test_historica import partida, pasado, ir
from pruebas.test_hogar_aurora import tripulacion
from pruebas.test_orbita import visitar


def _salir(robot, veces=1):
    for _ in range(veces):
        robot.tecla(pygame.K_ESCAPE)


def _abrir(robot):
    robot.tecla(pygame.K_m)
    elegir(robot, "Investigación de campo")


def test_desde_el_movil_hasta_ambos_canales(robot):
    p = partida(robot)
    p.teletransportar(*ER.punto(p, "selva"))
    _abrir(robot)
    elegir(robot, "Filmar un documental")
    elegir(robot, "Erosión del suelo")
    elegir(robot, "Erosión del suelo")
    assert len(C.registros(p)) == 1 and "Ya consta" in robot.dicho()
    _salir(robot)
    elegir(robot, "Estudiar el entorno")
    elegir(robot, "Tiempo y tendencias")
    _salir(robot)
    elegir(robot, "Montar un documental")
    elegir(robot, "Apunte. Tiempo")
    elegir(robot, "Terminar el montaje")
    assert not TV.obras(p, False) and "Incluye" in robot.dicho()
    elegir(robot, "Filmación. Erosión")
    elegir(robot, "Terminar el montaje")
    assert not TV.obras(p)
    obra, = TV.obras(p, False)
    assert [C.registros(p)[k]["clase"] for k in obra["tomas"]] == ["nota", "pelicula"]
    elegir(robot, "Publicar por cuenta propia")
    assert TV.obras(p) == [obra]
    _salir(robot, 3)
    assert p.app.pila[-1] is p
    p.sis.emisoras_locales.abrir()
    elegir(robot, "Radio. Documentales de campo")
    elegir(robot, obra["nombre"])
    s = p.app.pila[-1]
    assert isinstance(s, TV.Programa)
    robot.tecla(pygame.K_RETURN)
    assert "Desde" in robot.dicho() and "Tiempo y tendencias" in robot.dicho()
    robot.tecla(pygame.K_RETURN)
    assert "Erosión" in robot.dicho()
    _salir(robot, 2)
    elegir(robot, "Televisión. Documentales de campo")
    elegir(robot, obra["nombre"])
    robot.tecla(pygame.K_RETURN)
    assert "Plano 1" in robot.dicho()
    _salir(robot, 3)
    assert p.app.pila[-1] is p
    robot.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    assert TV.obras(robot.p)[0]["tomas"] == obra["tomas"]


def test_muestras_ventas_y_donacion_una_sola_vez(robot):
    p = partida(robot)
    antes = p.j.dinero
    _abrir(robot)
    elegir(robot, "Muestras de ADN")
    elegir(robot, "ADN de Persona voluntaria")
    elegir(robot, "ARN de Persona voluntaria")
    _salir(robot)
    elegir(robot, "Archivo de campo")
    elegir(robot, "Muestra. ADN de")
    elegir(robot, "Vender los derechos")
    vieja = fila(p, "Academia de ciencias").accion
    elegir(robot, "Academia de ciencias")
    saldo = p.j.dinero
    assert saldo > antes and "Cesión" in fila(p, "Cesión a Academia").texto
    vieja()
    assert p.j.dinero == saldo
    _salir(robot)
    elegir(robot, "Muestra. ARN de")
    elegir(robot, "Donar para su publicación")
    elegir(robot, "Museo de los primeros")
    assert p.j.dinero == saldo and all(f["editor"] for f in C.registros(p).values())
    assert {f["importe"] for f in C.registros(p).values()} == {0, saldo - antes}


def test_excavacion_desde_el_movil_y_cambio_de_vida(robot):
    p = partida(robot)
    _abrir(robot)
    elegir(robot, "Excavaciones arqueológicas")
    elegir(robot, "Muelle de las Tres Mareas")
    elegir(robot, "Excavar al este")
    elegir(robot, "Sirena de mano")
    assert len(C.registros(p)) == 1
    _salir(robot, 4)
    assert p.app.pila[-1] is p
    pasado(p)
    _abrir(robot)
    elegir(robot, "Filmar un documental")
    elegir(robot, "Erosión del suelo")
    _salir(robot, 3)
    historic = list(C.registros(p).values())[-1]
    assert historic["anio"] == 1929
    precio = C.valor(p, historic, C.lugar(p))
    ir(p, "casa_abuela")
    assert len(C.registros(p)) == 2 and C.valor(p, historic, C.lugar(p)) > precio


def test_expedicion_roma_y_muestras_prehistoricas(robot):
    p = tomo(robot)
    elegir(robot, "Roma, año")
    elegir(robot, "Investigación de campo")
    elegir(robot, "Muestras de ADN")
    elegir(robot, "ADN de Persona voluntaria")
    assert list(C.registros(p).values())[0]["anio"] == 410
    _salir(robot, 3)
    elegir(robot, "Antes de la talla")
    elegir(robot, "Investigación de campo")
    elegir(robot, "Muestras de ADN")
    assert not any("Persona voluntaria" in o.texto for o in p.app.pila[-1].opciones)
    toma = next(o for o in p.app.pila[-1].opciones if o.texto.startswith("ARN de "))
    elegir(robot, toma.texto)
    assert len(C.registros(p)) == 2
    primero, segundo = C.registros(p).values()
    assert C.valor(p, segundo, C.lugar(p)) > C.valor(p, primero, C.lugar(p))


def test_aurora_destinos_y_retirada_sin_violencia(robot):
    p = tripulacion(robot)
    elegir(robot, "Viajar a Aurora")
    s = p.app.pila[-1]
    robot.tecla(pygame.K_t)
    visitar(robot, s, 1)
    visitar(robot, s, 4)
    _salir(robot)
    elegir(robot, "Investigación de campo")
    elegir(robot, "Muestras de ADN")
    elegir(robot, "ADN de Rival humano")
    elegir(robot, "ARN de Rival alienígena")
    _salir(robot, 2)
    elegir(robot, "Reanudar la misión")
    assert p.app.pila[-1].clave == "diques"
    _salir(robot, 2)
    assert p.app.pila[-1] is p
    for f in C.registros(p).values():
        assert f["mapa"] == "aurora"
        assert C.valor(p, f, C.lugar(p)) > C.valor(p, f, C.lugar(p, 2186, True))
    C.encuentro(p, "bestia", True, "arena")
    _abrir(robot)
    elegir(robot, "Muestras de ADN")
    elegir(robot, "ADN de Criatura rival")
    assert len(C.registros(p)) == 3


def test_precio_del_futuro_y_cierre_de_opciones(robot):
    p = partida(robot)
    tema = estudio_natural.temas(p, 2186)[0]
    assert C.guardar(p, C.lugar(p, 2186), tema, "pelicula")
    f, = C.registros(p).values()
    assert C.valor(p, f, C.lugar(p)) > C.valor(p, f, C.lugar(p, 2186))
    _abrir(robot)
    elegir(robot, "Filmar un documental")
    vieja = fila(p, "Erosión del suelo").accion
    p.cfg["estudios_campo"] = False
    vieja()
    assert len(C.registros(p)) == 1 and not T.opciones(p)
    _salir(robot, 3)
    p.cfg["estudios_campo"] = True
    p.cfg["excavaciones"] = p.cfg["muestras_epocas"] = False
    menus_juego.movil(p)
    elegir(robot, "Investigación de campo")
    assert not any(o.texto.startswith(("Muestras", "Excavaciones")) for o in p.app.pila[-1].opciones)


def test_venta_a_un_naturalista_de_la_calle_y_limite_por_obra(robot):
    p = partida(robot)
    x, y = p.pos()
    comprador = Persona("civil", x, y, "Aroa")
    rival = Persona("enemigo", x, y, "Arturo")
    rival.hostil = True
    p.personas[:] = [comprador, rival]
    _abrir(robot)
    elegir(robot, "Muestras de ADN")
    elegir(robot, "ADN de Rival humano")
    _salir(robot)
    elegir(robot, "Archivo de campo")
    elegir(robot, "Muestra. ADN de Rival")
    elegir(robot, "Vender los derechos")
    assert not any("Arturo" in o.texto for o in p.app.pila[-1].opciones)
    saldo = p.j.dinero
    elegir(robot, "Coleccionista local, Aroa")
    f, = C.registros(p).values()
    assert p.j.dinero > saldo and f["editor"] == "Coleccionista local, Aroa"
    assert not C.ceder(p, f, C.lugar(p, 2186, True), "museo", False)


def test_ficha_de_criatura_al_terminar_el_duelo(robot):
    p = partida(robot)
    _entrar(robot, p)
    elegir(robot, "Bestias de la marea")
    _pulsar(robot, "ccr")
    rivales = list(C.archivo(p)["encuentros"].values())
    assert len(rivales) == 1 and rivales[0]["rival"] == "bestia" and rivales[0]["mapa"] == "aurora"
