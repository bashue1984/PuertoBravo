"""Finite weapon flames and optional persistent, progressively spreading fires.

The sparse grid covers the whole current map. Work per frame is bounded, not the
distance a fire can eventually reach. Inactive maps retain their exact state.
"""
import heapq
import hashlib
import json
import math

OPTION = "cheat_fuego_propagable"
WEAPONS = "cheat_armas_incendio"
SPREAD_SECONDS = 2.0
WORK_PER_STEP = 256
FLAME_HEIGHT = 4.0


def local(p):
    return (not p.en_servidor and not p.online_activo()
            and getattr(p.app, "enlace", None) is None)


def enabled(p):
    return local(p) and (p.cheat_on(OPTION) or p.cheat_on(WEAPONS) or p.cheat_on("cheat_minas"))


def _number(value, default=0.0, maximum=1e9):
    try:
        result = float(value)
        return result if math.isfinite(result) and 0 <= result <= maximum else default
    except (TypeError, ValueError, OverflowError):
        return default


def _owner(p, owner):
    if owner == "player":
        return "player"
    from .gang_persistence import causa
    return causa(p, owner)


def _layout(m):
    size = max(6.0, math.ceil(max(m.ancho, m.alto) / 255.0))
    return size, int(m.ancho // size) + 1, int(m.alto // size) + 1


def _state(p, create=False):
    maps = getattr(p, "_world_fires", None)
    if maps is None:
        maps = p._world_fires = {}
    state = maps.get(p.mundo.id)
    if state is None and create:
        size, cols, rows = _layout(p.mundo)
        state = maps[p.mundo.id] = {"size": size, "cols": cols, "rows": rows,
                                  "clock": 0.0, "cells": {}, "incident": 0,
                                  "flames": {}, "_finite_index": {},
                                  "_queue": [], "_quenched": set()}
    return state


def _index(state, x, y):
    ix, iy = int(x // state["size"]), int(y // state["size"])
    if 0 <= ix < state["cols"] and 0 <= iy < state["rows"]:
        return iy * state["cols"] + ix
    return None


def _center(state, index):
    return ((index % state["cols"] + .5) * state["size"],
            (index // state["cols"] + .5) * state["size"])


def _circle(state, x, y, radius):
    size = state["size"]
    for iy in range(max(0, int((y - radius) // size)), min(state["rows"], int((y + radius) // size) + 1)):
        for ix in range(max(0, int((x - radius) // size)), min(state["cols"], int((x + radius) // size) + 1)):
            # Include a cell if the real circle intersects its rectangle.
            dx = max(ix * size - x, 0.0, x - (ix + 1) * size)
            dy = max(iy * size - y, 0.0, y - (iy + 1) * size)
            if dx * dx + dy * dy <= radius * radius:
                yield iy * state["cols"] + ix


def _add(state, index, damage, owner, persistent, duration, direct=False, culpable=True):
    key = str(index)
    if index in state["_quenched"]:
        if not direct:
            return False
        state["_quenched"].discard(index)
    row = state["cells"].get(key)
    expires = None if persistent else state["clock"] + duration
    if row is not None:
        if len(row) < 6:
            row.append(True)
        if damage > row[0]:
            row[0], row[3], row[5] = damage, owner, culpable is not False
        if expires is None and row[1] is not None:
            row[1], row[2] = None, state["clock"] + SPREAD_SECONDS
            heapq.heappush(state["_queue"], (row[2], index, "spread"))
        elif row[1] is not None:
            row[1] = max(row[1], expires)
        return False
    due = state["clock"] + SPREAD_SECONDS if persistent else None
    state["cells"][key] = [damage, expires, due, owner, state["clock"] + SPREAD_SECONDS, culpable is not False]
    heapq.heappush(state["_queue"], (due if persistent else expires, index,
                                   "spread" if persistent else "expire"))
    return True


def ignite(p, x, y, radius=6.0, damage=12.0, owner="player", duration=10.0, culpable=True):
    """Ignite a real local area; damage is per second, overlap never stacks."""
    if not enabled(p):
        return False
    x, y = _number(x, -1), _number(y, -1)
    radius, damage, duration = _number(radius), _number(damage, maximum=1e6), _number(duration)
    if x < 0 or y < 0 or damage <= 0 or duration <= 0 or radius <= 0:
        return False
    state = _state(p, True)
    was_empty = not state["cells"] and not state["flames"]
    persistent = p.cheat_on(OPTION)
    cause, added = _owner(p, owner), False
    culpable = culpable is not False
    if not (0 <= x <= p.mundo.ancho and 0 <= y <= p.mundo.alto):
        return False
    # Finite weapon flames retain exact circles, regardless of grid resolution.
    cause_key = hashlib.sha256(json.dumps([cause, culpable], sort_keys=True).encode("utf-8")).hexdigest()[:16]
    key = "%.3f:%.3f:%.3f:%.6g:%s" % (x, y, radius, damage, cause_key)
    old = state["flames"].get(key)
    state["flames"][key] = [x, y, radius, max(damage, old[3] if old else 0),
                            state["clock"] + duration, cause, culpable]
    if persistent:
        for index in _circle(state, x, y, min(radius, max(p.mundo.ancho, p.mundo.alto))):
            added = _add(state, index, damage, cause, True, duration, direct=True, culpable=culpable) or added
    if was_empty:
        state["incident"] += 1
        from .world_news import record
        record(p, "fire_started", "Ha comenzado un incendio en la localidad.",
               "A fire has started in the town.", key="fire:%s:%s" % (p.mundo.id, state["incident"]))
    return added or old is None


def burn_vehicle(p, v, damage=18.0, owner="player", duration=8.0, culpable=True):
    """Attach flames to one selected, spatially reached vehicle, including air."""
    if not enabled(p) or v.muerto or v not in p.vehiculos:
        return False
    damage, duration = _number(damage, maximum=1e6), _number(duration)
    if damage <= 0 or duration <= 0:
        return False
    old = getattr(v, "_world_fire_attached", None)
    cause = _owner(p, owner)
    culpable = culpable is not False
    same_source = bool(old and cause == old["owner"] and culpable == old.get("culpable", True))
    if old and (damage < old["damage"] or (damage == old["damage"] and not same_source)):
        return True  # strongest source wins; ties keep the first source and lifetime
    v._world_fire_attached = {"damage": max(damage, (old or {}).get("damage", 0)),
                              "remaining": duration,
                              "owner": cause,
                              "culpable": culpable,
                              "persistent": p.cheat_on(OPTION) or bool(same_source and old.get("persistent"))}
    return True


def dump_vehicle(p, v, data, motion=True):
    from .mines import dump_vehicle as dump_mines
    dump_mines(p, v, data)
    if local(p) and not v.muerto and v.ardiendo >= 0 and v.salud <= 0:
        data["world_burn"] = {"remaining": v.ardiendo,
                              "owner": _owner(p, getattr(v, "_world_fire_owner", None)),
                              "cause": _owner(p, getattr(v, "_burn_cause", None)),
                              "culpable": getattr(v, "_world_fire_blame", True) is not False}
    attached = getattr(v, "_world_fire_attached", None)
    if local(p) and attached:
        data["world_fire"] = dict(attached)
        data["world_fire"].pop("motion", None)
        if motion and v.modelo.get("vuela"):
            p.vuelo_prep(v)
            data["world_fire"]["motion"] = {"fase": v.fase, "alt": v.alt,
                                             "queroseno": v.queroseno, "vel": v.vel}
    return data


def _stored_burn(p, source):
    burn = source.get("world_burn")
    if not local(p) or not isinstance(burn, dict):
        return None
    remaining = burn.get("remaining")
    if isinstance(remaining, bool) or _number(remaining, -1) < 0:
        return None
    return {"remaining": float(remaining), "owner": _owner(p, burn.get("owner")),
            "cause": _owner(p, burn.get("cause")),
            "culpable": burn.get("culpable", True) is not False}


def copy_stored_fire(p, source, target):
    """Move a saved owned vehicle to storage without losing fire or paid fuel."""
    from .mines import copy_stored_mines
    copy_stored_mines(p, source, target)
    burn = _stored_burn(p, source)
    if burn is not None:
        target["world_burn"] = burn
    attached = source.get("world_fire")
    if not local(p) or not isinstance(attached, dict):
        return target
    damage, remaining = _number(attached.get("damage"), maximum=1e6), _number(attached.get("remaining"))
    if damage <= 0 or remaining <= 0:
        return target
    target["world_fire"] = {"damage": damage, "remaining": remaining,
                            "persistent": attached.get("persistent") is True,
                            "culpable": attached.get("culpable", True) is not False,
                            "owner": _owner(p, attached.get("owner"))}
    motion = attached.get("motion")
    if isinstance(motion, dict) and (p.modelos.get(source.get("modelo")) or {}).get("vuela"):
        fuel = _number(motion.get("queroseno"), -1, 100)
        if fuel >= 0:
            target.setdefault("queroseno", fuel)
    return target


def restore_vehicle(p, v, data):
    from .mines import restore_vehicle as restore_mines
    restore_mines(p, v, data)
    burn = _stored_burn(p, data)
    if burn is not None:
        v.salud, v.ardiendo = 0, burn["remaining"]
        v._world_fire_owner, v._burn_cause = burn["owner"], burn["cause"]
        v._world_fire_blame = burn["culpable"]
        if not v.fuego:
            v.fuego = p.son("fuego", bucle=True, xy=(v.x, v.y), ref=8, maxd=90)
    attached = data.get("world_fire")
    if not local(p) or not isinstance(attached, dict):
        return
    damage = _number(attached.get("damage"), maximum=1e6)
    remaining = _number(attached.get("remaining"))
    if damage <= 0 or remaining <= 0:
        return
    v._world_fire_attached = {"damage": damage, "remaining": remaining,
                              "persistent": attached.get("persistent") is True,
                              "culpable": attached.get("culpable", True) is not False,
                              "owner": _owner(p, attached.get("owner"))}
    motion = attached.get("motion")
    if isinstance(motion, dict):
        v._world_fire_attached["motion"] = dict(motion)
        restore_after_board(p, v)


def restore_after_board(p, v):
    """Boarding resets velocity; retain the saved burning aircraft's real state."""
    if not local(p) or not v.modelo.get("vuela"):
        return
    motion = (getattr(v, "_world_fire_attached", None) or {}).get("motion")
    if not isinstance(motion, dict):
        return
    from .vuelo import FASES
    phase = motion.get("fase")
    altitude, fuel = _number(motion.get("alt"), -1, 1000000), _number(motion.get("queroseno"), -1, 100)
    velocity = motion.get("vel")
    if (not isinstance(phase, str) or phase not in FASES or altitude < 0 or fuel < 0
            or isinstance(velocity, bool) or not isinstance(velocity, (int, float))):
        return
    try:
        if not math.isfinite(velocity) or abs(velocity) > 10000:
            return
    except OverflowError:
        return
    v.fase, v.alt, v.queroseno, v.vel = phase, altitude, fuel, float(velocity)


def vehicle_explosion(p, v, x=None, y=None, owner=None, culpable=True):
    """One real destruction/ground-impact callback adds one fuel patch."""
    if not p.cheat_on(OPTION) or not local(p) or getattr(v, "_world_fire_exploded", False):
        return False
    v._world_fire_exploded = True
    return ignite(p, v.x if x is None else x, v.y if y is None else y,
                  radius=9, damage=18, owner=owner, culpable=culpable)


def _active(p, row, state):
    return (row is not None and p.cheat_on(OPTION) and row[4] <= state["clock"]
            and (row[1] is None or row[1] > state["clock"]))


def _row(p, state, x, y):
    if state is None:
        return None
    index = _index(state, x, y)
    row = state["cells"].get(str(index)) if index is not None else None
    result = row if _active(p, row, state) else None
    for flame in state["_finite_index"].get(index, ()):
        if math.hypot(flame[0] - x, flame[1] - y) <= flame[2]:
            if result is None or flame[3] > result[0]:
                result = [flame[3], flame[4], None, flame[5], 0, flame[6] if len(flame) > 6 else True]
    return result


def _finite_index(state):
    buckets = {}
    for key, flame in list(state["flames"].items()):
        if flame[4] <= state["clock"]:
            del state["flames"][key]
            continue
        for index in _circle(state, flame[0], flame[1], flame[2]):
            buckets.setdefault(index, []).append(flame)
    state["_finite_index"] = buckets


def _airborne(p, v):
    height = p.vuelo_alt() if v is p.j.veh and p.volando(v) else getattr(v, "alt", 0)
    return bool(getattr(v, "volando", False) or _number(height) > FLAME_HEIGHT)


def _vehicle_damage(p, v, amount, owner, culpable=True):
    burning = v.ardiendo >= 0
    from .combat_cheats import prepare
    spirit_hit = prepare(p, v, amount, owner == "player")
    if owner == "player" and culpable:
        p.marcar_ataque_jugador_vehiculo(v)
    p.danar_vehiculo(v, amount, atacante=None if owner == "player" else owner,
                    responsable=owner == "player", calor=True, espiritu=spirit_hit, culpable=culpable)
    if not burning and v.ardiendo >= 0:
        v._world_fire_owner = owner
        v._world_fire_blame = culpable


def _dps(p, damage, owner):
    # Growth is a DPS bonus, not a bonus for every simulation callback.
    return p.cheat_damage(damage) if owner == "player" else damage


def extinguish_vehicle(p, v, power=100.0):
    """Suppress only an explicitly reached vehicle, at its actual altitude."""
    if not enabled(p) or v.muerto or v not in p.vehiculos or _number(power) <= 0:
        return 0
    count = 0
    attached = getattr(v, "_world_fire_attached", None)
    if attached:
        attached["damage"] -= power
        if attached["damage"] <= 0:
            v._world_fire_attached = None
        count += 1
    if v.ardiendo >= 0:
        v.ardiendo, v._burn_cause, v._world_fire_owner = -1.0, None, None
        v._world_fire_blame = True
        v.salud = max(1.0, v.salud)
        if v.fuego:
            v.fuego.parar()
            v.fuego = None
        count += 1
    return count


def extinguish(p, x, y, radius=12.0, power=100.0):
    """Suppress flames and burning vehicles without applying damage or crimes."""
    if not enabled(p):
        return 0
    x, y, radius, power = _number(x, -1), _number(y, -1), _number(radius), _number(power)
    if x < 0 or y < 0 or radius <= 0 or power <= 0:
        return 0
    state, count = _state(p), 0
    had_fire = bool(state and (state["cells"] or state["flames"]))
    if state:
        for index in _circle(state, x, y, radius):
            row = state["cells"].get(str(index))
            if row is not None:
                row[0] -= power
                if row[0] <= 0:
                    del state["cells"][str(index)]
                    state["_quenched"].add(index)
                    count += 1
        for key, flame in list(state["flames"].items()):
            if math.hypot(flame[0] - x, flame[1] - y) <= radius + flame[2]:
                flame[3] -= power
                if flame[3] <= 0:
                    del state["flames"][key]
                    count += 1
        _finite_index(state)
    for v in list(p.vehiculos):
        if v.muerto or _airborne(p, v) or v.dist(x, y) > radius:
            continue
        count += extinguish_vehicle(p, v, power)
    if had_fire and not state["cells"] and not state["flames"]:
        from .world_news import record
        record(p, "fire_extinguished", "El incendio de la localidad ha sido extinguido.",
               "The town fire has been extinguished.", key="fire-out:%s:%s" % (p.mundo.id, state["incident"]))
    return count


def stop_audio(p):
    for channel in getattr(p, "_world_fire_audio", ()):
        channel.parar()
    p._world_fire_audio = []


def _audio(p, state):
    stop_audio(p)
    if state is None:
        return
    x, y = p.pos()
    nearby = []
    for index in _circle(state, x, y, 48):
        row = state["cells"].get(str(index))
        if _active(p, row, state):
            center = _center(state, index)
            nearby.append((math.hypot(center[0] - x, center[1] - y), center))
    nearby += [(math.hypot(flame[0] - x, flame[1] - y), (flame[0], flame[1]))
               for flame in state["flames"].values() if math.hypot(flame[0] - x, flame[1] - y) <= 48]
    p._world_fire_audio = [p.son("fuego", bucle=True, xy=center, ref=6, maxd=65, vol=.35)
                           for _, center in sorted(nearby)[:4]]


def step(p, dt):
    if not enabled(p) or p.transicion:
        stop_audio(p)
        return
    elapsed = _number(getattr(p, "_world_fire_elapsed", 0)) + _number(dt)
    if elapsed < .25:
        p._world_fire_elapsed = elapsed
        return
    delta = min(elapsed, 1.0)
    p._world_fire_elapsed = elapsed - delta
    state = _state(p)
    if state:
        state["clock"] += delta
        queue = state["_queue"]
        pending = []
        for _ in range(WORK_PER_STEP):
            if not queue or queue[0][0] > state["clock"]:
                break
            due, index, action = heapq.heappop(queue)
            row = state["cells"].get(str(index))
            if row is None:
                continue
            if action == "expire":
                if row[1] is not None:
                    if row[1] <= state["clock"]:
                        del state["cells"][str(index)]
                    else:
                        heapq.heappush(queue, (row[1], index, action))
                continue
            if row[1] is not None or row[2] != due:
                continue
            if not p.cheat_on(OPTION):
                pending.append((due, index, action))
                continue
            row[2] = None
            ix, iy = index % state["cols"], index // state["cols"]
            for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                nx, ny = ix + dx, iy + dy
                if 0 <= nx < state["cols"] and 0 <= ny < state["rows"]:
                    _add(state, ny * state["cols"] + nx, row[0], row[3], True, 0,
                         culpable=row[5] if len(row) > 5 else True)
        for entry in pending:
            heapq.heappush(queue, entry)
        _finite_index(state)
    for v in list(p.vehiculos):
        if v.muerto:
            continue
        attached = getattr(v, "_world_fire_attached", None)
        ground = None if _airborne(p, v) else _row(p, state, v.x, v.y)
        amount, owner, culpable = (ground[0], ground[3], ground[5] if len(ground) > 5 else True) if ground else (0, None, True)
        if attached and (not attached.get("persistent") or p.cheat_on(OPTION)):
            if attached["damage"] > amount:
                amount, owner, culpable = attached["damage"], attached["owner"], attached.get("culpable", True)
            if not attached.get("persistent"):
                attached["remaining"] -= delta
                if attached["remaining"] <= 0:
                    v._world_fire_attached = None
        if amount:
            _vehicle_damage(p, v, _dps(p, amount, owner) * delta, owner, culpable=culpable)
    carriers = {id(person): v for v in p.vehiculos if not v.muerto
                for person in getattr(v, "pasajeros", ())}
    for person in list(p.personas):
        if person.muerto or p._va_contigo(person):
            continue
        if person.tipo in ("aliado", "perro") and not p.cfg["fuego_amigo"]:
            continue
        carrier = carriers.get(id(person))
        if carrier is not None and _airborne(p, carrier):
            continue
        row = _row(p, state, carrier.x, carrier.y) if carrier is not None else _row(p, state, person.x, person.y)
        if row:
            p.danar_persona(person, _dps(p, row[0], row[3]) * delta,
                           crecimiento=False, responsable=row[3] == "player",
                           culpable=row[5] if len(row) > 5 else True)
    if not p.j.veh:
        row = _row(p, state, *p.pos())
        if row:
            p.danar_jugador(_dps(p, row[0], row[3]) * delta, p.pos(),
                           atacante=None if row[3] == "player" else row[3])
    p._world_fire_audio_timer = getattr(p, "_world_fire_audio_timer", 0) - delta
    if p._world_fire_audio_timer <= 0:
        p._world_fire_audio_timer = 1.0
        _audio(p, state)


def dump(p):
    if not local(p):
        return {}
    return {ident: {"clock": state["clock"], "incident": state["incident"],
                    "cells": {key: list(row) for key, row in state["cells"].items()},
                    "flames": {key: list(flame) for key, flame in state["flames"].items()},
                    "quenched": sorted(state["_quenched"])}
            for ident, state in getattr(p, "_world_fires", {}).items()
            if state["cells"] or state["flames"] or state["_quenched"]}


def load(p, saved):
    p._world_fires = {}
    if not local(p) or not isinstance(saved, dict):
        return
    for ident, raw in saved.items():
        if ident not in p.mapas or not isinstance(raw, dict):
            continue
        size, cols, rows = _layout(p.mapas[ident])
        state = {"size": size, "cols": cols, "rows": rows, "clock": _number(raw.get("clock")),
                 "incident": int(_number(raw.get("incident"))), "cells": {}, "flames": {},
                 "_finite_index": {}, "_queue": [], "_quenched": set()}
        for key, row in (raw.get("cells") or {}).items() if isinstance(raw.get("cells"), dict) else ():
            if not isinstance(key, str) or not key.isdecimal() or len(key) > 8:
                continue
            index = int(key)
            if not 0 <= index < cols * rows or not isinstance(row, list) or len(row) not in (5, 6):
                continue
            damage = _number(row[0], maximum=1e6)
            if damage <= 0:
                continue
            expiry = None if row[1] is None else _number(row[1])
            due = None if row[2] is None else _number(row[2])
            if expiry is not None and expiry <= state["clock"]:
                continue
            owner = _owner(p, row[3])
            state["cells"][str(index)] = [damage, expiry, due, owner, _number(row[4]),
                                         row[5] is not False if len(row) > 5 else True]
            if expiry is not None or due is not None:
                heapq.heappush(state["_queue"], (expiry if expiry is not None else due, index,
                                               "expire" if expiry is not None else "spread"))
        for index in raw.get("quenched", ()) if isinstance(raw.get("quenched"), list) else ():
            if type(index) is int and 0 <= index < cols * rows:
                state["_quenched"].add(index)
        for key, flame in (raw.get("flames") or {}).items() if isinstance(raw.get("flames"), dict) else ():
            if not isinstance(key, str) or len(key) > 100 or not isinstance(flame, list) or len(flame) not in (6, 7):
                continue
            x, y, radius, damage, expiry = (_number(value, -1) for value in flame[:5])
            if (not 0 <= x <= p.mapas[ident].ancho or not 0 <= y <= p.mapas[ident].alto
                    or radius <= 0 or damage <= 0 or expiry <= state["clock"]):
                continue
            state["flames"][key] = [x, y, radius, damage, expiry, _owner(p, flame[5]),
                                    flame[6] is not False if len(flame) > 6 else True]
        _finite_index(state)
        p._world_fires[ident] = state
