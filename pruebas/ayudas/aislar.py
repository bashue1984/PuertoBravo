"""Guardar y restaurar lo que todas las pruebas de un proceso comparten, para que ninguna se lo deje cambiado a la
siguiente. pruebas/conftest.py los usa en cada prueba (fixture automático _proceso_como_estaba):

    with aislar.azar(), aislar.sys_path(), aislar.ajustes():
        ...la prueba...

- azar(): el estado del generador global de random (una prueba que hace random.seed no deja su secuencia a la siguiente).
- sys_path(): sys.path (las carpetas que una prueba añade, como herramientas o herramientas/i18n, se quitan al acabar).
- ajustes(): los números y las frases de todos los Ajustes del juego (juego/ajustes.py), en el sitio: los mismos
  diccionarios con lo que tenían, por si algún módulo guarda una referencia a AJ.n o AJ.l, y el mismo diccionario
  aunque la prueba haya puesto otro (AJ.n = {...}).
"""
import contextlib
import random
import sys


@contextlib.contextmanager
def azar():
    estado = random.getstate()
    try:
        yield
    finally:
        random.setstate(estado)


@contextlib.contextmanager
def sys_path():
    antes = list(sys.path)
    try:
        yield
    finally:
        sys.path[:] = antes


CAMPOS_AJUSTES = ("n", "l", "_n", "_l")


def _copia(d):
    return {k: (list(v) if isinstance(v, list) else v) for k, v in d.items()}


@contextlib.contextmanager
def ajustes():
    from juego import ajustes as A
    antes = [(a, [(c, getattr(a, c), _copia(getattr(a, c))) for c in CAMPOS_AJUSTES]) for a in A._TODOS]
    try:
        yield
    finally:
        for a, campos in antes:
            for c, d, copia in campos:
                if getattr(a, c) is not d:
                    setattr(a, c, d)
                if d != copia:
                    d.clear()
                    d.update(copia)
