"""Local building services while retaining the actual occupied vehicle.

The game's interiors are paused menus and room screens. No substitute vehicle,
landing, parking transition or restoration callback is involved.
"""
import math

OPTION = "cheat_edificios_vehiculo"
BUILDINGS = frozenset((
    "casa", "armeria", "tienda", "farmacia", "comida", "pizzeria", "hospital",
    "comisaria", "taller", "desguace", "casino", "bar", "negocio", "periodico",
    "nautica", "concesionario", "banco", "loteria", "empenos", "pescaderia",
    "gimnasio", "ropa", "cine", "hotel", "taberna", "aeropuerto", "helipuerto",
    "protectora", "club", "proveedor", "empleo", "academia", "ong",
))


def enabled(p):
    return (p.cheat_on(OPTION) and not p.online_activo()
            and getattr(p.app, "enlace", None) is None)


def allowed(p, place):
    v = p.j.veh
    return (enabled(p) and v is not None and not v.muerto
            and not getattr(v, "_cheat_converted", False)
            and place.tipo in BUILDINGS)


def entered(p, place):
    if allowed(p, place):
        p.j.veh._building_access_used = True


def save_occupied(p, data):
    """Keep a saved aircraft airborne after saving from a building menu.

The existing save eligibility remains authoritative (for example mission-tagged
vehicles are not added to a save). Only an already serialised occupied vehicle
can receive this additional movement state.
"""
    v = p.j.veh
    if not (not p.en_servidor and not p.online_activo()
            and getattr(p.app, "enlace", None) is None
            and v is not None and data.get("veh")
            and getattr(v, "_building_access_used", False)):
        return
    state = {"vel": v.vel}
    if v.modelo.get("vuela"):
        p.vuelo_prep(v)
        state.update(fase=v.fase, alt=v.alt, queroseno=v.queroseno)
    data["veh"]["building_motion"] = state


def restore_occupied(p, v, data):
    state = data.get("building_motion")
    if (not isinstance(state, dict) or p.en_servidor or p.online_activo()
            or getattr(p.app, "enlace", None) is not None):
        return
    # A saved movement state is not an entry permission. Keep it when a local
    # player later disables the option, so loading never silently lands them.
    from .vuelo import FASES
    def number(key, low, high):
        value = state.get(key)
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            return None
        try:
            return float(value) if math.isfinite(value) and low <= value <= high else None
        except OverflowError:
            return None
    speed = number("vel", -10000, 10000)
    if v.modelo.get("vuela"):
        altitude, fuel = number("alt", 0, 100000), number("queroseno", 0, 100)
        if not isinstance(state.get("fase"), str) or state["fase"] not in FASES or altitude is None or fuel is None:
            return
        v.fase, v.alt, v.queroseno = state["fase"], altitude, fuel
    if speed is not None:
        v.vel = speed
    v._building_access_used = True
