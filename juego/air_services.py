"""Optional local news and medical flights, independent of police pursuit."""
import math

from . import mundo as M
from .cheats import text
from .entidades import Vehiculo


NEWS = "heli_noticias"
MEDICAL = "heli_medico"
OPTIONS = {NEWS: "cheat_helicopteros_noticias", MEDICAL: "cheat_helicopteros_medicos"}
MODELS = {NEWS: "helicoptero_noticias", MEDICAL: "helicoptero_medico"}


def _networked(p):
    return (getattr(p.app, "enlace", None) is not None or getattr(p, "en_servidor", False)
            or p.online_activo())


def ensure_models(p):
    """Register stable local IDs without changing the network's model set."""
    registered = getattr(p, "_air_service_models", None)
    if registered is None:
        registered = p._air_service_models = {}
    # App keeps its pending server enlace throughout Partida construction.
    # Checking it here protects saved-vehicle restoration before sv_entrar.
    if getattr(p.app, "enlace", None) is not None or getattr(p, "en_servidor", False):
        for ident, model in registered.items():
            if p.modelos.get(ident) is model:
                del p.modelos[ident]
        return False
    if p.online_activo():
        # Friends keep the local saved fleet: garages/hangars require these
        # definitions to restore an owned aircraft. Only the wire ID is shared.
        return False
    base = p.modelos.get("helicoptero")
    if not base:
        return False
    for role, ident in MODELS.items():
        if ident in p.modelos:
            continue
        if ident in registered:
            p.modelos[ident] = registered[ident]
            continue
        model = dict(base)
        model.update(id=ident, servicio_aereo=role, valor=0)
        if role == MEDICAL:
            model.update(nombre=text("Helicóptero médico", "Medical helicopter"), trabajo="ambulancia",
                         desc=text("Emergencias y salvamento. J inicia el trabajo de ambulancia; aterriza para recoger y entregar heridos.",
                                   "Emergency and rescue service. J starts ambulance work; land to collect and deliver patients."))
        else:
            model.pop("trabajo", None)
            model.update(nombre=text("Helicóptero de noticias", "News helicopter"),
                         desc=text("Una aeronave civil de prensa. Observa, no ataca ni localiza para la policía.",
                                   "A civilian news aircraft. Observes without attacking or spotting for police."))
        p.modelos[ident] = model
        registered[ident] = model
    return True


def network_model_id(p, v):
    """Friends hear the ordinary helicopter; local ownership/role stays intact."""
    ident = v.modelo["id"]
    if getattr(p, "_air_service_models", {}).get(ident) is v.modelo:
        return "helicoptero"
    return ident


def role(v):
    return getattr(v, "air_service_role", None) or getattr(v, "modelo", {}).get("servicio_aereo")


def _state(p):
    state = getattr(p, "_air_services", None)
    if not isinstance(state, dict):
        state = {"flights": {}, "next": {}, "medical_request": None}
        p._air_services = state
    return state


def _enabled(p, kind):
    return (bool(p.cheat_on(OPTIONS[kind])) and not p.online_activo()
            and not getattr(p, "transicion", False) and p.mundo.tipo != "mar")


def _protected(p, v):
    return (v is p.j.veh or bool(getattr(v, "mio", False)) or bool(getattr(v, "propio", False))
            or getattr(v, "id_red", None) is not None or bool(getattr(v, "con_chofer", False)))


def detach(p, v):
    """Release service ownership before a player takes over; never remove it."""
    state = _state(p)
    found = False
    for kind, flight in list(state["flights"].items()):
        if flight["veh"] is v:
            del state["flights"][kind]
            state["next"][kind] = p.t + 90.0
            found = True
            if kind == MEDICAL:
                state["medical_request"] = None
    if found or getattr(v, "ia", None) in OPTIONS:
        if getattr(v, "volando", False) or getattr(v, "alt", 0) > 0:
            v.fase = "vuelo"
            v.alt = max(1.0, float(getattr(v, "alt", 35.0)))
        v.ia = None
        v.hostil = v.ocupado = v.volando = False
        v.tag = None
        v.cerrado = False
        v.callar()
        return True
    return False


def _remove(p, kind, cooldown=90.0):
    state = _state(p)
    flight = state["flights"].get(kind)
    state["next"][kind] = p.t + cooldown
    if not flight:
        return
    v = flight["veh"]
    if _protected(p, v):
        detach(p, v)
    else:
        state["flights"].pop(kind, None)
        if v in p.vehiculos and not v.muerto:
            p.quitar_vehiculo(v)


def reset(p):
    """Map-local dispatch never follows or deletes the player's aircraft."""
    state = _state(p)
    for kind in list(state["flights"]):
        _remove(p, kind)
    p._air_services = {"flights": {}, "next": {}, "medical_request": None}
    ensure_models(p)
    job = getattr(p, "trabajo", None)
    if (_networked(p) and job and job.get("tipo") == "ambulancia"
            and role(job.get("veh")) == MEDICAL):
        p.terminar_trabajo(text("El servicio médico aéreo termina al conectarte; está disponible en partidas locales.",
                               "Air ambulance work ends when you connect; it is available in local games."))


def _spawn(p, kind, x, y, airborne=False):
    if not ensure_models(p):
        return None
    model = p.modelos.get(MODELS[kind])
    if not model:
        return None
    v = Vehiculo(model, x, y, 0, kind)
    v.air_service_role = kind
    v.hostil = False
    v.ocupado = v.volando = bool(airborne)
    v.alt = 35.0 if airborne else 0.0
    v.fase = "vuelo" if airborne else "tierra"
    v.tag = kind
    v.cerrado = False
    p.vehiculos.append(v)
    flight = {"veh": v, "phase": "fly" if airborne else "parked", "age": 0.0, "angle": 0.0}
    _state(p)["flights"][kind] = flight
    return flight


def _sound(p, v):
    if v.volando:
        if v.canal is None:
            v.canal = p.son("motor_helicoptero", bucle=True, xy=(v.x, v.y), ref=18, maxd=360, vol=0.5)
        v.canal.alto = v.alt
        v.canal.mover(v.x, v.y)
    elif v.canal is not None:
        v.canal.parar()
        v.canal = None


def _move(v, target, dt, speed=35.0):
    dx, dy = target[0] - v.x, target[1] - v.y
    distance = math.hypot(dx, dy)
    if distance > 0.01:
        step = min(distance, speed * dt)
        v.x += dx / distance * step
        v.y += dy / distance * step
        v.rumbo = M.rumbo_a(dx, dy)
    v.vel = speed if distance > 1 else 0.0
    return distance <= max(2.0, speed * dt)


def _hospital(p):
    hospitals = [l for l in p.mundo.lugares.values() if l.tipo == "hospital"]
    return min(hospitals, key=lambda l: math.hypot(l.x - p.pos()[0], l.y - p.pos()[1])) if hospitals else None


def _hospital_parking(p, hospital):
    x, y, _ = p.mundo.plaza_junto_a(hospital)
    for dx, dy in ((0, 0), (10, 0), (-10, 0), (0, 10), (0, -10)):
        px, py = p.mundo.punto_libre(x + dx, y + dy)
        if all(v.muerto or v.dist(px, py) >= 5 for v in p.vehiculos):
            return px, py
    return None


def alert_medical(p, x, y):
    """Claim a casualty once; caller then skips the ground ambulance dispatch."""
    if not _enabled(p, MEDICAL) or _hospital(p) is None:
        return False
    if p.mision and p.mision["def"].get("tutorial"):
        return False
    if getattr(p, "ambulancia", None):
        return False  # an existing ground service owns its patients
    state = _state(p)
    if state["medical_request"] is not None:
        return True  # one response at a time; never duplicate the same victims
    flight = state["flights"].get(MEDICAL)
    if flight and flight["phase"] != "parked":
        return True
    if p.t < state["next"].get(MEDICAL, 0.0):
        return False
    ensure_models(p)
    if MODELS[MEDICAL] not in p.modelos:
        return False
    state["medical_request"] = {"x": float(x), "y": float(y), "wait": 12.0, "remaining": 150.0}
    return True


def _medical(p, dt):
    state = _state(p)
    flight = state["flights"].get(MEDICAL)
    request = state["medical_request"]
    if request:
        request["remaining"] -= dt
        if request["remaining"] <= 0:
            state["medical_request"] = None
            return
        from .targeting import npc_threat, vehicle_threat
        danger = (p.j.estrellas >= 3
                  or any(npc_threat(p, npc) and npc.dist(request["x"], request["y"]) < 50 for npc in p.personas)
                  or any(vehicle_threat(p, car) and car.dist(request["x"], request["y"]) < 50 for car in p.vehiculos))
        if danger:
            return  # emergency staff do not enter an active firefight
        request["wait"] -= dt
        if request["wait"] > 0:
            return
        if not flight:
            hospital = _hospital(p)
            if hospital is None:
                state["medical_request"] = None
                return
            parking = _hospital_parking(p, hospital)
            if parking is None:
                return
            x, y = parking
            flight = _spawn(p, MEDICAL, x, y, airborne=True)
        if flight is None:
            return
        v = flight["veh"]
        destination = p.mundo.punto_libre(request["x"], request["y"])
        flight.update(phase="arrive", destination=destination, casualty=(request["x"], request["y"]), attend=14.0)
        v.ocupado = v.volando = True
        v.alt, v.fase = 35.0, "vuelo"
        state["medical_request"] = None
        p.decir(text("Llega un helicóptero médico para atender a los heridos.", "A medical helicopter is coming to attend to the injured."))
    if not flight:
        if p.t < state["next"].get(MEDICAL, 0.0):
            return
        hospital = _hospital(p)
        if hospital and math.hypot(hospital.x - p.pos()[0], hospital.y - p.pos()[1]) <= 160:
            parking = _hospital_parking(p, hospital)
            if parking is not None:
                x, y = parking
                _spawn(p, MEDICAL, x, y)
        return
    v = flight["veh"]
    if flight["phase"] == "arrive":
        if _move(v, flight["destination"], dt):
            flight["phase"] = "land"
    elif flight["phase"] == "land":
        v.vel = 0.0
        v.alt = max(0.0, v.alt - 8.0 * dt)
        if v.alt == 0:
            v.volando = False
            v.fase = "tierra"
            flight["phase"] = "attend"
            p.decir(text("El helicóptero médico aterriza. Los sanitarios atienden a los heridos.",
                         "The medical helicopter lands. The emergency crew attends to the injured."))
    elif flight["phase"] == "attend":
        flight["attend"] -= dt
        if flight["attend"] <= 0:
            x, y = flight["casualty"]
            for npc in list(p.personas):
                if npc.muerto and not npc.tag and npc.dist(x, y) < 30:
                    p.personas.remove(npc)  # same ownership exclusions as the ambulance
            p.son("curar", xy=(v.x, v.y), ref=8, maxd=60)
            flight.update(phase="leave", remaining=12.0, destination=(v.x + 400, v.y + 400))
            v.ocupado = v.volando = True
            v.alt, v.fase = 35.0, "vuelo"
            p.decir(text("Los sanitarios terminan y el helicóptero médico se retira.", "The emergency crew finishes and the medical helicopter leaves."))
    elif flight["phase"] == "leave":
        _move(v, flight["destination"], dt)
        flight["remaining"] -= dt
        if flight["remaining"] <= 0:
            _remove(p, MEDICAL, 60.0)
            return
    _sound(p, v)


def _news(p, dt):
    state = _state(p)
    flight = state["flights"].get(NEWS)
    event = p.j.estrellas >= 3
    if not event:
        if flight:
            _remove(p, NEWS)
        return
    if not flight:
        if p.t < state["next"].get(NEWS, 0.0):
            return
        x, y = p.pos()
        flight = _spawn(p, NEWS, x + 250, y + 180, airborne=True)
        if not flight:
            return
        p.decir(text("Un helicóptero de noticias observa desde el aire. No es un enemigo.",
                     "A news helicopter observes from the air. It is not an enemy."))
    flight["angle"] += dt * 0.25
    x, y = p.pos()
    target = (x + math.sin(flight["angle"]) * 85, y + math.cos(flight["angle"]) * 85)
    _move(flight["veh"], target, dt)
    _sound(p, flight["veh"])


def step(p, dt):
    if not isinstance(dt, (int, float)) or not math.isfinite(dt) or dt <= 0:
        return
    ensure_models(p)
    state = _state(p)
    for kind, flight in list(state["flights"].items()):
        v = flight["veh"]
        if _protected(p, v) or v.ia != kind:
            detach(p, v)
        elif v.muerto or v not in p.vehiculos:
            state["flights"].pop(kind, None)
            state["next"][kind] = p.t + 90.0
            if kind == MEDICAL:
                state["medical_request"] = None
        elif not _enabled(p, kind):
            _remove(p, kind)
    if not _enabled(p, MEDICAL):
        state["medical_request"] = None
    else:
        _medical(p, dt)
    if _enabled(p, NEWS):
        _news(p, dt)


def damage(p, v, amount, owner=None, culpable=True):
    """Handle service aircraft without police charges or retaliation AI."""
    kind = role(v)
    if kind not in OPTIONS or _protected(p, v) or v.ia != kind:
        return False
    if v.muerto or not isinstance(amount, (int, float)) or not math.isfinite(amount) or amount <= 0:
        return True
    v.hostil = False
    v.salud = max(0.0, v.salud - amount)
    if v.salud == 0:
        p.son("explosion", xy=(v.x, v.y), ref=20, maxd=250)
        from .world_fire import vehicle_explosion
        vehicle_explosion(p, v, owner=owner, culpable=culpable)
        flight = _state(p)["flights"].get(kind)
        if flight and flight["veh"] is v:
            _remove(p, kind)
        elif v in p.vehiculos:
            p.quitar_vehiculo(v)
        if kind == MEDICAL:
            _state(p)["medical_request"] = None
    else:
        p.son("bala_impacto", xy=(v.x, v.y), ref=15, maxd=180)
    return True
