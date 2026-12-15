"""Identidad comercial de una puerta entre épocas, sin mover al cliente."""

PREFIJO = "premisa_epoca_"


def es_alias(l):
    return l is not None and str(getattr(l, "id", "")).startswith(PREFIJO)


def sistema(p):
    return getattr(getattr(p, "sis", None), "premisas_epocas", None)


def origen(p, l):
    """Una puerta desconocida no se convierte en un mostrador remoto."""
    if not es_alias(l):
        return l
    s = sistema(p)
    return s.origen(l) if s is not None else None


def clave(p, l):
    real = origen(p, l)
    return real.id if real is not None else None


def permite_compra(p, l):
    if not es_alias(l):
        return True
    s = sistema(p)
    return bool(s is not None and s.permite_compra(l))


def limpiar_mapas(mapas):
    """Elimina únicamente las puertas dinámicas de la partida anterior."""
    for m in mapas.values():
        for k in list(m.lugares_todos):
            if k.startswith(PREFIJO):
                m.lugares_todos.pop(k, None)
                m.lugares.pop(k, None)
