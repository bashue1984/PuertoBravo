"""Foro 1097 (1.8.6): empezar la limpieza del agua en el Espigón de los pescadores, quitar el GPS y pulsar la G cerraba el
juego (el trabajo guardaba el sitio por su id, y la G lo pasaba al GPS como si fuera el sitio). Ahora la G vuelve a guiar."""
import pygame

from juego import limpieza as L


def _partida(robot):
    p = robot.nueva_partida()
    for k, v in dict(sucesos=False, patrullas_calle=False, ambulancias=False, charla_peatones="nada").items():
        p.cfg[k] = v
    p.t_evento = 1e9
    return p


def test_la_g_en_la_limpieza_desde_el_espigon_no_cierra_el_juego(robot):
    p = _partida(robot)
    l = p.lugares["mirador_puerto"]
    p.cambiar_mapa(l.mapa, l.x, l.y)
    robot.frames(2)
    z = p.limpieza_zona_lugar(l)
    assert z is not None
    p.empezar_limpieza(z, False, l=l)
    t = p.trabajo
    assert t["tipo"] == "limpieza" and t.get("lugar") is None and t["lugar_id"] == l.id
    p.gps = None
    robot.tecla(pygame.K_g)                                      # antes: AttributeError 'str' object has no attribute 'mapa'
    assert p.trabajo is t
    if t["piezas"]:
        assert p.gps is not None


def test_la_g_en_la_ronda_vuelve_a_la_pieza_mas_cercana(robot):
    p = _partida(robot)
    p.cambiar_mapa("mar", 1300.0, 1400.0)
    robot.frames(2)
    z = next(z for z in L.ZONAS if z["id"] == "bahia_cala")
    p.empezar_limpieza(z, False)
    t = p.trabajo
    assert t["piezas"]
    p.gps = None
    robot.tecla(pygame.K_g)
    assert p.gps is not None and t["gps_de"] in t["piezas"] and "Limpieza de" in robot.dicho()


def test_el_gps_acepta_un_id_y_uno_que_no_existe_no_rompe(robot):
    p = _partida(robot)
    p.gps_a_lugar("mirador_puerto", auto=True, callar=True)
    assert p.gps is not None
    p.gps = None
    p.gps_a_lugar("no_existe", auto=True, callar=True)
    assert p.gps is None
