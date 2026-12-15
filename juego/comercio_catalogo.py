"""Identidades de los mostradores con existencias y caja reales."""
from contextlib import contextmanager

from . import cafeterias, areas_catalogo


def _historicos(p):
    datos = p.datos.get("comercios_historicos", ())
    return (x for x in datos if isinstance(x, dict)) if isinstance(datos, list) else ()


def registros(p):
    consulta = getattr(p, "_consulta_catalogo_comercio", None)
    if consulta is not None:
        return list(consulta)
    return list(_historicos(p)) + cafeterias.registros(p)


class _Consulta(list):
    """Índice efímero de una consulta. Un identificador ambiguo nunca se ofrece."""
    def __init__(self, filas):
        super().__init__(filas)
        self.productos = None
        self.ofertas = {}
        self.tipos = {}
        self.negocios = None
        if all(f.get("negocio") is None or isinstance(f["negocio"], str) for f in filas):
            self.negocios = {}
            for f in filas:
                for ident in (f.get("lugar"), f.get("negocio")):
                    if isinstance(ident, str):
                        self.negocios.setdefault(ident, set()).add(f.get("negocio"))
        self.gestionados = {i for f in filas if not f.get("anexo")
                            for i in (f.get("lugar"), f.get("negocio")) if isinstance(i, str)}
        self.por_lugar = None
        if any(not isinstance(f.get("id"), str) or not isinstance(f.get("lugar"), str) for f in filas):
            return  # los datos no normalizados conservan la comparación completa
        unicos = {}
        for f in filas:
            ident = f["id"]
            if ident:
                unicos[ident] = f if ident not in unicos else None
        self.por_lugar = {}
        for f in unicos.values():
            if f is not None:
                self.por_lugar.setdefault(f["lugar"], []).append(f)


@contextmanager
def consulta(p):
    """Una búsqueda sin callbacks lee un catálogo coherente y lo descarta al salir."""
    anterior = getattr(p, "_consulta_catalogo_comercio", None)
    if anterior is not None:
        yield
        return
    p._consulta_catalogo_comercio = _Consulta(registros(p))
    try:
        yield
    finally:
        del p._consulta_catalogo_comercio


def gestionado(p, l):
    """No sustituye las cuentas ni los mostradores de otros negocios."""
    if l is None:
        return False
    if areas_catalogo.area(p, l) is not None:
        return True
    # Las cafeterías generadas siempre son anexos. Averiguar quién lleva
    # la caja de un negocio no necesita reconstruirlas en todas las ciudades.
    indice = getattr(getattr(p, "_consulta_catalogo_comercio", None), "gestionados", None)
    if indice is not None and isinstance(l.id, str):
        return l.id in indice
    return any(not s.get("anexo") and l.id in (s.get("lugar"), s.get("negocio")) for s in _historicos(p))


def servicios(p, l):
    if l is None:
        return []
    indice = getattr(getattr(p, "_consulta_catalogo_comercio", None), "por_lugar", None)
    if indice is not None:
        return [dict(s) for s in indice.get(l.id, ())]
    todos = registros(p)
    return [dict(s) for s in todos if s.get("lugar") == l.id and s.get("id")
            and sum(x.get("id") == s["id"] for x in todos) == 1]


def negocio(p, l):
    if l is None:
        return None
    comun = areas_catalogo.negocio(p, l)
    if comun is not None:
        return comun
    indice = getattr(getattr(p, "_consulta_catalogo_comercio", None), "negocios", None)
    if indice is not None and isinstance(l.id, str):
        ids = indice.get(l.id, ())
    else:
        ids = {s.get("negocio") for s in registros(p) if l.id in (s.get("lugar"), s.get("negocio"))}
    return p.lug(next(iter(ids))) if len(ids) == 1 and None not in ids else None
