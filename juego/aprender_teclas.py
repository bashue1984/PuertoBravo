"""El modo para aprender las teclas (versión 1.8.3), como la ayuda de entrada de NVDA.

Jugando, Control F1 (o «Aprender las teclas» en el menú de pausa) entra en un modo en el que cada tecla que pulsas dice lo
que hace ahí mismo, a pie o al volante, sin hacerlo. Escape, o Control F1 otra vez, sale. El mundo se queda quieto mientras
tanto. Usa las teclas cambiadas por el jugador: dice la tecla que pulsas y lo que hace la función que le has puesto; con
mando, el botón dice lo que hace. Los textos salen de la ayuda de teclas (ayuda.py) y de las teclas que se pueden cambiar
(teclado.py), así que no hay que escribirlos dos veces.
"""
from .i18n import tr
import re

import pygame

from . import ayuda, i18n, teclado

# Los nombres de las teclas en las etiquetas de la ayuda (en español: se leen con i18n.original).
_NOMBRES = {"intro": pygame.K_RETURN, "escape": pygame.K_ESCAPE, "espacio": pygame.K_SPACE, "retroceso": pygame.K_BACKSPACE,
            "tabulador": pygame.K_TAB, "re pág": pygame.K_PAGEUP, "av pág": pygame.K_PAGEDOWN, "inicio": pygame.K_HOME, "fin": pygame.K_END,
            "suprimir": pygame.K_DELETE, "insertar": pygame.K_INSERT, "coma": pygame.K_COMMA, "punto": pygame.K_PERIOD,
            "apóstrofo": pygame.K_QUOTE, "apostrophe": pygame.K_QUOTE,
            "flecha arriba": pygame.K_UP, "flecha abajo": pygame.K_DOWN, "flecha izquierda": pygame.K_LEFT, "flecha derecha": pygame.K_RIGHT}
_MODS = {"mayúsculas": "shift", "control": "ctrl", "alt": "alt"}
_FLECHAS = (pygame.K_UP, pygame.K_DOWN, pygame.K_LEFT, pygame.K_RIGHT)
_CTRL = (pygame.K_LCTRL, pygame.K_RCTRL)
_SOLO_MODS = (pygame.K_LSHIFT, pygame.K_RSHIFT, pygame.K_LCTRL, pygame.K_RCTRL, pygame.K_LALT, pygame.K_RALT)


def _tecla(nombre):
    n = nombre.strip().lower()
    if len(n) == 1 and n.isalnum():
        return ord(n)
    if re.fullmatch(r"f\d{1,2}", n) and 1 <= int(n[1:]) <= 12:
        return pygame.K_F1 + int(n[1:]) - 1
    return _NOMBRES.get(n)


def combinaciones(etiqueta):
    """Las pulsaciones que nombra una etiqueta de la ayuda: [(tecla, frozenset de modificadores)]. Vacío si no nombra ninguna.
    Se entiende en español: si la etiqueta viene traducida, se lee la original."""
    for e in (str(etiqueta), str(i18n.original(etiqueta))):
        c = _combinaciones(e.strip())
        if c:
            return c
    return []


def _combinaciones(e):
    b = e.lower()
    especiales = {"punto y coma o eñe": [(pygame.K_SEMICOLON, frozenset()), (ord("ñ"), frozenset())],
                  "flechas": [(k, frozenset()) for k in _FLECHAS],
                  "flechas izquierda y derecha": [(pygame.K_LEFT, frozenset()), (pygame.K_RIGHT, frozenset())],
                  "flecha izquierda y flecha derecha": [(pygame.K_LEFT, frozenset()), (pygame.K_RIGHT, frozenset())],
                  "mayúsculas izquierda con las flechas": [(k, frozenset({"shift"})) for k in _FLECHAS],
                  "números del 1 al 9": [(pygame.K_1 + n, frozenset()) for n in range(9)],
                  "control": [(k, frozenset()) for k in _CTRL]}
    if b in especiales:
        return especiales[b]
    fuera = []
    for parte in re.split(r",\s*|\s+y\s+", e):
        palabras = parte.split()
        mods = set()
        while palabras and palabras[0].lower() in _MODS and len(palabras) > 1:
            mods.add(_MODS[palabras.pop(0).lower()])
        k = _tecla(" ".join(palabras))
        if k is None:
            return []                                        # una etiqueta que no es de teclas («En el mar», «Rampas»)
        fuera.append((k, frozenset(mods)))
    return fuera


def contexto(p):
    """De qué grupos de la ayuda salen las teclas ahora: al volante o a pie, y lo de cualquier momento."""
    return ("coche", "general") if getattr(p.j, "veh", None) else ("pie", "general")


def que_hace(p, k, mods):
    """Lo que hace aquí la función de la tecla k con esos modificadores, o None."""
    for g in contexto(p):
        for etiqueta, que in ayuda.TECLAS.get(g, ()):
            if (k, frozenset(mods)) in combinaciones(etiqueta):
                return que
    if not mods or k in _SOLO_MODS:
        for kk, _, que in teclado.funciones():                   # las que no tienen su línea en la ayuda: la Mayúsculas, la coma...
            if kk == k:
                return que
    return None


def _mods(mod):
    m = set()
    if mod & pygame.KMOD_SHIFT:
        m.add("shift")
    if mod & pygame.KMOD_CTRL:
        m.add("ctrl")
    if mod & pygame.KMOD_ALT:
        m.add("alt")
    return m


def _prefijo(mods):
    return "".join(t for c, t in (("ctrl", tr("Control") + " "), ("alt", tr("Alt") + " "), ("shift", tr("Mayúsculas") + " ")) if c in mods)


class AprenderTeclas:
    """La pantalla del modo: no hace nada con las teclas, solo dice lo que harían."""
    pausa_mundo = True
    teclas_crudas = True                                         # la App no traduce: aquí se sabe qué tecla física has pulsado

    def __init__(self, p):
        self.p, self.app = p, p.app

    def al_entrar(self):
        self.app.son("aprender_teclas")
        donde = tr("al volante") if getattr(self.p.j, "veh", None) else tr("a pie")
        self.app.decir(tr("Modo para aprender las teclas, {donde}. Pulsa cualquier tecla y te digo lo que hace, sin hacerlo. Escape o Control F1 sale.").format(donde=donde), True)

    def describir(self, ev):
        """Lo que se dice al pulsar esta tecla."""
        cfg = self.app.cfg
        fisica = ev.key
        mod = getattr(ev, "mod", 0) or 0
        del_mando = getattr(ev, "mando", False)
        funcion = fisica if del_mando else teclado.traducir(cfg, fisica)
        mods = _mods(mod if del_mando else teclado.modificadores(cfg, mod, self.app.teclas | {funcion}))
        if fisica in _SOLO_MODS or funcion in _SOLO_MODS:
            mods.discard({pygame.K_LSHIFT: "shift", pygame.K_RSHIFT: "shift", pygame.K_LCTRL: "ctrl", pygame.K_RCTRL: "ctrl",
                          pygame.K_LALT: "alt", pygame.K_RALT: "alt"}.get(funcion, ""))
        nombre = ((_prefijo(_mods(mod)) if fisica not in _SOLO_MODS else "") + teclado.nombre(fisica)).strip()
        nombre = nombre[:1].upper() + nombre[1:]
        que = que_hace(self.p, funcion, mods)
        cambiada = "" if del_mando or funcion == fisica else " " + tr("(la has puesto en lugar de {t})").format(t=teclado.nombre(funcion))
        if que is None:
            return tr("{tecla}{cambiada}: aquí no hace nada.").format(tecla=nombre, cambiada=cambiada)
        return tr("{tecla}{cambiada}: {que}.").format(tecla=nombre, cambiada=cambiada, que=que)

    def tecla(self, ev):
        k = ev.key
        mod = getattr(ev, "mod", 0) or 0
        if k == pygame.K_ESCAPE or (k == pygame.K_F1 and mod & pygame.KMOD_CTRL):
            return self.salir()
        self.app.decir(self.describir(ev), True)

    def salir(self):
        self.app.son("aprender_teclas", tono=0.8)
        self.app.cerrar(self)
        self.app.decir(tr("Fin del modo para aprender las teclas. Vuelves al juego."), True)

    def actualizar(self, dt):
        pass

    def cerrado(self):
        pass


def abrir(p, desde_pausa=False):
    app = p.app
    if desde_pausa:
        while app.pila and app.pila[-1] is not p:                # del menú de pausa, de vuelta al juego
            app.cerrar(app.pila[-1])
    pantalla = AprenderTeclas(p)
    app.abrir(pantalla)
    return pantalla
