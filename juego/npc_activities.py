"""Optional offline NPC meals, lessons and training with real budgets and time.

Profiles live with the finite vehicle-market actor pool in the ordinary save.
Only unreserved, peaceful people can start activities. Fees are transferred to
the venue; courses, qualifications and gym visits finish after their game time.
"""
import math
import random

from .cheats import text
from . import gente
from .necesidades import HAMBRE_POR_MINUTO
from .vehicle_market import market_state, register_actor, money, MAX_ACTORS

SKILLS = ("conduccion", "punteria", "resistencia", "pesca")
MAX_XP = 60 * 10 ** 2
COMBAT_FACTS = ("provocado", "agresor", "ataco_primero", "recibio_ataque_jugador")


def _number(value, default=0.0, maximum=1e12):
    if isinstance(value, bool):
        return float(default)
    try:
        value = float(value)
        return max(0.0, min(maximum, value)) if math.isfinite(value) else float(default)
    except (TypeError, ValueError, OverflowError):
        return float(default)


def enabled(p):
    return p.cheat_on("cheat_vida_npc") and not p.online_activo()


def profile(actor, person=None):
    """Initialise only activity fields; preserve vehicle and business ownership."""
    actor["wallet"] = money(actor.get("wallet"))
    for key in ("hab", "titulos"):
        if not isinstance(actor.get(key), dict):
            actor[key] = {}
    for skill in SKILLS:
        actor["hab"][skill] = _number(actor["hab"].get(skill), maximum=MAX_XP)
    actor["hambre"] = _number(actor.get("hambre"), maximum=100)
    actor["ciudadania"] = _number(actor.get("ciudadania", 50), 50, 100)
    if "salud_max" not in actor:
        actor["salud_max"] = _number(getattr(person, "salud_max", getattr(person, "salud", 50)), 50, 1000000)
    actor["salud_max"] = max(10.0, _number(actor["salud_max"], 50, 1000000))
    actor.setdefault("base_health", actor["salud_max"])
    actor.setdefault("salud", _number(getattr(person, "salud", actor["salud_max"]), actor["salud_max"], actor["salud_max"]))
    actor.setdefault("base_aim", _number(getattr(person, "punteria", gente.PUNTERIA), gente.PUNTERIA, 1))
    if not isinstance(actor.get("activity_log"), list):
        actor["activity_log"] = []
    if person is not None:
        actor["activity_person"] = True
        actor.setdefault("person_type", person.tipo)
        actor["person_weapon"] = person.arma
        actor["person_hostile"] = person.hostil
        actor["person_band"] = getattr(person, "banda", None)
        _remember_combat(actor, person)
    return actor


def _remember_combat(actor, person):
    actor["person_combat"] = {key: bool(getattr(person, key, False)) for key in COMBAT_FACTS}
    if person.tipo == "banda":
        actor["person_patrol"] = {"block": list(person.bloque) if person.bloque is not None else None,
                                  "u": person.u, "direction": person.sentido, "speed": person.vel,
                                  "warned": bool(person.avisado)}


def _restore_gang_patrol(p, person, actor):
    """Rebuild the stock street gang's required patrol state, including old saves."""
    if person.tipo != "banda":
        return
    from . import mundo
    saved = actor.get("person_patrol")
    saved = saved if isinstance(saved, dict) else {}
    block = saved.get("block")
    if (isinstance(block, (list, tuple)) and len(block) == 2
            and all(isinstance(n, int) and not isinstance(n, bool) for n in block)
            and 0 <= block[0] <= max(0, getattr(p.mundo, "NX", 2) - 2)
            and 0 <= block[1] <= max(0, getattr(p.mundo, "NY", 2) - 2)):
        person.bloque = tuple(block)
        person.u = _number(saved.get("u")) % (4 * (mundo.B - 15))
    else:
        # Legacy resident records contain a position but no sidewalk route.
        # Choose the nearest side of that same stock block perimeter.
        person.bloque = p.mundo.bloque(person.x, person.y)
        side = mundo.B - 15
        x0, y0 = person.bloque[0] * mundo.B + 7.5, person.bloque[1] * mundo.B + 7.5
        dx, dy = max(0.0, min(side, person.x - x0)), max(0.0, min(side, person.y - y0))
        edges = ((abs(person.y - y0), dx), (abs(person.x - x0 - side), side + dy),
                 (abs(person.y - y0 - side), 3 * side - dx), (abs(person.x - x0), 4 * side - dy))
        person.u = min(edges)[1] % (4 * side)
    person.sentido = -1 if saved.get("direction") == -1 else 1
    person.vel = _number(saved.get("speed"), person.vel, 1000)
    person.avisado = bool(saved.get("warned", person.avisado))


def capture_combat(p):
    """Snapshot known residents without running their optional activity system."""
    for person in p.personas:
        actor = _actor(p, person)
        if actor is not None and actor.get("activity_person"):
            actor["person_type"] = person.tipo
            actor["person_weapon"] = person.arma
            actor["person_hostile"] = person.hostil
            actor["person_band"] = getattr(person, "banda", None)
            _remember_combat(actor, person)


def level(actor, skill):
    return min(10, int(math.sqrt(_number(actor.get("hab", {}).get(skill), maximum=MAX_XP) / 60.0)))


def _safe(p, person):
    from .targeting import npc_threat
    return bool(not person.muerto and person.tipo in ("civil", "banda", "policia")
                and not npc_threat(p, person) and not person.tag and not getattr(person, "rendido", False)
                and person.estado not in ("huye", "sigue")
                and (person.estado != "ataca" or person.tipo == "banda")
                and not getattr(person, "deportivo", False) and not getattr(person, "inofensivo", False)
                and not (person.tipo == "policia" and p.j.estrellas))


def _existing(p):
    return p.j.desguace.get("market", {}) if isinstance(p.j.desguace, dict) else {}


def _actor(p, person):
    return _existing(p).get("actors", {}).get(getattr(person, "_market_actor", None))


def _record(actor, p, kind, venue, price, result):
    actor["activity_log"].append({"day": p.dia, "kind": kind, "venue": venue,
                                  "price": int(price), "result": result})
    del actor["activity_log"][:-12]


def _cancel(p, actor):
    action = actor.pop("activity", None)
    if action:
        _record(actor, p, action.get("kind", ""), action.get("venue", ""), action.get("price", 0), "interrupted")
        actor["busy_until"] = 0.0
        actor.pop("activity_origin", None)


def person_died(p, person):
    """Mark an already-bound actor dead without creating actors or new funds."""
    actor = _actor(p, person)
    if actor is not None:
        profile(actor)
        actor["dead"] = True
        actor["salud"] = 0.0
        _cancel(p, actor)
        actor.pop("activity_paused", None)
        actor["busy_until"] = 0.0


def damage_factor(p, person):
    actor = _actor(p, person)
    if not enabled(p) or actor is None or actor.get("dead"):
        return 1.0
    return 1.0 - 0.02 * level(actor, "resistencia")


def _sync(person, actor):
    # The player's ordinary shooting bonus, without stacking it each frame.
    person.punteria = min(1.0, _number(actor.get("base_aim"), gente.PUNTERIA, 1) + 0.012 * level(actor, "punteria"))
    person.salud_max = actor["salud_max"]
    person.salud = min(actor["salud"], person.salud_max)


def _release(p, person, actor):
    origin = actor.get("activity_origin")
    if not origin or not _safe(p, person) or origin.get("map") != p.mundo.id:
        return
    person.x, person.y = origin["x"], origin["y"]
    person.estado = origin.get("state", "quieto")
    person.bloque = tuple(origin["block"]) if origin.get("block") is not None else None
    person.u, person.sentido = origin.get("u", 0.0), origin.get("direction", 1)
    if person.tipo == "banda" and person.bloque is None:
        _restore_gang_patrol(p, person, actor)


def option_changed(p):
    """Pause paid work and restore normal street AI/bonuses when disabled."""
    active = enabled(p)
    p._npc_activities_running = active
    now = p.dia * 1440.0 + p.reloj
    for actor in _existing(p).get("actors", {}).values():
        actor["activity_clock"] = now
        if active:
            _resume(p, actor, now)
        elif actor.get("activity"):
            actor["activity_paused"] = actor.pop("activity")
            actor["busy_until"] = 0.0
    if active:
        return
    for person in p.personas:
        actor = _actor(p, person)
        if actor is None or actor.get("dead"):
            continue
        _release(p, person, actor)
        person.punteria = actor.get("base_aim", gente.PUNTERIA)
        person.salud_max = actor.get("base_health", actor.get("salud_max", person.salud))
        person.salud = min(person.salud, person.salud_max)


def carry_over(p):
    """Rebase paid unfinished work onto a new game's clock without paying twice."""
    now = p.dia * 1440.0 + p.reloj
    for actor in _existing(p).get("actors", {}).values():
        actor["activity_clock"] = now
        for key in ("curso_dia", "estudio_dia", "gimnasio_dia"):
            actor.pop(key, None)
        action = actor.get("activity") or actor.get("activity_paused")
        if action:
            action["day"] = p.dia
            actor["busy_until"] = now + _number(action.get("remaining")) if actor.get("activity") else 0.0
            key = {"course": "curso_dia", "title": "estudio_dia", "gym": "gimnasio_dia"}.get(action.get("kind"))
            if key:
                actor[key] = p.dia


def _resume(p, actor, now):
    action = actor.get("activity_paused")
    if (not action or actor.get("dead") or actor.get("market_action")
            or _number(actor.get("busy_until")) > now):
        return False
    venue = p.lugares.get(action.get("venue"))
    person = next((q for q in p.personas if getattr(q, "_market_actor", None) == actor.get("id")), None)
    if venue is None or venue.id not in p.mundo.lugares or person is None or not _safe(p, person):
        return False
    actor["activity"] = actor.pop("activity_paused")
    actor["activity_clock"] = now
    actor["busy_until"] = now + _number(action.get("remaining"))
    actor["activity_origin"] = {"map": p.mundo.id, "x": float(person.x), "y": float(person.y),
                                "state": person.estado, "block": list(person.bloque) if person.bloque is not None else None,
                                "u": person.u, "direction": person.sentido}
    actor["map"], actor["x"], actor["y"] = p.mundo.id, float(venue.x), float(venue.y)
    return True


def _open(p, venue):
    # Do not borrow the player's owned-property or mission admission exemptions.
    from . import encuentros
    if encuentros.modo(p) != "todo":
        return True
    hours = encuentros.horario_local(p, venue)
    if hours is None:
        return True
    opens, closes, closed_days = hours
    day = encuentros.dia_semana(p)
    if (closes < opens or closes > 24) and p.reloj < (closes % 24) * 60:
        return (day - 1) % 7 not in closed_days
    return day not in closed_days and encuentros._en_franja(p.reloj, opens, closes)


def _local(p, venue, kinds):
    return bool(venue and venue.id in p.mundo.lugares and venue.tipo in kinds
                and p.lugar_abierto(venue) and _open(p, venue))


def _food_factor(p, actor, venue):
    from .honrado import AJ
    standing = actor["ciudadania"]
    pct = 0.0
    if p.hon_nivel():
        pct = (AJ("recargo_evitan") * p.hon_f() if standing < 10 else
               0.0 if standing < 40 else -AJ("rebaja_aprecian") if standing < 75 else -AJ("rebaja_ejemplar"))
    factor = round(1.0 + pct / 100.0, 3)
    if p.azar_activo():
        own = random.Random(f"{p.j.semilla}-{p.dia}-comida-{venue.id}").uniform(0.92, 1.1)
        factor = round(float(p.dia_azar["efectos"].get("comida", 1.0)) * own * factor, 3)
    return factor * (3.0 if venue.get("caro") and venue.tipo in ("comida", "pizzeria") else 1.0)


def food_choices(p, actor, venue):
    """The venue's actual menu and prices, using this NPC's own standing."""
    from .menus_juego import carta_de
    if not _local(p, venue, ("comida", "pizzeria", "gasolinera", "bar", "taberna")):
        return []
    menu = carta_de(p, venue)
    if not menu and venue.tipo not in ("comida", "pizzeria", "gasolinera"):
        return []
    factor = _food_factor(p, actor, venue)
    out = []
    for item in menu or p.datos.get("comidas", []):
        if not isinstance(item, dict) or item.get("tipo") == "bebida":
            continue
        hunger = _number(item.get("hambre", 0 if "sed" in item else 45), maximum=100)
        price = int(_number(item.get("precio")) * factor)
        if hunger > 0 and price <= actor["wallet"]:
            out.append({"id": str(item.get("id") or item.get("nombre", "")), "name": str(item.get("nombre", "")),
                        "price": price, "hunger": hunger, "health": _number(item.get("salud"), maximum=150)})
    return sorted(out, key=lambda item: (item["price"] / item["hunger"], item["price"]))


def title_reason(p, actor, title):
    ident = title.get("id")
    if not ident or actor["titulos"].get(ident, {}).get("ok"):
        return "completed"
    if title.get("requiere") and not actor["titulos"].get(title["requiere"], {}).get("ok"):
        return "prerequisite"
    if actor["ciudadania"] < _number(title.get("prestigio")):
        return "standing"
    if _number(actor.get("wanted")) > 0:
        return "wanted"
    if actor.get("estudio_dia") == p.dia:
        return "daily"
    return ""


def start_action(p, actor, kind, venue, ident=None):
    """Pay once for an eligible action; rewards wait for its full game time."""
    if (not enabled(p) or actor.get("dead") or actor.get("activity") or actor.get("activity_paused") or actor.get("market_action")
            or _number(actor.get("busy_until")) > p.dia * 1440.0 + p.reloj):
        return False
    person = next((q for q in p.personas if getattr(q, "_market_actor", None) == actor.get("id")), None)
    if person is None or not _safe(p, person):
        return False
    profile(actor)
    action = {"kind": kind, "venue": venue.id if venue else "", "day": p.dia}
    if kind == "food":
        choices = food_choices(p, actor, venue)
        food = next((c for c in choices if ident is None or c["id"] == ident), None)
        if actor["hambre"] < 15 or food is None:
            return False
        action.update(food=food, price=food["price"], remaining=15.0)
    elif kind == "course":
        skills = venue.get("cursos") or SKILLS if venue else ()
        if (not _local(p, venue, ("academia",)) or ident not in skills or ident not in SKILLS
                or actor.get("curso_dia") == p.dia or level(actor, ident) >= 10):
            return False
        action.update(skill=ident, price=int(_number(p.precio("curso", 250))), remaining=240.0)
    elif kind == "title":
        title = next((t for t in p.datos.get("titulos", []) if t.get("id") == ident), None)
        if not _local(p, venue, ("academia",)) or not title or title_reason(p, actor, title):
            return False
        action.update(title=ident, price=int(_number(title.get("precio"))),
                      remaining=max(1.0, int(_number(title.get("horas", 3), 3)) * 60.0))
    elif kind == "gym":
        if (not _local(p, venue, ("gimnasio",)) or actor.get("gimnasio_dia") == p.dia
                or actor["salud_max"] >= 150):
            return False
        action.update(price=int(_number(p.precio("gimnasio", 60))), remaining=120.0)
    else:
        return False
    if action["price"] > actor["wallet"]:
        return False
    actor["wallet"] -= action["price"]
    state = market_state(p)
    takings = state.setdefault("activity_takings", {})
    takings[venue.id] = int(takings.get(venue.id, 0)) + action["price"]
    actor["activity"] = action
    actor["activity_clock"] = p.dia * 1440.0 + p.reloj
    actor["activity_origin"] = {"map": p.mundo.id, "x": float(person.x), "y": float(person.y),
                                "state": person.estado, "block": list(person.bloque) if person.bloque is not None else None,
                                "u": person.u, "direction": person.sentido}
    actor["busy_until"] = p.dia * 1440.0 + p.reloj + action["remaining"]
    actor["map"], actor["x"], actor["y"] = p.mundo.id, float(venue.x), float(venue.y)
    if kind != "food":
        actor[{"course": "curso_dia", "title": "estudio_dia", "gym": "gimnasio_dia"}[kind]] = p.dia
    return True


def finish_action(p, actor):
    action = actor.get("activity")
    if not enabled(p) or not action or _number(action.get("remaining")) > 0 or actor.get("dead"):
        return False
    kind = action.get("kind")
    if kind == "food":
        food = action.get("food", {})
        actor["hambre"] = max(0.0, actor["hambre"] - _number(food.get("hunger"), maximum=100))
        actor["salud"] = min(actor["salud_max"], actor["salud"] + _number(food.get("health"), maximum=150))
    elif kind == "course" and action.get("skill") in SKILLS:
        skill = action["skill"]
        actor["hab"][skill] = min(MAX_XP, actor["hab"][skill] + 320)
        actor["ciudadania"] = min(100.0, actor["ciudadania"] + 1)
    elif kind == "title":
        if _number(actor.get("wanted")) > 0:
            return False
        title = next((t for t in p.datos.get("titulos", []) if t.get("id") == action.get("title")), None)
        if title and (not title.get("requiere") or actor["titulos"].get(title["requiere"], {}).get("ok")):
            result = actor["titulos"].setdefault(title["id"], {"s": 0, "ok": 0})
            result["s"] = min(max(1, int(_number(title.get("sesiones", 4), 4))), int(_number(result.get("s"))) + 1)
            if result["s"] >= max(1, int(_number(title.get("sesiones", 4), 4))):
                from .honrado import AJ
                result["ok"] = max(1, p.dia)
                actor["ciudadania"] = min(100.0, actor["ciudadania"] + AJ("titulo_prestigio"))
    elif kind == "gym":
        actor["salud_max"] = min(150.0, actor["salud_max"] + 5)
        actor["salud"] = actor["salud_max"]
    _record(actor, p, kind, action.get("venue", ""), action.get("price", 0), "completed")
    actor.pop("activity", None)
    actor["busy_until"] = 0.0
    actor["activity_wait"] = 15.0
    return True


def _plan(p, actor):
    venues = sorted(p.mundo.lugares.values(), key=lambda l: math.hypot(l.x - actor["x"], l.y - actor["y"]))
    if actor["hambre"] >= 60:
        for venue in venues:
            if start_action(p, actor, "food", venue):
                return
    for venue in venues:
        if venue.tipo != "academia":
            continue
        for title in p.datos.get("titulos", []):
            if start_action(p, actor, "title", venue, title.get("id")):
                return
        skills = sorted(SKILLS, key=lambda skill: level(actor, skill))
        for skill in skills:
            if start_action(p, actor, "course", venue, skill):
                return
    for venue in venues:
        if start_action(p, actor, "gym", venue):
            return


def _people(p, state):
    bound = {getattr(person, "_market_actor", None): person for person in p.personas}
    # The finite saved residents keep their identity and budget after loading;
    # dead residents are never recreated, and no unrelated street NPC is replaced.
    from .entidades import Persona
    for ident, actor in list(state["actors"].items()):
        if (ident not in bound and actor.get("activity_person") and not actor.get("dead")
                and actor.get("map") == p.mundo.id and len(bound) <= MAX_ACTORS):
            x, y = p.mundo.punto_libre(float(actor["x"]), float(actor["y"]))
            person = Persona(actor.get("person_type", "civil"), x, y, actor.get("name"))
            person._market_actor = ident
            person.estado = "quieto"
            person.arma = actor.get("person_weapon")
            person.hostil = bool(actor.get("person_hostile"))
            combat = actor.get("person_combat")
            if isinstance(combat, dict):
                for key in COMBAT_FACTS:
                    setattr(person, key, bool(combat.get(key, False)))
            if actor.get("person_band"):
                person.banda = actor["person_band"]
            _restore_gang_patrol(p, person, actor)
            person.salud = _number(actor.get("salud"), 50, 1000000)
            p.personas.append(person)
            bound[ident] = person
    for person in list(p.personas):
        if not _safe(p, person):
            continue
        actor = register_actor(p, person=person)
        if actor and not actor.get("dead"):
            profile(actor, person)
            bound[actor["id"]] = person
    return bound


def step(p, dt):
    """Consume world seconds only; at most one new action per resident per call."""
    if not enabled(p):
        if (getattr(p, "_npc_activities_running", False)
                or any(actor.get("activity") for actor in _existing(p).get("actors", {}).values())):
            option_changed(p)
        return
    if getattr(p, "_npc_activities_running", None) is False:
        option_changed(p)
    else:
        p._npc_activities_running = True
    if not math.isfinite(dt) or dt <= 0 or p.transicion:
        return
    state = market_state(p)
    people = _people(p, state)
    now = p.dia * 1440.0 + p.reloj
    for ident, person in people.items():
        actor = state["actors"].get(ident)
        if actor is None:
            continue
        if person.muerto:
            person_died(p, person)
            continue
        if actor.get("dead"):
            continue
        profile(actor, person)
        # Ordinary frames advance by dt/2 game minutes. Sleeping, courses and
        # other explicit time skips also advance the same paid NPC work once.
        minutes = max(dt / 2.0, now - _number(actor.get("activity_clock", now)))
        actor["activity_clock"] = now
        actor["salud"] = min(actor["salud_max"], person.salud)
        if not _safe(p, person):
            _cancel(p, actor)
            continue
        actor["hambre"] = min(100.0, actor["hambre"] + minutes * HAMBRE_POR_MINUTO)
        if actor["hambre"] >= 100:
            actor["salud"] = max(10.0, actor["salud"] - minutes * 0.05)
        resumed = _resume(p, actor, now) if actor.get("activity_paused") else False
        action = actor.get("activity")
        if action:
            action["remaining"] = max(0.0, _number(action.get("remaining")) - (0.0 if resumed else minutes))
            actor["busy_until"] = p.dia * 1440.0 + p.reloj + action["remaining"]
            if finish_action(p, actor):
                person.salud = actor["salud"]
                _release(p, person, actor)
                actor.pop("activity_origin", None)
        else:
            actor["map"], actor["x"], actor["y"] = p.mundo.id, float(person.x), float(person.y)
            actor["activity_wait"] = max(0.0, _number(actor.get("activity_wait")) - minutes)
            if (not actor.get("market_action") and not actor.get("activity_paused") and actor["activity_wait"] <= 0
                    and _number(actor.get("busy_until")) <= p.dia * 1440.0 + p.reloj):
                _plan(p, actor)
                if not actor.get("activity"):
                    actor["activity_wait"] = 30.0
        if actor.get("activity"):
            person.x, person.y = p.mundo.punto_libre(actor["x"], actor["y"])
            person.estado = "quieto"
            if person.tipo != "banda":
                person.bloque = None
        _sync(person, actor)


def summary(p, actor):
    action = actor.get("activity") or {}
    status = action.get("kind") or (text("en pausa: ", "paused: ") + actor["activity_paused"]["kind"] if actor.get("activity_paused") else
                                    text("fallecido", "deceased") if actor.get("dead") else text("libre", "idle"))
    return text("{name}: {money} euros; {status}; hambre {hunger}; vehículos {cars}, negocios {businesses}",
                "{name}: {money} euros; {status}; hunger {hunger}; vehicles {cars}, businesses {businesses}").format(
        name=actor.get("name", actor.get("id", "")), money=actor.get("wallet", 0), status=status,
        hunger=round(actor.get("hambre", 0)), cars=len(actor.get("vehicles", [])), businesses=len(actor.get("businesses", [])))


def menu(p):
    """Read-only spoken ledger: no actor is created just by opening the menu."""
    from .menus import Menu, Opcion
    def detail(actor):
        action = actor.get("activity") or actor.get("activity_paused") or {}
        rows = [Opcion(summary(p, actor), ayuda=text("Resumen del dinero, hambre, actividad actual y propiedades de este vecino. Intro vuelve a leer la fila.", "Summary of this resident's money, hunger, current activity and owned assets. Enter reads the row again."))]
        if action:
            venue = p.lugares.get(action.get("venue"))
            rows.append(Opcion(text("En {venue}; faltan {minutes} minutos de juego", "At {venue}; {minutes} game minutes remaining").format(
                venue=venue.nombre if venue else action.get("venue"), minutes=math.ceil(action.get("remaining", 0))), ayuda=text("Lugar de la actividad y minutos de juego que quedan para terminarla. Una actividad en pausa conserva el tiempo pendiente.", "Activity location and game minutes remaining. A paused activity keeps its remaining time.")))
        rows.append(Opcion(text("Habilidades: ", "Skills: ") + ", ".join(skill + " " + str(level(actor, skill)) + "/10" for skill in SKILLS), ayuda=text("Niveles actuales de las habilidades, hasta diez. El vecino progresa con sus estudios y entrenamientos.", "Current skill levels, up to ten. The resident progresses through study and training.")))
        rows.append(Opcion(text("Salud máxima: ", "Maximum health: ") + str(actor.get("salud_max", 50)), ayuda=text("La salud máxima actual de este vecino; el entrenamiento físico puede aumentarla.", "This resident's current maximum health; physical training can increase it.")))
        for ident, result in actor.get("titulos", {}).items():
            title = next((t for t in p.datos.get("titulos", []) if t.get("id") == ident), {})
            rows.append(Opcion(str(title.get("nombre", ident)) + ": " + str(result.get("s", 0)) + "/" + str(title.get("sesiones", 4))
                              + (text("; título obtenido", "; qualified") if result.get("ok") else ""), ayuda=text("Sesiones cursadas y necesarias para esta titulación, y si ya la ha obtenido.", "Completed and required sessions for this qualification, and whether it has been earned.")))
        for ident in actor.get("businesses", []):
            venue = p.lugares.get(ident)
            rows.append(Opcion(text("Negocio: ", "Business: ") + (venue.nombre if venue else ident), ayuda=text("Un negocio de este vecino. Sus ingresos, sueldos y mejoras se gestionan con su propio dinero.", "A business owned by this resident. Its income, wages and upgrades use the resident's own money.")))
        for uid in actor.get("vehicles", []):
            rows.append(Opcion(text("Vehículo propio: ", "Owned vehicle: ") + uid, ayuda=text("Un vehículo que pertenece a este vecino. Su compra y venta utilizan su presupuesto real.", "A vehicle belonging to this resident. Its purchase and sale use the resident's actual budget.")))
        for record in actor.get("activity_log", [])[-5:]:
            rows.append(Opcion(str(record["day"]) + ": " + record["kind"] + ", " + str(record["price"]) + " euros; " + record["result"], ayuda=text("Actividad reciente: día de juego, tipo, dinero gastado y resultado. Se muestran las cinco últimas.", "Recent activity: game day, type, money spent and result. The last five are shown.")))
        p.app.abrir(Menu(p.app, actor.get("name", "NPC"), rows))
    def options():
        actors = _existing(p).get("actors", {})
        return [Opcion(lambda actor=actor: summary(p, actor), lambda actor=actor: detail(actor), ayuda=text("Intro abre las actividades, habilidades, estudios, propiedades y pagos recientes de este vecino.", "Enter opens this resident's activities, skills, studies, assets and recent payments.")) for actor in actors.values()] or [
            Opcion(text("Aún no hay vecinos registrados", "No residents have been registered yet"), ayuda=text("Los vecinos que encuentres con su vida cotidiana activada aparecerán aquí cuando estén registrados.", "Residents you encounter while NPC daily life is enabled appear here once registered."))]
    p.app.abrir(Menu(p.app, text("Actividad y cuentas de los vecinos", "Residents' activities and accounts"), options,
                    intro=text("Comen, estudian y entrenan con su propio dinero y tiempo. El historial conserva sus resultados.",
                               "Residents eat, study and train using their own money and time. Their ledger records the results.")))
