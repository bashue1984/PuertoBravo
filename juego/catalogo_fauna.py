"""Catálogo común para las capturas, los animales de compañía y el comercio."""
from .i18n import tr


GRUPOS = ("tierra", "aire", "agua", "reptil", "insecto", "roedor", "gusano", "planta")


def especies(p):
    for f in p.datos.get("fauna_viva", ()):
        if (isinstance(f, dict) and isinstance(f.get("id"), str) and f["id"] and isinstance(f.get("nombre"), str)
                and f.get("grupo") in GRUPOS and type(f.get("precio")) is int and 0 < f["precio"] <= 10000
                and type(f.get("raciones")) is int and 0 <= f["raciones"] <= 100
                and type(f.get("cupo")) is int and 0 <= f["cupo"] <= 10000
                and type(f.get("desde")) is int and type(f.get("hasta")) is int):
            yield f


def ficha(p, ident):
    for f in especies(p):
        if f["id"] == ident:
            return dict(f, nombre=tr(f["nombre"]))
    return {}


def sonido(f):
    if f["grupo"] == "aire":
        return "gaviota" if f["id"] in ("gaviota", "charran") else "pajaro"
    return "salpicadura" if f["grupo"] == "agua" else "hojas_rama"
