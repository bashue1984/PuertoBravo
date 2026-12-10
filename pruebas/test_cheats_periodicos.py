"""Edición pagada por fecha, archivo inmutable y nueva partida con mundo nuevo."""
import copy

import pygame
import pytest

from juego import cifrado, menus_juego as MJ, menus_trucos as MT, trucos as T, trucos_mundo as TM, world_news as W
from pruebas.test_182_trucos import _partida, _poner


def test_periodico_una_compra_por_fecha_y_noticias_en_directo_independientes(robot):
    p = _partida(robot)
    _poner(p, "noticias_mundo")
    TM.noticia(p, "noticias_fuego", barrio="Puerto inicial")
    money = p.j.dinero
    assert W.buy(p)
    paid = money - p.j.dinero
    assert paid == T.AJ.entero("periodico_precio")
    first = copy.deepcopy(W.archive(p)[0])
    TM.noticia(p, "noticias_fuego", barrio="Puerto posterior")
    assert "Puerto posterior" in " ".join(p.trucos_noticias())
    for _ in range(3):
        assert W.buy(p)
    assert p.j.dinero == money - paid and W.archive(p) == [first]
    assert "Puerto posterior" not in " ".join(first["titulares"])
    p.dia += 1
    assert W.buy(p) and p.j.dinero == money - 2 * paid
    assert W.archive(p)[0] == first and W.archive(p)[1]["id"] != first["id"]


@pytest.mark.parametrize("diario", [False, True], ids=["sin_diario", "con_diario"])
def test_periodico_compra_y_archivo_por_menus_nativos(robot, diario):
    p = _partida(robot)
    p.cfg["periodico_manana"] = diario
    assert p.pe_activo() is diario
    _poner(p, "noticias_mundo")
    lugar = next(l for l in p.lugares.values() if l.tipo == "periodico")
    MJ._periodico(p, lugar)
    menu = robot.app.pila[-1]
    menu.i = next(i for i, o in enumerate(menu.opciones) if o.texto.startswith("Comprar El Faro"))
    before = p.j.dinero
    robot.tecla(pygame.K_RETURN)
    assert robot.app.pila[-1] is menu
    money = p.j.dinero
    assert money == before - T.AJ.entero("periodico_precio")
    assert menu.opciones[menu.i].texto == "Leer El Faro de hoy, ya comprado"
    robot.tecla(pygame.K_RETURN)
    assert p.j.dinero == money and len(W.archive(p)) == 1
    robot.tecla(pygame.K_ESCAPE)
    MT.SUBMENUS["mis_periodicos"](p, T.POR_ID["mis_periodicos"])
    robot.app.pila[-1].i = next(i for i, o in enumerate(robot.app.pila[-1].opciones) if o.texto.startswith("El Faro del"))
    robot.tecla(pygame.K_RETURN)
    assert p.j.dinero == money and "El Faro del" in robot.dicho()


def test_periodico_guardado_cifrado_y_migracion_copia_nativa(robot, tmp_path):
    p = _partida(robot)
    _poner(p, "noticias_mundo")
    p.tru()["periodicos"] = [{"dia": p.dia, "titulares": ["Copia nativa ya pagada"]}]
    money = p.j.dinero
    assert W.buy(p) and p.j.dinero == money
    before = copy.deepcopy(W.archive(p))
    path = tmp_path / "p.pbs"
    cifrado.escribir_json(str(path), p.a_dict(), cifrado=True)
    robot.app.empezar_partida(cifrado.leer_json(str(path)))
    p = robot.p
    assert W.archive(p) == before
    assert W.buy(p) and p.j.dinero == money


def test_periodico_compra_fallida_apagado_red_y_callback_antiguo_no_cobran(robot, monkeypatch):
    p = _partida(robot)
    _poner(p, "noticias_mundo")
    p.j.dinero = 0
    assert not W.buy(p) and W.archive(p) == []
    p.j.dinero = 100
    p.truco_alternar("noticias_mundo")
    assert not W.buy(p) and p.j.dinero == 100
    _poner(p, "noticias_mundo")
    monkeypatch.setattr(p, "en_servidor", True)
    assert not W.buy(p)
    monkeypatch.setattr(p, "en_servidor", False)
    monkeypatch.setattr(p.app, "enlace", object())
    assert not W.buy(p)
    monkeypatch.setattr(p.app, "enlace", None)
    monkeypatch.setattr(p, "online_activo", lambda: True)
    assert not W.buy(p) and p.j.dinero == 100
    monkeypatch.setattr(p, "online_activo", lambda: False)
    monkeypatch.setattr(p, "es_anfitrion", lambda: True)
    assert not W.buy(p) and p.j.dinero == 100
    monkeypatch.setattr(p, "es_anfitrion", lambda: False)
    p.app.volver_al_menu()
    assert not W.buy(p) and p.j.dinero == 100


def test_periodico_ng_conserva_solo_copias_historicas_y_cobra_nueva_generacion(robot, monkeypatch):
    from juego import menus_partidas
    p = _partida(robot)
    _poner(p, "noticias_mundo", "partida_nueva_con_estudios")
    assert W.buy(p)
    edition = copy.deepcopy(W.archive(p)[0])
    TM.noticia(p, "noticias_fuego", barrio="Mundo anterior")
    old = copy.deepcopy(p.a_dict())
    monkeypatch.setattr(menus_partidas, "leer_ranura", lambda r, *a, **k: copy.deepcopy(old) if r == "5" else None)
    MJ.partida_mas(p.app)
    menu = p.app.pila[-1]
    menu.i = next(i for i, o in enumerate(menu.opciones) if o.texto == MJ.texto_ranura("5") and callable(o.accion))
    robot.tecla(pygame.K_RETURN)
    robot.saltar_dialogos()
    q = robot.p
    assert q is not p and q.j.ciclo == p.j.ciclo + 1
    assert W.archive(q)[0]["historico"] and W.archive(q)[0]["id"] == edition["id"]
    assert not q.tru().get("noticias") and not old["jugador"]["trucos"]["periodicos"][0].get("historico")
    money = q.j.dinero
    assert W.buy(q) and q.j.dinero == money - T.AJ.entero("periodico_precio")
    assert len(W.archive(q)) == 2 and W.archive(q)[1]["id"] != edition["id"]


def test_periodico_sin_opcion_conservar_no_traslada_archivo(robot):
    p = _partida(robot)
    _poner(p, "noticias_mundo")
    assert W.buy(p)
    old = copy.deepcopy(p.j.a_dict())
    p.j.trucos = {}
    p.truco_conservar(old)
    assert not p.tru().get("periodicos")
