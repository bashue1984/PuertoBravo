"""Identidad e inventario de una preparación propia, solo durante esta sesión (PR 106, 1.8.5).

Al terminar una descarga se apunta qué versión es, para qué instalación, y la huella de cada archivo preparado. Si se
vuelve a pedir la misma versión, se comprueba esa huella y se reutiliza, sin descargar ni extraer otra vez. Una
preparación de otra sesión no se adopta nunca: la carpeta se limpia y se descarga de nuevo."""
import hashlib
import os
import stat

from .i18n import tr
from . import actualizador as A


def identidad(info, programa):
    return (info.version, info.archivo, info.sha256, info.tamano,
            os.path.normcase(os.path.abspath(programa)))


def _normal(ruta):
    return os.path.normcase(os.path.abspath(ruta))


def _sin_enlace(ruta):
    s = os.lstat(ruta)
    if stat.S_ISLNK(s.st_mode) or getattr(s, "st_file_attributes", 0) & 1024:
        raise A.ErrorActualizacion(tr("La actualización preparada contiene una ruta enlazada. No se instala."))
    return s


def _cancelar(cancelado):
    if cancelado and cancelado():
        raise A.Cancelado(tr("Cancelado."))


def _huella(trabajo, cancelado=None):
    """Lo que hay en la carpeta de la preparación, archivo a archivo con su SHA-256. Los enlaces se miran solo dentro de
    ella: el juego puede estar bajo una carpeta enlazada o redirigida, y eso no debe impedir actualizar."""
    raiz = os.path.abspath(trabajo)
    _sin_enlace(raiz)
    entradas = {}
    def fallo(error):
        raise error
    for carpeta, dirs, files in os.walk(raiz, followlinks=False, onerror=fallo):
        _cancelar(cancelado)
        for nombre in sorted(dirs + files):
            ruta = os.path.join(carpeta, nombre)
            antes = _sin_enlace(ruta)
            relativa = os.path.relpath(ruta, raiz)
            if stat.S_ISDIR(antes.st_mode):
                entradas[relativa] = None
                continue
            if not stat.S_ISREG(antes.st_mode):
                raise A.ErrorActualizacion(tr("La actualización preparada contiene un archivo no permitido. No se instala."))
            h = hashlib.sha256()
            with open(ruta, "rb") as f:
                for bloque in iter(lambda: f.read(1024 * 1024), b""):
                    _cancelar(cancelado)
                    h.update(bloque)
            despues = _sin_enlace(ruta)
            if (antes.st_size, antes.st_mtime_ns, antes.st_ino) != (despues.st_size, despues.st_mtime_ns, despues.st_ino):
                raise A.ErrorActualizacion(tr("La actualización preparada ha cambiado. No se instala."))
            entradas[relativa] = h.hexdigest()
    return entradas


def recordar(info, bat, programa, trabajo, cancelado=None):
    """Después de descargar/verificar/extraer: vincula el lote a su instalación."""
    trabajo = os.path.abspath(trabajo)
    bat = os.path.abspath(bat)
    if _normal(os.path.dirname(bat)) != _normal(trabajo) or not os.path.isdir(os.path.join(trabajo, "nueva")):
        raise A.ErrorActualizacion(tr("La preparación no pertenece a esta actualización. No se instala."))
    huella = _huella(trabajo, cancelado)
    if os.path.basename(bat) not in huella or huella[os.path.basename(bat)] is None:
        raise A.ErrorActualizacion(tr("Falta el instalador de la versión preparada. No se instala."))
    return dict(identidad=identidad(info, programa), trabajo=trabajo, bat=bat, huella=huella,
                pid=os.getpid(), version=info.version)


def comprobar(preparada, programa, trabajo, cancelado=None):
    """Nunca adopta preparaciones de otra sesión ni vuelve a extraer encima."""
    if (preparada["pid"] != os.getpid() or preparada["identidad"][-1] != _normal(programa)
            or _normal(preparada["trabajo"]) != _normal(trabajo)
            or _normal(os.path.dirname(preparada["bat"])) != _normal(trabajo)):
        raise A.ErrorActualizacion(tr("La preparación no pertenece a esta actualización. No se instala."))
    if _huella(trabajo, cancelado) != preparada["huella"]:
        raise A.ErrorActualizacion(tr("La actualización preparada ha cambiado. No se instala."))
    return preparada["bat"]
