"""Foro 1052 y 1058 (1.8.6): el cuadro de texto de Windows, para escribir en cualquier idioma y editar a gusto."""
import ctypes
import sys
import threading
import time

import pygame
import pytest

from juego import config, cuadro_windows as CW
from juego.menus import EntradaTexto


def test_la_opcion():
    assert config.POR_DEFECTO["cuadro_windows"] == "f2" and config.OPCIONES["cuadro_windows"] == ["f2", "siempre", "no"]


def _responder(titulo, texto, ok=True):
    """Lo que haría quien juega: encuentra el cuadro, escribe y pulsa Aceptar (o Cancelar)."""
    user32 = ctypes.WinDLL("user32")
    for _ in range(100):
        h = user32.FindWindowW(None, titulo)
        if h:
            edit = user32.GetDlgItem(h, CW.ID_EDIT)
            user32.SetWindowTextW(edit, texto)
            user32.PostMessageW(h, CW.WM_COMMAND, CW.IDOK if ok else CW.IDCANCEL, 0)
            return
        time.sleep(0.05)


@pytest.mark.skipif(sys.platform != "win32", reason="solo en Windows")
def test_el_cuadro_de_windows_devuelve_lo_escrito_en_cualquier_idioma():
    t = threading.Thread(target=_responder, args=("Prueba del cuadro", "你好, Dani. Привет, ¿qué tal?"))
    t.start()
    assert CW.pedir("Prueba del cuadro", "hola") == "你好, Dani. Привет, ¿qué tal?"
    t.join()
    t = threading.Thread(target=_responder, args=("Prueba del cuadro", "nada", False))
    t.start()
    assert CW.pedir("Prueba del cuadro") is None
    t.join()


def test_f2_en_el_cuadro_del_juego_usa_el_de_windows(robot, monkeypatch):
    hecho = []
    monkeypatch.setattr(CW, "disponible", lambda: True)
    monkeypatch.setattr(CW, "pedir", lambda titulo, inicial="", maximo=120, secreto=False, ventana=None: "xin chào")
    e = EntradaTexto(robot.app, "Tu mensaje", hecho.append)
    robot.app.abrir(e)
    robot.app.cfg["cuadro_windows"] = "f2"
    e.tecla(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_F2, mod=0, unicode=""))
    assert e.aceptado and e.texto == "xin chào"
