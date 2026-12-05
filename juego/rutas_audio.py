"""Windows transport paths for audio cache I/O; logical cache names stay unchanged."""
from contextlib import nullcontext
import ntpath
import os

_WINDOWS = os.name == 'nt'


def sistema(ruta):
    """Pass an absolute extended path to Windows; leave streams/other OSes alone."""
    if not _WINDOWS or not isinstance(ruta, (str, bytes, os.PathLike)):
        return ruta
    valor = os.fspath(ruta)
    texto = os.fsdecode(valor)
    if texto.startswith('\\\\?\\'):
        return valor
    texto = ntpath.abspath(texto)
    texto = '\\\\?\\UNC\\' + texto[2:] if texto.startswith('\\\\') else '\\\\?\\' + texto
    return os.fsencode(texto) if isinstance(valor, bytes) else texto


def _logica(ruta):
    """Remove only the Windows transport prefix after canonical resolution."""
    if not _WINDOWS:
        return ruta
    texto = os.fsdecode(ruta)
    if texto[:8].lower() == '\\\\?\\unc\\':
        texto = '\\\\' + texto[8:]
    elif texto.startswith('\\\\?\\'):
        texto = texto[4:]
    return os.fsencode(texto) if isinstance(ruta, bytes) else texto


def real(ruta):
    """Resolve containment through Windows extended I/O, returning a logical path."""
    return _logica(os.path.realpath(sistema(ruta)))


def abrir(ruta, modo):
    """Own handles opened from paths; preserve caller-owned file objects/descriptors."""
    return open(sistema(ruta), modo) if isinstance(ruta, (str, bytes, os.PathLike)) else nullcontext(ruta)
