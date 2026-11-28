"""Optional finite used-vehicle economy, separate from terminal dismantling.

Ordinary DGT/CAT destruction is irreversible. GOV.UK likewise distinguishes
repair-and-resale before a destruction certificate. This fictional market
handles clean, repairable vehicles only; it never resurrects dismantled stock.
"""
import copy
import math

from .cheats import text

MAX_ACTORS = 16
MAX_CARS = 64
MAX_LOT = 16
MAX_WALLET = 1000000000


def money(value, default=0):
    """Nonnegative stored money, preserving Python integers without a cap."""
    if isinstance(value, bool):
        return default
    if isinstance(value, int):
        return max(0, value)
    try:
        return max(0, int(value))
    except (TypeError, ValueError, OverflowError):
        try:
            number = float(value)
            return max(0, int(number)) if math.isfinite(number) else default
        except (TypeError, ValueError, OverflowError):
            return default


def enabled(p):
    return p.cheat_on("cheat_mercado_vehiculos") and not p.online_activo()


def _integer(value, default=0, maximum=MAX_WALLET):
    if isinstance(value, bool):
        return default
    try:
        number = float(value)
        return max(0, min(maximum, int(number))) if math.isfinite(number) else default
    except (TypeError, ValueError, OverflowError):
        return default


def market_state(p):
    """Shared persistent actor pool; unrelated actor/business fields survive."""
    if not isinstance(p.j.desguace, dict):
        p.j.desguace = {}
    s = p.j.desguace.get("market")
    if not isinstance(s, dict):
        s = p.j.desguace["market"] = {}
    s.setdefault("version", 1)
    for key, default in (("actors", {}), ("venues", {}), ("cars", []), ("player_ids", {}),
                         ("journal", []), ("retired", []), ("seq", 0), ("elapsed", 0.0),
                         ("trade_wait", 0.0), ("phase", 0)):
        if key not in s or not isinstance(s[key], type(default)):
            s[key] = copy.deepcopy(default)
    return s


def _next_id(s):
    s["seq"] = _integer(s.get("seq"), maximum=10**12) + 1
    return "vehicle-" + str(s["seq"])


def _model(v):
    return getattr(v, "_cheat_ground_model", None) or v.modelo


def _road_model(model):
    from . import desguace
    official = {str(x).strip() for x in desguace.AJ.lista("oficiales")}
    return bool(model and not model.get("barco") and not model.get("vuela")
                and model.get("id") not in official and (model.get("precio") or model.get("valor")))


def _snapshot(p, v):
    d = copy.deepcopy(p._ficha_garaje(v))
    d.update(x=float(v.x), y=float(v.y), rumbo=float(v.rumbo), mapa=p.mundo.id)
    return d


def _entry_reason(p, e):
    d = e.get("vehicle", {})
    model = p.modelos.get(d.get("modelo"))
    if not _road_model(model):
        return text("Solo vehículos civiles de carretera admitidos.", "Only approved civilian road vehicles are accepted.")
    if e.get("title") != "clean" or e.get("destroyed"):
        return text("Sin título limpio: un vehículo robado o destruido no se revende para circular.",
                    "A clean title is required: stolen or destroyed vehicles cannot be resold for road use.")
    try:
        health = float(d.get("salud", 0))
    except (TypeError, ValueError):
        health = 0
    if not math.isfinite(health) or health <= 0:
        return text("Ese vehículo no es recuperable.", "That vehicle is not repairable.")
    return ""


def vehicle_reason(p, v):
    if v is None or v not in p.vehiculos or v.muerto:
        return text("No hay un vehículo disponible.", "No available vehicle was found.")
    if v.tag or getattr(v, "alquilado", False) or getattr(v, "con_chofer", False):
        return text("No puedes vender un vehículo reservado, de misión o alquilado.", "Reserved, mission and rented vehicles cannot be sold.")
    if not getattr(v, "propio", False) or getattr(v, "robado", False):
        return text("Debes ser su propietario legal.", "You must legally own the vehicle.")
    if v.ardiendo >= 0 or float(getattr(v, "alt", 0)) > 0 or abs(v.vel) > 3:
        return text("Aparca y apaga el fuego antes de venderlo.", "Park and extinguish any fire before selling.")
    if getattr(v, "baja_definitiva", False) or getattr(v, "desmantelado", False):
        return text("La destrucción definitiva impide revenderlo.", "Final destruction prevents resale.")
    return _entry_reason(p, {"vehicle": _snapshot(p, v), "title": "clean"})


def register_actor(p, person=None, vehicle=None):
    """Register a real NPC once; starting funds are finite, never refreshed."""
    from .targeting import npc_threat
    s = market_state(p)
    source = person if person is not None else vehicle
    if source is None:
        return None
    old = getattr(source, "_market_actor", None)
    if old in s["actors"]:
        actor = s["actors"][old]
        return actor if not actor.get("dead") and not getattr(source, "muerto", False) else None
    if len(s["actors"]) >= MAX_ACTORS or getattr(source, "muerto", False):
        return None
    if person is not None and (getattr(person, "tag", None) or getattr(person, "deportivo", False)
                               or getattr(person, "tipo", "") in ("perro", "aliado")
                               or getattr(person, "inofensivo", False) or npc_threat(p, person)):
        return None
    if vehicle is not None and (vehicle is p.j.veh or vehicle.muerto or vehicle.tag
                                or getattr(vehicle, "propio", False) or getattr(vehicle, "robado", False)
                                or getattr(vehicle, "baja_definitiva", False) or vehicle.salud <= 0
                                or vehicle.ardiendo >= 0 or not _road_model(_model(vehicle))):
        return None
    n = 1
    while "npc-" + str(n) in s["actors"]:
        n += 1
    ident = "npc-" + str(n)
    a = {"id": ident, "name": getattr(person, "nombre", None) or text("Conductor local ", "Local driver ") + str(n),
         "wallet": 8000 + n * 1500, "vehicles": [], "map": p.mundo.id,
         "x": float(source.x), "y": float(source.y),
         "criminal": getattr(person, "tipo", "") == "banda" or (person is None and n % 4 == 0)}
    if person is not None and getattr(person, "_robbery_taken", False):
        # Registration keeps the same person's emptied pockets after reloading.
        items = getattr(person, "_robbery_inventory", [])
        a.update(robbery_taken=True, robbery_cash=0,
                 robbery_inventory=copy.deepcopy(items) if isinstance(items, list) else [])
    s["actors"][ident] = a
    source._market_actor = ident
    if vehicle is not None and len(s["cars"]) < MAX_CARS:
        uid = _next_id(s)
        e = {"uid": uid, "owner": "npc:" + ident, "venue": "", "title": "clean",
             "vehicle": _snapshot(p, vehicle)}
        s["cars"].append(e)
        a["vehicles"].append(uid)
        vehicle._market_uid = uid
    return a


def _venue(p, l):
    s = market_state(p)
    if l is None or l.tipo not in ("concesionario", "desguace"):
        return None
    return s["venues"].setdefault(l.id, {"wallet": 100000, "kind": l.tipo})


def _place(p, ident):
    return p.lugares.get(ident)


def _accepts(p, l, e):
    if l is None or l.tipo not in ("concesionario", "desguace") or _entry_reason(p, e):
        return False
    brands = l.get("modelos")
    return l.tipo != "concesionario" or not brands or e["vehicle"]["modelo"] in brands


def quote(p, e, purchase=True):
    """The same condition, improvements and bid/ask rules apply to every actor."""
    if _entry_reason(p, e):
        return 0
    d = e["vehicle"]
    model = p.modelos[d["modelo"]]
    from .entidades import Vehiculo
    from . import sistemas, desguace
    v = Vehiculo(model, 0, 0)
    sistemas.poner(v, d.get("mejoras"))
    condition = min(1.0, max(0.0, float(d["salud"]) / v.salud_max))
    base = _integer(model.get("precio") or model.get("valor"))
    retail = max(1, int(base * (0.35 + 0.65 * condition) + desguace.gastado_en_mejoras(v) * 0.35))
    return _integer(retail if purchase else max(1, int(retail * 0.65)))


def _wallet(p, owner):
    s = market_state(p)
    if owner == "player":
        return money(p.j.dinero, -1)
    kind, _, ident = owner.partition(":")
    source = s["actors"].get(ident) if kind == "npc" else s["venues"].get(ident) if kind == "venue" else None
    if source is None:
        return -1
    return money(source.get("wallet", 0), -1)


def _set_wallet(p, owner, value):
    value = money(value)
    if owner == "player":
        p.j.dinero = value
    else:
        kind, _, ident = owner.partition(":")
        market_state(p)["actors" if kind == "npc" else "venues"][ident]["wallet"] = value


def _move_money(p, buyer, seller, amount):
    funds, old = _wallet(p, buyer), _wallet(p, seller)
    if amount <= 0 or funds < amount or old < 0:
        return False
    _set_wallet(p, buyer, funds - amount)
    _set_wallet(p, seller, old + amount)
    return True


def _journal(p, e, source, destination, amount, kind="trade"):
    s = market_state(p)
    s["journal"].append({"uid": e["uid"], "model": e["vehicle"]["modelo"], "from": source,
                         "to": destination, "euros": amount, "kind": kind, "day": p.dia})
    del s["journal"][:-32]
    from .world_news import market_trade
    market_trade(p, e, source, destination, amount, kind)


def _owner_change(p, e, destination):
    s = market_state(p)
    old = e["owner"]
    if old.startswith("npc:"):
        actor = s["actors"].get(old[4:])
        if actor and e["uid"] in actor["vehicles"]:
            actor["vehicles"].remove(e["uid"])
    if destination.startswith("npc:"):
        actor = s["actors"][destination[4:]]
        if e["uid"] not in actor["vehicles"]:
            actor["vehicles"].append(e["uid"])
    e["owner"] = destination
    e["venue"] = destination[6:] if destination.startswith("venue:") else ""


def _physical(p, uid):
    return next((v for v in p.vehiculos if not v.muerto and getattr(v, "_market_uid", None) == uid), None)


def _stock_vehicle(p, l, e):
    if l.mapa != p.mundo.id:
        v = _physical(p, e["uid"])
        if v is not None and v is not p.j.veh:
            p.quitar_vehiculo(v)
        e["vehicle"].update(mapa=l.mapa, x=float(l.x), y=float(l.y))
        return None
    v = _physical(p, e["uid"])
    if v is None:
        x, y, direction = p.mundo.plaza_junto_a(l)
        x, y, direction = p._plaza_al_lado(x, y)
        v = p._veh_de_dict(dict(e["vehicle"], rumbo=direction * 90.0), x, y)
        v._market_uid = e["uid"]
    elif v is p.j.veh:
        return v
    else:
        x, y, direction = p.mundo.plaza_junto_a(l)
        x, y, direction = p._plaza_al_lado(x, y)
        v.x, v.y, v.dir, v.rumbo = x, y, direction, direction * 90.0
    v.callar()
    v.ia, v.tag, v.vel = "aparcado", "market_lot", 0.0
    v.propio, v.mio, v.robado = False, False, e.get("title") != "clean"
    v.ocupado, v.cerrado, v.con_alarma = False, True, True
    e["vehicle"] = _snapshot(p, v)
    return v


def _available(p, e):
    v = _physical(p, e["uid"])
    return v is None or (v is not p.j.veh and not v.muerto and getattr(v, "_market_uid", None) == e["uid"])


def sell_vehicle(p, l, v):
    if not enabled(p):
        return False, text("Activa el mercado de vehículos.", "Enable the vehicle market.")
    if l is None or l.tipo not in ("desguace", "concesionario"):
        return False, text("Este lugar no compra vehículos usados.", "This place does not buy used vehicles.")
    reason = vehicle_reason(p, v)
    if reason:
        return False, reason
    s = market_state(p)
    _venue(p, l)
    destination = "venue:" + l.id
    if len(s["cars"]) >= MAX_CARS or sum(e["owner"] == destination for e in s["cars"]) >= MAX_LOT:
        return False, text("El patio está lleno.", "The lot is full.")
    n = str(getattr(v, "mio_n", 0))
    uid = s["player_ids"].get(n) or getattr(v, "_market_uid", None)
    if not uid or any(e["uid"] == uid for e in s["cars"]):
        uid = _next_id(s)
    e = {"uid": uid, "owner": "player", "venue": "", "title": "clean", "vehicle": _snapshot(p, v)}
    amount = quote(p, e, False)
    if not _accepts(p, l, e) or _wallet(p, destination) < amount:
        return False, text("Este comprador no admite el vehículo o no tiene presupuesto.", "This buyer does not accept the vehicle or cannot afford it.")
    if p.chofer and p.chofer.get("veh") is v:
        p.despedir_chofer(callar=True)
    if p.j.veh is v:
        p.salir_vehiculo(forzado=True)
    p.quitar_vehiculo(v)
    if p.ultimo_veh is v:
        p.ultimo_veh = None
    if not _move_money(p, destination, "player", amount):
        raise RuntimeError("Validated market payment failed")
    s["player_ids"].pop(n, None)
    s["cars"].append(e)
    _owner_change(p, e, destination)
    _journal(p, e, "player", destination, amount)
    p.j.stats["mercado_ventas"] = p.j.stats.get("mercado_ventas", 0) + 1
    p.j.stats["dinero_ganado"] += amount
    _stock_vehicle(p, l, e)
    p.business_finance_step()
    return True, text("Venta de vehículo recuperable: ", "Repairable vehicle sold: ") + str(amount) + " euros."


def buy_vehicle(p, uid, l, buyer="player"):
    if not enabled(p):
        return False, text("El mercado está desactivado.", "The market is disabled.")
    s = market_state(p)
    e = next((e for e in s["cars"] if e["uid"] == uid), None)
    if e is None or e["owner"] == buyer or not _available(p, e):
        return False, text("El vehículo ya no está disponible.", "The vehicle is no longer available.")
    reason = _entry_reason(p, e)
    if reason:
        return False, reason
    if buyer.startswith("venue:"):
        venue = _place(p, buyer[6:])
        _venue(p, venue)
        if not _accepts(p, venue, e) or sum(c["owner"] == buyer for c in s["cars"]) >= MAX_LOT:
            return False, text("El concesionario no admite este vehículo.", "The dealership does not accept this vehicle.")
    elif buyer.startswith("npc:"):
        actor = s["actors"].get(buyer[4:])
        if not actor or len(actor["vehicles"]) >= 2:
            return False, text("El comprador no tiene sitio.", "The buyer has no space.")
    elif buyer != "player":
        return False, ""
    if buyer == "player":
        # Settle principal and reserve pledged upgrade funds before checking
        # spendable cash, without changing upgrade levels mid-transaction.
        p.business_finance_step(automatic=False)
    # Trade-ins to a business use its bid; purchases from a business/private
    # seller use the same asking price for the player and every NPC buyer.
    amount = quote(p, e, not (buyer.startswith("venue:") and e["owner"].startswith("npc:")))
    source = e["owner"]
    if source.startswith("npc:") and s["actors"].get(source[4:], {}).get("dead"):
        return False, text("El propietario ya no está disponible.", "The owner is no longer available.")
    seller_funds = _wallet(p, source)
    if _wallet(p, buyer) < amount or seller_funds < 0:
        return False, text("No hay dinero suficiente para esta compra.", "There is not enough money for this purchase.")
    v = _physical(p, uid)
    if buyer == "player":
        if l is None or l.mapa != p.mundo.id or p.mundo.tipo == "mar":
            return False, text("Ven al punto de entrega.", "Come to the collection point.")
        created = v is None
        if v is None:
            x, y, direction = p.mundo.plaza_junto_a(l)
            x, y, direction = p._plaza_al_lado(x, y)
            v = p._veh_de_dict(dict(e["vehicle"], rumbo=direction * 90.0), x, y)
            v._market_uid = uid
        before = {key: (hasattr(v, key), getattr(v, key, None)) for key in ("tag", "cerrado", "propio", "robado", "mio", "mio_n")}
        v.tag, v.cerrado, v.propio, v.robado = None, False, True, False
        if not p.hacer_mio(v, callar=True):
            if created:
                p.quitar_vehiculo(v)
            else:
                for key, (existed, value) in before.items():
                    if existed:
                        setattr(v, key, value)
                    elif hasattr(v, key):
                        delattr(v, key)
            return False, text("No se pudo registrar el vehículo.", "The vehicle could not be registered.")
    if not _move_money(p, buyer, source, amount):
        return False, text("La oferta ya no está disponible.", "The offer is no longer available.")
    _owner_change(p, e, buyer)
    _journal(p, e, source, buyer, amount)
    if buyer == "player":
        s["player_ids"][str(v.mio_n)] = uid
        while len(s["player_ids"]) > MAX_CARS:
            s["player_ids"].pop(next(iter(s["player_ids"])))
        s["cars"].remove(e)
        p.j.stats["mercado_compras"] = p.j.stats.get("mercado_compras", 0) + 1
    elif buyer.startswith("venue:"):
        _stock_vehicle(p, _place(p, buyer[6:]), e)
    elif v is not None:
        for owned_uid in s["actors"][buyer[4:]]["vehicles"]:
            old_vehicle = _physical(p, owned_uid)
            if old_vehicle is not None and old_vehicle is not v:
                old_vehicle.vel, old_vehicle.ocupado, old_vehicle.ia = 0.0, False, "aparcado"
                old_vehicle.cerrado = True
        v.tag, v.cerrado, v.propio = None, False, False
        v.ia, v.ocupado, v.robado = "trafico", True, False
        v._market_actor = buyer[4:]
    return True, text("Compra realizada por ", "Purchased for ") + str(amount) + " euros."


def record_destruction(p, l, v):
    if not enabled(p):
        return
    s = market_state(p)
    v.baja_definitiva = True
    saved_uid = s["player_ids"].pop(str(getattr(v, "mio_n", 0)), None)
    uid = getattr(v, "_market_uid", None) or saved_uid or _next_id(s)
    e = next((e for e in s["cars"] if e["uid"] == uid), None)
    if e:
        _owner_change(p, e, "destroyed")
        s["cars"].remove(e)
    s["retired"].append({"uid": uid, "model": v.modelo["id"], "title": "destroyed", "venue": l.id, "day": p.dia})
    del s["retired"][:-32]


def vehicle_removed(p, v, destroyed=False):
    """Retire a destroyed physical market vehicle before world removal."""
    if not destroyed and v.salud > 0 and not v.muerto:
        return
    uid = getattr(v, "_market_uid", None)
    if not uid or p.en_servidor or p.online_activo():
        return
    s = market_state(p)
    e = next((e for e in s["cars"] if e["uid"] == uid), None)
    if e is None:
        return
    _owner_change(p, e, "destroyed")
    s["cars"].remove(e)
    s["retired"].append({"uid": uid, "model": v.modelo["id"], "title": "destroyed", "day": p.dia})
    del s["retired"][:-32]


def claim_theft(p, v, actor="player"):
    """Called before player boarding; NPC thieves use exactly this transfer."""
    # Existing stock stays stealable if the optional market is switched off.
    if p.en_servidor or p.online_activo():
        return False
    uid = getattr(v, "_market_uid", None)
    if not uid:
        return False
    s = market_state(p)
    e = next((e for e in s["cars"] if e["uid"] == uid), None)
    destination = "player" if actor == "player" else "npc:" + actor
    if e is None or e["owner"] == destination or (actor != "player" and actor not in s["actors"]):
        return False
    if actor != "player":
        a = s["actors"][actor]
        if (a.get("dead") or a.get("activity") or a.get("map") != p.mundo.id
                or math.hypot(float(a.get("x", 0)) - v.x, float(a.get("y", 0)) - v.y) > 5.5
                or v is p.j.veh or v.muerto or v.ocupado or abs(v.vel) > 3
                or v.tag != "market_lot" or not e["owner"].startswith("venue:")):
            return False
    source = e["owner"]
    e["title"] = "stolen"
    _owner_change(p, e, destination)
    _journal(p, e, source, destination, 0, "theft")
    v.tag, v.cerrado, v.robado, v.propio = None, False, True, False
    if actor == "player":
        s["cars"].remove(e)
        from .i18n import tr
        p.delito(1, tr("robo de vehículo"), siempre=True)
    else:
        a = s["actors"][actor]
        a["wanted"] = _integer(a.get("wanted")) + 1
        v.ia, v.ocupado, v._market_actor = "huida", True, actor
    return True


def _sync_physical(p):
    s = market_state(p)
    for e in list(s["cars"]):
        v = _physical(p, e["uid"])
        if v is not None:
            if v.muerto:
                continue
            e["vehicle"] = _snapshot(p, v)
            if e["owner"].startswith("npc:") and v.ocupado:
                a = s["actors"].get(e["owner"][4:])
                if a and not a.get("activity"):
                    a.update(map=p.mundo.id, x=float(v.x), y=float(v.y))
        if e["owner"].startswith("venue:"):
            l = _place(p, e["owner"][6:])
            if l is not None and l.mapa == p.mundo.id and v is None:
                _stock_vehicle(p, l, e)


def step(p, dt):
    if dt <= 0 or not enabled(p):
        return
    s = market_state(p)
    s["elapsed"] += dt
    _sync_physical(p)
    for a in s["actors"].values():
        if a.get("dead"):
            a.pop("market_action", None)
            continue
        action = a.get("market_action")
        if not isinstance(action, dict):
            continue
        action["remaining"] -= dt
        if action["remaining"] <= 0:
            v = _physical(p, action["uid"])
            e = next((e for e in s["cars"] if e["uid"] == action["uid"]), None)
            if (v is not None and e is not None and e["owner"] == action.get("owner")
                    and e.get("venue") == action.get("venue") and p.mundo.id == action.get("map")
                    and math.hypot(v.x - action.get("x", v.x + 100), v.y - action.get("y", v.y + 100)) < 0.2):
                claim_theft(p, v, a["id"])
            a.pop("market_action", None)
    s["trade_wait"] -= dt
    if s["trade_wait"] > 0:
        return
    s["trade_wait"] = 30.0
    # Existing civilian traffic supplies the starting owned vehicles. No car
    # or wallet is minted each time a sale happens.
    candidates = [v for v in p.vehiculos if v.ia == "trafico" and v.ocupado and not getattr(v, "_market_uid", None)]
    if candidates and len(s["actors"]) < MAX_ACTORS:
        register_actor(p, vehicle=candidates[0])
    if not s["actors"]:
        return
    actor = list(s["actors"].values())[s["phase"] % len(s["actors"])]
    phase = s["phase"] % 4
    s["phase"] += 1
    if actor.get("dead") or actor.get("activity") or actor.get("market_action"):
        return
    places = [l for l in p.lugares.values() if l.tipo in ("concesionario", "desguace")]
    if not places:
        return
    own = [e for e in s["cars"] if e["owner"] == "npc:" + actor["id"] and not _entry_reason(p, e)]
    stock = [e for e in s["cars"] if e["owner"].startswith("venue:") and not _entry_reason(p, e)]
    if phase in (0, 2) and own:
        # Include yards first, so their repairable lot becomes usable without
        # requiring the player to supply its first vehicle.
        places.sort(key=lambda l: (l.tipo != "desguace", l.mapa != actor.get("map")))
        for l in places:
            _venue(p, l)
            if _accepts(p, l, own[0]) and buy_vehicle(p, own[0]["uid"], l, "venue:" + l.id)[0]:
                break
    elif phase == 1 and stock:
        for e in sorted(stock, key=lambda e: quote(p, e)):
            l = _place(p, e["venue"])
            if buy_vehicle(p, e["uid"], l, "npc:" + actor["id"])[0]:
                break
    elif phase == 3 and stock and "market_action" not in actor and (actor.get("criminal") or actor.get("ciudadania", 0) < 0):
        # A criminal NPC can force a parked lock too. It acquires a stolen
        # title and its own wanted record; the player receives no blame.
        e = next((e for e in stock if _physical(p, e["uid"]) is not None
                  and actor.get("map") == p.mundo.id
                  and math.hypot(float(actor.get("x", 0)) - _physical(p, e["uid"]).x,
                                 float(actor.get("y", 0)) - _physical(p, e["uid"]).y) <= 5.5), None)
        if e:
            v = _physical(p, e["uid"])
            actor["market_action"] = {"uid": e["uid"], "remaining": 3.5, "owner": e["owner"],
                                      "venue": e["venue"], "map": p.mundo.id, "x": v.x, "y": v.y}


def carry_over(p, old):
    if isinstance(old, dict) and isinstance(old.get("market"), dict):
        p.j.desguace["market"] = copy.deepcopy(old["market"])
        p.j.desguace["market"]["player_ids"] = {}


def menu_options(p, l):
    if not enabled(p):
        return []
    from .menus import Opcion
    return [Opcion(text("Mercado de vehículos recuperables y usados", "Repairable and used vehicle market"),
                   lambda: menu(p, l), ayuda=text("Compraventa antes de la baja definitiva. Vehículos físicos en el patio, con dinero, propietarios y robos reales.",
                   "Trade before final destruction. Physical lot vehicles have money, owners and normal vehicle theft."))]


def menu(p, l):
    from .menus import Menu, Opcion
    _venue(p, l)
    _sync_physical(p)
    def act(fn):
        ok, message = fn()
        p.app.son("menu_ok" if ok else "error")
        p.decir(message, True)
        m.refrescar(False)
    def options():
        s = market_state(p)
        current = p.j.veh or p.tu_vehiculo(120)
        ops = []
        if current is not None:
            e = {"vehicle": _snapshot(p, current), "title": "clean"}
            amount = quote(p, e, False)
            ops.append(Opcion(text("Vender tu vehículo recuperable: ", "Sell your repairable vehicle: ") + current.nombre + ": " + str(amount) + " euros",
                              lambda: act(lambda: sell_vehicle(p, l, current)),
                              ayuda=vehicle_reason(p, current) or text("Transfiere el vehículo y sus mejoras; no es una venta para destrucción.", "Transfers the vehicle and its improvements; this is not a sale for destruction.")))
        for e in list(s["cars"]):
            if e["owner"] == "venue:" + l.id or e["owner"].startswith("npc:"):
                price = quote(p, e)
                if price:
                    owner = s["actors"][e["owner"][4:]]["name"] if e["owner"].startswith("npc:") else l.nombre
                    ops.append(Opcion(text("Comprar ", "Buy ") + e["vehicle"].get("nombre", e["vehicle"]["modelo"]) + ": " + str(price) + " euros. " + owner,
                                      lambda uid=e["uid"]: act(lambda: buy_vehicle(p, uid, l)),
                                      ayuda=text("Título limpio; el estado y las mejoras se conservan. El vendedor recibe el dinero una sola vez.", "Clean title; condition and improvements are preserved. The seller receives the money once.")))
        if l.tipo == "desguace":
            for e in list(s["cars"]):
                if e["owner"] != "venue:" + l.id or _entry_reason(p, e):
                    continue
                for dealer in p.lugares.values():
                    if dealer.tipo == "concesionario" and _accepts(p, dealer, e):
                        ops.append(Opcion(text("Enviar al concesionario ", "Transfer to dealership ") + dealer.nombre + ": " + e["vehicle"].get("nombre", e["vehicle"]["modelo"]),
                                          lambda uid=e["uid"], dest=dealer: act(lambda: buy_vehicle(p, uid, l, "venue:" + dest.id)),
                                          ayuda=text("El concesionario paga al patio y recibe el mismo vehículo. Solo antes de la destrucción definitiva.", "The dealership pays the yard and receives the same vehicle. Only before final destruction.")))
                        break
        if not ops:
            ops.append(Opcion(text("Todavía no hay vehículos recuperables en venta", "No repairable vehicles are currently for sale"),
                              ayuda=text("Los conductores locales compran y venden con su propio presupuesto mientras pasa el tiempo.", "Local drivers buy and sell using their own budgets as world time passes.")))
        for row in s["journal"][-5:]:
            ops.append(Opcion(row["kind"] + ": " + row["model"] + ", " + str(row["euros"]) + " euros. " + row["from"] + " > " + row["to"], ayuda=text("Operación reciente de un vehículo: tipo, modelo, importe, vendedor y comprador. Refleja el dinero transferido entre sus cuentas.", "Recent vehicle transaction: type, model, amount, seller and buyer. Records the money transferred between their accounts.")))
        return ops
    m = Menu(p.app, text("Vehículos usados. Tienes ", "Used vehicles. You have ") + str(p.j.dinero) + " euros", options,
             intro=text("Los vehículos destruidos para despiece nunca vuelven a venderse para circular. El patio conserva vehículos recuperables separados.", "Vehicles destroyed for dismantling never return to road resale. Repairable vehicles are held separately."))
    p.app.abrir(m)
