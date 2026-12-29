"""Una ración real de la cocina común por comensal. La reserva infinita sólo afecta a los lotes propios."""
from . import alimentos_infinitos as AI, comida_lotes as CL, infancia_pertenencias as IP
from .partida_local import local


def servir(p, casa, *, hambre=None, sed=None):
    """Elige primero lo que vence antes, sin borrar lo inadecuado para compartir."""
    lotes = p.j.despensa.get(casa)
    if not lotes or casa not in p.j.propiedades or not local(p):
        return None
    elegido = None
    for lote in lotes:
        if (not isinstance(lote, dict) or lote.get("n", 0) <= 0 or CL.caducado(p, lote)
                or lote.get("comida_alterada") or IP.restringido(p, "comida", IP.lote_id(lote))):
            continue
        info = p.lote_info(lote)
        if (not info or not info.get("comestible") or info.get("aseo") or info.get("perfume")
                or info.get("salud", 0) < 0 or info.get("cafeina", 0) > 0):
            continue
        prod = lote if lote.get("plato") else p.producto(lote.get("id"))
        if not prod or any(prod.get(k) for k in ("alcohol", "sustancia", "tabaco", "droga", "adulto")):
            continue
        if hambre is not None and not ((hambre >= 45 and info.get("hambre", 0) > 0)
                                       or (sed >= 45 and info.get("sed", 0) > 0)):
            continue
        cad = lote.get("cad") or float("inf")
        if elegido is None or cad < elegido[0]:
            elegido = cad, lote, info
    if elegido is not None:
        _, lote, info = elegido
        AI.gastar(p, lotes, lote)
        return info
    return None


def _tomar(p, casa, f, q, comida):
    fisico = f.setdefault("fisico", {})
    hambre = getattr(q, "hambre", fisico.get("hambre", 0))
    sed = getattr(q, "sed", fisico.get("sed", 0))
    info = servir(p, casa) if comida else servir(p, casa, hambre=hambre, sed=sed)
    if not info:
        return False
    for k, antes in (("hambre", hambre), ("sed", sed)):
        despues = max(0., antes - max(0., info.get(k, 0)))
        fisico[k] = despues
        if q is not None:
            setattr(q, k, despues)
    return True


def compartir(p, casa, comensales, *, comida=False):
    if not p.cfg["compartir_nevera"] or not p.j.despensa.get(casa):
        return 0
    vistos = set()
    actores = {id(f): q for q, f in getattr(p, "_familia_actores", {}).items()}
    total = 0
    for f in comensales:
        if not isinstance(f, dict) or f.get("jugador") or f.get("traslado") or f.get("cuidado"):
            continue
        cuerpo = f.get("cuerpo") or {}
        ident = cuerpo.get("id")
        if (not ident or ident in vistos or f.get("salud", 100) <= 0
                or any(f.get(k) or cuerpo.get(k) for k in ("muerto", "desaparecido", "pendiente"))):
            continue
        q = actores.get(id(f))
        if q is not None and (q.muerto or q.salud <= 0 or q.ciclo_vida is not cuerpo):
            continue
        vistos.add(ident)
        if _tomar(p, casa, f, q, comida):
            total += 1
    return total


def residente(p, q):
    casa = getattr(q, "necesidades_lugar", None)
    if (not casa or not p.j.despensa.get(casa) or not p.cfg["compartir_nevera"]
            or q.hostil or getattr(q, "veh", None) or q.muerto or q.salud <= 0 or getattr(q, "necesidades_mapa", None) != p.mundo.id):
        return False
    lugar = p.lugares.get(casa)
    if lugar is None or lugar.mapa != p.mundo.id or q.dist(lugar.x, lugar.y) > 7:
        return False
    f = getattr(p, "_familia_actores", {}).get(q)
    if f and (f.get("traslado") or f.get("cuidado") or f.get("muerto") or f.get("desaparecido")):
        return False
    return _tomar(p, casa, f or {}, q, False)
