"""Aprender los sonidos de cualquier pack (1.8.4, foro 861). Arriba de Aprender los sonidos se elige de qué pack se
escuchan, sin cambiar el que usas en el juego: el que usas, los de serie o cualquier pack instalado. Si el pack no trae
un sonido, suena el de serie y se dice. Con un pack extendido, sus sonidos de más tienen su grupo. Con Usar este pack en
el juego te quedas con él. La elección se recuerda (aprender_pack)."""
import os
import shutil

import numpy as np
import pygame
import pytest

from juego import catalogo_sonidos as cat, menus_juego, packs, sintesis
from juego.config import POR_DEFECTO

SR = sintesis.SR
PACK = "_prueba_aprender"


def _tono(f, dur=0.5, amp=0.3):
    t = np.arange(int(SR * dur)) / SR
    return (amp * np.sin(2 * np.pi * f * t) * np.hanning(len(t))).astype(np.float32)


@pytest.fixture
def pack():
    ruta = os.path.join(packs.carpeta_packs(), PACK)
    shutil.rmtree(ruta, ignore_errors=True)
    os.makedirs(ruta)
    sintesis.escribir_audio(os.path.join(ruta, "disparo_pistola"), _tono(900, 0.37))
    sintesis.escribir_audio(os.path.join(ruta, "disparo_pistola_lejos"), _tono(300))
    sintesis.escribir_audio(os.path.join(ruta, "pitido_oidos_1"), _tono(5000, 1.0, 0.1))
    packs._CLASES.clear()
    yield PACK
    packs._CLASES.clear()
    shutil.rmtree(ruta, ignore_errors=True)


def _abrir(app):
    menus_juego.sonidos(app)
    return app.pila[-1]


def _textos(m):
    return [o.texto for o in m.opciones]


def _tocar(app, m, sonido):
    """Entra en el grupo del sonido, lo hace sonar y vuelve. Devuelve [(nombre, datos registrados)] de lo que sonó."""
    sonados, original = [], app.mez.sonar
    app.mez.sonar = lambda n, **k: (sonados.append((n, app.mez.sonidos.get(n))), original(n, **k))[1]
    try:
        for o in list(m.opciones):
            if not o.texto.endswith(" sonidos") or o.texto.startswith("Los más importantes"):
                continue
            o.accion()
            g = app.pila[-1]
            op = next((x for x in g.opciones if x.texto.startswith(cat.nombre(sonido) + ".")), None)
            if op:
                op.accion()
                app.cerrar(g)
                return sonados
            app.cerrar(g)
    finally:
        app.mez.sonar = original
    raise AssertionError(sonido)


def test_la_opcion_y_su_valor_de_serie():
    assert POR_DEFECTO["aprender_pack"] == "actual"


def test_elegir_el_pack_que_escuchas_sin_cambiar_el_del_juego(robot, pack):
    app = robot.app
    app.cfg["pack_sonidos"] = ""
    app.cfg["aprender_pack"] = "actual"
    app.recargar_sonidos()
    m = _abrir(app)
    assert _textos(m)[0] == "Escuchar los sonidos de: los de serie, el que usas en el juego"
    assert "Usar este pack en el juego" not in _textos(m) and not any(t.startswith("Sonidos extendidos") for t in _textos(m))
    assert m.opciones[0].ayuda and "No cambia el pack del juego" in m.opciones[0].ayuda
    m.i = 0
    for _ in range(20):                                                  # hasta el pack de la prueba
        robot.tecla(pygame.K_RIGHT)
        if app.cfg["aprender_pack"] == PACK:
            break
    assert app.cfg["aprender_pack"] == PACK and app.cfg["pack_sonidos"] == ""
    assert app.voz.registro[-1].startswith("Escuchar los sonidos de: ") and "pack extendido" in app.voz.registro[-1]
    t = _textos(m)
    assert t[0].startswith("Escuchar los sonidos de: ") and "pack extendido" in t[0] and t[0].endswith("no es el que usas")
    assert "Sonidos extendidos de este pack: 2 sonidos" in t and "Usar este pack en el juego" in t and t[-1] == "Volver"
    assert not any("lejos" in x.lower() and x.endswith(" sonidos") and x.startswith("Otros") for x in t)
    # el del pack, igualado al de serie; uno que no trae, el de serie y lo dice
    sonado = _tocar(app, m, "disparo_pistola")
    assert len(sonado) == 1 and sonado[0][0] == menus_juego.MUESTRA_APRENDER
    esperado, del_pack = packs.muestra(PACK, "disparo_pistola", app.cfg)
    assert del_pack and np.allclose(sonado[0][1], esperado)
    sonado = _tocar(app, m, "claxon")
    assert sonado[0][0] == menus_juego.MUESTRA_APRENDER and np.allclose(sonado[0][1], packs.muestra_de_serie("claxon", app.cfg))
    assert "Este pack no lo trae: suena el de serie." in app.voz.registro[-3:]
    # el grupo de los extendidos
    o = next(x for x in m.opciones if x.texto.startswith("Sonidos extendidos de este pack"))
    o.accion()
    g = app.pila[-1]
    assert g.opciones[0].texto.startswith(cat.nombre("disparo_pistola") + ", oído de lejos. ")
    assert g.opciones[1].texto.startswith("Pitido de oídos 1. ")
    sonados, original = [], app.mez.sonar
    app.mez.sonar = lambda n, **k: (sonados.append(n), original(n, **k))[1]
    g.opciones[0].accion()
    app.mez.sonar = original
    assert sonados == [menus_juego.MUESTRA_APRENDER]
    app.cerrar(g)
    # te quedas con él
    next(x for x in m.opciones if x.texto == "Usar este pack en el juego").accion()
    assert app.cfg["pack_sonidos"] == PACK and app.cfg["aprender_pack"] == "actual"
    assert app.voz.registro[-1].startswith("Hecho: ahora usas ") and "Sus opciones están en Opciones, Sonido y música" in app.voz.registro[-1]
    assert "Usar este pack en el juego" not in _textos(m) and _textos(m)[0].endswith("el que usas en el juego")
    # con el pack en el juego, el sonido del pack suena tal cual, por su nombre
    assert [n for n, _ in _tocar(app, m, "disparo_pistola")] == ["disparo_pistola"]
    app.cerrar(m)
    app.cfg["pack_sonidos"] = ""
    app.recargar_sonidos()


def test_los_de_serie_con_un_pack_en_el_juego_y_un_pack_que_ya_no_esta(robot, pack):
    app = robot.app
    app.cfg["pack_sonidos"] = PACK
    app.recargar_sonidos()
    app.cfg["aprender_pack"] = ""                                          # los de serie, aunque uses un pack
    m = _abrir(app)
    assert _textos(m)[0] == "Escuchar los sonidos de: los de serie, no es el que usas"
    sonado = _tocar(app, m, "disparo_pistola")
    assert sonado[0][0] == menus_juego.MUESTRA_APRENDER and np.allclose(sonado[0][1], packs.muestra_de_serie("disparo_pistola", app.cfg))
    assert "Este pack no lo trae: suena el de serie." not in app.voz.registro[-3:]
    app.cerrar(m)
    app.cfg["aprender_pack"] = "_no_existe"                               # desinstalado: el que usas
    assert menus_juego.pack_aprender(app.cfg) == PACK
    app.cfg["aprender_pack"] = "actual"
    app.cfg["pack_sonidos"] = ""
    app.recargar_sonidos()


def test_tu_ajuste_de_volumen_vale_tambien_al_escuchar_otro_pack(app, pack):
    app.cfg["vol_sonidos"]["disparo_pistola"] = 0.5
    try:
        a, _ = packs.muestra(PACK, "disparo_pistola", app.cfg)
        app.cfg["vol_sonidos"].pop("disparo_pistola")
        b, _ = packs.muestra(PACK, "disparo_pistola", app.cfg)
        assert np.allclose(a, b * 0.5, atol=1e-6)
    finally:
        app.cfg["vol_sonidos"].pop("disparo_pistola", None)
    assert packs.muestra("", "claxon", app.cfg) == (None, False) and packs.muestra(PACK, "claxon", app.cfg) == (None, False)
    assert [x[:2] for x in packs.extendidos_de(PACK)] == [("disparo_pistola_lejos", "lejos"), ("pitido_oidos_1", "pitido")]
    assert packs.instalado(PACK) and not packs.instalado("") and not packs.instalado("_no_existe")
