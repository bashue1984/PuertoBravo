"""Funciones del laboratorio con las teclas y las pantallas reales de Meridiano."""
import json

import pygame

from juego import alianza_alienigena as AA, magia, programa_llaves as programa, recursos_infinitos as RI
from pruebas.test_182_trucos import _poner
from pruebas.test_comunidades import elegir, fila
from pruebas.test_historica import ir, partida
from pruebas.test_orbita import embarcar, visitar


def saltar(robot, n):
    s = robot.p.app.pila[-1]
    robot.tecla(pygame.K_l)
    elegir(robot, s.nombre(n))
    robot.tecla(pygame.K_BACKQUOTE)
    assert s.pos == s.puntos[n]
    robot.tecla(pygame.K_RETURN)


def accion(robot, nombre):
    robot.tecla(pygame.K_x)
    elegir(robot, nombre)


def test_puerta_y_camara_comparten_el_programa_y_el_guardado(robot):
    p = partida(robot)
    _poner(p, "teletransporte_u")
    p.j.objetos["ganzua"] = 2
    s = embarcar(robot)
    saltar(robot, 5)
    robot.tecla(pygame.K_F1)
    assert "2 8 0 3" in robot.dicho()
    vieja = fila(p, "Usar una ganzúa")
    elegir(robot, "Usar una ganzúa")
    vieja.accion()
    assert p.j.objetos["ganzua"] == 1 and s.d["laboratorio"]
    robot.tecla(pygame.K_ESCAPE)
    accion(robot, "Sintetizador")
    assert s.d["energia"] == 80
    robot.tecla(pygame.K_RETURN)
    elegir(robot, "Entrar en animación suspendida")
    assert s.d["energia"] == 100 and s.d["reposo"]
    robot.tecla(pygame.K_RETURN)
    assert not any(o.texto.startswith("Entrar en") for o in p.app.pila[-1].opciones)
    robot.tecla(pygame.K_ESCAPE)
    saltar(robot, 3)
    piezas = RI.disponible(p, "piezas")
    orden = fila(p, "Instalar el programa")
    elegir(robot, "Instalar el programa")
    orden.accion()
    assert programa.instalado(p) and RI.disponible(p, "piezas") == piezas - 2
    robot.tecla(pygame.K_ESCAPE)
    saltar(robot, 1)
    saltar(robot, 4)
    assert s.clave == "remolcador" and not s.d.get("reposo") and not s.d.get("laboratorio")
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict(), allow_nan=False)))
    robot.app.pila[:] = [robot.p]
    s = embarcar(robot)
    saltar(robot, 5)
    elegir(robot, "Usar el programa de llaves")
    assert robot.p.j.objetos["ganzua"] == 1
    assert s.d["patrulla"]["humano"]["pos"] == [0, 4]
    elegir(robot, "Entrar en animación suspendida")
    assert s.d["patrulla"]["humano"]["pos"] == [1, 4] and s.d["salud"] == 100


def test_nova_y_eco_no_cuentan_la_baja_dos_veces(robot):
    p = partida(robot)
    ir(p, "mirador_puerto")
    assert AA.rescatar(p, "mirador_puerto")
    _poner(p, "teletransporte_u", "baterias_infinitas")
    s = embarcar(robot)
    for _ in range(3):
        robot.tecla(pygame.K_t)
        saltar(robot, 2)
        saltar(robot, 1)
        saltar(robot, 4)
    assert len(s.patrulla) == 2 and not s.d.get("baja")
    accion(robot, "Reconstruir")
    assert "Una tregua" in robot.dicho()
    robot.tecla(pygame.K_ESCAPE)
    accion(robot, "Criogénesis")
    robot.tecla(pygame.K_DOWN)
    assert s.d["hielo"] == 3 and s.patrulla["humano"]["pos"] == [0, 4]
    # En el puerto, una pared obliga a rodear la esquina del muelle.
    assert len(s.ruta("humano")) == 5
    robot.tecla(pygame.K_DOWN)
    robot.tecla(pygame.K_SPACE)
    robot.tecla(pygame.K_SPACE)
    assert len(s.patrulla) == 1
    accion(robot, "Reconstruir")
    assert s.d["eco_aliado"] and s.d["energia"] == 100
    accion(robot, "Nova")
    assert not s.patrulla and "Iriax" in robot.dicho()
    assert AA.estado(p)["confianza"] == 80
    accion(robot, "Nova")
    assert AA.estado(p)["confianza"] == 80


def test_paz_cosecha_y_control_al_cambiar_de_sector(robot):
    p = partida(robot)
    p.cfg["pacifismo"] = True
    _poner(p, "todos_hechizos", "concentracion_infinita")
    s = embarcar(robot)
    robot.tecla(pygame.K_x)
    opciones = p.app.pila[-1].opciones
    assert not any(o.texto.startswith(("Nova", "Reconstruir", "Cataclismo", "Guardia de")) for o in opciones)
    vieja = fila(p, "Sintetizador")
    antes = RI.disponible(p, "piezas")
    elegir(robot, "Cosecha de estrellas")
    vieja.accion()
    assert RI.disponible(p, "piezas") == antes + 3 and s.d["energia"] == 100
    visitar(robot, s, 1)
    visitar(robot, s, 4)
    accion(robot, "Criogénesis")
    assert s.d["hielo"] == 4
    robot.tecla(pygame.K_RIGHT)
    robot.tecla(pygame.K_LEFT)
    robot.tecla(pygame.K_RIGHT)
    robot.tecla(pygame.K_LEFT)
    assert s.d["hielo"] == 0 and s.patrulla["humano"]["pos"] == [0, 4]
    robot.tecla(pygame.K_DOWN)
    assert s.patrulla["humano"]["pos"] == [0, 3]


def test_sin_tecnologia_o_sin_cerradura(robot):
    p = partida(robot)
    p.cfg["tecnologia_orbital"] = False
    s = embarcar(robot)
    robot.tecla(pygame.K_x)
    assert s is p.app.pila[-1] and 5 not in s.puntos
    robot.tecla(pygame.K_ESCAPE)
    p.cfg["tecnologia_orbital"] = True
    p.cfg["llaves_electronicas"] = False
    elegir(robot, "Estación Meridiano")
    s = p.app.pila[-1]
    visitar(robot, s, 5)
    assert fila(p, "Entrar en animación suspendida")


def test_ensayar_en_la_consola_sin_grimorio_ni_clase(robot):
    p = partida(robot)
    s = embarcar(robot)
    assert not magia.aprendidos(p)
    antes = RI.disponible(p, "piezas")
    accion(robot, "Cosecha de estrellas")
    assert RI.disponible(p, "piezas") == antes + 1
    assert magia.dominio(p, magia.COSECHA) == 5 and magia.aprendidos(p) == [magia.COSECHA]
    assert s.d["energia"] == 100 - magia.ficha(p, magia.COSECHA)["coste"]
