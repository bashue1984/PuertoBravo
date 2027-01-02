"""El móvil en dos partes, lo tuyo y lo demás, y en qué apartado salen tus negocios (movil_apartados.py): 1.8.11, foro."""
import pygame

from ayudas import al_juego, partida, texto
from ayudas.menus import cambiar_opcion
from juego import menus_juego


def _textos(m):
    return [texto(o) for o in m.opciones]


def _movil(robot, **cfg):
    p = partida(robot, dinero=1000, **cfg)
    p.mision = None
    p.j.propiedades.append(next(l.id for l in p.lugares.values() if l.tipo == "negocio"))
    menus_juego.movil(p)
    return p, robot.app.pila[-1]


def _abrir(robot, m, empieza):
    m.i = next(k for k, t in enumerate(_textos(m)) if t.startswith(empieza))
    robot.tecla(pygame.K_RETURN)
    return robot.app.pila[-1]


def test_dos_partes_y_cada_cosa_en_la_suya(robot):
    p, m = _movil(robot, movil_categorias="dos_partes")
    t = _textos(m)
    assert sum(x.startswith(("Lo tuyo:", "Lo demás:")) for x in t) == 2 and "Inventario" not in t
    assert not any(x.startswith("La ciudad:") for x in t)
    mio = _textos(_abrir(robot, m, "Lo tuyo:"))
    robot.tecla(pygame.K_ESCAPE)
    assert robot.app.pila[-1] is m
    resto = _textos(_abrir(robot, m, "Lo demás:"))
    for x in ("Objetivo actual", "Inventario", "Propiedades", "Gestión de stock de tus negocios", "Estadísticas", "Tu banda o tu grupo: no tienes"):
        assert x in mio and x not in resto, x
    for x in ("Misiones disponibles", "Lugares y GPS", "Barrios", "Llamar al 112, emergencias"):
        assert x in resto and x not in mio, x
    al_juego(robot)
    p.cfg["movil_categorias"] = "lista"
    menus_juego.movil(p)
    sueltas = _textos(robot.app.pila[-1])
    faltan = [x for x in mio[:-1] + resto[:-1] if x not in sueltas]
    assert not faltan, "en dos partes sale lo mismo que en la lista"
    al_juego(robot)


def test_tus_negocios_en_la_ciudad_o_en_trabajo_y_calle(robot):
    p, m = _movil(robot, movil_categorias="categorias")
    assert "Gestión de stock de tus negocios" in _textos(_abrir(robot, m, "La ciudad:"))
    al_juego(robot)
    p.cfg["movil_negocios"] = "calle"
    menus_juego.movil(p)
    m = robot.app.pila[-1]
    assert "Gestión de stock de tus negocios" in _textos(_abrir(robot, m, "Trabajo y calle:"))
    robot.tecla(pygame.K_ESCAPE)
    assert "Gestión de stock de tus negocios" not in _textos(_abrir(robot, m, "La ciudad:"))
    al_juego(robot)


def test_la_opcion_de_los_negocios_esta_en_su_seccion(robot):
    robot.nueva_partida()
    c = cambiar_opcion(robot, "movil_negocios")
    assert (c.antes, c.despues, c.seccion) == ("ciudad", "calle", "El móvil y el portátil") and "Trabajo y calle" in c.ayuda
