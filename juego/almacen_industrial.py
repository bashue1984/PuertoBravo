"""Existencias locales por época. Las rutas por turnos tienen su propio almacén."""
from . import estado_redes as ER


def zona(p, anio=None):
    if anio is None:
        return ER.zona(p)
    return ER.cuenta(p).setdefault("historicas", {}).setdefault(str(anio), {})


def existencias(p, anio=None):
    return zona(p, anio).setdefault("existencias", {})
