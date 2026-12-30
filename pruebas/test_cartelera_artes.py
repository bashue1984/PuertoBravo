"""Rutas reales de inventario, móvil, GPS, visitas, concursos y caja."""
import json

import pygame

from juego import cartelera_artes as C, estado_redes as ER, i18n, inventario, menus_movil
from juego.menus import Menu
from pruebas.test_181_justicia_carcel import _elegir, _textos
from pruebas.test_arte_paisaje import encargo
from pruebas.test_nucleo_leal import partida, persona


def abrir(p, robot):
    inventario.abrir(p)
    _elegir(robot, "Música, arte y jardines")


def test_inventario_exposicion_talento_premio_unico_y_guardado(robot):
    p = partida(robot)
    abrir(p, robot)
    _elegir(robot, "Taller de arte")
    for i, (a, b) in enumerate(((0, 1), (1, 0), (2, 2))):
        encargo(robot, i, a, b)
    robot.tecla(pygame.K_ESCAPE)
    _elegir(robot, "Concursos y premios")
    dinero = p.j.dinero
    _elegir(robot, "Bellas artes")
    assert p.j.dinero == dinero + 250
    _elegir(robot, "Bellas artes")
    assert p.j.dinero == dinero + 250
    _elegir(robot, "Concurso de talentos")
    _elegir(robot, "Bellas artes")
    assert p.j.dinero == dinero + 750
    _elegir(robot, "Historial de premios")
    assert any("500 euros" in t for t in _textos(robot))
    datos = p.j.honra["certamenes"]
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    assert p.app.partida.j.honra["certamenes"] == datos


def test_movil_guitarra_y_cambio_de_dia(robot):
    p = partida(robot)
    p.cfg["movil_categorias"] = "lista"
    p.j.objetos["guitarra"] = 1
    p.j.vida_mas.aficiones["guitarra"] = 10
    menus_movil.movil(p)
    _elegir(robot, "Música, arte y jardines")
    _elegir(robot, "Concursos y premios")
    antes = p.j.dinero
    _elegir(robot, "Interpretación instrumental")
    robot.tecla(pygame.K_ESCAPE)
    assert antes == p.j.dinero
    _elegir(robot, "Interpretación instrumental")
    _elegir(robot, "Guitarra española")
    assert antes + 250 == p.j.dinero
    p.dia += 1
    p.app.pila[-1].refrescar(False)
    _elegir(robot, "Interpretación instrumental")
    p.dia += 1
    _elegir(robot, "Guitarra española")
    assert antes + 250 == p.j.dinero


def test_mapa_entrada_comida_y_museo(robot):
    p = partida(robot)
    p.j.dinero = 100
    abrir(p, robot)
    _elegir(robot, "Visitar escuelas")
    for i, k in enumerate(C._sedes()):
        xy = ER.punto(p, k)
        assert p.mundo.transitable(*xy)
        if k == "auditorio":
            p.j.x, p.j.y = ER.punto(p, "conservatorio")
            p.app.pila[-1].i = i
            robot.tecla(pygame.K_RETURN)
            assert p.gps
        p.j.x, p.j.y = xy
        p.app.pila[-1].i = i
        robot.tecla(pygame.K_RETURN)
        _elegir(robot, "Puesto de comida")
        _elegir(robot, "Agua")
        _elegir(robot, _textos(robot)[1])
        robot.tecla(pygame.K_ESCAPE)
        if k == "pinacoteca":
            _elegir(robot, "Recorrer la exposición")
            assert len(_textos(robot)) >= 3
            robot.tecla(pygame.K_ESCAPE)
        if k == "tribuna_abierta":
            _elegir(robot, "Escuchar a los ponentes")
            assert len(_textos(robot)) >= 3
            robot.tecla(pygame.K_ESCAPE)
        robot.tecla(pygame.K_ESCAPE)
    assert p.j.dinero == 100 - 6 * len(C._sedes())


def test_persona_musica_callejera_una_vez_por_dia_y_propina(robot):
    p = partida(robot)
    q = persona(p, nombre="Mar")
    q.ficha["instrumento"] = "flauta"
    C.dia(p)
    assert q.dinero > 73 and q.tr_bolsillo["dinero"] == q.dinero
    ganado = q.dinero
    C.dia(p)
    assert ganado == q.dinero
    abrir(p, robot)
    antes = p.j.dinero
    _elegir(robot, "Escuchar a Mar")
    assert "Flauta de caña" in _textos(robot)[0]
    _elegir(robot, "Dar tres")
    assert p.j.dinero == antes - 3 and q.dinero == ganado + 3
    q.muerto = True
    _elegir(robot, "Dar tres")
    assert p.j.dinero == antes - 3 and not C.musico(p, q, "Mar", lambda: True)


def test_visita_epoca_ingles_y_cierre(robot, monkeypatch):
    p = partida(robot)
    idioma = i18n.actual()
    try:
        monkeypatch.delenv("PUERTOBRAVO_IDIOMA", raising=False)
        assert i18n.cargar("en") == "en"
        p.app.abrir(Menu(p.app, "Era", lambda: C.opciones(p, 1929, lambda: True)))
        _elegir(robot, "Music, art and gardens")
        _elegir(robot, "Visit schools")
        _elegir(robot, "Music school")
        _elegir(robot, "Attend a lesson")
        assert any("Guitar" in t for t in _textos(robot))
        assert not any("DJ mixing" in t for t in _textos(robot))
    finally:
        i18n.cargar(idioma)
