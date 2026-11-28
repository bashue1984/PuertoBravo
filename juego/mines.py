"""Acquired local incendiary mines, with saved placements and bounded contact work."""
from collections import deque
import math

OPTION = "cheat_minas"
TELEPORT = "cheat_minas_teletransporte"
ATTACH = "cheat_minas_vehiculos"
MARKER = "_cheat_player_mine"
IDENT = "mina_incendiaria"
TRIGGER_RADIUS = 2.5
BLAST_RADIUS = 6.0
BLAST_DAMAGE = 70.0
ARM_SECONDS = 1.0
CELL_SIZE = 5.0
CELL_WORK = 4096
CONTACT_WORK = 256


def _text(es, en):
    from .cheats import text
    return text(es, en)


def definition():
    return dict(id=IDENT, nombre=_text("Mina incendiaria", "Incendiary mine"),
                tipo="explosivo", dano=70, alcance=12, radio=6, cadencia=1,
                precision=1, cargador=1, balas=4, precio=500, precio_balas=250,
                sonido="lanzar", ruido=3, donde="armeria", sin_silenciador=True,
                sin_ampliacion=True, unidad=_text("mina|minas", "mine|mines"),
                desc=_text("Una mina de proximidad que explota una sola vez y prende fuego.",
                           "A proximity mine that explodes once and starts a fire."),
                **{MARKER: True})


def ensure_definitions(p):
    if getattr(p.app, "enlace", None) is not None or getattr(p, "en_servidor", False):
        return False
    if any(a["id"] == IDENT for a in p.datos["armas"]):
        return False  # Existing mod definitions retain their identity and behavior.
    p.datos = dict(p.datos)
    p.datos["armas"] = list(p.datos["armas"]) + [definition()]
    return True


def is_mine(a):
    return a.get(MARKER) is True


def short_info(a):
    if is_mine(a):
        return _text("daño 70; explosión a 6 metros; proximidad 2,5 metros",
                     "damage 70; blast radius 6 metres; proximity 2.5 metres")


def full_info(a):
    if is_mine(a):
        return _text(
            "Daño: 70; radio de explosión 6 metros y fuego posterior. Cadencia: una mina por segundo. Se arma un segundo después de llegar al suelo. Proximidad: 2,5 metros. Espacio a pie, Control desde un vehículo con armas montadas. El jugador y su vehículo ocupado no la activan; la explosión conserva las protecciones habituales. Las opciones de teletransporte enemigo y adhesión a vehículos son independientes.",
            "Damage: 70; blast radius 6 metres and subsequent fire. Cadence: one mine per second. Arms one second after reaching the surface. Proximity: 2.5 metres. Space on foot, Control aboard a vehicle with mounted weapons. The player and their occupied vehicle do not trigger it; ordinary blast protections still apply. Enemy teleporting and vehicle attachment are separate options.")


def refill_message(a, reserve):
    if is_mine(a):
        return _text("Minas compradas. Reserva: {n}.", "Mines purchased. Reserve: {n}.").format(n=reserve)


def local(p):
    return (not p.en_servidor and not p.online_activo()
            and getattr(p.app, "enlace", None) is None)


def enabled(p):
    return local(p) and p.cheat_on(OPTION)


def _number(value, default=0.0):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return default
    try:
        value = float(value)
    except (ValueError, OverflowError):
        return default
    return value if math.isfinite(value) else default


def _new_state():
    return {"clock": 0.0, "next_id": 0, "detonations": 0, "mines": {},
            "_buckets": {}, "_pending": deque(), "_last": {}, "_epoch": 0,
            "_ready": set(), "_teleport": None, "_crew": deque()}


def _state(p, create=False):
    maps = getattr(p, "_player_mines", None)
    if maps is None:
        maps = p._player_mines = {}
    state = maps.get(p.mundo.id)
    if state is None and create:
        state = maps[p.mundo.id] = _new_state()
    return state


def _cell(x, y):
    return math.floor(x / CELL_SIZE), math.floor(y / CELL_SIZE)


def _index(state, row):
    if not row.get("carrier"):
        # Stable append-only IDs keep retained cursors valid after detonations.
        state["_buckets"].setdefault(_cell(row["x"], row["y"]), []).append(row["id"])


def _carrier_token(p, v):
    token = getattr(v, "_player_mine_carrier", None)
    if not token:
        n = getattr(p, "_player_mine_carrier_next", 0) + 1
        p._player_mine_carrier_next = n
        token = v._player_mine_carrier = "carrier:%d" % n
    if not hasattr(p, "_player_mine_carriers"):
        p._player_mine_carriers = {}
    p._player_mine_carriers[token] = v
    return token


def dump_vehicle(p, v, data):
    if local(p) and getattr(v, "_player_mine_carrier", None):
        data["player_mine_carrier"] = v._player_mine_carrier
    return data


def _stored_token(data):
    token = data.get("player_mine_carrier") if isinstance(data, dict) else None
    if (isinstance(token, str) and token.startswith("carrier:")
            and token[8:].isascii() and token[8:].isdecimal() and len(token) <= 40):
        return token
    return None


def copy_stored_mines(p, source, target):
    token = _stored_token(source)
    if local(p) and token:
        target["player_mine_carrier"] = token
    return target


def restore_vehicle(p, v, data):
    if not local(p):
        return
    token = _stored_token(data)
    if token:
        v._player_mine_carrier = token
        p._player_mine_carrier_next = max(getattr(p, "_player_mine_carrier_next", 0), int(token[8:]))
        _carrier_token(p, v)
        if not hasattr(p, "_player_mine_repositioned"):
            p._player_mine_repositioned = set()
        p._player_mine_repositioned.add(token)


def _stored_tokens(p):
    """Only real persisted vehicle records distinguish storage from destruction."""
    pending = [getattr(p.j, key, None) for key in ("garajes", "hangares", "barcos")]
    pending += [getattr(p, key, None) for key in ("mis_lejos", "veh_fuera", "veh_guardado")]
    found, seen = set(), set()
    while pending:
        item = pending.pop()
        if not isinstance(item, (dict, list)) or id(item) in seen:
            continue
        seen.add(id(item))
        if isinstance(item, dict):
            token = _stored_token(item)
            if token:
                found.add(token)
            pending.extend(v for v in item.values() if isinstance(v, (dict, list)))
        else:
            pending.extend(v for v in item if isinstance(v, (dict, list)))
    return found


def _blocked(p, es, en):
    p.j.t_ataque = .5
    p.decir(_text(es, en), True)
    return True


def attack(p, a):
    if not is_mine(a):
        return False
    if not enabled(p):
        return _blocked(p, "Activa las minas en una partida local.", "Enable mines in a local game.")
    if p.j.veh and not p.cheat_on("cheat_armas_vehiculo"):
        return _blocked(p, "Activa las armas montadas.", "Enable mounted weapons.")
    if a["id"] not in p.j.armas:
        return _blocked(p, "Primero compra las minas en la armería.", "Buy mines at the gun shop first.")
    from .combat_cheats import fists_required
    if fists_required(p):
        return _blocked(p, "En este combate solo valen los puños.", "Only fists are allowed in this contest.")
    from .fire_weapons import altitude
    from .entidades import Vehiculo
    x, y = p.pos()
    z = altitude(p, p.j.veh)
    carrier = None
    if p.cheat_on(ATTACH):
        target = p.objetivo
        if (isinstance(target, Vehiculo) and target in p.vehiculos and not target.muerto
                and math.hypot(target.dist(x, y), altitude(p, target) - z) <= 12):
            carrier = target
        elif p.j.veh in p.vehiculos and not p.j.veh.muerto:
            carrier = p.j.veh
        if carrier is None:
            return _blocked(p, "Fija un vehículo físico a doce metros o sube a uno.",
                            "Target a physical vehicle within twelve metres or board one.")
        x, y, z = carrier.x, carrier.y, altitude(p, carrier)
    if not (0 <= x <= p.mundo.ancho and 0 <= y <= p.mundo.alto):
        return _blocked(p, "No hay una superficie válida aquí.", "There is no valid surface here.")
    ammo = p.j.armas[a["id"]]
    infinite = p.cheat_infinite_ammo(a["id"])
    if not infinite:
        if ammo["cargador"] <= 0:
            if ammo["reserva"] <= 0:
                p.son("sin_balas")
                return _blocked(p, "No te quedan minas.", "No mines remaining.")
            ammo["reserva"] -= 1
            ammo["cargador"] = 1
        ammo["cargador"] -= 1
        if ammo["reserva"] > 0:
            ammo["reserva"] -= 1
            ammo["cargador"] = 1
    state = _state(p, True)
    state["next_id"] += 1
    from .mine_witness import mine_observed
    landing = state["clock"] + (0 if carrier else math.sqrt(2 * z / 9.81))
    row = {"id": state["next_id"], "x": x, "y": y, "z": z if carrier else 0.0,
           "placed_at": state["clock"], "land_at": landing, "arm_at": landing + ARM_SECONDS,
           "blame": bool(mine_observed(p, x, y, alt=z)),
           "carrier": _carrier_token(p, carrier) if carrier else None}
    state["mines"][row["id"]] = row
    _index(state, row)
    p.j.t_ataque = a["cadencia"]
    p.son(a["sonido"], vol=.5)
    p.decir(_text("Mina adherida al vehículo.", "Mine attached to the vehicle.") if carrier else
            _text("Mina desplegada. Se armará al llegar a la superficie.", "Mine deployed. It will arm after reaching the surface."))
    return True


def _snapshots(p):
    from .fire_weapons import altitude
    own = p.j.veh
    carried = {}
    for v in p.vehiculos:
        for person in getattr(v, "pasajeros", ()):
            carried[id(person)] = v
    result = {}
    for v in p.vehiculos:
        if not v.muerto and v is not own:
            result[id(v)] = (v.x, v.y, altitude(p, v))
    for person in p.personas:
        if person is p.j or person.muerto or p._va_contigo(person):
            continue
        v = carried.get(id(person))
        if v is not None and v is own:
            continue
        result[id(person)] = ((v.x, v.y, altitude(p, v)) if v and not v.muerto
                              else (person.x, person.y, 0.0))
    return result


def begin(p):
    """Capture before physics, so high speed crossings retain their whole path."""
    if enabled(p):
        _move_carriers_to_map(p)
        from .fire_weapons import altitude
        pending = getattr(p, "_player_mine_repositioned", set())
        for token in tuple(pending):
            v = getattr(p, "_player_mine_carriers", {}).get(token)
            if v is None or v.muerto or v not in p.vehiculos:
                continue
            for state in getattr(p, "_player_mines", {}).values():
                for row in state["mines"].values():
                    if row.get("carrier") == token:
                        row["x"], row["y"], row["z"] = v.x, v.y, altitude(p, v)
            pending.discard(token)
    state = _state(p)
    if not enabled(p) or not state or not state["mines"]:
        p._player_mines_before = None
        return
    p._player_mines_before = (p.mundo.id, _snapshots(p))


def _move_carriers_to_map(p):
    carriers = getattr(p, "_player_mine_carriers", {})
    moves = []
    for mid, state in getattr(p, "_player_mines", {}).items():
        if mid == p.mundo.id:
            continue
        for ident, row in state["mines"].items():
            v = carriers.get(row.get("carrier"))
            if v is not None and not v.muerto and v in p.vehiculos:
                moves.append((state, ident, row))
    for source, ident, row in moves:
        destination = _state(p, True)
        source["mines"].pop(ident, None)
        destination["next_id"] += 1
        row["id"] = destination["next_id"]
        remaining_land = max(0, row["land_at"] - source["clock"])
        remaining_arm = max(remaining_land, row["arm_at"] - source["clock"])
        row["placed_at"] = destination["clock"]
        row["land_at"] = destination["clock"] + remaining_land
        row["arm_at"] = destination["clock"] + remaining_arm
        from .fire_weapons import altitude
        v = carriers[row["carrier"]]
        row["x"], row["y"], row["z"] = v.x, v.y, altitude(p, v)
        destination["mines"][row["id"]] = row


def _cells(segment):
    x0, y0, _, x1, y1 = segment[:5]
    cx, cy = _cell(x0, y0)
    ex, ey = _cell(x1, y1)
    dx, dy = x1 - x0, y1 - y0
    sx, sy = (1 if dx > 0 else -1), (1 if dy > 0 else -1)
    tx = (((cx + (dx > 0)) * CELL_SIZE - x0) / dx) if dx else math.inf
    ty = (((cy + (dy > 0)) * CELL_SIZE - y0) / dy) if dy else math.inf
    stepx, stepy = (CELL_SIZE / abs(dx) if dx else math.inf), (CELL_SIZE / abs(dy) if dy else math.inf)
    while True:
        for ox in (-1, 0, 1):
            for oy in (-1, 0, 1):
                yield cx + ox, cy + oy
        if (cx, cy) == (ex, ey):
            return
        if tx < ty:
            cx, tx = cx + sx, tx + stepx
        elif ty < tx:
            cy, ty = cy + sy, ty + stepy
        else:
            cx, cy, tx, ty = cx + sx, cy + sy, tx + stepx, ty + stepy


def _task(segment, cutoff, attached):
    return {"segment": segment, "cutoff": cutoff, "attached": attached,
            "_cells": _cells(segment), "_seen": set(), "_bucket": None, "_index": 0,
            "_attached_index": 0, "_ground_done": False}


def _distance(segment, row, moving=None):
    x0, y0, z0, x1, y1, z1, t0, t1, entity = segment
    if row["arm_at"] > t1 or row["placed_at"] > t1:
        return math.inf
    f = max(0.0, min(1.0, (row["arm_at"] - t0) / (t1 - t0))) if t1 > t0 else 0.0
    if moving is None:
        if min(z0, z1) > .5:
            return math.inf  # A surface sensor never triggers aircraft overhead.
        if z0 > .5 and z0 != z1:
            f = max(f, (z0 - .5) / (z0 - z1))
        if z1 > .5 and z0 != z1:
            end_fraction = (.5 - z0) / (z1 - z0)
            if f > end_fraction:
                return math.inf
            x1, y1, z1 = (x0 + (x1 - x0) * end_fraction,
                          y0 + (y1 - y0) * end_fraction, .5)
            f = f / end_fraction if end_fraction else 0
    if moving:
        mx0, my0, mz0, mx1, my1, mz1 = moving
    else:
        mx0 = mx1 = row["x"]
        my0 = my1 = row["y"]
        mz0 = mz1 = row["z"]
    start = [x0 - mx0, y0 - my0, z0 - mz0]
    end = [x1 - mx1, y1 - my1, z1 - mz1]
    start = [a + (b - a) * f for a, b in zip(start, end)]
    delta = [b - a for a, b in zip(start, end)]
    length = sum(d * d for d in delta)
    u = max(0.0, min(1.0, -sum(a * d for a, d in zip(start, delta)) / length)) if length else 0.0
    return math.sqrt(sum((a + u * d) ** 2 for a, d in zip(start, delta)))


def _detonate(p, state, ident, target=None, contact=None):
    row = state["mines"].pop(ident, None)
    if row is None:
        return False
    state["detonations"] += 1  # Consume before callbacks/save/death transitions.
    from .fire_weapons import altitude
    from . import world_fire
    x, y, z = contact if contact is not None else (row["x"], row["y"], row["z"])
    if target is not None:
        x, y, z = target.x, target.y, altitude(p, target)
    air_target = target if target is not None and z > .5 else None
    event = {"x": x, "y": y, "radio": BLAST_RADIUS, "dano": BLAST_DAMAGE, "arma": IDENT,
             MARKER: True, "_cheat_mine_blame": row["blame"]}
    if air_target is not None:
        event["sigue"] = air_target
    p._estallar(event)
    if air_target is not None:
        if not air_target.muerto:
            world_fire.burn_vehicle(p, air_target, damage=12, owner="player", duration=10,
                                    culpable=row["blame"])
    elif not p.cheat_on(world_fire.OPTION):
        world_fire.ignite(p, x, y, radius=BLAST_RADIUS, damage=12, owner="player", duration=10,
                          culpable=row["blame"])
    from .world_news import record
    record(p, "mine_explosion", "Ha explotado una mina incendiaria en la localidad.",
           "An incendiary mine has exploded in the town.", key="mine:%s:%s" % (p.mundo.id, ident))
    return True


def _attached(p, state, dt):
    from .fire_weapons import altitude
    traces = []
    carriers = getattr(p, "_player_mine_carriers", {})
    stored = _stored_tokens(p)
    dead = []
    for row in state["mines"].values():
        token = row.get("carrier")
        if not token:
            continue
        v = carriers.get(token)
        if v is not None and v.muerto and token not in stored:
            dead.append(row["id"])
            continue
        if v is None or v.muerto or v not in p.vehiculos:
            for key in ("land_at", "arm_at"):
                if row[key] > state["clock"] - dt:
                    row[key] += dt
            continue  # A naturally stored vehicle and its mine pause together.
        previous = (row["x"], row["y"], row["z"])
        row["x"], row["y"], row["z"] = v.x, v.y, altitude(p, v)
        crew = v is not p.j.veh and bool(v.ocupado or any(not q.muerto for q in getattr(v, "pasajeros", ())))
        traces.append([row["id"], id(v), *previous, row["x"], row["y"], row["z"], crew])
    for ident in dead:
        state["mines"].pop(ident, None)
    return traces


def _teleport(p, state, budget):
    if not p.cheat_on(TELEPORT):
        state["_teleport"] = None
        return 0
    from .targeting import npc_threat, vehicle_threat
    from .entidades import Vehiculo
    scan = state["_teleport"]
    if scan is None:
        scan = state["_teleport"] = [1, state["next_id"], None, 0, 0]
    used = 0
    while used < budget:
        used += 1
        if scan[2] not in state["mines"]:
            if scan[0] > scan[1]:
                state["_teleport"] = None
                break
            scan[2], scan[0] = scan[0], scan[0] + 1
            scan[3:] = [0, 0]
        row = state["mines"].get(scan[2])
        if row is None:
            continue
        if row["arm_at"] > state["clock"]:
            scan[2] = None
            continue
        if row.get("carrier"):
            carrier = getattr(p, "_player_mine_carriers", {}).get(row["carrier"])
            if carrier is None or carrier not in p.vehiculos or carrier.muerto:
                scan[2] = None
                continue
        entities = p.personas if scan[3] == 0 else p.vehiculos
        if scan[4] >= len(entities):
            if scan[3] == 0:
                scan[3:] = [1, 0]
            else:
                scan[2] = None
            continue
        target = entities[scan[4]]
        scan[4] += 1
        if target is p.j or target is p.j.veh or target.muerto:
            continue
        if not isinstance(target, Vehiculo) and (p._va_contigo(target)
                or any(target in getattr(v, "pasajeros", ()) for v in p.vehiculos)):
            continue  # Select the actual hostile carrier, preserving altitude.
        valid = vehicle_threat(p, target) if isinstance(target, Vehiculo) else npc_threat(p, target)
        if valid:
            _detonate(p, state, row["id"], target=target)
            scan[2] = None
    return used


def step(p, dt):
    state = _state(p)
    if not enabled(p) or not state or not state["mines"] or p.transicion:
        p._player_mines_before = None
        return
    delta = max(0.0, _number(dt))
    if not delta:
        return
    t0 = state["clock"]
    state["clock"] += delta
    ready = {ident for ident, row in state["mines"].items() if row["arm_at"] <= state["clock"]}
    if ready - state["_ready"]:
        state["_epoch"] += 1
    state["_ready"] = ready
    before = getattr(p, "_player_mines_before", None)
    old = before[1] if before and before[0] == p.mundo.id else {}
    current = _snapshots(p)
    attached = _attached(p, state, delta)
    for key, point in current.items():
        start = old.get(key, point)
        signature = (*point, state["_epoch"])
        if start == point and state["_last"].get(key) == signature and not attached:
            continue
        state["_last"][key] = signature
        segment = [*start, *point, t0, state["clock"], key]
        state["_pending"].append(_task(segment, state["next_id"], attached))
    state["_last"] = {key: state["_last"][key] for key in current if key in state["_last"]}
    # A real NPC operator/boarder is contact, independently of faction/hostility.
    for trace in attached:
        row = state["mines"].get(trace[0])
        if row and trace[-1] and row["arm_at"] <= state["clock"]:
            v = getattr(p, "_player_mine_carriers", {}).get(row["carrier"])
            if v is not None:
                state["_crew"].append(row["id"])
    checked = 0
    for _ in range(min(64, len(state["_crew"]))):
        ident = state["_crew"].popleft()
        row = state["mines"].get(ident)
        checked += 1
        if row:
            v = getattr(p, "_player_mine_carriers", {}).get(row["carrier"])
            if v is not None and v is not p.j.veh and v in p.vehiculos and not v.muerto:
                _detonate(p, state, ident, target=v)
    checked += _teleport(p, state, min(64, CONTACT_WORK - checked))
    queue = state["_pending"]
    for _ in range(CELL_WORK):
        if not queue or checked >= CONTACT_WORK:
            break
        task = queue.popleft()
        if not task["_ground_done"]:
            ids = state["_buckets"].get(task["_bucket"], ())
            if task["_index"] < len(ids):
                ident = ids[task["_index"]]
                task["_index"] += 1
                row = state["mines"].get(ident)
                if row and ident <= task["cutoff"]:
                    checked += 1
                    if _distance(task["segment"], row) <= TRIGGER_RADIUS:
                        _detonate(p, state, ident)
            else:
                cell = next(task["_cells"], None)
                if cell is None:
                    task["_ground_done"] = True
                elif cell not in task["_seen"]:
                    task["_seen"].add(cell)
                    task["_bucket"], task["_index"] = cell, 0
            queue.append(task)
        elif task["_attached_index"] < len(task["attached"]):
            trace = task["attached"][task["_attached_index"]]
            task["_attached_index"] += 1
            row = state["mines"].get(trace[0])
            if row and row["id"] <= task["cutoff"] and task["segment"][8] != trace[1]:
                checked += 1
                if _distance(task["segment"], row, trace[2:8]) <= TRIGGER_RADIUS:
                    v = getattr(p, "_player_mine_carriers", {}).get(row.get("carrier"))
                    if v is not None and not v.muerto and v in p.vehiculos:
                        _detonate(p, state, row["id"], target=v)
            queue.append(task)
    state["_last_work"] = checked
    if not state["mines"]:
        state["_pending"].clear()
        state["_buckets"].clear()
        state["_crew"].clear()
        state["_last"].clear()
        state["_ready"].clear()
        state["_teleport"] = None
    p._player_mines_before = None


def dump(p):
    if not local(p):
        return {}
    result = {mid: {"clock": s["clock"], "next_id": s["next_id"], "detonations": s["detonations"],
                  "mines": [dict(row) for row in s["mines"].values()],
                  "pending": [{"segment": list(t["segment"]), "cutoff": t["cutoff"],
                               "attached": [list(trace) for trace in t["attached"]]} for t in s["_pending"]]}
            for mid, s in getattr(p, "_player_mines", {}).items() if s["mines"] or s["detonations"]}
    counter = getattr(p, "_player_mine_carrier_next", 0)
    if counter:
        result["_carrier_next"] = counter
    return result


def load(p, saved):
    p._player_mines = {}
    p._player_mines_before = None
    if not local(p) or not isinstance(saved, dict):
        return
    counter = saved.get("_carrier_next", 0)
    p._player_mine_carrier_next = max(getattr(p, "_player_mine_carrier_next", 0),
                                       counter if type(counter) is int and counter >= 0 else 0,
                                       *(int(token[8:]) for token in _stored_tokens(p)), 0)
    for mid, raw in saved.items():
        if mid not in p.mapas or not isinstance(raw, dict):
            continue
        state = _new_state()
        state["clock"] = max(0.0, _number(raw.get("clock")))
        state["next_id"] = max(0, int(_number(raw.get("next_id"))))
        state["detonations"] = max(0, int(_number(raw.get("detonations"))))
        for row in raw.get("mines", ()) if isinstance(raw.get("mines"), list) else ():
            if not isinstance(row, dict) or type(row.get("id")) is not int or row["id"] <= 0:
                continue
            values = [_number(row.get(k), -1) for k in ("x", "y", "z", "placed_at", "land_at", "arm_at")]
            x, y, z, placed, landed, armed = values
            if not (0 <= x <= p.mapas[mid].ancho and 0 <= y <= p.mapas[mid].alto
                    and z >= 0 and 0 <= placed <= landed <= armed):
                continue
            token = _stored_token({"player_mine_carrier": row.get("carrier")})
            if token:
                p._player_mine_carrier_next = max(p._player_mine_carrier_next, int(token[8:]))
            clean = dict(zip(("x", "y", "z", "placed_at", "land_at", "arm_at"), values))
            clean.update(id=row["id"], blame=row.get("blame") is True, carrier=token)
            state["mines"][clean["id"]] = clean
            state["next_id"] = max(state["next_id"], clean["id"])
            _index(state, clean)
        for raw_task in raw.get("pending", ()) if isinstance(raw.get("pending"), list) else ():
            if not isinstance(raw_task, dict):
                continue
            segment = raw_task.get("segment")
            cutoff = raw_task.get("cutoff")
            if (not isinstance(segment, list) or len(segment) != 9
                    or any(_number(v, None) is None for v in segment)
                    or type(cutoff) is not int or not 0 <= cutoff <= state["next_id"]
                    or not 0 <= segment[6] <= segment[7] <= state["clock"]):
                continue
            traces = []
            for trace in raw_task.get("attached", ()) if isinstance(raw_task.get("attached"), list) else ():
                if (isinstance(trace, list) and len(trace) == 9 and type(trace[0]) is int
                        and all(_number(v, None) is not None for v in trace[:8]) and type(trace[8]) is bool):
                    traces.append(list(trace))
            state["_pending"].append(_task(list(segment), cutoff, traces))
        p._player_mines[mid] = state
