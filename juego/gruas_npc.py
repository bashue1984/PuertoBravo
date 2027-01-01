"""Remolques breves del tráfico local. El ocupante conserva el volante y la propiedad."""
import math

from . import nucleo_estado as NE, trucos_contacto, vehiculo_nucleo
from .i18n import tr


def _calle(p, v):
    return (not v.muerto and not v.tag and v.salud > 0 and v.ardiendo < 0
            and not v.modelo.get("montura") and getattr(v, "mapa", p.mundo.id) == p.mundo.id
            and not getattr(v, "alt", 0.) and not getattr(v, "profundidad", 0.)
            and not getattr(v, "volando", False) and not getattr(v, "conductor_npc", None)
            and not getattr(v, "red_dueno", False) and not getattr(v, "_conductor_robo", None)
            and all(getattr(v, k, None) is None for k in ("id_red", "sv_id", "po_id", "tr_id")))


def _conduce(p, g):
    q = getattr(g, "conductor", None)
    return (g is not p.j.veh and g.ia in ("trafico", "rutina") and _calle(p, g)
            and not getattr(g, "remolcado_por", None)
            and (g.ocupado if q is None else not q.muerto and getattr(q, "veh", None) in (None, g)))


def _tuyo(p, o):
    return o is p.j.veh or o is p.ultimo_veh or p.es_mio(o)


def _broma(p, g, o):
    return (vehiculo_nucleo.conductor(p, g) is not None
            and (_tuyo(p, o) or vehiculo_nucleo.conductor(p, o) is not None
                 or p.sis.rutinas_vehiculos.protegido(o)))


def _protegido(p, g, o):
    if _tuyo(p, o):
        if p.truco("choque_explosivo"):
            trucos_contacto._detonar(p, g, propio=o)
            return True
        if p.truco("vehiculo_indestructible"):
            return True
    return p.truco_veh_intacto(o)


def soltar(p, v, *, avisar=True):
    """Cancela también la maniobra al entrar en la grúa o salir del coche."""
    activos = getattr(p, "_gruas_npc", {})
    g = getattr(v, "remolcado_por", None) or v
    if g not in activos:
        return
    o, _, broma = activos.pop(g)
    if getattr(g, "remolque", None) is o:
        g.remolque = None
    if getattr(o, "remolcado_por", None) is g:
        o.remolcado_por = None
    g._proxima_grua = o._proxima_grua = p.t + 45.
    if not avisar or o.muerto or g.muerto:
        return
    p.son("cadenas_grua", xy=(o.x, o.y), vol=.8, tono=.9)
    if broma:
        p.son("risa", xy=(g.x, g.y), tono=getattr(getattr(g, "conductor", None), "tono", 1.), vol=.8)
    if _tuyo(p, o) or (broma and o.dist(*p.pos()) < 30):
        p.decir(tr("La grúa suelta el vehículo entre risas.") if broma else tr("La grúa suelta tu vehículo."), canal="trafico")


def limpiar(p):
    for g in tuple(getattr(p, "_gruas_npc", ())):
        soltar(p, g, avisar=False)


def _sitio(p, g, o, distancia):
    """No arrastrar un vehículo a través de una pared ni fuera de la calle al girar."""
    rad = math.radians(g.rumbo)
    x, y = g.x - math.sin(rad) * distancia, g.y - math.cos(rad) * distancia
    if any(v not in (g, o) and not v.muerto and v.dist(x, y) < 3.4 for v in p.vehiculos):
        return False
    for destino in ((x, y), (g.x, g.y)):
        pasos = max(1, math.ceil(o.dist(*destino)))
        if pasos > distancia * 2 + 2:
            return False
        dx, dy = (destino[0] - o.x) / pasos, (destino[1] - o.y) / pasos
        if not all(p.mundo.transitable(o.x + dx * i, o.y + dy * i) for i in range(1, pasos + 1)):
            return False
    return True


def _enganchar(p, g, o, broma, ajustes):
    if o.plaza is not None:
        p.plazas_usadas.add(o.plaza)
        p.plazas_activas.pop(o.plaza, None)
        o.plaza = None
    g.vel = min(g.vel, ajustes("grua_vel"))
    g.remolque, o.remolcado_por = o, g
    p._gruas_npc[g] = (o, 2. if broma else 6., broma)
    p.son("grua_cabrestante", xy=(o.x, o.y), vol=.8)
    p.son("cadenas_grua", xy=(o.x, o.y), vol=.8)
    if _tuyo(p, o) or (broma and o.dist(*p.pos()) < 30):
        texto = (tr("{nombre} engancha el vehículo de broma.").format(nombre=vehiculo_nucleo.conductor(p, g).nombre)
                 if broma else tr("Una grúa está remolcando tu vehículo."))
        p.decir(texto, True, canal="trafico")


def _arrastrar(p, g, o, ajustes):
    p._vc_poner_detras(g, o)
    g.vel = min(g.vel, g.modelo["vel_max"] * ajustes("grua_vel_factor"))
    for q in getattr(o, "pasajeros", ()):
        if getattr(q, "veh", None) is o:
            q.x, q.y = o.x, o.y
    if o.canal:
        o.canal.mover(o.x, o.y)


def paso(p, dt, ajustes, es_grua):
    if dt <= 0:
        return
    if (not NE.local(p) or p.interior or getattr(p, "_combate_interior", None) is not None
            or p.mundo.tipo in ("mar", "recinto") or ((p.mision or {}).get("def") or {}).get("tutorial")):
        return limpiar(p)
    distancia = ajustes("grua_distancia")
    alcance = ajustes("grua_alcance")
    for g, (o, tiempo, broma) in tuple(p._gruas_npc.items()):
        if (g not in p.vehiculos or o not in p.vehiculos or not _conduce(p, g) or not _calle(p, o)
                or g.remolque is not o or o.remolcado_por is not g or tiempo <= dt
                or not _sitio(p, g, o, distancia) or broma != _broma(p, g, o)
                or (not broma and _protegido(p, g, o))):
            soltar(p, g)
            continue
        p._gruas_npc[g] = o, tiempo - dt, broma
        _arrastrar(p, g, o, ajustes)
    for g in tuple(p.vehiculos):
        if (not es_grua(g) or getattr(g, "remolque", None) or getattr(g, "_proxima_grua", 0.) > p.t
                or not _conduce(p, g)):
            continue
        candidatos = (o for o in p.vehiculos if o is not g and o.dist(g.x, g.y) <= alcance
                      and getattr(o, "_proxima_grua", 0.) <= p.t and not getattr(o, "remolque", None)
                      and p._vc_enganchable(g, o, npc=True) and _calle(p, o) and _sitio(p, g, o, distancia))
        o = min(candidatos, key=lambda v: v.dist(g.x, g.y), default=None)
        if o is None:
            continue
        broma = _broma(p, g, o)
        if not broma and _protegido(p, g, o):
            continue
        _enganchar(p, g, o, broma, ajustes)
        _arrastrar(p, g, o, ajustes)
