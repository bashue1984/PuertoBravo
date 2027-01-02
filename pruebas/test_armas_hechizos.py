"""El primer grupo de Armas prepara hechizos sin aprenderlos ni lanzarlos."""
import pygame
import pytest

from juego import ciclo_vida as C, i18n, magia, menus_juego
from pruebas.ayudas import elegir
from pruebas.test_171_mando import Md
from pruebas.test_182_trucos import _poner
from pruebas.test_historica import partida, pasado


def _hechizos(p, invocacion=0):
    armas = [magia.ficha(p, k)["nombre"] for k in sorted(magia.IDS, key=lambda k: magia.ficha(p, k)["dano"])]
    return armas + [f"Invocar espíritus. Dominio, {invocacion} por ciento."]


def test_hechizos_primero_incluso_con_pistola_y_sin_magia(robot):
    p = partida(robot, trucos=False)
    p.dar_arma("pistola", 12)
    p.elegir_arma("pistola")
    robot.tecla(pygame.K_i)
    elegir(robot, "Armas")
    armas = p.app.pila[-1]
    assert armas.i == 0 and armas.opciones[0].texto == "Hechizos"
    robot.tecla(pygame.K_F1)
    assert "Intro prepara uno" in robot.dicho()
    robot.tecla(pygame.K_RETURN)
    assert [o.texto for o in p.app.pila[-1].opciones] == _hechizos(p) + ["Psiónica", "Volver"]
    assert "Sutura de luz" in robot.dicho()
    assert all("Dominio, 0 por ciento." in o.ayuda for o in p.app.pila[-1].opciones[:-3])
    assert "espíritu" in p.app.pila[-1].opciones[-3].ayuda
    assert "magia" not in C.cuerpo(p)
    robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1] is armas and armas.i == 0 and p.j.arma == "pistola"
    assert not magia.aprendidos(p) and not p.trucos_marcada()
    elegir(robot, "Cuerpo a cuerpo")
    elegir(robot, "Combate sin armas")
    elegir(robot, "Puños")
    assert p.app.pila[-1] is p and p.j.arma == "punos"


def test_mando_muestra_tambien_los_no_aprendidos_y_recuerda_la_seleccion(robot):
    p = partida(robot)
    pasado(p)
    C.cuerpo(p)["magia"] = dict(v=1, oficio="mago", hechizos=[magia.SUTURA, magia.PASO])
    foco = p.j.foco
    md = Md(robot)
    md.combinar("r3")
    md.elegir("Armas", empieza=True)
    armas = p.app.pila[-1]
    textos = [o.texto for o in armas.opciones]
    assert textos[0] == "Hechizos" and textos.count("Hechizos") == 1
    assert not any(t.startswith(("Sutura de luz", "Paso de niebla")) for t in textos)
    md.pulsar("a")
    menu = p.app.pila[-1]
    assert [o.texto for o in menu.opciones] == _hechizos(p) + ["Psiónica", "Volver"]
    assert magia.aprendidos(p) == [magia.SUTURA, magia.PASO]
    assert all(o.ayuda for o in menu.opciones)
    md.elegir("Paso de niebla")
    assert p.app.pila[-1] is p and p.j.arma == magia.PASO and p.j.foco == foco
    assert not set(magia.IDS).intersection(p.j.armas)
    menus_juego.menu_armas(p)
    md.pulsar("a")
    menu = p.app.pila[-1]
    assert menu.opciones[menu.i].texto == "Paso de niebla, en la mano"


@pytest.mark.parametrize("cambio", ["cerrar", "pacifismo", "cuerpo", "truco"])
def test_una_fila_antigua_no_prepara_un_hechizo_prestado(robot, cambio):
    p = partida(robot)
    pasado(p)
    _poner(p, "todos_hechizos")
    menus_juego.menu_armas(p)
    elegir(robot, "Hechizos")
    menu = p.app.pila[-1]
    assert [o.texto for o in menu.opciones[:-1]] == _hechizos(p, invocacion=100) + ["Psiónica"]
    accion = next(o.accion for o in menu.opciones if o.texto == "Rayo de tormenta")
    if cambio == "cerrar":
        robot.tecla(pygame.K_ESCAPE)
        elegir(robot, "Hechizos")
    elif cambio == "pacifismo":
        p.cfg["pacifismo"] = True
    elif cambio == "cuerpo":
        p.j.comunidad.ciclo_vida["jugador"] = C.cuerpo(p).copy()
    else:
        p.truco_alternar("todos_hechizos")
    antes = list(p.app.pila), p.j.arma, p.j.foco
    accion()
    assert (p.app.pila, p.j.arma, p.j.foco) == antes
    assert "magia" not in C.cuerpo(p)


def test_menu_de_hechizos_en_ingles(robot, monkeypatch):
    p = partida(robot, trucos=False)
    anterior = i18n.actual()
    monkeypatch.delenv("PUERTOBRAVO_IDIOMA", raising=False)
    try:
        assert i18n.cargar("en") == "en"
        menus_juego.menu_armas(p)
        fila = p.app.pila[-1].opciones[0]
        assert fila.texto == "Spells" and "Press Enter" in fila.ayuda
        robot.tecla(pygame.K_RETURN)
        assert p.app.pila[-1].opciones[0].texto == "Suture of Light"
        assert "0" in p.app.pila[-1].opciones[0].ayuda
    finally:
        i18n.cargar(anterior)
