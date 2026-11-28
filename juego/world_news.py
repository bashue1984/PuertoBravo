"""Optional local reporting of observed world changes and purchased newspapers.

The existing radio station, home television and printed editions share this bounded,
saved journal. No invented headlines or mission-count guesses enter this feed.
"""
import copy

from .cheats import text


OPTION = "cheat_noticias_mundo"
MAX_STORIES = 40
MAX_EDITIONS = 8
NEWSPAPER_PRICE = 2


def enabled(p):
    return p.cheat_on(OPTION) and not p.online_activo()


def state(p):
    h = p.j.honra
    s = h.get("world_news")
    if not isinstance(s, dict):
        s = {"version": 1, "sequence": 0, "stories": [], "editions": [], "seen": [], "radio_sequence": 0}
        h["world_news"] = s
    for key in ("stories", "editions", "seen"):
        if not isinstance(s.get(key), list):
            s[key] = []
    s["stories"] = [r for r in s["stories"] if _valid_story(r)][-MAX_STORIES:]
    s["editions"] = [e for e in s["editions"] if isinstance(e, dict) and isinstance(e.get("stories"), list)
                     and all(_valid_story(r) for r in e["stories"]) and isinstance(e.get("id"), str)
                     and isinstance(e.get("current"), str) and "day" in e and "time" in e][-MAX_EDITIONS:]
    s["seen"] = [k for k in s["seen"] if isinstance(k, str)][-96:]
    for key in ("sequence", "radio_sequence"):
        if type(s.get(key)) is not int or s[key] < 0:
            s[key] = 0
    s["sequence"] = max([s["sequence"]] + [r["id"] for r in s["stories"]])
    return s


def _valid_story(row):
    return (isinstance(row, dict) and isinstance(row.get("es"), str) and isinstance(row.get("en"), str)
            and type(row.get("id")) is int and row["id"] > 0 and isinstance(row.get("place"), str)
            and "day" in row and "time" in row)


def record(p, kind, es, en, key=None):
    """Record an actual completed callback, optionally deduplicated by its ID."""
    if not enabled(p):
        return None
    s = state(p)
    if key is not None and str(key) in s["seen"]:
        return None
    s["sequence"] += 1
    row = {"id": s["sequence"], "kind": kind, "day": p.dia, "time": p.hora_txt(),
           "place": p.mundo.nombre, "es": es, "en": en}
    s["stories"] = (s["stories"] + [row])[-MAX_STORIES:]
    if key is not None:
        s["seen"] = (s["seen"] + [str(key)])[-96:]
    return row


def _snapshot(p):
    stats = p.j.stats
    kinds = ("vehiculos_robados", "detenciones", "helicopteros", "eventos", "servicios", "atracos")
    counts = {k: max(0, int(stats.get(k, 0))) for k in kinds}
    market = p.j.desguace.get("market", {}) if isinstance(p.j.desguace, dict) else {}
    if not isinstance(market, dict):
        market = {}
    owners = market.get("business_owners", {})
    if not isinstance(owners, dict):
        owners = {}
    return {"counts": counts, "wanted": int(p.j.estrellas), "rain": bool(p.lluvia),
            "missions": list(p.completadas), "properties": list(p.j.propiedades),
            "territories": list(p.j.territorios), "war": bool(getattr(p, "guerra", None)),
            "stocks": [str(n.get("dia")) + ":" + str(n.get("id")) + ":" + str(n.get("texto"))
                       for n in p.j.bolsa_noticias if isinstance(n, dict)],
            "business_owners": dict(owners),
            "air": sorted({v.ia for v in p.vehiculos if not v.muerto and v.ocupado
                           and v.ia in ("heli_policia", "heli_medico")})}


def observe(p):
    """Collect real state changes once; first enabling sets a baseline only."""
    if not enabled(p):
        p._world_news_was_enabled = False
        s = p.j.honra.get("world_news")
        if isinstance(s, dict):
            s.pop("observed", None)  # survives save/reload while collection is disabled
        return
    s = state(p)
    now = _snapshot(p)
    old = s.get("observed")
    valid = (isinstance(old, dict) and isinstance(old.get("counts"), dict)
             and all(type(old["counts"].get(k)) is int for k in now["counts"])
             and all(isinstance(old.get(k), list) for k in ("missions", "properties", "territories", "stocks", "air"))
             and isinstance(old.get("business_owners"), dict))
    if not valid or getattr(p, "_world_news_was_enabled", True) is False:
        s["observed"] = now
        p._world_news_was_enabled = True
        return
    s["observed"] = now
    p._world_news_was_enabled = True
    if now["wanted"] != old.get("wanted"):
        level = now["wanted"]
        record(p, "police", f"La persecución policial ha cambiado al nivel {level}." if level else "La persecución policial ha terminado.",
               f"The police pursuit changed to wanted level {level}." if level else "The police pursuit ended.")
    counts = {"vehiculos_robados": ("robos de vehículos", "vehicle thefts"),
              "detenciones": ("detenciones", "arrests"), "helicopteros": ("helicópteros policiales derribados", "police helicopters brought down"),
              "eventos": ("incidentes vecinales resueltos", "neighbourhood incidents resolved"),
              "servicios": ("servicios de trabajo completados", "work services completed"), "atracos": ("atracos", "robberies")}
    for key, (es, en) in counts.items():
        change = now["counts"][key] - old.get("counts", {}).get(key, now["counts"][key])
        if change > 0:
            record(p, key, f"Desde el último boletín: {change} {es}.", f"Since the previous bulletin: {change} {en}.")
    definitions = {m["id"]: m for m in p.datos.get("misiones", ()) if isinstance(m, dict) and "id" in m}
    for ident in now["missions"]:
        if ident not in old.get("missions", ()):
            mission = definitions.get(ident, {})
            if mission.get("tutorial") or mission.get("explicacion") or (mission.get("adultos") and not p.cfg["adultos"]):
                continue
            title = mission.get("titulo", ident)
            record(p, "mission", f"Concluye la operación: {title}.", f"Operation completed: {title}.")
    for ident in now["properties"]:
        if ident not in old.get("properties", ()):
            place = p.lugares.get(ident)
            if place is not None and place.tipo == "negocio":
                record(p, "business", f"{place.nombre} cambia de propietario.", f"{place.nombre} has a new owner.")
    for ident, owner in now["business_owners"].items():
        if owner != old.get("business_owners", {}).get(ident):
            place = p.lugares.get(ident)
            if place is not None:
                record(p, "business", f"{place.nombre} tiene un nuevo propietario local.", f"{place.nombre} has a new local owner.")
    if now["territories"] != old.get("territories", now["territories"]):
        record(p, "territory", "Ha cambiado el control de los territorios de las bandas.", "Control of gang territories has changed.")
    if now["war"] != old.get("war", now["war"]):
        record(p, "war", "Comienza un enfrentamiento entre bandas." if now["war"] else "Termina el enfrentamiento entre bandas.",
               "A gang conflict has begun." if now["war"] else "The gang conflict has ended.")
    if now["rain"] != old.get("rain", now["rain"]):
        record(p, "weather", "Comienza a llover en la localidad." if now["rain"] else "Deja de llover en la localidad.",
               "Rain has begun in the locality." if now["rain"] else "The rain has stopped in the locality.")
    for news in p.j.bolsa_noticias:
        if not isinstance(news, dict):
            continue
        key = str(news.get("dia")) + ":" + str(news.get("id")) + ":" + str(news.get("texto"))
        if key not in old.get("stocks", ()):
            value = str(news.get("texto", ""))
            record(p, "stocks", "Bolsa: " + value, "Stock market: " + value, key="stocks:" + key)
    for role in now["air"]:
        if role not in old.get("air", ()):
            if role == "heli_policia":
                record(p, "air", "La policía opera con un helicóptero en la localidad.", "Police are operating a helicopter in the locality.")
            else:
                record(p, "air", "Un helicóptero médico atiende una emergencia en la localidad.", "A medical helicopter is responding to a local emergency.")


def before_save(p):
    """Capture final changes, or invalidate an unobserved disabled interval."""
    observe(p)


def carry_over(p, previous):
    """Keep paid print copies in NG+, without replaying the previous world's news."""
    old = previous.get("honra", {}).get("world_news")
    if not p.cfg["cheat_ngplus"] or not isinstance(old, dict):
        return
    p.j.honra["world_news"] = {"editions": copy.deepcopy(old.get("editions", []))}
    for edition in state(p)["editions"]:
        edition["historical"] = True
    p._world_news_was_enabled = False


def _render(row):
    return text("Día ", "Day ") + str(row["day"]) + ", " + str(row["time"]) + ", " + row["place"] + ": " + text(row["es"], row["en"])


def market_trade(p, entry, source, destination, amount, kind):
    """Called only after a successful player/NPC market transaction."""
    if not enabled(p):
        return
    name = entry["vehicle"].get("nombre") or p.modelos.get(entry["vehicle"]["modelo"], {}).get("nombre", entry["vehicle"]["modelo"])
    if kind == "theft":
        record(p, "market", f"Robo de un vehículo del mercado: {name}.", f"A market vehicle was stolen: {name}.")
    else:
        record(p, "market", f"El mercado registra la compraventa de {name} por {amount} euros.",
               f"The used-vehicle market records the sale of {name} for {amount} euros.")


def current(p):
    weather = text("lluvia", "rain") if p.lluvia else text("sin lluvia", "no rain")
    return (text("Ahora en ", "Now in ") + p.mundo.nombre + ", " + p.hora_txt() + ": " + weather + ". "
            + (text("Persecución policial activa, nivel ", "Police pursuit active, wanted level ") + str(p.j.estrellas) + "."
               if p.j.estrellas else text("No hay una persecución policial activa contra el jugador.", "There is no active police pursuit of the player.")))


def bulletin(p):
    observe(p)
    s = state(p)
    unread = [r for r in s["stories"] if r["id"] > s["radio_sequence"]]
    if unread:
        row = unread[0]
        s["radio_sequence"] = row["id"]
        return _render(row)
    return current(p)


def television(p, introduction=""):
    """Read current news on the existing home TV without advancing the radio queue."""
    if not enabled(p):
        return None
    from .menus import Menu, Opcion
    observe(p)
    stories = state(p)["stories"][-12:]
    rows = [Opcion(_render(r), ayuda=text("Un hecho registrado en esta partida, con su día, hora y lugar. Intro lo repite.",
                                         "An event recorded in this game, with its day, time and place. Enter repeats it.")) for r in reversed(stories)]
    rows.append(Opcion(current(p), ayuda=text("La hora, el tiempo y la situación policial al abrir este boletín. Intro lo repite.",
                                             "The time, weather and police situation when this bulletin opened. Enter repeats it.")))
    screen = Menu(p.app, text("El Faro Noticias: televisión", "El Faro News: television"),
                  rows + [Opcion(text("Volver", "Back"), lambda: p.app.cerrar(screen),
                                 ayuda=text("Cierra las noticias y vuelve al salón. También sirve Escape.",
                                            "Close the news and return to the living room. Escape also returns."))],
                  intro=introduction + " " + text("Flechas para leer las noticias, empezando por la más reciente. Escape para volver al salón.",
                                                 "Use arrows to read the news, newest first. Escape returns to the living room."))
    p.app.abrir(screen)
    return screen


def radio_step(p, dt):
    """News uses the normal speech path, including the portable radio."""
    observe(p)
    if not enabled(p) or dt <= 0:
        return
    listening = p.j.veh is not None or p.walkman_puesto()
    radio = p.app.radio
    if (not listening or radio.id_actual() != "noticias" or not getattr(radio, "encendida", False) or p.transicion
            or p.app.pila[-1] is not p or p.cfg["vol_musica"] <= 0 or radio.nivel <= 0):
        p._world_news_tuned = False
        return
    if not getattr(p, "_world_news_tuned", False):
        p._world_news_tuned = True
        p.t_noticia = 1.0
    p.t_noticia -= dt
    if p.t_noticia <= 0:
        p.t_noticia = 22.0
        p.decir(text("El Faro Noticias. ", "El Faro News. ") + bulletin(p))


def _edition(p):
    observe(p)
    s = state(p)
    return {"id": str(p.j.ciclo) + ":" + str(p.dia) + ":" + str(s["sequence"]), "cycle": p.j.ciclo, "day": p.dia, "time": p.hora_txt(),
            "current": current(p), "stories": copy.deepcopy(s["stories"][-12:])}


def read_edition(p, edition):
    from .menus import Menu, Opcion
    rows = [Opcion(edition["current"], ayuda=text("La situación del mundo cuando compraste esta edición. Intro la repite.",
                                                "The world situation when you bought this edition. Enter repeats it."))]
    rows += [Opcion(_render(r), ayuda=text("Una noticia conservada tal como estaba al comprar el periódico. Intro la repite.",
                                          "A story preserved as it was when you bought the newspaper. Enter repeats it.")) for r in reversed(edition["stories"])]
    screen = Menu(p.app, (text("Edición de una partida anterior. ", "Edition from a previous playthrough. ") if edition.get("historical") else "")
                  + text("El Faro, edición comprada. Día ", "El Faro, purchased edition. Day ") + str(edition["day"])
                  + ", " + str(edition["time"]), rows + [Opcion(text("Volver", "Back"), lambda: p.app.cerrar(screen),
                                                               ayuda=text("Cierra este ejemplar sin borrarlo. También sirve Escape.",
                                                                          "Close this edition without deleting it. Escape also returns."))],
                  intro=text("Flechas para leer cada noticia. Esta copia conserva lo publicado al comprarla.",
                             "Use arrows to read each story. This copy keeps the news as it was when purchased."))
    p.app.abrir(screen)
    return screen


def buy(p):
    if not enabled(p):
        return False
    edition = _edition(p)
    s = state(p)
    existing = next((e for e in s["editions"] if e["id"] == edition["id"]), None)
    if existing is not None:
        read_edition(p, existing)
        return True
    if not p.pagar(NEWSPAPER_PRICE):
        return False
    s["editions"] = (s["editions"] + [edition])[-MAX_EDITIONS:]
    p.son("dinero", cat="interfaz")
    read_edition(p, edition)
    return True


def archive(p):
    from .menus import Menu, Opcion
    editions = state(p)["editions"]
    rows = [Opcion((text("Partida anterior. ", "Previous playthrough. ") if e.get("historical") else "")
                   + text("Día ", "Day ") + str(e["day"]) + ", " + str(e["time"]),
                   lambda e=e: read_edition(p, e),
                   ayuda=text("Abre este ejemplar comprado para releerlo gratis. Su contenido no cambia.",
                              "Open this purchased edition to reread it for free. Its contents stay fixed.")) for e in reversed(editions)]
    if not rows:
        rows = [Opcion(text("Todavía no has comprado ningún periódico.", "You have not bought a newspaper yet."),
                       ayuda=text("Compra El Faro en la redacción o una tienda para guardar aquí un ejemplar.",
                                  "Buy El Faro at the newspaper office or a shop to keep a copy here."))]
    screen = Menu(p.app, text("Mis periódicos", "My newspapers"), rows + [Opcion(text("Volver", "Back"), lambda: p.app.cerrar(screen),
                                                                             ayuda=text("Cierra el archivo de periódicos. También sirve Escape.",
                                                                                        "Close the newspaper archive. Escape also returns."))])
    p.app.abrir(screen)
    return screen


def shop_options(p):
    from .menus import Opcion
    if not enabled(p):
        return []
    return [Opcion(lambda: text("Comprar El Faro: ", "Buy El Faro: ") + str(NEWSPAPER_PRICE)
                   + text(" euros; releer la misma edición es gratis", " euros; rereading the same edition is free"), lambda: buy(p),
                   ayuda=text("Noticias de hechos reales de esta partida. Se conserva la copia; ocho ediciones como máximo.",
                              "News of actual events in this game. Keeps your copy; up to eight editions."))]


def archive_options(p):
    from .menus import Opcion
    if not enabled(p):
        return []
    return [Opcion(text("Mis periódicos", "My newspapers"), lambda: archive(p),
                   ayuda=text("Lee las copias compradas sin volver a pagar.", "Read purchased copies without paying again."))]
