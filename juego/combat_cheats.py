"""Local gym rules and permanent Spirit accounting shared by real damage paths."""
import math


SPIRIT_STAT = "cheat_spirit"


def _level(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return 0.0
    try:
        value = float(value)
    except (OverflowError, ValueError):
        return 0.0
    return max(0.0, min(100.0, value)) if math.isfinite(value) else 0.0


def spirit(p):
    """Read the independent saved meter; old saves start at zero, never Mood."""
    stats = getattr(p.j, "stats", None)
    return _level(stats.get(SPIRIT_STAT, 0.0)) if isinstance(stats, dict) else 0.0


def set_spirit(p, value):
    """Store a finite capped level, retaining fractional health-point gains."""
    if not isinstance(getattr(p.j, "stats", None), dict):
        p.j.stats = {}
    value = _level(value)
    p.j.stats[SPIRIT_STAT] = value
    return value


def fists_required(p):
    task = getattr(p, "mision", None)
    return bool(task and task.get("def", {}).get("solo_punos")
                and not p.cheat_on("cheat_armas_gimnasio"))


def eligible(p, target):
    from .entidades import Persona, Vehiculo
    from .targeting import npc_threat, vehicle_threat
    if getattr(target, "muerto", False):
        return False
    if isinstance(target, Vehiculo):
        return target in p.vehiculos and vehicle_threat(p, target)
    if not isinstance(target, Persona) or target not in p.personas:
        return False
    if target.tipo in ("aliado", "perro", "jugador") or getattr(target, "inofensivo", False):
        return False
    task = getattr(p, "mision", None)
    if (task and task.get("def", {}).get("solo_punos")
            and target in task.get("enemigos", ())):
        return not getattr(target, "rendido", False)
    if target.tipo == "civil" and (not p.fue_agresor(target) or getattr(target, "provocado", False)):
        return False
    return npc_threat(p, target)


def prepare(p, target, damage, responsable=True):
    """Capture eligibility and meter BEFORE attack/provocation changes the target."""
    gain = p.cheat_on("cheat_vampiro_espiritu")
    lethal = p.cheat_on("cheat_espiritu_letal")
    before = getattr(target, "salud", 0.0)
    if (not responsable or not (gain or lethal) or not isinstance(damage, (int, float))
            or not math.isfinite(damage) or damage <= 0
            or not isinstance(before, (int, float)) or not math.isfinite(before) or before <= 0
            or not eligible(p, target)):
        return (0.0, False, False)
    return (float(before), gain, lethal and spirit(p) >= 100)


def finish(p, target, hit):
    """Only health actually removed earns Spirit; Mood and health are untouched."""
    before, gain, _ = hit
    after = getattr(target, "salud", before)
    if gain and isinstance(after, (int, float)) and math.isfinite(after):
        lost = max(0.0, min(before, before - max(0.0, after)))
        if lost:
            set_spirit(p, spirit(p) + lost)
