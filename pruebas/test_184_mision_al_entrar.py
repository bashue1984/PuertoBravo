"""Al entrar en un sitio con una misión (1.8.4, foro): «que te pregunte si quieres hacerla o entrar». Opción
mision_al_entrar: preguntar (de serie), directa (como antes) o marcada (solo la que marques en el móvil). La primera misión
del juego y las obligatorias empiezan siempre. Las pruebas automáticas van con la opción de serie, como el jugador."""
import pygame
import pytest

from juego import config
from juego import mision_al_entrar as MAE
from juego import opciones_dep as dep
from juego.menus import Menu


def _partida(robot):
    p = robot.nueva_partida()
    p.t_evento = 1e9
    return p


def _sitio_con_mision(p):
    """Un sitio con una misión que no es la primera del juego, y la misión."""
    for m in p.misiones_disponibles():
        if m["id"] != "tut01" and not m.get("honrada") and not m.get("obligatoria") and m["lugar"] in p.lugares:
            return p.lugares[m["lugar"]], m
    m = next(x for x in p.datos["misiones"] if x["id"] != "tut01" and not x.get("honrada") and x.get("lugar") in p.lugares and not x.get("tutorial"))
    return p.lugares[m["lugar"]], m


def _cerrar(robot):
    while robot.app.pila[-1] is not robot.p:
        robot.app.pila.pop()


def test_la_opcion():
    assert config.POR_DEFECTO["mision_al_entrar"] == "preguntar"
    assert config.OPCIONES["mision_al_entrar"] == ["preguntar", "directa", "marcada"]
    assert "mision_al_entrar" in dep.FOTO


def test_en_pruebas_va_la_opcion_de_serie(robot):
    p = robot.nueva_partida()
    assert MAE.modo(p) == "preguntar"                            # las pruebas, como el jugador
    p.cfg["mision_al_entrar"] = "directa"
    assert MAE.modo(p) == "directa"
    p.cfg["mision_al_entrar"] = "otra cosa"
    assert MAE.modo(p) == "preguntar"


def test_preguntar_hacer_o_solo_entrar(robot, monkeypatch):
    p = _partida(robot)
    l, m = _sitio_con_mision(p)
    empezadas, entradas = [], []
    monkeypatch.setattr(p, "empezar_mision_aqui", lambda m_, l_: empezadas.append(m_["id"]))
    from juego import menus_juego as mj
    monkeypatch.setattr(mj, "lugar", lambda p_, l_: entradas.append(l_.id))
    assert MAE.decidir(p, l, [m], None)
    menu = robot.app.pila[-1]
    assert isinstance(menu, Menu) and m["titulo"] in menu.titulo
    textos = [o.texto for o in menu.opciones]
    assert textos[0].startswith("Hacer la misión") and any(t.startswith("Solo entrar") for t in textos)
    assert any("no volver a preguntar" in t for t in textos)
    menu.i = 1                                                   # solo entrar
    robot.tecla(pygame.K_RETURN)
    assert entradas == [l.id] and empezadas == [] and not MAE.callado_hoy(p, l)
    MAE.decidir(p, l, [m], None)
    robot.app.pila[-1].i = 0                                     # hacer la misión
    robot.tecla(pygame.K_RETURN)
    assert empezadas == [m["id"]]
    MAE.decidir(p, l, [m], None)
    robot.app.pila[-1].i = 2                                     # entrar y no volver a preguntar hoy
    robot.tecla(pygame.K_RETURN)
    assert MAE.callado_hoy(p, l) and entradas == [l.id, l.id]
    MAE.decidir(p, l, [m], None)                                 # hoy ya no pregunta
    assert entradas == [l.id, l.id, l.id] and robot.app.pila[-1] is p
    assert "Hoy no se pregunta" in MAE.anuncio_txt(p, m) or p.lugar_act is not l
    p.dia += 1                                                   # mañana vuelve a preguntar
    assert not MAE.callado_hoy(p, l)
    _cerrar(robot)


def test_escape_no_entra_ni_empieza(robot, monkeypatch):
    p = _partida(robot)
    l, m = _sitio_con_mision(p)
    hechos = []
    monkeypatch.setattr(p, "empezar_mision_aqui", lambda *a: hechos.append("mision"))
    from juego import menus_juego as mj
    monkeypatch.setattr(mj, "lugar", lambda *a: hechos.append("entrar"))
    MAE.decidir(p, l, [m], None)
    robot.tecla(pygame.K_ESCAPE)
    assert robot.app.pila[-1] is p and hechos == []


@pytest.mark.parametrize("modo,esperado", [("directa", "mision"), ("marcada", "entrar")])
def test_directa_y_marcada(robot, monkeypatch, modo, esperado):
    p = _partida(robot)
    p.cfg["mision_al_entrar"] = modo
    l, m = _sitio_con_mision(p)
    hechos = []
    monkeypatch.setattr(p, "empezar_mision_aqui", lambda *a: hechos.append("mision"))
    from juego import menus_juego as mj
    monkeypatch.setattr(mj, "lugar", lambda *a: hechos.append("entrar"))
    MAE.decidir(p, l, [m], None)
    assert hechos == [esperado] and robot.app.pila[-1] is p
    MAE.decidir(p, l, [m], m)                                    # la marcada en el móvil empieza siempre
    assert hechos[-1] == "mision"
    assert ("Pulsa Intro para empezarla" in MAE.anuncio_txt(p, m)) == (modo == "directa")
    p.cfg["mision_al_entrar"] = "preguntar"


def test_las_obligatorias_empiezan_siempre(robot, monkeypatch):
    p = _partida(robot)
    l, m = _sitio_con_mision(p)
    hechos = []
    monkeypatch.setattr(p, "empezar_mision_aqui", lambda m_, l_: hechos.append(m_["id"]))
    for modo in ("preguntar", "marcada"):
        p.cfg["mision_al_entrar"] = modo
        MAE.decidir(p, l, [dict(m, obligatoria=True)], None)
        MAE.decidir(p, l, [dict(m, id="tut01")], None)
    assert hechos == [m["id"], "tut01"] * 2 and robot.app.pila[-1] is p
    p.cfg["mision_al_entrar"] = "preguntar"


def test_varias_misiones_se_eligen_o_se_entra(robot, monkeypatch):
    p = _partida(robot)
    l, m = _sitio_con_mision(p)
    otra = dict(m, id="otra_prueba", titulo="Otra de prueba")
    from juego import menus_juego as mj
    entradas = []
    monkeypatch.setattr(mj, "lugar", lambda *a: entradas.append(1))
    MAE.decidir(p, l, [m, otra], None)
    menu = robot.app.pila[-1]
    textos = [o.texto for o in menu.opciones]
    assert any("sin empezar ninguna" in t for t in textos) and any("no volver a preguntar" in t for t in textos)
    menu.i = next(k for k, t in enumerate(textos) if "no volver a preguntar" in t)
    robot.tecla(pygame.K_RETURN)
    assert entradas and MAE.callado_hoy(p, l)


def test_intro_en_la_puerta_pregunta(robot):
    """De punta a punta: Intro en la puerta de un sitio con misión abre la pregunta."""
    p = _partida(robot)
    l, m = _sitio_con_mision(p)
    if m not in p.misiones_disponibles() or l.mapa != p.mundo.id:
        pytest.skip("ninguna misión disponible al empezar en este mapa")
    p.teletransportar(l.x, l.y)
    robot.frames(2)
    assert p.lugar_al_alcance() is l
    p.interactuar()
    menu = robot.app.pila[-1]
    assert isinstance(menu, Menu) and ("misión" in menu.titulo or "misiones" in menu.titulo)
    _cerrar(robot)


def test_opcion_en_el_menu_con_ayuda(robot):
    robot.nueva_partida()
    from juego import menus_juego as mj
    secciones = mj.opciones(robot.app, abrir=False, construir=True)
    todas = []

    def recorrer(ops):
        for o in ops:
            todas.append(o)
            recorrer(getattr(o, "hijas", None) or [])
    recorrer(secciones)
    o = next(o for o in todas if getattr(o, "clave", None) == "mision_al_entrar")
    assert "preguntar" in o.texto and "hasta medianoche" in o.ayuda
