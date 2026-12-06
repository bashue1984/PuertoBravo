"""1.8.5: F1 en el juego abre las teclas por categorías, no una lista larguísima. Intro entra en una categoría, Escape o
Volver sube un nivel, y desde el primero se vuelve al juego (juego/ayuda_teclas.py)."""
import pygame

from juego import ayuda, ayuda_teclas
from juego.menus import Menu


def test_f1_abre_las_categorias_y_escape_vuelve_al_juego(robot):
    p = robot.nueva_partida()
    robot.tecla(pygame.K_F1)
    m = robot.app.pila[-1]
    assert isinstance(m, Menu) and m.titulo == "Ayuda de teclas y botones"
    textos = [o.texto for o in m.opciones]
    assert any(t.startswith("Moverse: ") for t in textos) and "En otras pantallas" in textos and textos[-1] == "Volver al juego"
    assert len(textos) < 25                                      # unas pocas categorías, no cientos de líneas
    m.i = next(k for k, t in enumerate(textos) if t.startswith("Moverse: "))
    robot.tecla(pygame.K_RETURN)
    lista = robot.app.pila[-1]
    assert lista is not m and lista.titulo == "Moverse" and any("Flecha" in o.texto or "flecha" in o.texto for o in lista.opciones)
    assert lista.opciones[-1].texto == "Volver"
    robot.tecla(pygame.K_ESCAPE)                                 # a las categorías
    assert robot.app.pila[-1] is m
    m.i = next(k for k, t in enumerate(textos) if t == "En otras pantallas")
    robot.tecla(pygame.K_RETURN)
    otras = robot.app.pila[-1]
    otras.i = len(otras.opciones) - 1                            # Volver
    robot.tecla(pygame.K_RETURN)
    assert robot.app.pila[-1] is m
    robot.tecla(pygame.K_ESCAPE)                                 # y al juego
    assert robot.app.pila[-1] is p


def test_ninguna_tecla_se_pierde_al_repartirlas(robot):
    robot.nueva_partida()
    cfg = robot.app.cfg
    for ctx, grupos in ayuda_teclas.GRUPOS.items():
        repartidas = sum(len(t) for _titulo, _que, t in ayuda_teclas.por_categorias(cfg, grupos))
        assert repartidas == sum(len(ayuda.TECLAS[g]) for g in grupos), ctx
    pantallas = ayuda_teclas.otras_pantallas()
    assert len(pantallas) == 8 and all(dentro for _t, _e, dentro in pantallas)
