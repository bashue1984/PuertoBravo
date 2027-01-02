"""Cambiar el idioma en Opciones: las flechas solo proponen, e Intro lo pregunta en el idioma de ahora y en el nuevo."""
import pygame

from juego import i18n, menus_juego, opciones_idioma as OI


def _menu(robot):
    menus_juego.opciones(robot.app)
    m = robot.app.pila[-1]
    m.i = 0
    return m


def _proponer(robot, m, cod):
    for _ in range(len(i18n.disponibles()) + 1):
        robot.tecla(pygame.K_RIGHT)
        if m.opciones[0].texto.startswith(i18n.nombre_en(cod) + ":"):
            return
    raise AssertionError(m.opciones[0].texto)


def test_las_flechas_no_cambian_el_idioma_y_cancelar_lo_deja(robot):
    app = robot.app
    app.cfg["idioma"] = "es"
    m = _menu(robot)
    _proponer(robot, m, "de")
    assert app.cfg["idioma"] == "es" and "pulsa Intro para cambiarlo" in robot.dicho()
    robot.tecla(pygame.K_RETURN)
    pregunta = app.pila[-1]
    assert pregunta is not m and "alemán (Deutsch)" in pregunta.titulo
    robot.tecla(pygame.K_RETURN)                                    # Intro sin moverse: «No, dejarlo como está»
    assert app.pila[-1] is m and app.cfg["idioma"] == "es" and m.opciones[0].texto == "Idioma: " + i18n.nombre_en("es")
    _proponer(robot, m, "de")
    robot.tecla(pygame.K_RETURN)
    robot.tecla(pygame.K_ESCAPE)
    assert app.pila[-1] is m and app.cfg["idioma"] == "es"


def test_confirmar_lo_cambia_y_se_guarda(robot, monkeypatch):
    app = robot.app
    guardado = []
    monkeypatch.setattr(app.cfg, "guardar", lambda: guardado.append(app.cfg["idioma"]))
    app.cfg["idioma"] = "es"
    m = _menu(robot)
    _proponer(robot, m, "de")
    robot.tecla(pygame.K_RETURN)
    robot.tecla(pygame.K_DOWN)
    robot.tecla(pygame.K_RETURN)
    assert app.pila[-1] is m and app.cfg["idioma"] == "de" and "Se aplica al volver a abrir el juego" in m.opciones[0].texto
    assert guardado == ["de"]
    app.cfg["idioma"] = "auto"


def test_la_pregunta_va_en_los_dos_idiomas(monkeypatch):
    monkeypatch.setitem(i18n._catalogos, "de", {OI.PREGUNTA: "Spiel auf {idioma} umstellen?", OI.NO: "Nein", "alemán": "Deutsch"})
    assert OI.en_los_dos(OI.PREGUNTA, "de") == "¿Quieres poner el juego en alemán (Deutsch)? Se aplica al volver a abrirlo. Spiel auf Deutsch umstellen?"
    assert OI.en_los_dos(OI.NO, "de") == "No, dejarlo como está. Nein"
    assert OI.en_los_dos(OI.SI, "de") == "Sí, poner el juego en alemán (Deutsch)"      # sin traducir aún: una sola vez


def test_escribir_el_idioma_que_ya_suena_no_pregunta(robot):
    app = robot.app
    app.cfg["idioma"] = "auto"                                      # en las pruebas, automático es el español
    m = _menu(robot)
    _proponer(robot, m, "es")
    robot.tecla(pygame.K_RETURN)
    assert app.pila[-1] is m and app.cfg["idioma"] == "es"
    app.cfg["idioma"] = "auto"
