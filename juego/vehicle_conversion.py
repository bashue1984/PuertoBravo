"""Optional direct conversion of the occupied vehicle at fixed reference values."""
import math

from .cheats import text
from .vehicle_market import money
from .vehicle_values import FALLBACK_EUROS, REFERENCE_EUROS

OPTION = "cheat_convertir_vehiculo"


def enabled(p):
    return (p.cheat_on(OPTION) and not p.online_activo()
            and getattr(p.app, "enlace", None) is None)


def _positive(value):
    if isinstance(value, bool):
        return 0
    if isinstance(value, int):
        return max(0, value)
    try:
        number = float(value)
        return max(0, int(number)) if math.isfinite(number) else 0
    except (TypeError, ValueError, OverflowError):
        return 0


def quote(p, v):
    """Whole-vehicle reference euros; damage and existing game prices do not apply."""
    model = getattr(v, "_cheat_ground_model", None) or v.modelo
    ident = getattr(v, "_conversion_model_id", None) or model.get("id")
    if getattr(v, "ia", None) == "heli_policia":
        ident = "helicoptero_policia"
    if ident in REFERENCE_EUROS:
        return REFERENCE_EUROS[ident]
    # Mods can explicitly state reference euros; normal precio/valor remain
    # the creator's separate game economy and never imply a real-world price.
    custom = _positive(model.get("valor_real_euros"))
    if custom:
        return custom
    kind = "air" if model.get("vuela") else "water" if model.get("barco") else "land"
    return FALLBACK_EUROS[kind]


def _market_ids(p, v):
    state = p.j.desguace.get("market") if isinstance(p.j.desguace, dict) else None
    ids = {getattr(v, "_market_uid", None)}
    if isinstance(state, dict) and isinstance(state.get("player_ids"), dict):
        ids.add(state["player_ids"].get(str(getattr(v, "mio_n", 0))))
    return {uid for uid in ids if isinstance(uid, str) and uid}


def _retire_market(p, ids, model_id):
    """Remove only the converted identities, even while the market switch is off."""
    state = p.j.desguace.get("market") if isinstance(p.j.desguace, dict) else None
    if not isinstance(state, dict) or not ids:
        return
    cars = state.get("cars")
    if isinstance(cars, list):
        cars[:] = [entry for entry in cars if not isinstance(entry, dict) or entry.get("uid") not in ids]
    player_ids = state.get("player_ids")
    if isinstance(player_ids, dict):
        for key, uid in list(player_ids.items()):
            if uid in ids:
                del player_ids[key]
    actors = state.get("actors")
    for actor in actors.values() if isinstance(actors, dict) else ():
        if not isinstance(actor, dict):
            continue
        if isinstance(actor.get("vehicles"), list):
            actor["vehicles"][:] = [uid for uid in actor["vehicles"] if uid not in ids]
        action = actor.get("market_action")
        if isinstance(action, dict) and action.get("uid") in ids:
            actor.pop("market_action", None)
    retired = state.get("retired")
    if isinstance(retired, list):
        recorded = {entry.get("uid") for entry in retired if isinstance(entry, dict)}
        retired.extend({"uid": uid, "model": model_id, "title": "converted", "day": p.dia}
                       for uid in sorted(ids) if uid not in recorded)
        del retired[:-32]


def _pay(p, amount, name):
    p.j.dinero = money(p.j.dinero) + amount
    p.j.stats["dinero_ganado"] = money(p.j.stats.get("dinero_ganado")) + amount
    p.j.stats["vehiculos_convertidos"] = money(p.j.stats.get("vehiculos_convertidos")) + 1
    from .world_news import record
    record(p, "vehicle_conversion",
           "Vehículo convertido en dinero: " + name + ". " + str(amount) + " euros.",
           "Vehicle converted into money: " + name + ". " + str(amount) + " euros.",
           key="conversion:" + str(p.j.stats["vehiculos_convertidos"]))
    p.business_finance_step()
    return text("Vehículo convertido: ", "Vehicle converted: ") + name + ". " + str(amount) + " euros."


def convert_occupied(p):
    """Pay once, after real safe removal; no resale stock, insurance or explosion."""
    if not enabled(p):
        return False, text("Activa el truco de convertir vehículos en una partida local.",
                           "Enable vehicle conversion in a local game.")
    v = p.j.veh
    if (v is None or v not in p.vehiculos or v.muerto or getattr(v, "_cheat_converted", False)
            or getattr(v, "_cheat_converting", False)):
        return False, text("No estás dentro de un vehículo disponible.", "You are not inside an available vehicle.")
    amount, name = quote(p, v), v.nombre
    ids, model_id = _market_ids(p, v), v.modelo.get("id")
    v._cheat_converting = True
    try:
        if not p.cheat_convert_vehicle_cleanup(v) or p.j.veh is v or v in p.vehiculos:
            return False, text("No se ha podido retirar el vehículo con seguridad. No se ha pagado nada.",
                               "The vehicle could not be safely removed. No money was paid.")
        v._cheat_converted = True
        _retire_market(p, ids, model_id)
        return True, _pay(p, amount, name)
    finally:
        v._cheat_converting = False


def convert_trip(p, trip, model_id, cleanup):
    """Convert the currently occupied public transport, represented by its trip."""
    if (not enabled(p) or p.app.partida is not p or not p.app.pila or p.app.pila[-1] is not trip
            or getattr(trip, "app", None) is not p.app or getattr(trip, "_cheat_converted", False)
            or getattr(trip, "_cheat_converting", False) or model_id not in REFERENCE_EUROS):
        return False, text("No hay un viaje local disponible para convertir.", "No current local journey can be converted.")
    trip._cheat_converting = True
    try:
        if not cleanup() or trip in p.app.pila:
            return False, text("No se ha podido terminar el viaje con seguridad. No se ha pagado nada.",
                               "The journey could not be safely ended. No money was paid.")
        trip._cheat_converted = True
        name = (p.modelos.get(model_id) or {}).get("nombre")
        if not name:
            name = {"tren": text("Tren", "Train"), "tranvia": text("Tranvía", "Tram"),
                    "avion_pasajeros": text("Avión de pasajeros", "Passenger aircraft")}.get(model_id, model_id)
        return True, _pay(p, REFERENCE_EUROS[model_id], name)
    finally:
        trip._cheat_converting = False
