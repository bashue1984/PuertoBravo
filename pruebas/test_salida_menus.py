"""Navegación de emergencia con una sola pulsación, sin saltar decisiones."""
import pygame

from juego.menus import Menu, Opcion
from pruebas.test_182_trucos import _partida


def _salir(app, **kw):
    app.inyectar(pygame.K_ESCAPE, pygame.KMOD_SHIFT, **kw)


def test_atras_una_capa_y_salida_hasta_la_partida(robot):
    p = _partida(robot)
    app = p.app
    efectos = []
    base = tuple(app.pila)
    for i in range(4):
        app.abrir(Menu(app, str(i), [Opcion("Comprar", lambda: efectos.append(99))], lambda i=i: efectos.append(i)))
    app.inyectar(pygame.K_ESCAPE)
    assert efectos == [3]
    _salir(app)
    assert tuple(app.pila) == base and efectos == [3, 2, 1, 0]


def test_decision_obligatoria_no_se_omite_y_salir_exige_confirmacion(robot, monkeypatch):
    app = _partida(robot).app
    efectos = []
    monkeypatch.setattr(app, "volver_al_menu", lambda: efectos.append("salir"))
    obligatorio = Menu(app, "Decisión", [Opcion("Elegir", lambda: efectos.append("elegir"))], escapable=False)
    app.abrir(obligatorio)
    app.inyectar(pygame.K_ESCAPE)
    assert app.pila[-1] is obligatorio
    _salir(app, soltar=False)
    aviso = app.pila[-1]
    assert aviso is not obligatorio
    _salir(app)
    assert app.pila[-1] is aviso
    app.inyectar(pygame.K_RETURN)
    assert app.pila[-1] is obligatorio and not efectos
    _salir(app)
    app.inyectar(pygame.K_DOWN)
    app.inyectar(pygame.K_RETURN)
    assert efectos == ["salir"]


def test_menu_vacio_que_se_reabre_no_encierra_al_jugador(robot):
    app = _partida(robot).app
    veces = []

    def repetir():
        veces.append(1)
        app.abrir(Menu(app, "Vacío", [], repetir))

    repetir()
    _salir(app)
    assert len(veces) == 2 and app.pila[-1]._salida_segura
    _salir(app)
    assert len(veces) == 2 and not getattr(app.pila[-1], "_salida_segura", False)
