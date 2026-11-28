"""Placement witnesses for local mines; an explosion alone identifies nobody."""
import math


def _clear(p, ax, ay, bx, by):
    distance = math.hypot(bx - ax, by - ay)
    steps = max(1, math.ceil(distance / 0.5))
    return all(p.mundo.superficie(ax + (bx - ax) * n / steps,
                                 ay + (by - ay) * n / steps) not in ("pared", "fuera")
               for n in range(steps + 1))


def mine_observed(p, x, y, alt=None):
    """A live observer must see both the planter and placement in actual 3D range."""
    from .fire_weapons import altitude
    if (getattr(p, "interior", None) is not None or getattr(p, "en_servidor", False)
            or p.online_activo() or getattr(p.app, "enlace", None) is not None):
        return False
    px, py = p.pos()
    player_alt = altitude(p, p.j.veh)
    alt = player_alt if alt is None else alt
    if any(isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v)
           for v in (x, y, alt, px, py, player_alt)):
        return False
    carriers = {id(q): v for v in p.vehiculos if not v.muerto
                for q in getattr(v, "pasajeros", ())}

    def sees(ox, oy, height, limit):
        if max(math.dist((ox, oy, height), (px, py, player_alt)),
               math.dist((ox, oy, height), (x, y, alt))) > limit:
            return False
        return _clear(p, ox, oy, px, py) and _clear(p, ox, oy, x, y)

    for q in p.personas:
        if q.muerto or q.tipo == "perro" or getattr(q, "inofensivo", False) or getattr(q, "deportivo", False):
            continue
        carrier = carriers.get(id(q))
        ox, oy = (carrier.x, carrier.y) if carrier is not None else (q.x, q.y)
        if sees(ox, oy, altitude(p, carrier), 80 if q.tipo == "policia" else 35):
            return True
    for v in p.vehiculos:
        if (v is p.j.veh or v.muerto or not p.es_patrulla(v)
                or not (getattr(v, "ocupado", False) or getattr(v, "pasajeros", ()))):
            continue
        if sees(v.x, v.y, altitude(p, v), 80):
            return True
    return False
