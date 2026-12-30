"""Los concursos reciben el mejor trabajo, incluso después de volver a abrir la partida."""
import json

import pygame

from juego import arte_paisaje as AP, i18n
from juego.entidades import Jugador
from juego.menus import Menu
from pruebas.test_181_justicia_carcel import _elegir, _textos
from pruebas.test_182_trucos import _partida


def sala(robot):
    p = _partida(robot)
    p.app.abrir(Menu(p.app, "Artes", lambda: AP.opciones(p)))
    return p


def elegir_indice(robot, i):
    robot.app.pila[-1].i = i
    robot.tecla(pygame.K_RETURN)


def encargo(robot, pieza, tecnica, acabado):
    for i in (pieza, tecnica, acabado):
        elegir_indice(robot, i)


def test_nueve_encargos_concursos_y_guardado(robot):
    p = sala(robot)
    assert "arte_paisaje" not in p.j.honra
    for rama, taller, soluciones in [
            ("arte", "Taller de arte", [(0, 1), (1, 0), (2, 2)]),
            ("jardineria", "Jardinería", [(1, 2), (2, 1), (0, 0)]),
            ("paisaje", "Paisajismo", [(1, 1), (0, 2), (2, 0)])]:
        assert AP.nivel(p, rama) == 0
        _elegir(robot, taller)
        for i, (tecnica, acabado) in enumerate(soluciones):
            encargo(robot, i, tecnica, acabado)
            assert AP.nivel(p, rama) == round(100 * (i + 1) / 3)
        encargo(robot, 0, 2, 0)
        assert AP.nivel(p, rama) == 100
        robot.tecla(pygame.K_ESCAPE)
    copia = Jugador()
    copia.de_dict(json.loads(json.dumps(p.j.a_dict())))
    assert copia.honra["arte_paisaje"] == p.j.honra["arte_paisaje"]
    assert AP.nivel(p, "otra") == 0


def test_tecnica_y_acabado_influyen_sin_premio_por_cancelar(robot):
    p = sala(robot)
    _elegir(robot, "Taller de arte")
    _elegir(robot, "Niebla")
    _elegir(robot, "Pintar")
    boton = p.app.pila[-1].opciones[1]
    robot.tecla(pygame.K_ESCAPE)
    boton.accion()
    assert AP.nivel(p, "arte") == 0
    encargo(robot, 0, 2, 0)
    assert AP.nivel(p, "arte") == 13
    encargo(robot, 0, 0, 0)
    assert AP.nivel(p, "arte") == 23
    encargo(robot, 0, 0, 1)
    assert AP.nivel(p, "arte") == 33


def test_museo_audiodescripcion_y_reconocimiento_una_sola_vez(robot):
    p = sala(robot)
    antes = p.j.stats.get("visitas_museo", 0)
    AP.museo(p)
    _elegir(robot, "Organizar")
    assert _textos(robot)[0].startswith("Completa un encargo")
    robot.tecla(pygame.K_ESCAPE)
    for i, detalle in enumerate(("incisión", "fuente", "arena")):
        elegir_indice(robot, i)
        assert detalle in robot.dicho()
    elegir_indice(robot, 0)
    assert p.j.stats["visitas_museo"] == antes + 1
    robot.tecla(pygame.K_ESCAPE)
    _elegir(robot, "Taller de arte")
    encargo(robot, 0, 0, 1)
    encargo(robot, 1, 1, 0)
    robot.tecla(pygame.K_ESCAPE)
    _elegir(robot, "Jardinería")
    encargo(robot, 0, 1, 2)
    robot.tecla(pygame.K_ESCAPE)
    p.j.ciudadania = 30
    AP.museo(p)
    _elegir(robot, "Organizar")
    _elegir(robot, "Exponer: Niebla")
    _elegir(robot, "Retirar de la sala: Niebla")
    _elegir(robot, "Exponer: Niebla")
    assert p.j.ciudadania == 31
    _elegir(robot, "Exponer: Retrato")
    _elegir(robot, "Exponer: El rincón")
    assert p.j.ciudadania == 33
    robot.tecla(pygame.K_ESCAPE)
    assert "En exposición: Niebla en el puerto" not in _textos(robot)
    assert sum(t.startswith("En exposición") for t in _textos(robot)) == 2
    _elegir(robot, "En exposición: Retrato")
    assert "Tallar en madera" in robot.dicho()


def test_se_exige_la_misma_partida_y_localidad(robot, monkeypatch):
    p = sala(robot)
    _elegir(robot, "Paisajismo")
    encargo(robot, 0, 1, 1)
    robot.tecla(pygame.K_ESCAPE)
    AP.museo(p)
    _elegir(robot, "Organizar")
    boton = p.app.pila[-1].opciones[0]
    for objeto, campo, valor in ((p, "mundo", object()), (p.app, "partida", None), (p, "transicion", True)):
        with monkeypatch.context() as cambio:
            cambio.setattr(objeto, campo, valor)
            boton.accion()
        assert "salas" not in p.j.honra["arte_paisaje"]


def test_ingles_del_taller_y_la_visita(robot, monkeypatch):
    p = _partida(robot)
    try:
        monkeypatch.delenv("PUERTOBRAVO_IDIOMA", raising=False)
        assert i18n.cargar("en") == "en"
        p.app.abrir(Menu(p.app, "Arts", lambda: AP.opciones(p)))
        _elegir(robot, "Art studio")
        _elegir(robot, "Harbour mist")
        _elegir(robot, "Paint in watercolour")
        _elegir(robot, "Leave the white paper showing")
        assert "100 out of 100" in robot.dicho()
        robot.tecla(pygame.K_ESCAPE)
        AP.museo(p)
        _elegir(robot, "Print room")
        assert "white cut" in robot.dicho()
    finally:
        i18n.cargar("es")
