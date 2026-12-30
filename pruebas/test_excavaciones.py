"""Hallazgos de la partida local. Se puede pausar entre el plano y la identificación."""
import json
from pathlib import Path

import pygame

from juego import cuaderno_campo, excavaciones as X, i18n
from juego.entidades import Jugador
from juego.menus import Menu
from pruebas.test_comunidades import elegir, fila
from pruebas.test_historica import partida, pasado


def abrir(p, guardar, anio=None, vigente=lambda: True):
    base = Menu(p.app, "Campo", X.opciones(p, anio, vigente, guardar))
    p.app.abrir(base)
    base.opciones[0].accion()
    return p.app.pila[-1]


def test_pista_error_pausa_y_registro_unico(robot):
    p = partida(robot)
    antes = p.dia, p.reloj, p.pos(), p.j.dinero
    notas = cuaderno_campo.registros(p)
    origen = cuaderno_campo.lugar(p)
    abrir(p, lambda n: cuaderno_campo.guardar(p, origen, n, "arqueologia"))
    elegir(robot, "Muelle de las Tres Mareas")
    robot.tecla(pygame.K_F1)
    assert "plano" in robot.dicho()
    elegir(robot, "Excavar al oeste")
    assert "Solo hay tierra" in robot.dicho()
    elegir(robot, "Repetir la pista")
    assert "sale el sol" in robot.dicho()
    vieja = fila(p, "Excavar al este").accion
    elegir(robot, "Excavar al este")
    elegir(robot, "Reloj de bolsillo")
    assert "Apagón" in robot.dicho() and not notas
    vieja()
    j = Jugador()
    j.de_dict(json.loads(json.dumps(p.j.a_dict())))
    assert j.redes.datos["cuaderno_campo"]["yacimientos"] == {"muelle": 1}
    robot.tecla(pygame.K_ESCAPE)
    elegir(robot, "Muelle de las Tres Mareas")
    confirmar = fila(p, "Sirena de mano").accion
    elegir(robot, "Sirena de mano")
    confirmar()
    assert list(notas) == ["exc/exc_muelle"]
    nota = notas["exc/exc_muelle"]
    assert nota["origen"] == 1944 and nota["anio"] == 2026
    assert "cuna" in nota["detalle"] and "Capa 2" in robot.dicho()
    assert not cuaderno_campo.guardar(p, cuaderno_campo.lugar(p, 2186), X._registro(p.datos["excavaciones"][0]), "arqueologia")
    elegir(robot, "Oír de nuevo. Sirena")
    assert "cuna" in robot.dicho() and len(notas) == 1
    assert (p.dia, p.reloj, p.pos(), p.j.dinero) == antes


def test_estratos_compartidos_por_fecha_sin_hallazgos_futuros(robot):
    p = partida(robot)
    notas = []

    def guardar(nota):
        notas.append(nota)
        return True

    def completar(anio):
        sitios = abrir(p, guardar, anio)
        for o in sitios.opciones[:-1]:
            o.accion()
            y = p.app.pila[-1]
            assert isinstance(y, X.Yacimiento)
            for f in y.capas:
                assert f["anio"] < anio
                if y.pendiente() is f:
                    sector = {"oeste": "Excavar al oeste", "centro": "Excavar en el centro", "este": "Excavar al este"}[f["sector"]]
                    elegir(robot, sector)
                    elegir(robot, f["nombre"])
            assert "completa" in y.titulo
            robot.tecla(pygame.K_ESCAPE)
        for _ in range(2):
            robot.tecla(pygame.K_ESCAPE)

    assert X.opciones(p, 1912, lambda: True, guardar) == []
    completar(1929)
    assert sorted(n["origen"] for n in notas) == [-21000, -1200, 410, 1250, 1912]
    completar(2026)
    assert len(notas) == 7
    completar(2186)
    completar(1929)
    assert len(notas) == len({n["id"] for n in notas}) == 8
    for nota in notas:
        assert nota["tipo"] == "arqueologia" and nota["nombre"] and nota["detalle"]
        assert (Path(__file__).parents[1] / "data" / "sonidos" / "por_defecto" / (nota["sonido"] + ".flac")).is_file()


def test_opcion_caducidad_datos_invalidos_y_duplicado(robot, monkeypatch):
    p = partida(robot)
    pasado(p)
    vigente = [True]
    registros = []
    f = p.datos["excavaciones"][1]
    monkeypatch.setitem(p.datos, "excavaciones", [None, {}, f, f, dict(f, id="x", alternativas=["A", "A"]),
                                                  dict(f, id="y", anio=True), dict(f, id="z", sector="sur")])
    assert X._sitios(p, 1929) == {f["sitio"]: [f]}
    cuaderno_campo.archivo(p)["yacimientos"] = []
    abrir(p, registros.append, vigente=lambda: vigente[0])
    elegir(robot, "Muelle")
    elegir(robot, "Excavar en el centro")
    accion = fila(p, "Campana del vapor").accion
    vigente[0] = False
    accion()
    vigente[0] = True
    p.cfg["excavaciones"] = False
    accion()
    assert not registros and X.opciones(p, None, lambda: True, registros.append) == []
    p.cfg["excavaciones"] = True
    accion()
    assert "ya estaba" in robot.dicho() and len(registros) == 1
    robot.tecla(pygame.K_ESCAPE)
    accion()
    assert "1 de 1" in fila(p, "Muelle").texto and len(registros) == 1


def test_ingles_y_ayuda(robot, monkeypatch):
    p = partida(robot)
    anterior = i18n.actual()
    try:
        monkeypatch.setenv("PUERTOBRAVO_IDIOMA", "en")
        assert i18n.cargar("en") == "en"
        for f in p.datos["excavaciones"]:
            for s in (f["sitio"], f["nombre"], f["pista"], f["rasgo"], f["detalle"], *f["alternativas"]):
                assert i18n.tr(s) != s
        notas = []
        sitios = abrir(p, notas.append)
        assert sitios.titulo == "Archaeological digs"
        elegir(robot, "Shepherds")
        elegir(robot, "Dig in the west")
        elegir(robot, "Mountain sheep bell")
        elegir(robot, "Dig in the east")
        elegir(robot, "Stone lamp")
        assert "21000 BCE" in notas[-1]["detalle"] and "frozen pass" in notas[-1]["detalle"]
    finally:
        monkeypatch.setenv("PUERTOBRAVO_IDIOMA", anterior)
        i18n.cargar(anterior)
