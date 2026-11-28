"""Optional durable local gang wars and territory loss tied to a fatal attacker."""
import copy
import math

from .cheats import text
from .entidades import Persona

WAR_OPTION = "cheat_guerras_persistentes"
TERRITORY_OPTION = "cheat_territorios_protegidos"
MAX_MEMBERS = 256
_WAR_FIELDS = ("tipo", "barrio", "nombre", "banda", "oleada", "total", "t", "fuera", "quedan", "limpia",
               "avisado", "rec", "base", "bandas", "mapa")
_PERSON_FIELDS = ("tipo", "nombre", "x", "y", "salud", "arma", "hostil", "estado", "banda", "activo", "tag",
                  "rendido", "inofensivo", "deportivo", "provocado", "ataco_primero", "agresor", "recibio_ataque_jugador", "ha_resistido",
                  "avisado", "deja_pasar", "t_disparo", "t_estado", "tono", "punteria", "frases", "clase", "ha_gritado",
                  "atracado", "_robbery_taken", "_robbery_wallet", "_robbery_inventory", "_robbery_ammo", "_market_actor")


def _local(p):
    return not getattr(p, "en_servidor", False) and not (hasattr(p, "online_activo") and p.online_activo())


def persistent(p):
    return bool(getattr(p, "cheat_on", lambda key: False)(WAR_OPTION)) and _local(p)


def protected(p):
    return bool(getattr(p, "cheat_on", lambda key: False)(TERRITORY_OPTION)) and _local(p)


def protect_loss(p, bid):
    # Keeping a fight alive and protecting already owned land are independent.
    return protected(p)


def gang_name(p, actor):
    """Factual affiliation only; no hostility changes or nearby-person guessing."""
    if actor is None:
        return ""
    if isinstance(actor, dict):
        name = actor.get("gang") if actor.get("kind") == "gang" else None
        return str(name)[:200] if isinstance(name, str) and name.strip() else ""
    if isinstance(actor, Persona):
        if actor.tipo in ("policia", "aliado", "perro", "civil"):
            return ""
        name = getattr(actor, "banda", None)
        if isinstance(name, str) and name.strip():
            return name[:200]
        if actor.tipo == "banda":
            from . import gente
            return gente.banda_en(actor.nombre) or text("Banda no identificada", "Unidentified gang")
        return ""
    # A hostile vehicle label is not proof that its driver belongs to a gang.
    # Use actual crew objects while the attack happens, or a captured cause.
    if getattr(actor, "muerto", False) or not getattr(actor, "ocupado", False) or actor is p.j.veh:
        return ""
    for crew in [getattr(actor, "conductor", None)] + list(getattr(actor, "pasajeros", ()) or ()):
        if isinstance(crew, Persona) and not crew.muerto and not getattr(crew, "rendido", False):
            name = gang_name(p, crew)
            if name:
                return name
    explicit = getattr(actor, "banda", None)
    if getattr(actor, "ia", None) == "enemigos" and isinstance(explicit, str) and explicit.strip():
        return explicit[:200]
    return ""


def gang_member(p, actor):
    return bool(gang_name(p, actor))


def causa(p, actor):
    """Capture affiliation at the actual attack for a later burn/explosion hit."""
    name = gang_name(p, actor)
    return {"kind": "gang", "gang": name} if name else {"kind": "other"}


def _number(value, default=0.0, maximum=1e12):
    try:
        number = float(value)
        return max(0.0, min(maximum, number)) if math.isfinite(number) else default
    except (TypeError, ValueError, OverflowError):
        return default


def fighting(p, person):
    if person.muerto or not getattr(person, "hostil", False) or getattr(person, "rendido", False):
        return False
    from .targeting import npc_threat
    return npc_threat(p, person)


def started(p):
    g = getattr(p, "guerra", None)
    if g:
        g.setdefault("mapa", p.mundo.id)
        g.setdefault("_mapa_actual", p.mundo.id)
        g.setdefault("_seguimiento", 0.0)


def _join(p, person, relocate=False):
    # A regrouped passenger is now on foot. Leaving the same actor aboard would
    # append it again when the old transport eventually disembarks its crew.
    transports = list(p.vehiculos) + list(getattr(p, "guerra", {}).get("veh", ()))
    for vehicle in transports:
        crew = getattr(vehicle, "pasajeros", ())
        if person in crew:
            vehicle.pasajeros = [member for member in crew if member is not person]
            if not vehicle.pasajeros and not vehicle.muerto and vehicle.ia == "enemigos" and vehicle is not p.j.veh:
                p.bajar_enemigos(vehicle)
    x, y = p.pos()
    if relocate or person.dist(x, y) > 110:
        person.x, person.y = p.mundo.punto_libre(x + 24, y + 12)
        person.t_disparo = max(0.6, _number(getattr(person, "t_disparo", 0)))
    person.tag, person.activo = "guerra", True
    if person.estado == "huye":
        person.estado = "ataca"
    if person not in p.personas:
        p.personas.append(person)


def step(p, dt=0.0):
    """Surviving war actors regroup; no killed actor or vehicle is resurrected."""
    if not persistent(p) or getattr(p, "transicion", False):
        return
    g = getattr(p, "guerra", None)
    if not g:
        return
    started(p)
    changed_map = g.get("_mapa_actual") != p.mundo.id
    g["_seguimiento"] = _number(g.get("_seguimiento")) + _number(dt)
    regroup = changed_map or g["_seguimiento"] >= 2.0
    for person in g.get("vivos", ()):
        if fighting(p, person):
            detached = person not in p.personas and not any(person in getattr(v, "pasajeros", ()) for v in p.vehiculos if not v.muerto)
            if changed_map or detached or (regroup and person.dist(*p.pos()) > 110):
                _join(p, person, True)
    if changed_map:
        # The map cleanup retired old transport, not the living gang members.
        g["veh"] = []
    if regroup:
        g["_seguimiento"] = 0.0
    g["_mapa_actual"] = p.mundo.id
    g["fuera"], g["avisado"] = 0.0, False


def dump(p):
    if not persistent(p) or not getattr(p, "guerra", None):
        return None
    started(p)
    g = p.guerra
    members = []
    for person in g.get("vivos", ()):
        if person.muerto:
            continue
        record = {key: copy.deepcopy(getattr(person, key)) for key in _PERSON_FIELDS if hasattr(person, key)}
        members.append(record)
    return {"version": 1, "war": {key: copy.deepcopy(g[key]) for key in _WAR_FIELDS if key in g},
            "members": members, "current_map": p.mundo.id}


def restore(p, payload):
    if not persistent(p) or not isinstance(payload, dict) or payload.get("version") != 1:
        return False
    data = payload.get("war")
    if not isinstance(data, dict) or data.get("tipo") not in ("conquista", "defensa", "pelea"):
        return False
    origin = p.mapas.get(data.get("mapa"))
    if origin is None or not any(b["id"] == data.get("barrio") for b in origin.barrios):
        return False
    g = {key: copy.deepcopy(data[key]) for key in _WAR_FIELDS if key in data}
    for key in ("barrio", "nombre", "banda", "mapa"):
        if not isinstance(g.get(key), str):
            return False
    g["total"] = max(1, min(1000, int(_number(g.get("total"), 1, 1000))))
    g["oleada"] = min(g["total"], int(_number(g.get("oleada"), 0, 1000)))
    g["t"], g["base"] = _number(g.get("t")), int(_number(g.get("base"), 0, MAX_MEMBERS))
    g["bandas"] = [str(name)[:200] for name in g.get("bandas", ()) if isinstance(name, str) and name][:20] or [g["banda"]]
    g.update(vivos=[], veh=[], fuera=0.0, avisado=False, quedan=None,
             limpia=bool(g.get("limpia", True)), rec=bool(g.get("rec", False)),
             _mapa_actual=payload.get("current_map"), _seguimiento=0.0)
    records = payload.get("members", ())
    if not isinstance(records, list) or len(records) > MAX_MEMBERS:
        return False
    for record in records:
        if not isinstance(record, dict) or _number(record.get("salud")) <= 0:
            continue
        kind = record.get("tipo") if record.get("tipo") in ("enemigo", "banda") else "enemigo"
        person = Persona(kind, p.j.x, p.j.y, str(record.get("nombre", g["banda"]))[:300])
        for key in _PERSON_FIELDS:
            if key in record and key not in ("tipo", "nombre"):
                value = record[key]
                if isinstance(value, (str, int, float, bool)) or value is None:
                    setattr(person, key, copy.deepcopy(value))
                elif key in ("frases", "_robbery_inventory", "_robbery_ammo") and isinstance(value, (list, dict)):
                    setattr(person, key, copy.deepcopy(value))
        person.salud = _number(person.salud, 1)
        person.x, person.y = _number(person.x), _number(person.y)
        person.banda = str(getattr(person, "banda", None) or g["banda"])[:200]
        person.tag = "guerra"
        g["vivos"].append(person)
    p.guerra = g
    step(p, 0.0)
    return True


def _territory_at_stake(p):
    g = getattr(p, "guerra", None)
    assault = p.j.reconquista.get("asalto")
    threat = p.j.amenaza
    fight_only = bool(g and g.get("tipo") == "pelea")
    choices = [g.get("barrio") if g and not fight_only else None, assault.get("barrio") if assault else None,
               threat.get("territorio") if threat else None, p.mundo.barrio(*p.pos()).get("id") if not fight_only else None]
    return next((bid for bid in choices if bid in p.j.territorios), None)


def player_died(p, attacker=None):
    """Only this fatal event matters; earlier nonfatal gang hits are irrelevant."""
    name = gang_name(p, attacker)
    if not name or not _local(p):
        return False
    g = getattr(p, "guerra", None)
    bid = _territory_at_stake(p) if protected(p) else (g.get("barrio") if persistent(p) and g and g.get("tipo") != "pelea" and g.get("barrio") in p.j.territorios else None)
    if bid:
        assault = p.j.reconquista.get("asalto")
        if assault and assault.get("barrio") == bid:
            p._rec_perdido(text("La banda te ha abatido. ", "The gang has killed you. "), forzar=True, banda=name)
        else:
            p.j.territorios.remove(bid)
            p.j.barrios_banda[bid] = name
            if p.j.amenaza and p.j.amenaza.get("territorio") == bid:
                p.j.amenaza = None
            p.j.stats["barrios_perdidos"] = p.j.stats.get("barrios_perdidos", 0) + 1
            p.cambiar_reputacion(-4)
            p.son("barrio_perdido", cat="interfaz")
            p.decir(text("{gang} te ha abatido y toma {territory}.", "{gang} killed you and takes {territory}.").format(gang=name, territory=bid))
    if persistent(p) and getattr(p, "guerra", None):
        p.guerra_retirada(text("La banda te ha abatido.", "The gang has killed you."), forzar=True)
    return True


def ngplus(p, previous):
    if not (persistent(p) or protected(p)) or not isinstance(previous, dict):
        return
    old = previous.get("jugador", {})
    p.j.territorios = list(dict.fromkeys(str(bid) for bid in old.get("territorios", ())))
    if isinstance(old.get("barrios_banda"), dict):
        p.j.barrios_banda = copy.deepcopy(old["barrios_banda"])
    if isinstance(old.get("amenaza"), dict):
        p.j.amenaza = copy.deepcopy(old["amenaza"])
        if isinstance(p.j.amenaza.get("dia"), (int, float)):
            p.j.amenaza["dia"] += p.dia - int(_number(previous.get("dia"), p.dia))
    if isinstance(old.get("reconquista"), dict):
        p.j.reconquista = copy.deepcopy(old["reconquista"])
        delta = p.dia - int(_number(previous.get("dia"), p.dia))
        rec = p.j.reconquista
        for key in ("calma", "descanso", "forastera_dia"):
            if isinstance(rec.get(key), (int, float)):
                rec[key] += delta
        if isinstance(rec.get("asalto"), dict) and isinstance(rec["asalto"].get("dia"), (int, float)):
            rec["asalto"]["dia"] += delta
        for band in rec.get("bandas", {}).values():
            if isinstance(band, dict):
                for key in ("fuera", "tregua", "golpe"):
                    if isinstance(band.get(key), (int, float)) and band[key] > 0:
                        band[key] += delta
        for territory in rec.get("barrios", {}).values():
            if isinstance(territory, dict):
                for key in ("pisado", "visita", "inversion"):
                    if isinstance(territory.get(key), (int, float)) and territory[key] > 0:
                        territory[key] += delta
    if persistent(p):
        restore(p, previous.get("gang_war"))
