"""Hiperimpulsor y queroseno pagados por el cuerpo junto a un campo real."""
from . import hiperimpulso as H, inventario_npc as I, equipo_especial as E
from . import posesion_estado as PE, control_actor as A, vuelo_actor_estado as VE
from .i18n import tr


def tiene(q):
    return E.estado(q).get(H.OBJETO) is True


def disponible(p, q):
    return (q is not None and not q.muerto and q.salud > 0 and tiene(q)
            and getattr(p.app, "partida", None) is p and not p.transicion)


def campo(p, q, v=None):
    if (not PE.dirigido(p, q) or A.inmovil(p, q) or p.truco_tiempo(1.) <= 0
            or getattr(p, "_combate_interior", None) is not None or p.transicion
            or p.mundo.tipo in ("recinto", "interior", "mar")
            or v is not None and (not VE.pertenece(p, v, q) or getattr(v, "alt", 0) > 0 or abs(v.vel) > .5)
            or v is None and getattr(q, "veh", None) is not None):
        return None
    sitios = [l for l in p.mundo.lugares.values() if l.tipo in ("helipuerto", "aeropuerto")
              and l.mapa == p.mundo.id and p.lugar_abierto(l) and q.dist(l.x, l.y) <= 22]
    return min(sitios, key=lambda l: q.dist(l.x, l.y)) if sitios else None


def comprar(p, q):
    if campo(p, q) is None:
        p.decir(tr("Acerca este cuerpo a pie a un helipuerto o aeropuerto abierto para comprar su hiperimpulsor."), True)
        return False
    if tiene(q):
        p.decir(tr("Este cuerpo ya lleva su propio hiperimpulsor."), True)
        return False
    if not I.pagar(p, q, H.PRICE):
        p.decir(tr("El cuerpo no tiene dinero suficiente para ese equipo."), True)
        return False
    E.estado(q)[H.OBJETO] = True
    p.son("caja", cat="interfaz")
    p.decir(tr("El cuerpo compra su hiperimpulsor. Solo su equipo permite el aterrizaje instantáneo; no concede protección."), True)
    return True


def repostar(p, q, v):
    if campo(p, q, v) is None or not v.modelo.get("vuela"):
        p.decir(tr("Detén la aeronave en tierra junto a un helipuerto o aeropuerto abierto para repostar con el dinero del cuerpo."), True)
        return False
    p.vuelo_prep(v)
    if v.queroseno >= 99:
        p.decir(tr("El depósito está lleno."), True)
        return False
    precio = p.vuelo_precio_repostar(v)
    if not I.pagar(p, q, precio):
        p.decir(tr("El cuerpo no tiene dinero suficiente para repostar."), True)
        return False
    v.queroseno = 100.
    p.son("repostar", cat="interfaz")
    p.decir(tr("El cuerpo paga el queroseno de esta aeronave. Depósito lleno."), True)
    return True

def precio():
    return H.PRICE
