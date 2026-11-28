"""A unique earned inventory home; never a rentable or transferable property."""
import copy
from types import SimpleNamespace

OPTION = "cheat_ultima_casa_alquiler"
OWNED = "portable_player_tent_owned"
STORAGE = "__portable_player_tent__"


def text(es, en):
    from .cheats import text as translated
    return translated(es, en)


def local(p):
    return (not p.en_servidor and not p.online_activo()
            and getattr(p.app, "enlace", None) is None)


def owned(p):
    return p.j.stats.get(OWNED) is True


def ensure(p):
    """Grant one permanent kit when explicitly enabled; never add a loot stack."""
    if p.cheat_on(OPTION):
        p.j.stats[OWNED] = True
    return owned(p)


def is_tent(place):
    return getattr(place, "id", None) == STORAGE


def place(p):
    x, y = p.pos()
    return SimpleNamespace(id=STORAGE, tipo="casa", mapa=p.mundo.id, x=x, y=y,
                           nombre=text("tu tienda de campaña", "your player tent"))


def access_reason(p):
    if (not local(p) or getattr(p.app, "partida", None) is not p
            or p not in getattr(p.app, "pila", ())):
        return text("La tienda solo se usa en tu partida local activa.",
                    "The tent is only usable in your active local game.")
    if not owned(p):
        return text("Todavía no tienes la tienda de campaña.", "You do not own the player tent yet.")
    if p.transicion:
        return text("Espera a que termine la transición.", "Wait for the current transition to finish.")
    if p.j.veh is not None:
        from .vehicle_buildings import allowed
        if not allowed(p, place(p)):
            return text("Baja del vehículo o activa el acceso a edificios desde vehículos.",
                        "Leave the vehicle or enable building access from vehicles.")
    elif p.mundo.tipo == "mar" or p.nadando or p.buceando:
        return text("Llega a tierra antes de usar la tienda.", "Reach land before using the tent.")
    return ""


def check(p, saving=False):
    reason = access_reason(p)
    if not reason and saving and p.mision:
        reason = text("No se puede guardar durante una misión.", "You cannot save during a mission.")
    if reason:
        p.app.son("error")
        p.decir(reason, True)
        return False
    return True


def guard_options(p, options, saving=False):
    """Protect stale callbacks in reused storage/slot menus; Back stays usable."""
    from .menus import SALIDAS
    for option in options:
        action = option.accion
        if action is not None and not option.texto.startswith(SALIDAS):
            def guarded(action=action):
                if check(p, saving=saving):
                    return action()
            option.accion = guarded
    return options


def inventory_options(p):
    if not local(p) or not ensure(p):
        return []
    from .menus import Opcion
    return [Opcion(text("Tienda de campaña: tu hogar portátil", "Player tent: your portable home"),
                   lambda: open_home(p), ayuda=text(
                       "Una sola tienda tuya, que siempre llevas contigo y no se vende, regala, suelta ni alquila. Intro abre descanso, guardado y almacén privado. Una vez adquirida permanece al apagar el truco de alquiler. Solo se usa sin conexión.",
                       "One owned tent that you always carry and cannot sell, give away, drop or rent. Enter opens rest, saving and private storage. Once acquired it remains when the rental cheat is switched off. Usable offline only."))]


def open_home(p):
    ensure(p)
    if not check(p):
        return False
    from .menus import Menu, Opcion
    from . import menus_juego, mochila, vehicle_buildings
    app = p.app
    tent = place(p)
    vehicle_buildings.entered(p, tent)

    def rest():
        if not check(p):
            return
        if p.j.estrellas:
            app.son("error")
            p.decir(text("No puedes descansar mientras te busca la policía.",
                         "You cannot rest while the police are looking for you."), True)
            return
        p.pasar_horas(8, dormir=True)
        p.j.salud = p.j.salud_max
        p.son("pasan_horas", cat="interfaz")
        p.decir(text("Duermes ocho horas en tu tienda. Salud al máximo. Son las {time} del día {day}.",
                     "You sleep eight hours in your tent. Health restored. It is {time} on day {day}.")
                .format(time=p.hora_txt(), day=p.dia), True)

    def save():
        if not check(p, saving=True):
            return
        menus_juego.menu_guardar(p)
        menu = app.pila[-1]
        source = menu._fuente
        menu._fuente = lambda: guard_options(p, list(source() if callable(source) else source), saving=True)
        menu.refrescar(False)

    def storage():
        if check(p):
            mochila.menu_armario(p, place(p))

    app.abrir(Menu(app, text("Tu hogar portátil", "Your portable home"), [
        Opcion(text("Descansar ocho horas y recuperar la salud", "Rest eight hours and restore health"), rest,
               ayuda=text("Usa el descanso normal: pasan ocho horas con sus necesidades y cobros habituales. No se puede con búsqueda policial.",
                          "Uses ordinary rest: eight hours pass with normal needs and income bookkeeping. Unavailable while wanted.")),
        Opcion(text("Guardar la partida", "Save game"), save,
               ayuda=text("Abre las ranuras normales de guardado. No se puede durante una misión.",
                          "Opens the ordinary save slots. Unavailable during a mission.")),
        Opcion(lambda: text("Almacén privado: ", "Private storage: ") + p.almacen_txt(STORAGE), storage,
               ayuda=text("Guarda y recupera dinero, armas, munición, objetos y mercancía con las reglas habituales de capacidad. El almacén viaja con tu tienda y se guarda con la partida.",
                          "Store and retrieve money, weapons, ammunition, valuables and goods using ordinary capacity rules. Storage travels with your tent and is saved with the game.")),
        Opcion(text("Volver", "Back"), lambda: app.cerrar(),
               ayuda=text("Cierra la tienda y vuelve al inventario, sin mover al jugador ni su vehículo.",
                          "Closes the tent and returns to inventory without moving the player or vehicle.")),
    ]))
    return True


def carry_over(p, previous):
    """The existing inventory-carry New Game Plus menu keeps this owned kit too."""
    if not (previous.get("stats") or {}).get(OWNED):
        return
    p.j.stats[OWNED] = True
    storage = (previous.get("almacen") or {}).get(STORAGE)
    if isinstance(storage, dict):
        p.j.almacen[STORAGE] = copy.deepcopy(storage)
