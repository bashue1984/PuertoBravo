"""Spoken target categories and side-effect-free local threat classification."""

from . import i18n
from .entidades import Objeto, Persona, Vehiculo


CATEGORIES = ("enemigos", "mision", "personas", "vehiculos", "objetos", "todo")


def text(es, en):
    return es if i18n.actual() == "es" else en


def label(key):
    return {
        "enemigos": text("Enemigos que quieren atacarte", "Enemies who intend to attack you"),
        "mision": text("Objetivos de misi\u00f3n, trabajo o pr\u00e1ctica", "Mission, job or practice targets"),
        "personas": text("Personas", "People"),
        "vehiculos": text("Veh\u00edculos", "Vehicles"),
        "objetos": text("Objetos sueltos", "Loose items"),
        "todo": text("Todas las categor\u00edas", "All categories"),
    }.get(key, text("Enemigos que quieren atacarte", "Enemies who intend to attack you"))


def category(p):
    value = p.cfg.v.get("objetivos_categoria", "enemigos")
    return value if value in CATEGORIES else "enemigos"


def npc_threat(p, npc):
    """Mirror attack intent, without moving NPCs or making random honour choices."""
    from .gang_persistence import gang_member
    gang = gang_member(p, npc)
    if (getattr(npc, "muerto", False) or getattr(npc, "rendido", False)
            or getattr(npc, "inofensivo", False) or getattr(npc, "deportivo", False)
            or getattr(npc, "tipo", None) in ("aliado", "perro")
            or getattr(npc, "estado", None) == "sigue"
            or (getattr(npc, "estado", None) == "huye" and not gang)):
        return False
    if npc.tipo == "policia":
        # At one star officers only arrest. Surrender also stops their attacks.
        if p.j.estrellas < 2 or getattr(p, "rendido", None):
            return False
        if getattr(npc, "po_id", None) is None:
            aggressors = p._agresores(npc.x, npc.y, 45)
            if aggressors and min(q.dist(npc.x, npc.y) for q in aggressors) <= npc.dist(*p.pos()):
                return False  # the officer is dealing with another aggressor
        return True
    if not getattr(npc, "hostil", False):
        return False
    # Losing territory or retreating does not end a gang member's attack intent.
    # A genuine surrender, reconciliation or safe passage still ends pursuit.
    if (gang and not getattr(npc, "provocado", False)
            and getattr(npc, "deja_pasar", False) and not getattr(npc, "agresor", False)):
        return False
    if npc.tipo == "banda" and not getattr(npc, "provocado", False):
        from .i18n import tr
        if p.rep_banda(getattr(npc, "banda", None) or tr("Los Calaveras")) >= 30:
            return False
    # Waiting mission enemies remain a threat: approaching wakes their attack AI.
    return True


def vehicle_threat(p, vehicle):
    from .air_services import role
    if role(vehicle):
        return False  # news observers and medical responders never attack
    if (getattr(vehicle, "muerto", False) or vehicle is p.j.veh
            or not getattr(vehicle, "hostil", False)):
        return False
    ia = getattr(vehicle, "ia", None)
    if ia == "heli_policia":
        return p.heli_hostil(vehicle)
    if ia == "huida":
        return False
    if ia == "policia":
        return p.j.estrellas >= 2 and not getattr(p, "rendido", None) and not vehicle.desplegado
    if ia == "enemigos":
        return any(npc_threat(p, npc) for npc in getattr(vehicle, "pasajeros", ()))
    return bool(getattr(vehicle, "ocupado", False))


def _available(p, obj):
    if isinstance(obj, Persona):
        return obj in p.personas and not obj.muerto
    if isinstance(obj, Vehiculo):
        return obj in p.vehiculos and obj is not p.j.veh and not obj.muerto
    if isinstance(obj, Objeto):
        return obj in p.objetos and not getattr(obj, "recogido", False)
    return False


def mission_targets(p):
    """Explicit mission references include harmless practice and friendly targets."""
    result = []
    for task in (getattr(p, "mision", None), getattr(p, "trabajo", None)):
        if not isinstance(task, dict):
            continue
        for key in ("veh", "veh_objetivo", "objeto", "objetivo"):
            obj = task.get(key)
            if _available(p, obj) and obj not in result:
                result.append(obj)
        for key in ("enemigos", "veh_enemigos", "personas", "sospechosos"):
            for obj in task.get(key, ()) or ():
                if _available(p, obj) and obj not in result:
                    result.append(obj)
    for obj in p.personas + p.vehiculos + p.objetos:
        mission = (getattr(obj, "tag", None) in ("mision", "objetivo")
                   or getattr(obj, "inofensivo", False) or getattr(obj, "deportivo", False))
        if mission and _available(p, obj) and obj not in result:
            result.append(obj)
    return result


def tutorial_practice_targets(p):
    """The active tutorial explicitly teaches Q on its harmless practice group."""
    task = getattr(p, "mision", None)
    if not isinstance(task, dict):
        return []
    definition = task.get("def", {})
    steps, index = definition.get("pasos", ()), task.get("paso", -1)
    if not definition.get("tutorial") or not isinstance(index, int) or not 0 <= index < len(steps):
        return []
    step = steps[index]
    groups = step.get("enemigos", ())
    if step.get("tipo") != "eliminar" or not groups or not all(group.get("inofensivo") for group in groups):
        return []
    radius = max(90.0, p.alcance_avistar())
    result = [npc for npc in task.get("enemigos", ()) if isinstance(npc, Persona)
              and _available(p, npc) and getattr(npc, "inofensivo", False) and npc.dist(*p.pos()) < radius]
    return sorted(result, key=lambda npc: npc.dist(*p.pos()))


def targets(p, selected="enemigos"):
    x, y = p.pos()
    radius = max(90.0, p.alcance_avistar())
    people = [q for q in p.personas if not q.muerto and q.dist(x, y) < radius]
    vehicles = [v for v in p.vehiculos if v is not p.j.veh and not v.muerto and v.dist(x, y) < 250]
    items = [o for o in p.objetos if not getattr(o, "recogido", False) and o.dist(x, y) < radius]
    if selected == "personas":
        result = people
    elif selected == "vehiculos":
        result = vehicles
    elif selected == "objetos":
        result = items
    elif selected == "mision":
        result = [o for o in mission_targets(p) if o.dist(x, y) < (250 if isinstance(o, Vehiculo) else radius)]
    elif selected == "todo":
        result = people + vehicles + items
    else:
        result = [q for q in people if npc_threat(p, q)] + [v for v in vehicles if vehicle_threat(p, v)]
    result.sort(key=lambda obj: obj.dist(x, y))
    return result


def menu(p):
    from .menus import Menu, Opcion
    if not p.cheat_on("cheat_categorias"):
        return None

    def choose(key):
        def action():
            p.cfg["objetivos_categoria"] = key
            p.cfg.guardar()
            p.objetivo = None
            p._categoria_anterior = None
            p.app.cerrar(screen)
            p.decir(text("Categor\u00eda guardada: ", "Saved category: ") + label(key)
                    + text(". Pulsa Q para recorrerla.", ". Press Q to cycle through it."), True)
        return action

    options = [Opcion(label(key) + (text("; seleccionada", "; selected") if key == category(p) else ""),
                      choose(key), ayuda=(text("Los objetivos de misi\u00f3n y los objetos pueden ser inofensivos. Seleccionarlos no los recoge ni los ataca.",
                                              "Mission targets and loose items may be harmless. Selecting them does not collect or attack them.")
                                              if key in ("mision", "objetos", "todo") else
                                        text("Guarda esta categor\u00eda para la tecla Q. May\u00fasculas Q vuelve a abrir la lista.",
                                             "Save this category for Q. Shift Q opens this list again."))) for key in CATEGORIES]
    screen = Menu(p.app, text("Categor\u00eda de objetivos", "Target category"), options,
                  intro=text("Flechas para elegir, Intro para guardar y Escape para volver. Q recorre la categor\u00eda guardada.",
                             "Use arrows to choose, Enter to save and Escape to return. Q cycles the saved category."))
    screen.i = CATEGORIES.index(category(p))
    p.app.abrir(screen)
    return screen


def cycle(p, quiet=False):
    selected = category(p)
    choices = targets(p, selected)
    if not choices:
        p.objetivo = None
        p._categoria_anterior = None
        if not quiet:
            p.decir(text("No hay objetivos cercanos en: ", "No nearby targets in: ") + label(selected) + ".", True)
        return None
    old_category, old = getattr(p, "_categoria_anterior", None) or (None, p.objetivo)
    if old_category != selected:
        old = p.objetivo
    obj = choices[(choices.index(old) + 1) % len(choices)] if old in choices else choices[0]
    p._categoria_anterior = selected, obj
    if isinstance(obj, Objeto):
        # Objects do not have health/combat fields. Keep them out of combat AI.
        p.objetivo = None
        p.fijar_gps(obj.x, obj.y, obj.nombre, cosa=obj, callar=True)
    else:
        p.objetivo = obj
        p.t_objetivo = 0.0
    if not quiet:
        p.app.vibrar(0.0, 0.5, 60)
        p.decir(text("Seleccionado: ", "Selected: ") + p.situar(obj.x, obj.y, obj.nombre)
                + text(". Categor\u00eda: ", ". Category: ") + label(selected)
                + ". " + str(len(choices)) + text(" en total.", " in total."), True)
    return obj
