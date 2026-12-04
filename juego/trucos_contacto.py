"""Detonaciones voluntarias por contacto; la protección solo dura su explosión."""
import math

import pygame

from .i18n import tr


def altura(p, v=None):
    if v is None:
        return float((getattr(p, "caida", None) or {}).get("alt", 0.0))
    if v is p.j.veh:
        return p.vuelo_alt()
    if getattr(v, "volando", False):
        return float(getattr(v, "alt", 35.0))
    if v.modelo.get("vuela") and getattr(v, "fase", "tierra") != "tierra":
        return float(getattr(v, "alt", 0.0))
    return 0.0


def _tripulacion(p, v):
    return tuple(getattr(v, "pasajeros", ())) + tuple(q for q in p.personas if p._va_contigo(q))


def protegido(p, entidad):
    """Se consulta antes del daño y de sus consecuencias, nunca se revive a nadie."""
    c = getattr(p, "_tr_contacto_explosion", None)
    if c is None:
        return False
    if entidad is c["vehiculo"] or any(entidad is q for q in c["tripulacion"]):
        return True
    if c.get("solo_identidades"):
        return entidad is p.j and c.get("proteger_jugador", False)
    from . import trucos_armas as A
    alcance = A.alcance_impacto(p, True)
    if entidad is p.j:
        return c.get("proteger_jugador", False) or c["vehiculo"] is not None or A.distancia_area(p, A.posicion(p), c["origen"], jugador=True, alcance=alcance) >= 11
    if "radio" in c and hasattr(entidad, "modelo"):
        return A.distancia_area(p, A.posicion(p, entidad), c["origen"], jugador=True, alcance=alcance) >= c["radio"] + 2
    if entidad in p.personas:
        return A.distancia_area(p, A.posicion(p, entidad), c["origen"], jugador=True, alcance=alcance) >= c.get("radio", 8)
    return False


def _detonar(p, v, propio=None):
    if v is propio or v.muerto or v not in p.vehiculos:
        return False
    anterior = getattr(p, "_tr_contacto_explosion", None)
    p._tr_contacto_explosion = {"vehiculo": propio, "tripulacion": _tripulacion(p, propio) if propio else (),
                               "origen": (v.x, v.y, altura(p, v))}
    try:
        p.explotar(v)                         # conserva las bajas, los restos, el seguro y los objetivos normales
    finally:
        p._tr_contacto_explosion = anterior
    p.truco_hecho(tr("El vehículo tocado explota."))
    return True


def espacio_ocupado(p):
    if pygame.K_SPACE not in p.app.teclas:
        p._tr_contacto_espacio = False
    return bool(getattr(p, "_tr_contacto_espacio", False))


def espacio(p, ev):
    if p.j.veh is not None or not p.truco("detonar_vehiculo_al_tocar"):
        return False
    if espacio_ocupado(p):
        return True
    if getattr(ev, "repeat", False):
        return False
    xyz = (*p.pos(), altura(p))
    candidatos = [v for v in p.vehiculos if not v.muerto and math.dist(xyz, (v.x, v.y, altura(p, v))) < 2.3]
    if not candidatos:
        from . import trucos_obstaculos
        if trucos_obstaculos.espacio(p):
            p._tr_contacto_espacio = True
            return True
        return False
    v = min(candidatos, key=lambda v: math.dist(xyz, (v.x, v.y, altura(p, v))))
    p._tr_contacto_espacio = True
    return _detonar(p, v)


def choque(p, v):
    """La misma separación y velocidad relativa de la colisión normal, también en altura."""
    if v is not p.j.veh or v.muerto or v.t_choque > p.t or not p.truco("choque_explosivo"):
        return False
    from . import trucos_obstaculos
    if trucos_obstaculos.choque(p, v):
        return True
    rad = math.radians(v.rumbo)
    for o in list(p.vehiculos):
        if o is v or o.muerto or getattr(o, "remolcado_por", None) is v:
            continue
        if math.dist((v.x, v.y, altura(p, v)), (o.x, o.y, altura(p, o))) >= 3.4:
            continue
        rel = v.vel - (o.vel * math.cos(math.radians(o.rumbo - v.rumbo)) if o.ia not in ("aparcado", None) else 0.0)
        delante = (o.x - v.x) * math.sin(rad) + (o.y - v.y) * math.cos(rad)
        if abs(v.vel) < 1.5 or abs(rel) < 1.5 or (delante > .3 and rel < 0) or (delante < -.3 and rel > 0):
            continue
        v.t_choque = p.t + .6
        return _detonar(p, o, propio=v)
    return False
