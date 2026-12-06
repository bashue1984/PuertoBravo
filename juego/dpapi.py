"""Protección de datos de Windows (DPAPI) para lo que no puede leer nadie más: las claves de los servicios de IA.

cifrado.py solo impide la edición casual, porque su clave está en el propio código. DPAPI usa una clave que guarda
Windows para tu usuario: lo protegido solo lo puede leer tu cuenta de Windows en este ordenador. Si el archivo se copia
a otro equipo o lo abre otro usuario, no se puede leer (issue 118, A7c). Fuera de Windows no hay DPAPI: disponible()
devuelve False y quien lo usa tiene que decir con claridad que lo guarda legible."""
import ctypes
import sys

_ENTROPIA = b"puerto-bravo|claves-ia"           # no es secreta: separa lo de este juego de lo de otros programas


class _Blob(ctypes.Structure):
    _fields_ = [("cbData", ctypes.c_uint32), ("pbData", ctypes.POINTER(ctypes.c_char))]


def disponible():
    return sys.platform == "win32"


def _blob(datos):
    buf = ctypes.create_string_buffer(datos, len(datos))
    return _Blob(len(datos), ctypes.cast(buf, ctypes.POINTER(ctypes.c_char))), buf


def _llamar(funcion, datos):
    from ctypes import wintypes
    k32 = ctypes.windll.kernel32
    k32.LocalFree.argtypes = [ctypes.c_void_p]
    k32.LocalFree.restype = ctypes.c_void_p
    entrada, _b1 = _blob(datos)
    entropia, _b2 = _blob(_ENTROPIA)
    salida = _Blob()
    funcion.restype = wintypes.BOOL
    ok = funcion(ctypes.byref(entrada), None, ctypes.byref(entropia), None, None, 0x1, ctypes.byref(salida))  # 0x1: sin preguntar nada
    if not ok:
        raise OSError(ctypes.GetLastError(), "DPAPI")
    try:
        return ctypes.string_at(salida.pbData, salida.cbData)
    finally:
        k32.LocalFree(ctypes.cast(salida.pbData, ctypes.c_void_p))


def proteger(datos):
    """Bytes que solo podrá leer esta cuenta de Windows. OSError si no se puede."""
    if not disponible():
        raise OSError("DPAPI solo existe en Windows")
    return _llamar(ctypes.windll.crypt32.CryptProtectData, bytes(datos))


def desproteger(datos):
    """Lo que protegió proteger(). OSError si no se puede: otro usuario, otro equipo o un archivo dañado."""
    if not disponible():
        raise OSError("DPAPI solo existe en Windows")
    return _llamar(ctypes.windll.crypt32.CryptUnprotectData, bytes(datos))
