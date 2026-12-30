"""Acquired local incendiary mines, with saved placements and bounded contact work."""
from collections import deque
import math

from . import pacifismo, nucleo_combate

OPTION = "minas"
TELEPORT = "minas_teletransporte"
ATTACH = "minas_vehiculos"
MARKER = "_cheat_player_mine"
IDENT = "mina_incendiaria"
TRIGGER_RADIUS = 2.5
BLAST_RADIUS = 6.0
BLAST_DAMAGE = 70.0
ARM_SECONDS = 1.0
ATTACHED_FUSE_SECONDS = 5.0
CELL_SIZE = 5.0
CELL_WORK = 4096
CONTACT_WORK = 256


def _text(es, en):
    from .i18n import tr
    return tr(es)














def local(p):
    from .defensa_propia import local as es_local
    return es_local(p)


def enabled(p):
    return local(p) and p.truco(OPTION)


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
    if a.get("truco") != "mina":
        return False
    if pacifismo.avisar(p):
        return True
    if not enabled(p):
        return _blocked(p, "Activa las minas en una partida local.", "Enable mines in a local game.")
    if p.j.veh and not p.truco("armas_desde_vehiculo"):
        return _blocked(p, "Activa las armas montadas.", "Enable mounted weapons.")
    if a["id"] not in p.j.armas:
        return _blocked(p, "Primero compra las minas en la armería.", "Buy mines at the gun shop first.")
    from .riesgos_persistentes import altitude
    from .entidades import Vehiculo
    x, y = p.pos()
    z = altitude(p, p.j.veh)
    carrier = None
    if p.truco(ATTACH):
        target = p.objetivo
        if (isinstance(target, Vehiculo) and target in p.vehiculos and not target.muerto
                and math.hypot(target.dist(x, y), altitude(p, target) - z) <= 12):
            carrier = target
        elif p.j.veh in p.vehiculos and not p.j.veh.muerto:
            carrier = p.j.veh
        if carrier is not None:
            if nucleo_combate.blanco_protegido(p, carrier):
                return True
            x, y, z = carrier.x, carrier.y, altitude(p, carrier)
    if not (0 <= x <= p.mundo.ancho and 0 <= y <= p.mundo.alto):
        return _blocked(p, "No hay una superficie válida aquí.", "There is no valid surface here.")
    from .trucos_mundo import _gastar
    if not _gastar(p, a, _text("No te quedan minas.", "No mines remaining.")):
        return True
    state = _state(p, True)
    state["next_id"] += 1
    from .riesgos_persistentes import mine_observed
    landing = state["clock"] + (0 if carrier else math.sqrt(2 * max(0., z) / 9.81))
    from .defensa_propia import legitima
    from .trucos_armas import alcance_impacto
    defensa = legitima(p, carrier if carrier is not None else p.objetivo)
    row = {"id": state["next_id"], "x": x, "y": y, "z": z if carrier or z < 0 else 0.0,
           "placed_at": state["clock"], "land_at": landing, "arm_at": landing + ARM_SECONDS,
           "blame": bool(mine_observed(p, x, y, alt=z)),
           "carrier": _carrier_token(p, carrier) if carrier else None, "defensa_uso": defensa,
           "alcance": alcance_impacto(p, jugador=True)}
    if a.get("sonido_explosion"):
        row["arma"] = a["id"]
    if carrier is not None:
        row["fuse_at"] = state["clock"] + ATTACHED_FUSE_SECONDS
    state["mines"][row["id"]] = row
    _index(state, row)
    p.j.t_ataque = a["cadencia"]
    p.son(a.get("sonido", "mina_colocar"), xy=(x, y), ref=4, maxd=40)
    if row["blame"] and not defensa:
        p.delito(3, _text("poner una mina", "placing a mine"))
    p.decir(_text("Mina adherida al vehículo. Explotará en cinco segundos de simulación.",
                 "Mine attached to the vehicle. It will explode in five simulated seconds.") if carrier else
            _text("Mina desplegada. Se armará al llegar a la superficie.", "Mine deployed. It will arm after reaching the surface."))
    return True


def _snapshots(p):
    from .riesgos_persistentes import altitude
    from . import necesidades_npc
    own = p.j.veh
    carried = {}
    for v in p.vehiculos:
        for person in getattr(v, "pasajeros", ()):
            carried[id(person)] = v
    result = {}
    for v in p.vehiculos:
        if not v.muerto and v is not own:
            result[_entity_key(p, v)] = (v.x, v.y, altitude(p, v))
    for person in p.personas:
        if person is p.j or person.muerto or p._va_contigo(person) or necesidades_npc.oculto(p, person):
            continue
        v = carried.get(id(person))
        if v is not None and v is own:
            continue
        result[_entity_key(p, person)] = ((v.x, v.y, altitude(p, v)) if v and not v.muerto
                              else (person.x, person.y, 0.0))
    return result


def _entity_key(p, q):
    from .entidades import Vehiculo
    from .equipo_especial import fuente_id
    if isinstance(q, Vehiculo):
        return "v:" + _carrier_token(p, q)
    return "p:" + fuente_id(q)


def _valid_entity_key(key):
    if not isinstance(key, str) or len(key) > 64:
        return False
    if key.startswith("v:"):
        return _stored_token({"player_mine_carrier": key[2:]}) is not None
    if key.startswith("p:"):
        import uuid
        try:
            return str(uuid.UUID(key[2:])) == key[2:]
        except (ValueError, AttributeError):
            pass
    return False


def begin(p):
    """Capture before physics, so high speed crossings retain their whole path."""
    if enabled(p):
        _move_carriers_to_map(p)
        from .riesgos_persistentes import altitude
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
    for v in p.vehiculos:
        if _stored_token({"player_mine_carrier": getattr(v, "_player_mine_carrier", None)}):
            _carrier_token(p, v)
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
        row["fuse_at"] = destination["clock"] + max(0., row["fuse_at"] - source["clock"])
        from .riesgos_persistentes import altitude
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


def _detonate(p, state, ident, target=None, contact=None, crossed=None):
    row = state["mines"].get(ident)
    if row is None:
        return False
    carrier = None
    if row.get("carrier"):
        carrier = getattr(p, "_player_mine_carriers", {}).get(row["carrier"])
        if (carrier is None or carrier.muerto or carrier not in p.vehiculos
                or state["clock"] + 1e-9 < row["fuse_at"]):
            return False
        target = carrier  # Never teleport an attached bomb away from its actual carrier.
    if nucleo_combate.blanco_protegido(p, target if target is not None else crossed):
        if carrier is not None:
            # Si cambió la lealtad durante la cuenta atrás, se desarma la bomba.
            state["mines"].pop(ident)
        return False
    state["mines"].pop(ident)
    state["detonations"] += 1
    from .riesgos_persistentes import explosion_mina, altitude
    punto = contact if contact is not None else (row["x"], row["y"], row["z"])
    if target is not None:
        punto = target.x, target.y, altitude(p, target)
    explosion_mina(p, punto, row["blame"], row.get("defensa_uso", False), crossed=crossed,
                   alcance=row.get("alcance") is True, carrier=carrier, arma=row.get("arma"))
    return True


def _attached(p, state, dt):
    from .riesgos_persistentes import altitude
    carriers = getattr(p, "_player_mine_carriers", {})
    stored = _stored_tokens(p)
    dead = []
    due = []
    for row in list(state["mines"].values()):
        token = row.get("carrier")
        if not token:
            continue
        v = carriers.get(token)
        if v is not None and v.muerto and token not in stored:
            dead.append(row["id"])
            continue
        if v is None or v.muerto or v not in p.vehiculos:
            row["fuse_at"] += dt
            for key in ("land_at", "arm_at"):
                if row[key] > state["clock"] - dt:
                    row[key] += dt
            continue  # A naturally stored vehicle and its mine pause together.
        row["x"], row["y"], row["z"] = v.x, v.y, altitude(p, v)
        if state["clock"] + 1e-9 >= row["fuse_at"]:
            due.append(row["id"])
    for ident in dead:
        state["mines"].pop(ident, None)
    for ident in due:
        _detonate(p, state, ident)


def _teleport(p, state, budget):
    if not p.truco(TELEPORT):
        state["_teleport"] = None
        return 0
    from .riesgos_persistentes import npc_threat, vehicle_threat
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
        if row.get("carrier") or row["arm_at"] > state["clock"]:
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
    ready = {ident for ident, row in state["mines"].items()
             if not row.get("carrier") and row["arm_at"] <= state["clock"]}
    if ready - state["_ready"]:
        state["_epoch"] += 1
    state["_ready"] = ready
    before = getattr(p, "_player_mines_before", None)
    old = before[1] if before and before[0] == p.mundo.id else {}
    current = _snapshots(p)
    entities = {_entity_key(p, q): q for q in [*p.personas, *p.vehiculos] if not q.muerto}
    _attached(p, state, delta)
    if p.transicion or _state(p) is not state:
        p._player_mines_before = None
        return
    for key, point in current.items():
        start = old.get(key, point)
        signature = (*point, state["_epoch"])
        if start == point and state["_last"].get(key) == signature:
            continue
        state["_last"][key] = signature
        segment = [*start, *point, t0, state["clock"], key]
        state["_pending"].append(_task(segment, state["next_id"], []))
    state["_last"] = {key: state["_last"][key] for key in current if key in state["_last"]}
    checked = 0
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
                        _detonate(p, state, ident, crossed=entities.get(task["segment"][8]))
            else:
                cell = next(task["_cells"], None)
                if cell is None:
                    task["_ground_done"] = True
                elif cell not in task["_seen"]:
                    task["_seen"].add(cell)
                    task["_bucket"], task["_index"] = cell, 0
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
        from .riesgos_persistentes import mapa
        scene = mapa(p, mid)
        if scene is None or not isinstance(raw, dict):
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
            if not (0 <= x <= scene.ancho and 0 <= y <= scene.alto
                    and (z >= 0 or scene.tipo == "mar" and z >= -1000) and 0 <= placed <= landed <= armed):
                continue
            token = _stored_token({"player_mine_carrier": row.get("carrier")})
            if token:
                p._player_mine_carrier_next = max(p._player_mine_carrier_next, int(token[8:]))
            clean = dict(zip(("x", "y", "z", "placed_at", "land_at", "arm_at"), values))
            clean.update(id=row["id"], blame=row.get("blame") is True, carrier=token,
                         defensa_uso=row.get("defensa_uso") is True, alcance=row.get("alcance") is True)
            if isinstance(row.get("arma"), str) and p.armas_d.get(row["arma"], {}).get("truco") == "mina":
                clean["arma"] = row["arma"]
            if token:
                # Legacy attached mines had contact sensors, not a saved fuse.
                # Give those saves the full escape interval on first migration.
                deadline = _number(row.get("fuse_at"), state["clock"] + ATTACHED_FUSE_SECONDS)
                if deadline < placed:
                    continue
                clean["fuse_at"] = deadline
            state["mines"][clean["id"]] = clean
            state["next_id"] = max(state["next_id"], clean["id"])
            _index(state, clean)
        for raw_task in raw.get("pending", ()) if isinstance(raw.get("pending"), list) else ():
            if not isinstance(raw_task, dict):
                continue
            segment = raw_task.get("segment")
            cutoff = raw_task.get("cutoff")
            if (not isinstance(segment, list) or len(segment) != 9
                    or any(_number(v, None) is None for v in segment[:8])
                    or not _valid_entity_key(segment[8])
                    or type(cutoff) is not int or not 0 <= cutoff <= state["next_id"]
                    or not 0 <= segment[6] <= segment[7] <= state["clock"]):
                continue
            # Only ground contacts survive. Old attached-contact work must not
            # bypass the new five-second fuse after loading an older save.
            state["_pending"].append(_task(list(segment), cutoff, []))
        p._player_mines[mid] = state


def guardar(p):
    if local(p):
        p.tru()["minas_estado"] = dump(p)


def cargar(p):
    load(p, (getattr(p.j, "trucos", None) or {}).get("minas_estado", {}))
    _move_carriers_to_map(p)


def retirar_vehiculo(p, v):
    """La venta terminal retira la mina real sin detonación ni reaparición."""
    token = getattr(v, "_player_mine_carrier", None)
    if not token:
        return
    for state in getattr(p, "_player_mines", {}).values():
        for ident, row in list(state["mines"].items()):
            if row.get("carrier") == token:
                del state["mines"][ident]
    getattr(p, "_player_mine_carriers", {}).pop(token, None)


# Claves literales para la extracción nativa de traducciones.
from .i18n import tr
_TEXTOS = (
    tr('Activa las armas montadas.'),
    tr('Activa las minas en una partida local.'),
    tr('Fija un vehículo físico a doce metros o sube a uno.'),
    tr('Mina adherida al vehículo. Explotará en cinco segundos de simulación.'),
    tr('Mina desplegada. Se armará al llegar a la superficie.'),
    tr('No hay una superficie válida aquí.'),
    tr('No te quedan minas.'),
    tr('Primero compra las minas en la armería.'),
    tr('poner una mina'),
)
