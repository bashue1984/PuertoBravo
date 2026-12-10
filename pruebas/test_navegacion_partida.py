"""El radar y los métodos públicos conservan sus llamadas al separar la navegación."""
import pygame

from juego.entidades import Persona
from juego.partida import Partida


def test_radar_describe_y_selecciona_a_una_persona_cercana(robot):
    p = robot.nueva_partida()
    persona = Persona("civil", p.j.x + 1, p.j.y, nombre="Vecina del radar")
    p.personas = [persona]
    p.cfg["radar_filtro"] = "personas"
    robot.tecla(pygame.K_TAB)
    assert p.radar_lista[p.radar_idx][3] is persona
    assert "Vecina del radar" in robot.dicho()


def test_la_longitud_de_la_ruta_sigue_siendo_estatica():
    assert Partida._largo(0, 0, [(3, 4), (6, 8)]) == 10
