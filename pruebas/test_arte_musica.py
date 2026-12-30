"""Los menús musicales no reproducen pistas, ni cobran o premian una selección inválida."""
import json
from types import SimpleNamespace

import pygame

from juego import arte_musica as M, i18n, portatil, redes_urbanas
from pruebas.test_181_justicia_carcel import _elegir, _textos
from pruebas.test_historica import partida, _poner


def test_actuar_en_vehiculo_con_la_guitarra_de_siempre_y_conservar_nivel(robot):
    p = partida(robot)
    p.j.objetos["guitarra"] = 1
    p.j.vida_mas.aficiones["guitarra"] = 5
    assert M.nivel(p, "musica") == 50
    v = p.crear_vehiculo("sedan", *p.pos(), 0, None)
    p._subir(v, False, callar=True)
    antes = p.j.dinero
    M.opciones(p)[0].accion()
    _elegir(robot, "Guitarra española")
    assert p.j.dinero > antes and p.j.veh is v and p.j.objetos["guitarra"] == 1
    assert M.nivel(p) == 52
    robot.tecla(pygame.K_ESCAPE)
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    nuevo = robot.app.partida
    assert M.nivel(nuevo, "guitarra") == 52
    assert nuevo.j.honra["arte_musica"]["ganado"] == nuevo.j.dinero - antes


def test_teclado_red_pilas_bateria_y_generador(robot, monkeypatch):
    p = partida(robot)
    M.opciones(p)[1].accion()
    _elegir(robot, "Teclado electrónico")
    robot.tecla(pygame.K_ESCAPE)
    M.opciones(p)[2].accion()
    _elegir(robot, "Comprar pilas")
    _elegir(robot, "Comprar batería externa")
    _elegir(robot, "Comprar generador")
    robot.tecla(pygame.K_ESCAPE)
    d = p.j.honra["arte_musica"]
    banco = p.j.portatil["externa"]
    assert banco == portatil.AJ.entero("externa_cargas")
    M.opciones_escenario(p)[0].accion()
    monkeypatch.setattr(redes_urbanas, "suministro", lambda *args, **kw: True)
    _elegir(robot, "Teclado electrónico")
    assert p.j.objetos["pilas"] == 1 and p.j.portatil["externa"] == banco
    monkeypatch.setattr(redes_urbanas, "suministro", lambda *args, **kw: False)
    _elegir(robot, "Teclado electrónico")
    assert not p.j.objetos.get("pilas") and p.j.portatil["externa"] == banco
    _elegir(robot, "Teclado electrónico")
    assert p.j.portatil["externa"] == banco - 1
    _elegir(robot, "Electricidad para actuar")
    _elegir(robot, "Generador portátil")
    robot.tecla(pygame.K_ESCAPE)
    _elegir(robot, "Teclado electrónico")
    assert d["combustible"] == 5 and d["conciertos"] == 4
    d["combustible"] = 0
    antes = p.j.dinero, p.dia, p.reloj, M.nivel(p)
    _elegir(robot, "Teclado electrónico")
    assert antes == (p.j.dinero, p.dia, p.reloj, M.nivel(p))


def test_curso_y_concurso_dj_con_equipo_propio_y_corriente(robot, monkeypatch):
    p = partida(robot)
    M.escuela(p)
    _elegir(robot, "Mezcla de DJ")
    assert M.nivel(p, "dj") == 10 and M.nivel(p, "musica") == 0
    robot.tecla(pygame.K_ESCAPE)
    resultados = []
    def jurado(n, texto):
        resultados.append((n, texto))

    M.concurso(p, "dj", jurado)
    assert not any("Controlador" in t for t in _textos(robot))
    robot.tecla(pygame.K_ESCAPE)
    M.opciones(p)[1].accion()
    _elegir(robot, "Controlador digital")
    robot.tecla(pygame.K_ESCAPE)
    monkeypatch.setattr(redes_urbanas, "suministro", lambda *args, **kw: False)
    M.concurso(p, "dj", jurado)
    _elegir(robot, "Controlador digital")
    assert not resultados
    p.j.objetos["pilas"] = 1
    dinero = p.j.dinero
    repetida = robot.app.pila[-1].opciones[0].accion
    _elegir(robot, "Controlador digital")
    repetida()
    assert len(resultados) == 1 and resultados[0][0] == M.puntuacion(p, "dj")
    assert p.j.dinero == dinero and not p.j.objetos.get("pilas")
    _poner(p, "baterias_infinitas")
    p.j.objetos["pilas"] = 1
    M.concurso(p, "dj", jurado)
    _elegir(robot, "Controlador digital")
    assert len(resultados) == 2 and p.j.objetos["pilas"] == 1


def test_banda_solo_con_truco_vigente_y_tres_familias(robot):
    p = partida(robot)
    p.j.objetos.update(guitarra=1, tambor=1, flauta=1)
    M.opciones(p)[0].accion()
    assert "Tocar toda la banda a solas" not in _textos(robot)
    _poner(p, "banda_solista")
    robot.app.pila[-1].refrescar(False)
    _elegir(robot, "Tocar toda la banda")
    assert all(M.nivel(p, f) == 2 for f in ("ritmo", "viento", "guitarra"))
    p.truco_alternar("banda_solista")
    _elegir(robot, "Tocar toda la banda")
    assert p.j.honra["arte_musica"]["conciertos"] == 1


def test_instrumentos_y_repertorio_segun_epoca_y_equipo(robot):
    p = partida(robot)
    assert "guitarra_electrica" not in M.catalogo(p, 1912)
    assert "lira" in M.catalogo(p, -100)
    assert "arpa_aurora" in M.catalogo(p, 2186)
    assert "lunas" in M.actuacion_npc(p, "Tara", anio=2186)
    q = SimpleNamespace(ficha={}, objetos={"guitarra": 1})
    assert "Guitarra española" in M.actuacion_npc(p, "Luz", q=q, anio=1912)
    assert "hueso" in M.instrumento_npc(p, 1, anio=-1000000)
    M.escuela(p, 1929)
    assert not any("DJ" in t for t in _textos(robot))
    robot.tecla(pygame.K_ESCAPE)
    M.opciones(p, 1929)[1].accion()
    _elegir(robot, "Flauta de caña")
    robot.tecla(pygame.K_ESCAPE)
    M.opciones(p, -1000000)[0].accion()
    _elegir(robot, "Flauta de caña")
    assert M.nivel(p, "viento") == 2


def test_ingles_escuela_y_recital_en_escenario(robot, monkeypatch):
    p = partida(robot)
    idioma = i18n.actual()
    try:
        monkeypatch.delenv("PUERTOBRAVO_IDIOMA", raising=False)
        assert i18n.cargar("en") == "en"
        assert M.opciones(p)[0].texto == "Busk here and collect tips"
        M.escuela(p)
        assert any(t.startswith("DJ mixing") for t in _textos(robot))
        robot.tecla(pygame.K_ESCAPE)
        p.j.objetos["guitarra"] = 1
        M.opciones_escenario(p)[0].accion()
        assert any(t.startswith("Spanish guitar") for t in _textos(robot))
    finally:
        i18n.cargar(idioma)
