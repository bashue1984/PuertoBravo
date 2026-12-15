"""Partida desde la base militar con el Frente Sonoro oficial instalado por el jugador."""
from pathlib import Path
import subprocess

import pygame

from . import frente_resultado, rutas
from .i18n import tr
from .menus import Menu, Opcion


def _ejecutable():
    """Preferir el componente interno. Nunca aceptar rutas de partidas o mods."""
    try:
        base = Path(rutas.base()).resolve(strict=True)
        for nombre in ("FrenteSonoroEnlace", "FrenteSonoro"):
            for raiz in (base, base.parent):
                carpeta = raiz / nombre
                for lugar in (carpeta, carpeta / "FrenteSonoro"):
                    exe = lugar / "FrenteSonoro.exe"
                    if exe.is_file() and exe.resolve(strict=True) == exe and exe.stat().st_nlink == 1:
                        return exe
    except (OSError, RuntimeError):
        return None
    return None


def _identidad(exe):
    try:
        datos = exe.stat()
        return datos.st_dev, datos.st_ino, datos.st_mtime_ns, datos.st_size
    except OSError:
        return None


def _falta(app):
    app.decir(tr("No encuentro Frente Sonoro. Extrae el juego oficial completo en la carpeta FrenteSonoro dentro de Puerto Bravo o junto a él. Debe contener FrenteSonoro.exe."), True)


class Espera:
    """Frente Sonoro lleva su propia ventana, su teclado y su audio hasta que sale."""
    pausa_mundo = True

    def __init__(self, app, proceso, sede, vigente, anotar, sesion):
        self.app = app
        self.proceso = proceso
        self.sede = sede
        self.vigente = vigente
        self.anotar = anotar
        self.sesion = sesion
        self.lector = None
        self.volumen = app.mez.vols["maestro"]
        self.pausa = app.mez.mundo_pausado

    def al_entrar(self):
        self.app._frente_sonoro = self
        self.app.voz.callar()
        self.app.teclas.clear()
        self.app.mez.vols["maestro"] = 0.0
        self.app.mez.mundo_pausado = True

    def tecla(self, ev):
        if self.lector is not None:
            if ev.key == pygame.K_ESCAPE:
                self._volver(tr("Has vuelto a la base sin registrar el resultado."))
            elif ev.key in (pygame.K_F1, pygame.K_RETURN):
                self._aviso()
        elif ev.key in (pygame.K_F1, pygame.K_ESCAPE, pygame.K_RETURN):
            self.app.decir(tr("Puerto Bravo está en pausa. Cierra Frente Sonoro para volver a la base."), True)

    def _aviso(self):
        self.app.decir(tr("Comprobando la última partida local. Escape para volver sin registrarla."), True)

    def cerrado(self):
        if getattr(self.app, "_frente_sonoro", None) is self:
            self.app._frente_sonoro = None
            self.app.mez.vols["maestro"] = self.volumen
            self.app.mez.mundo_pausado = self.pausa
            self.app.teclas.clear()
        if self.lector is not None:
            self.lector.close()
            self.lector = None

    def _volver(self, mensaje, resultado=None):
        app = self.app
        sonido = None
        if app.pila[-2:] == [self.sede, self] and getattr(app, "_frente_sonoro", None) is self:
            if not self.vigente():
                mensaje = tr("Esta base militar ya no está disponible.")
            elif resultado is not None:
                mensaje = self.anotar(resultado)
                sonido = "taller_golpe" if resultado == "victoria" else "sede_puerta"
            self.sede.antes = mensaje
        app.cerrar(self)
        if sonido:
            app.son(sonido)

    def actualizar(self, dt):
        if self not in self.app.pila:
            self.cerrado()
            return
        if self.lector is None:
            try:
                estado = self.proceso.poll()
            except (OSError, ValueError):
                estado = -1
            if estado is None:
                return
            if estado != 0:
                return self._volver(tr("Frente Sonoro no terminó normalmente. Ya puedes continuar en Puerto Bravo."))
            if self.anotar is None or self.app.pila[-2:] != [self.sede, self] or not self.vigente():
                return self._volver(tr("De vuelta en tu base militar."))
            self.lector = frente_resultado.leer(self.sesion)
            self._aviso()
        try:
            next(self.lector)
        except StopIteration as fin:
            self._volver(tr("Sin resultado. Activa las repeticiones en Frente Sonoro y termina una partida local fuera del tutorial."), fin.value)


def confirmar(app, sede, vigente, anotar):
    """Revalida la puerta, la elección de base y la instalación tras la confirmación."""
    if not app.pila or app.pila[-1] is not sede or not vigente() or getattr(app, "_frente_sonoro", None):
        return
    exe = _ejecutable()
    identidad = _identidad(exe) if exe is not None else None
    if identidad is None:
        return _falta(app)

    def abrir(registrar=False):
        if app.pila[-2:] != [sede, pregunta] or getattr(app, "_frente_sonoro", None):
            return
        app.cerrar(pregunta)
        if not app.pila or app.pila[-1] is not sede or not vigente():
            return app.decir(tr("Esta base militar ya no está disponible."), True)
        if _ejecutable() != exe:
            return _falta(app)
        sesion = frente_resultado.inicio(exe) if registrar else None
        if _identidad(exe) != identidad:
            return _falta(app)
        try:
            proceso = subprocess.Popen([str(exe)], cwd=str(exe.parent), shell=False)
        except (OSError, ValueError):
            return app.decir(tr("No se pudo abrir Frente Sonoro. Comprueba la instalación. Sigues en la base."), True)
        app.abrir(Espera(app, proceso, sede, vigente, anotar if registrar else None, sesion))

    pregunta = Menu(app, tr("¿Pausar Puerto Bravo y abrir el juego oficial en su propia ventana? {ruta}").format(ruta=str(exe)), [
        Opcion(tr("No, seguir en la base"), lambda: app.cerrar(pregunta), ayuda=tr("No abre ningún programa.")),
        Opcion(tr("Jugar y registrar el resultado local"), lambda: abrir(True),
               ayuda=tr("Confirma solo si instalaste el juego oficial ahí. Al salir se lee la última repetición local nueva. Si ganas, la banda refuerza la puerta una vez.")),
        Opcion(tr("Sí, abrir Frente Sonoro sin registrar resultados"), abrir,
               ayuda=tr("Confirma solo si instalaste el juego oficial ahí. Vuelves al cerrar su ventana. Puerto Bravo no lee las repeticiones."))])
    app.abrir(pregunta)
