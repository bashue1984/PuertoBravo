"""A reusable template creates a separate real life through the phone menu."""
import copy

from juego import menus_vida_prot as MVP, personajes_propios as PP
from pruebas.test_personajes_propios_menu import _perfil, _elegir


def test_elegir_perfil_del_movil_crea_otra_vida_sin_cambiar_plantilla(robot):
    p = robot.nueva_partida()
    p.mision = p.trabajo = None
    registro = PP.crear(_perfil())
    identidad = (p.j.personaje, p.j.nombre, p.j.apellido, p.j.voz)
    anteriores = copy.deepcopy(p.vp_otros)
    MVP.menu_protagonistas(p)
    _elegir(robot, "Empezar otra vida en esta partida")
    _elegir(robot, "Tus personajes guardados")
    _elegir(robot, "Lucía Luna")
    _elegir(robot, "Elegir este personaje")
    assert p.app.partida is p
    assert (p.j.personaje, p.j.nombre, p.j.apellido, p.j.voz) == identidad
    assert len(p.vp_otros) == len(anteriores) + 1
    nueva = p.vp_otros[-1]['jugador']
    assert (nueva['personaje'], nueva['nombre'], nueva['apellido']) == ('propio', 'Lucía', 'Luna')
    assert PP.listar() == [registro]
    nueva['nombre'] = 'Una vida cambiada'
    assert PP.listar() == [registro]
