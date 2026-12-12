"""Identidades de los mostradores con existencias y caja reales."""
from contextlib import contextmanager

from . import cafeterias, areas_catalogo


def registros(p):
    consulta = getattr(p, "_consulta_catalogo_comercio", None)
    if consulta is not None:
        return list(consulta)
    datos = p.datos.get("comercios_historicos", ())
    return ([x for x in datos if isinstance(x, dict)] if isinstance(datos, list) else []) + cafeterias.registros(p)


@contextmanager
def consulta(p):
    """Una búsqueda sin callbacks lee un catálogo coherente y lo descarta al salir."""
    anterior = getattr(p, "_consulta_catalogo_comercio", None)
    if anterior is not None:
        yield
        return
    p._consulta_catalogo_comercio = registros(p)
    try:
        yield
    finally:
        del p._consulta_catalogo_comercio


def gestionado(p, l):
    """No sustituye las cuentas ni los mostradores de otros negocios."""
    return l is not None and (areas_catalogo.area(p, l) is not None
                              or any(not s.get("anexo") and l.id in (s.get("lugar"), s.get("negocio")) for s in registros(p)))


def servicios(p, l):
    if l is None:
        return []
    todos = registros(p)
    return [dict(s) for s in todos if s.get("lugar") == l.id and s.get("id")
            and sum(x.get("id") == s["id"] for x in todos) == 1]


def negocio(p, l):
    if l is None:
        return None
    comun = areas_catalogo.negocio(p, l)
    if comun is not None:
        return comun
    ids = {s.get("negocio") for s in registros(p) if l.id in (s.get("lugar"), s.get("negocio"))}
    return p.lug(next(iter(ids))) if len(ids) == 1 and None not in ids else None
