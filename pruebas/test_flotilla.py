"""El mando de la flotilla se gana en el diario y se ejerce en el puente."""
import json

import pygame

from juego import ciclo_vida as C, vidas_epocas as V
from pruebas.test_comunidades import elegir, fila
from pruebas.test_trayectoria import carrera, tarea


def test_flotilla_guarda_las_ordenes_y_no_duplica_la_llegada(robot):
    p = carrera(robot)
    t = V.actual(p)["titanic"]["trayectoria"]
    for _ in range(16):
        assert not any("al mando del Ciudad" in o.texto for o in p.app.pila[-1].opciones)
        elegir(robot, "Trabajar en el vehículo")
        tarea(robot)
        tarea(robot)
        robot.tecla(pygame.K_f)
        elegir(robot, "Cobrar ")
    diario = p.app.pila[-1]
    assert diario.opciones[0].texto.startswith("Entrar en New Calder al mando")
    assert fila(p, "Continuar en 1929").ayuda
    antes = p.j.dinero, C.edad(p), p.dia
    hora = p.reloj
    abrir = fila(p, "Entrar en New Calder").accion
    elegir(robot, "Entrar en New Calder")
    s = p.app.pila[-1]
    assert s.mando and s.a_bordo and s.vehiculo not in p.vehiculos and s.salvamento is None
    assert s.vehiculo.nombre == "Ciudad de Brava"
    assert not s.encargo.usar("mando")
    robot.tecla(pygame.K_l)
    elegir(robot, "Puente de mando. Pedir")
    robot.tecla(pygame.K_RETURN)
    assert t["ordenes"] == 1
    robot.tecla(pygame.K_f)
    assert p.app.pila[-1] is diario and not s.encargo.usar("mando")
    assert p._combate_interior is None
    assert p.reloj == hora
    datos = json.loads(json.dumps(p.a_dict(), allow_nan=False))
    p.app.empezar_partida(datos)
    p = robot.p
    p.app.pila[:] = [p]
    robot.frames(3)
    # La carga necesita un fotograma del mundo para reabrir el diario.
    assert hora <= p.reloj < hora + .05
    reanudado = p.reloj
    d = V.actual(p)["titanic"]
    assert d["trayectoria"]["ordenes"] == 1
    elegir(robot, "Entrar en New Calder")
    puente = p.app.pila[-1]
    robot.tecla(pygame.K_l)
    elegir(robot, "Puente de mando. Dar la señal")
    robot.tecla(pygame.K_RETURN)
    assert d["trayectoria"]["ordenes"] == 2
    assert "Llevar el Ciudad de Brava" in robot.dicho()
    robot.tecla(pygame.K_RETURN)
    assert d["terminada"] and d["trayectoria"]["ordenes"] == 3
    assert p.app.pila[-1] is p and p.mundo.id == "new_calder" and p._combate_interior is None
    assert not puente.encargo.usar("mando")
    abrir()
    assert p.app.pila[-1] is p and p.j.veh is None
    assert (p.j.dinero, C.edad(p), p.dia) == antes
    assert p.reloj == reanudado
    assert len(d["trayectoria"]["prensa"]) == 16
