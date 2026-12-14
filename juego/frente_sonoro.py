"""Entrada voluntaria desde una base militar al juego independiente instalado al lado."""
from pathlib import Path
import subprocess

import pygame

from . import rutas
from .i18n import tr
from .menus import Menu, Opcion


def _ejecutable():
    """Solo el juego vecino. Ni la partida ni los mods eligen el programa o sus argumentos."""
    try:
        vecino = Path(rutas.base()).resolve(strict=True).parent / "FrenteSonoro"
        for carpeta in (vecino, vecino / "FrenteSonoro"):
            exe = carpeta / "FrenteSonoro.exe"
            if exe.is_file() and exe.resolve(strict=True) == exe:
                return exe
    except (OSError, RuntimeError):
        return None
    return None


def _falta(app):
    app.decir(tr("No encuentro Frente Sonoro. Instala el juego oficial por separado en la carpeta FrenteSonoro, junto a la de Puerto Bravo. Dentro debe estar FrenteSonoro.exe."), True)


class Espera:
    """Solo consulta el proceso que acaba de abrir. El mezclador es el de Puerto Bravo."""
    pausa_mundo = True

    def __init__(self, app, proceso):
        self.app = app
        self.proceso = proceso
        self.volumen = app.mez.vols["maestro"]
        self.pausa = app.mez.mundo_pausado

    def al_entrar(self):
        self.app._frente_sonoro = self
        self.app.voz.callar()
        self.app.teclas.clear()
        self.app.mez.vols["maestro"] = 0.0
        self.app.mez.mundo_pausado = True

    def tecla(self, ev):
        if ev.key in (pygame.K_F1, pygame.K_ESCAPE, pygame.K_RETURN):
            self.app.decir(tr("Puerto Bravo está en pausa. Cierra Frente Sonoro para volver a la base."), True)

    def cerrado(self):
        if getattr(self.app, "_frente_sonoro", None) is self:
            self.app._frente_sonoro = None
            self.app.mez.vols["maestro"] = self.volumen
            self.app.mez.mundo_pausado = self.pausa
            self.app.teclas.clear()

    def actualizar(self, dt):
        app = self.app
        if self not in app.pila:
            self.cerrado()
            return
        try:
            estado = self.proceso.poll()
        except (OSError, ValueError):
            estado = -1
        if estado is not None:
            app.cerrar(self)
            if estado != 0:
                app.decir(tr("Frente Sonoro no terminó normalmente. Ya puedes continuar en Puerto Bravo."), True)


def confirmar(app, sede, vigente):
    """Revalida la puerta, la elección de base y la instalación tras la confirmación."""
    if not app.pila or app.pila[-1] is not sede or not vigente() or getattr(app, "_frente_sonoro", None):
        return
    exe = _ejecutable()
    if exe is None:
        return _falta(app)

    def abrir():
        if app.pila[-2:] != [sede, pregunta] or getattr(app, "_frente_sonoro", None):
            return
        app.cerrar(pregunta)
        if not app.pila or app.pila[-1] is not sede or not vigente():
            return app.decir(tr("Esta base militar ya no está disponible."), True)
        if _ejecutable() != exe:
            return _falta(app)
        try:
            proceso = subprocess.Popen([str(exe)], cwd=str(exe.parent), shell=False)
        except (OSError, ValueError):
            return app.decir(tr("No se pudo abrir Frente Sonoro. Comprueba la instalación. Sigues en la base."), True)
        app.abrir(Espera(app, proceso))

    pregunta = Menu(app, tr("¿Pausar Puerto Bravo y abrir este juego independiente? {ruta}").format(ruta=str(exe)), [
        Opcion(tr("No, seguir en la base"), lambda: app.cerrar(pregunta), ayuda=tr("No abre ningún programa.")),
        Opcion(tr("Sí, abrir Frente Sonoro"), abrir,
               ayuda=tr("Confirma solo si instalaste el juego oficial en esa ruta. Al cerrarlo vuelves a esta base."))])
    app.abrir(pregunta)
