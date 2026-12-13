"""Cede la custodia del dependiente a la población ordinaria una sola vez."""
import copy
import uuid

from . import necesidades_npc as N, nucleo_espiritu as NS, posesion_estado as PE


def _cuerpo(r):
    return r.get("cuerpo", {}).get("ciclo_vida", {}).get("id") if isinstance(r, dict) else None


def _ocupado(p, q):
    return q is not None and (PE.controlado(p, q) or getattr(q, "veh", None) is not None
                              or any(getattr(v, "conductor", None) is q or q in getattr(v, "pasajeros", ())
                                     for v in p.vehiculos))


def retirar(personal, l):
    p, k = personal.p, l.mapa + "::" + l.id
    r = personal.datos.get(k)
    if not isinstance(r, dict) or r.get("rol") == "cedido":
        personal.actores.pop(k, None)
        return True
    if r.get("origen") != "interior_tienda" or r.get("rol") != "cajero":
        return False
    q = personal.actores.get(k)
    if _ocupado(p, q) or q is not None and not any(a is q for a in N.actores(p)):
        return False
    if q is not None:
        r = personal._guardar(l, q)
    r = copy.deepcopy(r)
    if not NS.instantanea(p, r):
        return False
    ident = _cuerpo(r)
    if not ident:
        return False
    vivos = [a for a in N.actores(p) if getattr(a, "ciclo_vida", {}).get("id") == ident]
    if len(vivos) > 1 or q is not None and vivos and vivos[0] is not q:
        return False
    if q is None and vivos:
        q = vivos[0]
        if q.tag != "interior_tienda":
            return False
    if _ocupado(p, q):
        return False
    if any(_cuerpo(otra) == ident for mk, filas in N._estado(p)["mapas"].items()
           for otra in filas):
        return False
    if q is None and p.mundo.id == l.mapa and r.get("salud", 0) > 0 and not r.get("muerto"):
        q = personal._recuperar(l, r)
        if q is None:
            return False
    nuevo = copy.deepcopy(r)
    ficha = copy.deepcopy(r.get("ficha"))
    if isinstance(ficha, dict):
        ficha.pop("empleo", None)
        nuevo["cuerpo"]["ficha"] = ficha
    nuevo.update(tag=None, estado="paseo", x=l.x, y=l.y)
    cuerpo = nuevo["cuerpo"]
    cuerpo.update(necesidades_lugar=None, necesidades_mapa=None, necesidades_npc={})
    for campo in ("mapa", "lugar", "rol", "origen", "ficha"):
        nuevo.pop(campo, None)
    recibo = uuid.uuid4().hex
    nuevo["cesion_interior"] = {"recibo": recibo, "lugar": l.id, "mapa": l.mapa, "cuerpo": ident}
    if q is None:
        # Una sola fila posee el cuerpo fuera del mapa actual. No se instancia
        # una persona para adelantar su vida ni para liquidar el cambio de dueño.
        N._estado(p)["mapas"].setdefault(l.mapa, []).append(nuevo)
    else:
        if q.tag != "interior_tienda":
            return False
        q.tag = None
        q.x, q.y = l.x, l.y
        q.estado = "paseo"
        q.necesidades_lugar = q.necesidades_mapa = None
        q.necesidades_npc = {}
        if isinstance(getattr(q, "ficha", None), dict):
            q.ficha.pop("empleo", None)
        # La población guarda el mismo objeto; esta fila solo es el recibo de cesión.
    personal.datos[k] = {"mapa": l.mapa, "lugar": l.id, "rol": "cedido",
                         "origen": "interior_tienda", "cuerpo_id": ident, "recibo": recibo}
    personal.actores.pop(k, None)
    return True
