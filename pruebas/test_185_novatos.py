"""1.8.5, foro, mensaje 1023: la F pregunta antes de robar un vehículo, caminar solo se para con un menú abierto o un
suceso, y Mayúsculas F1, pregúntale al juego (novatos.py)."""
import pygame

from juego.menus import EntradaTexto, Menu


def _coche_ajeno(p):
    v = next((v for v in p.vehiculos if v.ia == "aparcado" and not getattr(v, "propio", False)), None)
    if v is None:
        return None
    p.j.x, p.j.y = v.x + 1.5, v.y
    return v


def test_la_f_pregunta_antes_de_robar_y_no_es_no(robot):
    p = robot.nueva_partida()
    p.cfg["confirmar_robo"] = "preguntar"                         # lo de serie (las demás pruebas lo quitan en conftest)
    v = _coche_ajeno(p)
    if v is None:
        return
    robot.tecla(pygame.K_f)
    m = robot.app.pila[-1]
    assert isinstance(m, Menu) and "no es tuyo" in m.titulo
    m.i = 0                                                      # No, dejarlo
    robot.tecla(pygame.K_RETURN)
    assert p.j.veh is None and not p.forzando
    p.cfg["confirmar_robo"] = "no"
    assert not p.sis.novatos.preguntar_robo(v, lambda: None)


def test_preguntale_al_juego_encuentra_la_tecla_de_subir(robot):
    p = robot.nueva_partida()
    hallado = p.sis.novatos.buscar("entrar en un vehículo")
    assert hallado and any("F:" in t or "F " in t for _, _, t in hallado[:4])
    robot.tecla(pygame.K_F1, pygame.KMOD_LSHIFT)
    assert isinstance(robot.app.pila[-1], EntradaTexto)


def test_caminar_solo_no_sigue_con_un_menu_abierto(robot):
    p = robot.nueva_partida()
    p.paseo_auto = True
    p.sis.novatos.abrir()                                         # cualquier cosa abierta encima
    x, y = p.j.x, p.j.y
    robot.frames(10)
    assert (p.j.x, p.j.y) == (x, y)
