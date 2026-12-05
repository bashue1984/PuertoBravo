"""La Nochevieja en la plaza (1.8.4, foro): «que cuando sea Nochevieja y se junten en el ayuntamiento tenga una historia,
como cuando vas al cine o al estadio, y que lo puedas ver con tus seres queridos». Invitar desde el móvil, vivirla por
partes con su guion, la afinidad que sube, el plantón si no vas, la opción, los datos y el editor."""
import json
import os

import pygame
import pytest

from juego import config, genero, rutas
from juego import nochevieja as NV
from juego import opciones_dep as dep
from juego import fiestas as FI
from juego.menus import Menu


def _partida(robot, genero_="h"):
    p = robot.nueva_partida(genero=genero_)
    p.cfg["sucesos"] = False
    p.t_evento = 1e9
    return p


def _noche(p, hora=22.5):
    """Lleva la partida a la noche de Nochevieja, en Puerto Bravo."""
    f = next(x for x in FI.FIESTAS if x["id"] == "nochevieja")
    dia = p.fi_proximo(f, 400)
    assert dia is not None
    p.dia, p.reloj = dia, hora * 60
    return f, dia


def _conocido(p, nombre, amistad=60):
    c = {"nombre": nombre, "amistad": amistad, "genero": "m", "ultimo": p.dia}
    p.j.conocidos.append(c)
    return c


def _cerrar(robot):
    while robot.app.pila[-1] is not robot.p:
        robot.app.pila.pop()


def _hasta_el_final(robot, esc, tope=4000):
    """Deja pasar la escena; en cada elección, la primera opción."""
    for _ in range(tope):
        cima = robot.app.pila[-1]
        if cima is robot.p or (esc.acabado and esc not in robot.app.pila):
            return
        if isinstance(cima, Menu):
            cima.i = 0
            robot.tecla(pygame.K_RETURN)
        else:
            esc.t = 0.0
            robot.frames(1)
    raise AssertionError("la escena no acaba")


def test_la_opcion_y_los_datos():
    assert config.POR_DEFECTO["nochevieja_plaza"] == "completa"
    assert config.OPCIONES["nochevieja_plaza"] == ["completa", "corta", "no"]
    assert "nochevieja_plaza" in dep.FOTO
    from juego import mundo
    assert {"nochevieja", "guiones_nochevieja"} <= set(mundo.SECCIONES_MUNDO_CUENTA)
    with open(os.path.join(rutas.DATOS, "mundo_cuenta.json"), encoding="utf-8") as fh:
        d = json.load(fh)
    assert len(d["guiones_nochevieja"]) >= 4 and {"orquesta", "lluvia"} <= {g["id"] for g in d["guiones_nochevieja"]}
    assert d["nochevieja"][0]["frases_numeros"][0] and d["nochevieja"][0]["afinidad"] > 0
    from editor import esquema
    assert "ajuste_nochevieja" in esquema.ESQUEMAS and "guion_nochevieja" in esquema.ESQUEMAS
    assert len(NV.GUIONES) >= 4
    for g in NV.GUIONES:
        for k in NV.MOMENTOS:
            assert g[k], (g["id"], k)


def test_los_datos_de_un_mod_cambian_los_guiones():
    try:
        NV.configurar({"nochevieja": [{"afinidad": 20}], "guiones_nochevieja": [{"id": "solo", "nombre": "Uno", "llegada": ["Hola"]}]})
        assert NV.AJ("afinidad") == 20 and [g["id"] for g in NV.GUIONES] == ["solo"] and NV.GUIONES[0]["fuegos"] == []
    finally:
        from juego import mundo
        NV.configurar(mundo.cargar_datos())
    assert len(NV.GUIONES) >= 4


def test_solo_esa_noche_y_en_su_sitio(robot):
    p = _partida(robot)
    f, dia = _noche(p)
    l = p.fi_lugar(f)
    if l is None or l.mapa != p.mundo.id:
        pytest.skip("la plaza no está en este mapa")
    assert NV.hoy_aqui(p, l)
    assert "Nochevieja" in NV.anuncio_txt(p, l)
    otro = next(x for x in p.lugares.values() if x.id != l.id)
    assert not NV.hoy_aqui(p, otro)
    p.reloj = 15 * 60                                            # por la tarde todavía no
    assert not NV.hoy_aqui(p, l)
    p.reloj = 22.5 * 60
    p.cfg["nochevieja_plaza"] = "no"
    assert not NV.hoy_aqui(p, l) and NV.opciones_movil(p, lambda *a, **k: a) == []
    p.cfg["nochevieja_plaza"] = "completa"
    p.cfg["fiestas_calendario"] = False
    assert not NV.hoy_aqui(p, l)
    p.cfg["fiestas_calendario"] = True
    p.en_servidor = True
    assert not NV.hoy_aqui(p, l)
    p.en_servidor = False


def test_invitar_desde_el_movil_y_el_planton(robot, monkeypatch):
    p = _partida(robot)
    f, dia = _noche(p)
    p.dia = dia - 2                                              # dos días antes
    lucia = _conocido(p, "Lucía", 60)
    from juego.menus import Opcion
    ops = NV.opciones_movil(p, Opcion)
    assert len(ops) == 1 and "Invitar" in ops[0].texto
    monkeypatch.setattr(NV.random, "random", lambda: 0.0)       # dice que sí
    ops[0].accion()
    m = robot.app.pila[-1]
    assert isinstance(m, Menu) and "¿Con quién?" in m.titulo
    m.i = next(k for k, o in enumerate(m.opciones) if o.texto.startswith("Lucía"))
    robot.tecla(pygame.K_RETURN)
    assert [x["nombre"] for x in NV.invitados(p, dia)] == ["Lucía"]
    assert "viene" in m.opciones[m.i].texto
    _cerrar(robot)
    p.dia, p.reloj = dia + 1, 10 * 60                            # no fuiste
    NV.paso(p)
    assert lucia["amistad"] == 60 - NV.AJ.entero("planton") and "Lucía" in robot.dicho()
    assert NV.invitados(p) == []


def test_quien_dice_que_no(robot, monkeypatch):
    p = _partida(robot)
    f, dia = _noche(p)
    _conocido(p, "Marga", 10)
    monkeypatch.setattr(NV.random, "random", lambda: 0.99)
    c = next(x for x in NV.candidatos(p) if x["nombre"] == "Marga")
    viene, texto = NV.invitar(p, c, dia)
    assert not viene and "Marga" in texto and NV.estado_txt(p, c, dia) == "no puede"


@pytest.mark.parametrize("genero_,modo", [("h", "completa"), ("m", "completa"), ("m", "corta")])
def test_vivir_la_noche_con_los_tuyos(robot, monkeypatch, genero_, modo):
    p = _partida(robot, genero_)
    p.cfg["nochevieja_plaza"] = modo
    f, dia = _noche(p)
    l = p.fi_lugar(f)
    if l is None:
        pytest.skip("sin plaza")
    ana = _conocido(p, "Ana", 50)
    bea = _conocido(p, "Bea", 50)
    monkeypatch.setattr(NV.random, "random", lambda: 0.0)
    for c in NV.candidatos(p):
        if c["nombre"] in ("Ana", "Bea"):
            assert NV.invitar(p, c, dia)[0]
    m = NV.menu_invitar(p, dia, f, en_plaza=lambda: NV.vivir(p, l, f))
    assert m.opciones[0].texto.startswith("Empezar la noche en la plaza") and "Ana" in m.opciones[0].texto
    robot.tecla(pygame.K_RETURN)
    esc = robot.app.pila[-1]
    assert esc.__class__.__name__ == "Escena"
    _hasta_el_final(robot, esc)
    dicho = genero.resolver(robot.dicho())
    assert "Ana" in robot.dicho() or "Bea" in robot.dicho()
    assert "[" not in " ".join(robot.app.voz.registro[-80:])
    assert ana["amistad"] > 50 and bea["amistad"] > 50
    assert p.j.stats.get("nocheviejas_plaza") == 1
    assert not NV.hoy_aqui(p, l)                                 # una vez por noche
    p.dia, p.reloj = dia + 1, 10 * 60
    antes = ana["amistad"]
    NV.paso(p)                                                   # fuiste: no hay plantón
    assert ana["amistad"] == antes
    assert dicho


def test_salir_antes_de_las_campanadas(robot):
    p = _partida(robot)
    f, dia = _noche(p)
    l = p.fi_lugar(f)
    if l is None:
        pytest.skip("sin plaza")
    esc = NV.vivir(p, l, f)
    robot.frames(2)
    robot.tecla(pygame.K_ESCAPE)
    assert esc.acabado and robot.app.pila[-1] is not esc
    assert "campanadas" in robot.dicho()


def test_intro_en_la_plaza_lo_ofrece(robot):
    p = _partida(robot)
    f, dia = _noche(p)
    l = p.fi_lugar(f)
    if l is None or l.mapa != p.mundo.id:
        pytest.skip("la plaza no está en este mapa")
    from juego import menus_juego as mj
    mj.lugar(p, l)
    menu = robot.app.pila[-1]
    assert isinstance(menu, Menu)
    assert any(o.texto == NV.AJ.frase("frases_opcion") for o in menu.opciones)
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
    o = next(o for o in todas if getattr(o, "clave", None) == "nochevieja_plaza")
    assert "completa" in o.texto and "doce nudos" in o.ayuda
