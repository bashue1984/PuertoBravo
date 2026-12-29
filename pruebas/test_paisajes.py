"""Senderos climáticos. No hay viajes entre mapas principales ni cambios de fecha."""
import pygame

from pruebas.test_refugios_epocas import andar
from pruebas.test_equitacion import cuadra, llamar
from pruebas.test_comunidades import elegir, partida


def test_los_cinco_senderos_a_pie_con_guia_y_bebedero(robot):
    p = partida(robot)
    antes = p.mundo, p.pos(), p.dia, p.reloj
    robot.tecla(pygame.K_m)
    elegir(robot, "Vida de otras épocas")
    elegir(robot, "Senderos y climas")
    for nombre in ("Desierto", "Selva tropical", "Costa subtropical", "Valle templado", "Paso nevado"):
        elegir(robot, nombre)
        s = p.app.pila[-1]
        robot.tecla(pygame.K_F1)
        assert "U" in robot.dicho()
        robot.tecla(pygame.K_BACKQUOTE)
        assert s.pos == s.puntos[0]
        for n in range(1, 4):
            andar(robot)
            assert s.pos == s.puntos[n] and n in s.visitados
        robot.tecla(pygame.K_l)
        elegir(robot, s.nombre(1))
        andar(robot)
        assert s.pos == s.puntos[1]
        robot.tecla(pygame.K_ESCAPE)
    assert antes == (p.mundo, p.pos(), p.dia, p.reloj)


def test_camello_en_el_desierto_conserva_las_reservas_y_bebe_en_el_pozo(robot):
    p, _ = cuadra(robot)
    llamar(robot, p, "Camello")
    montura = p.j.veh
    robot.tecla(pygame.K_m)
    elegir(robot, "Vida de otras épocas")
    elegir(robot, "Senderos y climas")
    elegir(robot, "Desierto")
    robot.tecla(pygame.K_u)
    robot.frames(45, dt=.1)
    reservas = p.j.deportes.cuadra["eq_camello"]
    assert 0 < reservas["pienso"] < reservas["agua"] < 100
    robot.tecla(pygame.K_RETURN)
    assert reservas["pienso"] == reservas["agua"] == 100
    andar(robot)
    robot.tecla(pygame.K_ESCAPE)
    assert p.j.veh is montura and reservas["agua"] < 100
