"""Tablas de botones sin dependencias del motor ni de los menús del juego."""
import pygame as K

S = K.KMOD_SHIFT
PANTALLA = {"a": K.K_RETURN, "b": K.K_ESCAPE, "start": K.K_ESCAPE, "x": K.K_TAB, "y": K.K_n, "lb": K.K_HOME, "rb": K.K_d, "back": K.K_F1,
            "lt": K.K_BACKSPACE, "rt": K.K_SPACE, "arriba": K.K_UP, "abajo": K.K_DOWN, "izquierda": K.K_LEFT, "derecha": K.K_RIGHT,
            "l3": K.K_PAGEUP, "r3": K.K_PAGEDOWN}          # repasar los mensajes, también al recorrer un local por dentro (1.8.5)
# Una casa, un local o una tienda por dentro (sistemas.py): el móvil, el estado, la hora, el cuerpo y el portátil.
INTERIOR = dict(PANTALLA, lt=K.K_m, lb=K.K_v, rb=K.K_t, l3=(K.K_v, S), r3=(K.K_m, S))
