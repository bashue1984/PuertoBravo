"""La tribuna sólo conserva charlas completas de la partida local."""
import json

import pygame

from juego import cartelera_artes, i18n, tribuna_artes
from juego.entidades import Jugador, Persona
from juego.menus import EntradaTexto, Menu
from pruebas.test_181_justicia_carcel import _elegir, _textos
from pruebas.test_182_trucos import _partida


def _sala(robot, anio=None):
    p = _partida(robot)
    p.app.abrir(Menu(p.app, "Artes", lambda: tribuna_artes.opciones(p, anio)))
    return p


def _escribir(robot, texto):
    cuadro = robot.app.pila[-1]
    assert isinstance(cuadro, EntradaTexto)
    cuadro.texto_tecleado(texto)
    robot.tecla(pygame.K_RETURN)


def test_cartelera_discurso_preguntas_y_archivo(robot):
    p = _partida(robot)
    p.app.abrir(Menu(p.app, "Artes", lambda: cartelera_artes.opciones(p)))
    _elegir(robot, "Música, arte")
    _elegir(robot, "Dar o escuchar")
    _elegir(robot, "Dar una charla")
    _escribir(robot, "El color del océano {2026}")
    _escribir(robot, "Lo aprendí de mi hermana.")
    assert "Lo aprendí de mi hermana" in robot.dicho()
    _elegir(robot, "Responder al público")
    _escribir(robot, "Mirad el agua.")
    assert "Mirad el agua" in robot.dicho()
    assert not any(x.startswith("Responder") for x in _textos(robot))
    robot.tecla(pygame.K_ESCAPE)
    _elegir(robot, "Historial de charlas")
    _elegir(robot, p.j.nombre)
    assert "El color del océano {2026}" in robot.dicho() and "Mirad el agua" in robot.dicho()
    assert p.j.stats["charlas_dadas"] == 1
    copia = Jugador()
    copia.de_dict(json.loads(json.dumps(p.j.a_dict())))
    assert copia.honra["tribuna_artes"] == p.j.honra["tribuna_artes"]


def test_ponentes_y_turno_de_preguntas(robot):
    p = _sala(robot, 2186)
    q = Persona("civil", *p.pos(), "Ara")
    enemigo = Persona("civil", *p.pos(), "Lu")
    enemigo.hostil = True
    p.personas.extend([enemigo, q])
    _elegir(robot, "Escuchar a los ponentes")
    assert any("Cartas entre mundos" in t for t in _textos(robot))
    assert not any(t.startswith("Lu.") for t in _textos(robot))
    _elegir(robot, "Ara.")
    _elegir(robot, "Escuchar la charla")
    assert "Las gotas" in robot.dicho()
    _elegir(robot, "Abrir el turno")
    assert "ecos" in robot.dicho()
    for _ in range(2):
        robot.tecla(pygame.K_ESCAPE)
    _elegir(robot, "Ara.")
    _elegir(robot, "Proponer")
    _escribir(robot, "Los viajes en el tiempo")
    assert "viajes en el tiempo" in robot.dicho()
    assert p.j.stats["charlas_escuchadas"] == 2
    assert p.j.honra["tribuna_artes"][0]["ponente"] == "Ara"


def test_cancelar_y_validar_ponentes(robot):
    p = _sala(robot)
    _elegir(robot, "Dar una charla")
    _escribir(robot, "   ")
    _elegir(robot, "Dar una charla")
    _escribir(robot, "Cielo")
    robot.tecla(pygame.K_ESCAPE)
    q = Persona("civil", *p.pos(), "Eva")
    p.personas.append(q)
    _elegir(robot, "Escuchar a los ponentes")
    _elegir(robot, "Eva.")
    q.muerto = True
    _elegir(robot, "Escuchar la charla")
    assert "no está disponible" in robot.dicho()
    assert "tribuna_artes" not in p.j.honra


def test_sin_efecto_si_cambia_mundo_cuerpo_o_jugador(robot, monkeypatch):
    p = _sala(robot)
    for obj, campo, cambio in ((p, "mundo", object()), (p.app, "partida", None), (p, "transicion", True),
                               (p, "j", Jugador()), (p, "en_servidor", True)):
        _elegir(robot, "Dar una charla")
        _escribir(robot, "Mi tema")
        cuadro = p.app.pila[-1]
        final = cuadro.al_aceptar
        robot.tecla(pygame.K_ESCAPE)
        final("Cancelado.")
        cuadro.aceptado = True
        with monkeypatch.context() as parche:
            parche.setattr(obj, campo, cambio, raising=False)
            cuadro.texto = "Mi charla."
            cuadro.cerrado()
        final("Ya se cerró la entrada.")
    assert "tribuna_artes" not in p.j.honra


def test_historial_limitado_y_sin_puntos_por_repetir(robot):
    p = _sala(robot)
    for i in range(21):
        _elegir(robot, "Dar una charla")
        _escribir(robot, str(i))
        _escribir(robot, "Mi charla.")
        assert "Volver" in _textos(robot)
        _elegir(robot, "Repetir la charla")
        _elegir(robot, "Volver")
    assert p.j.stats["charlas_dadas"] == 21
    assert [h["tema"] for h in p.j.honra["tribuna_artes"]] == [str(i) for i in range(20, 0, -1)]


def test_ingles_y_ayuda_por_tab(robot, monkeypatch):
    try:
        monkeypatch.delenv("PUERTOBRAVO_IDIOMA", raising=False)
        assert i18n.cargar("en") == "en"
        p = _sala(robot, 1800)
        _elegir(robot, "Give a talk")
        for _ in range(2):
            robot.tecla(pygame.K_TAB)
            robot.tecla(pygame.K_RETURN)
        assert "Drops on leaves" in robot.dicho()
        robot.tecla(pygame.K_ESCAPE)
        _elegir(robot, "Listen to speakers")
        assert any("Remembering the trail" in t for t in _textos(robot))
        assert p.j.honra["tribuna_artes"][0]["anio"] == 1800
    finally:
        i18n.cargar("es")
