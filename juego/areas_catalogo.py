"""Consultas del catálogo de áreas, sin cargar acciones ni partidas."""


def filas(p):
    d = p.datos.get("areas_servicio", [])
    return [a for a in d if isinstance(a, dict) and isinstance(a.get("negocio"), str)
            and isinstance(a.get("instalaciones"), list)] if isinstance(d, list) else []


def area(p, l):
    if l is None:
        return None
    encontrados = [a for a in filas(p) if l.id == a["negocio"] or l.id in a["instalaciones"]]
    return encontrados[0] if len(encontrados) == 1 else None


def negocio(p, l):
    a = area(p, l)
    return p.lug(a["negocio"]) if a else None


def es_oficio(p, o):
    return any(o.get("id") in a.get("oficios", []) for a in filas(p))
