"""Optional acquired fire tools shared by on-foot and mounted controls."""
import math

OPTION = "cheat_armas_incendio"
MARKER = "_cheat_fire_tool"


def _text(es, en):
    from .cheats import text
    return text(es, en)


def definitions():
    common = dict(tipo="fuego", precision=1.0, automatica=True, alcance=12,
                  cadencia=0.2, ruido=0, sin_silenciador=True, sin_ampliacion=True,
                  donde="armeria")
    return [dict(common, id="lanzallamas", nombre=_text("Lanzallamas", "Flamethrower"),
                 desc=_text("Un chorro de fuego a corto alcance. El fuego permanece unos segundos; con propagación activada puede extenderse por todo el mapa hasta apagarlo.",
                            "A short-range flame stream. Flames last several seconds; with spreading fires enabled they can spread across the map until extinguished."),
                 dano=18, cargador=100, balas=100, precio=3000, precio_balas=300,
                 sonido="fuego", unidad=_text("carga de combustible|cargas de combustible", "fuel charge|fuel charges"),
                 **{MARKER: "flame"}),
            dict(common, id="extintor", nombre=_text("Extintor", "Fire extinguisher"),
                 desc=_text("Apaga llamas y vehículos ardiendo sin herir a nadie. Apunta con Q o rocía hacia delante; mantener el disparo continúa la descarga.",
                            "Suppresses flames and burning vehicles without hurting anyone. Aim with Q or spray ahead; hold fire for a continuous discharge."),
                 dano=0, cargador=200, balas=200, precio=150, precio_balas=50,
                 sonido="recarga", unidad=_text("carga de agente extintor|cargas de agente extintor", "suppressant charge|suppressant charges"),
                 **{MARKER: "extinguisher"})]


def ensure_definitions(p):
    """Keep save IDs available without mutating shared assets or mod definitions."""
    # App keeps the pending server connection throughout Partida construction.
    # A server character must use the server's asset registry before save loading.
    # Friends keep their local inventory; effect and sharing guards still apply.
    if getattr(p.app, "enlace", None) is not None or getattr(p, "en_servidor", False):
        return False
    p.datos = dict(p.datos)
    p.datos["armas"] = list(p.datos["armas"])
    existing = {a["id"] for a in p.datos["armas"]}
    p.datos["armas"].extend(a for a in definitions() if a["id"] not in existing)
    return True


def is_tool(a):
    return a.get(MARKER) in ("flame", "extinguisher")


def is_local_weapon(a):
    return is_tool(a) or a.get("_cheat_player_mine") is True


def available(p, a):
    if a.get("_cheat_player_mine") is True:
        return p.cheat_on("cheat_minas")
    return not is_tool(a) or p.cheat_on(OPTION)


def refill_message(a, reserve):
    if a.get("_cheat_player_mine") is True:
        from .mines import refill_message as mine_refill_message
        return mine_refill_message(a, reserve)
    if a.get(MARKER) == "flame":
        return _text("Combustible comprado. Reserva: {n} cargas.",
                     "Fuel purchased. Reserve: {n} charges.").format(n=reserve)
    if a.get(MARKER) == "extinguisher":
        return _text("Agente extintor comprado. Reserva: {n} cargas.",
                     "Suppressant purchased. Reserve: {n} charges.").format(n=reserve)
    return None


def short_info(a):
    if a.get(MARKER) == "extinguisher":
        return _text("sin daño; alcance 12 metros; apaga fuegos", "no damage; range 12 metres; suppresses fires")
    if a.get(MARKER) == "flame":
        return _text("fuego de 18 puntos por segundo; alcance 12 metros", "fire damage 18 per second; range 12 metres")
    return None


def full_info(a):
    short = short_info(a)
    if short is None:
        return None
    damage = (_text("Daño: 18 puntos por segundo de fuego; alcance 12 metros.",
                    "Damage: 18 points of fire per second; range 12 metres.")
              if a.get(MARKER) == "flame" else
              _text("Daño: ninguno; alcance 12 metros; apaga fuegos.",
                    "Damage: none; range 12 metres; suppresses fires."))
    return damage + _text(
        " Cadencia continua: una carga cada 0,2 segundos. A pie mantén Espacio; en un vehículo, Control con armas montadas activadas. R recarga a pie; al vaciarse se recarga automáticamente de la reserva. I elige el equipo. Sin silenciador ni cargador ampliado.",
        " Continuous cadence: one charge every 0.2 seconds. On foot hold Space; in a vehicle hold Control with mounted weapons enabled. R reloads on foot; an empty tank reloads automatically from reserve. I selects the tool. No silencer or expanded magazine.")


def _blocked(p, message):
    from .extinguisher_audio import stop
    stop(p, "tool")
    p.j.t_ataque = 0.5
    previous = getattr(p, "_fire_tool_notice", None)
    if previous is None or previous[0] != message or p.t - previous[1] >= 2:
        p.decir(message, True)
        p._fire_tool_notice = (message, p.t)
    return True


def altitude(p, entity):
    if entity is None:
        return 0.0
    if entity is p.j.veh:
        value = p.vuelo_alt()
        return max(0.0, float(value)) if math.isfinite(value) else 0.0
    npc_airborne = getattr(entity, "volando", False)
    airborne_phase = getattr(entity, "fase", "tierra") in ("despegue", "vuelo", "aterrizando", "sin_motor")
    if not npc_airborne and not airborne_phase:
        return 0.0
    fallback = 0.0
    if npc_airborne:
        from .calle import aj
        default = aj("helicoptero_altura") if getattr(entity, "ia", None) == "heli_policia" else 35.0
        fallback = getattr(getattr(entity, "canal", None), "alto", default)
    value = getattr(entity, "alt", fallback)
    return max(0.0, float(value)) if not isinstance(value, bool) and isinstance(value, (int, float)) and math.isfinite(value) else 0.0


def attack(p, a):
    """True means handled, including a blocked tool; never fall through to bullets."""
    if not is_tool(a):
        return False
    if not p.cheat_on(OPTION):
        return _blocked(p, _text("Este equipo requiere el truco de lanzallamas y extintor en una partida local.",
                                 "This tool requires the flamethrower and extinguisher option in a local game."))
    if p.j.veh is not None and not p.cheat_on("cheat_armas_vehiculo"):
        return _blocked(p, _text("Activa las armas montadas para usar este equipo desde un vehículo.",
                                 "Enable mounted weapons to use this tool from a vehicle."))
    if a["id"] not in p.j.armas:
        return _blocked(p, _text("Primero compra este equipo en la armería.", "Buy this tool at the gun shop first."))
    if p.mision and p.mision.get("def", {}).get("solo_punos") and not p.cheat_on("cheat_armas_gimnasio"):
        return _blocked(p, _text("En este combate solo valen los puños.", "Only fists are allowed in this contest."))
    ammo = p.j.armas[a["id"]]
    infinite = p.cheat_infinite_ammo(a["id"])
    if ammo["cargador"] <= 0 and not infinite:
        from .extinguisher_audio import stop
        stop(p, "tool")
        p.j.t_ataque = 0.3
        if ammo["reserva"] > 0:
            p.recargar()
        else:
            p.son("sin_balas")
            _blocked(p, _text("Sin cargas.", "No charges remaining."))
        return True
    if not infinite:
        ammo["cargador"] -= 1
    p.j.t_ataque = a["cadencia"]
    if a[MARKER] == "extinguisher":
        from .extinguisher_audio import pulse
        pulse(p)
    x, y = p.pos()
    target = p.objetivo
    reach = float(a["alcance"])
    source_alt = altitude(p, p.j.veh)
    if target is not None and (target.muerto or target.dist(x, y) > reach
                               or target is p.j.veh
                               or math.hypot(target.dist(x, y), altitude(p, target) - source_alt) > reach):
        target = None
    from . import world_fire
    if a[MARKER] == "extinguisher" and p.j.veh is not None:
        world_fire.extinguish_vehicle(p, p.j.veh, power=100)
    if target is not None and altitude(p, target) > 0:
        if a[MARKER] == "flame":
            world_fire.burn_vehicle(p, target, damage=a["dano"], owner="player", duration=8)
        else:
            world_fire.extinguish_vehicle(p, target, power=100)
        if a[MARKER] == "flame":
            p.son(a["sonido"], vol=0.3, xy=(target.x, target.y), ref=8, maxd=60)
        return True
    if source_alt > reach:
        # A short stream fired high above the ground cannot reach a ground cell.
        if a[MARKER] == "flame":
            p.son(a["sonido"], vol=0.25)
        return True
    if target is None:
        heading = math.radians(p.j.veh.rumbo if p.j.veh else p.j.rumbo)
        ground_reach = math.sqrt(max(0, reach * reach - source_alt * source_alt))
        tx, ty = x + math.sin(heading) * ground_reach, y + math.cos(heading) * ground_reach
    else:
        tx, ty = target.x, target.y
    if a[MARKER] == "flame":
        for fraction in (0.25, 0.5, 0.75, 1.0):
            world_fire.ignite(p, x + (tx - x) * fraction, y + (ty - y) * fraction,
                              radius=2.5, damage=a["dano"],
                              owner="player", duration=8)
        p.son("fuego", vol=0.35, xy=(tx, ty), ref=8, maxd=60)
    else:
        # A swept spray can reach fire beneath a vehicle and the selected spot.
        for fraction in (0.0, 0.25, 0.5, 0.75, 1.0):
            world_fire.extinguish(p, x + (tx - x) * fraction, y + (ty - y) * fraction,
                                  radius=4, power=100)
    return True
