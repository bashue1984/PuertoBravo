"""Abre audio con Python para admitir rutas largas de Windows sin cambiar sus nombres."""
from contextlib import nullcontext
import ntpath
import os

_WINDOWS = os.name == "nt"


def sistema(ruta):
    """La ruta extendida es solo para E/S; no se guarda en nombres ni metadatos."""
    if not _WINDOWS or not isinstance(ruta, (str, bytes, os.PathLike)):
        return ruta
    valor = os.fspath(ruta)
    texto = os.fsdecode(valor)
    if texto.startswith("\\\\?\\"):
        return valor
    texto = ntpath.abspath(texto)
    texto = "\\\\?\\UNC\\" + texto[2:] if texto.startswith("\\\\") else "\\\\?\\" + texto
    return os.fsencode(texto) if isinstance(valor, bytes) else texto


def abrir(ruta, modo):
    """Cierra sus propios archivos, conservando abiertos los que presta el llamador."""
    if isinstance(ruta, (str, bytes, os.PathLike)):
        return open(sistema(ruta), modo)
    if isinstance(ruta, int):
        return os.fdopen(os.dup(ruta), modo)
    return nullcontext(ruta)
