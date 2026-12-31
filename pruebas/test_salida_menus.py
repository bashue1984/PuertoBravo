"""Navegación de emergencia con una sola pulsación, sin saltar decisiones."""
import pygame

from juego.menus import Menu, Opcion
from pruebas.test_182_trucos import _partida


def _salir(app, **kw):
    app.inyectar(pygame.K_ESCAPE, pygame.KMOD_SHIFT, **kw)


def test_un_aviso_o_nombre_no_reemplaza_volver(robot):
    app = robot.app
    for opcion in (Opcion("No hay nadie disponible para un encuentro aquí."), Opcion("Noticias", lambda: None),
                   Opcion("Norma", lambda: None), Opcion("No fumar", ajuste=lambda d: None)):
        menu = Menu(app, "Servicios", [opcion])
        assert [o.texto for o in menu.opciones] == [opcion.texto, "Volver"]
    atras = Opcion("No, volver", lambda: None)
    assert Menu(app, "Pregunta", [atras]).opciones == [atras]


def test_atras_una_capa_y_salida_hasta_la_partida(robot):
    p = _partida(robot)
    app = p.app
    efectos = []
    base = tuple(app.pila)
    for i in range(4):
        app.abrir(Menu(app, str(i), [Opcion("Comprar", lambda: efectos.append(99))]))
    app.inyectar(pygame.K_ESCAPE)
    assert len(app.pila) == len(base) + 3 and not efectos
    _salir(app)
    assert tuple(app.pila) == base and not efectos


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
    assert len(veces) == 1 and app.pila[-1]._salida_segura
    _salir(app)
    assert len(veces) == 1 and not getattr(app.pila[-1], "_salida_segura", False)
    app.inyectar(pygame.K_ESCAPE)
    assert len(veces) == 2


def test_salida_no_rechaza_la_fianza_por_error(robot):
    from pruebas.test_181_justicia_carcel import _partida as justicia, _detener, _elegir, _hasta_elegir
    p = justicia(robot)
    _detener(robot, p)
    _elegir(robot, "El bufete Salgado")
    fianza = _hasta_elegir(robot)
    _salir(p.app)
    assert p.app.pila[-1]._salida_segura
    p.app.inyectar(pygame.K_ESCAPE)
    assert p.app.pila[-1] is fianza and p.jus_causa()["situacion"] == "guardia"
    p.app.inyectar(pygame.K_ESCAPE)
    assert p.jus_preso()["preventiva"]



def test_una_escena_no_se_resuelve_al_pedir_salida(robot):
    from juego.menus_iglesia import Ceremonia
    p = _partida(robot)
    efectos = []
    escena = Ceremonia(p, "Prueba", al_salir=lambda: efectos.append(1))
    p.app.abrir(escena)
    _salir(p.app)
    assert p.app.pila[-1]._salida_segura and not efectos
    p.app.inyectar(pygame.K_ESCAPE)
    assert p.app.pila[-1] is escena and not efectos
