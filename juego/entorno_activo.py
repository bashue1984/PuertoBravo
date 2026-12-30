"""Las dos simulaciones se pueden pausar por separado sin borrar la historia del mapa."""
from . import estado_redes as ER


def _activo(p, clave):
    cfg = getattr(p, "cfg", {})
    return ER.disponible(p) and bool(getattr(cfg, "v", cfg).get(clave, True))


def fauna(p):
    return _activo(p, "fauna_poblados")


def fenomenos(p):
    return _activo(p, "fenomenos_locales")
