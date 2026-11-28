"""Optional robbery filters with finite pockets shared with registered residents."""
import random

from .cheats import text
from .entidades import Objeto, Persona
from .vehicle_market import money


OPTION = "cheat_robar_categorias"
CATEGORIES = ("peatones", "todo", "enemigos", "policias", "bandas", "mision", "aliados", "otros")


def enabled(p):
    return (p.cheat_on(OPTION) and not getattr(p, "en_servidor", False)
            and not (hasattr(p, "online_activo") and p.online_activo()))


def category(p):
    key = p.cfg.v.get("robo_categoria", "peatones")
    return key if key in CATEGORIES else "peatones"


def label(key):
    return {
        "peatones": text("Peatones", "Pedestrians"),
        "todo": text("Todas las personas", "All people"),
        "enemigos": text("Enemigos que quieren atacarte", "Enemies who intend to attack you"),
        "policias": text("Policías", "Police officers"),
        "bandas": text("Miembros de bandas", "Gang members"),
        "mision": text("Personas de misión, trabajo o práctica", "Mission, job or practice people"),
        "aliados": text("Aliados", "Allies"),
        "otros": text("Otras personas", "Other people"),
    }.get(key, text("Peatones", "Pedestrians"))


def _present(p, npc):
    if not isinstance(npc, Persona) or npc not in p.personas or npc.muerto or npc.tipo == "perro":
        return False
    actor = _actor(p, npc)
    if actor and actor.get("dead"):
        return False
    return getattr(npc, "mapa", p.mundo.id) == p.mundo.id


def can_rob(p, npc, selected="todo"):
    """Pure category and current-map eligibility, without creating any loot."""
    if not enabled(p) or not _present(p, npc):
        return False
    if selected not in CATEGORIES:
        selected = "peatones"
    if selected == "todo":
        return True
    if selected == "enemigos":
        from .targeting import npc_threat
        return npc_threat(p, npc)
    if selected == "bandas":
        from .gang_persistence import gang_member
        return gang_member(p, npc)
    if selected == "mision":
        from .targeting import mission_targets
        return npc in mission_targets(p)
    if selected == "otros":
        return npc.tipo not in ("civil", "policia", "banda", "enemigo", "aliado")
    return npc.tipo == {"peatones": "civil", "policias": "policia", "aliados": "aliado"}[selected]


def _actor(p, npc):
    state = p.j.desguace.get("market", {}) if isinstance(p.j.desguace, dict) else {}
    actor = state.get("actors", {}).get(getattr(npc, "_market_actor", None))
    return actor if isinstance(actor, dict) else None


def new_robbed(p, npc):
    actor = _actor(p, npc)
    return bool(getattr(npc, "_robbery_taken", False) or (actor and actor.get("robbery_taken")))


def robbed(p, npc):
    return bool(getattr(npc, "atracado", False) or new_robbed(p, npc))


def _pockets(p, npc):
    """Seed the stock small cash/valuable allowance once, never an actor budget."""
    actor = _actor(p, npc)
    owner = actor if actor is not None else npc.__dict__
    cash_key = "robbery_cash" if actor is not None else "_robbery_wallet"
    items_key = "robbery_inventory" if actor is not None else "_robbery_inventory"
    if cash_key not in owner:
        cash = random.randint(5, 70)
        owner[cash_key] = min(cash, money(actor.get("wallet"))) if actor is not None else cash
    if items_key not in owner:
        from . import mochila
        item = mochila.de("atraco") if random.random() * 100 < mochila.AJ("atraco_prob") else None
        owner[items_key] = [{"id": item["id"]}] if item else []
    if not isinstance(owner[items_key], list):
        owner[items_key] = []
    cash = money(owner[cash_key])
    if actor is not None:
        cash = min(cash, money(actor.get("wallet")))
    return actor, owner, cash_key, items_key, cash


def death_cash(p, npc, stock_roll):
    """A killed person cannot drop a second copy of money already taken."""
    if new_robbed(p, npc):
        return 0
    if not enabled(p) or _actor(p, npc) is None:
        return money(stock_roll)
    actor, owner, cash_key, _, cash = _pockets(p, npc)
    amount = min(money(stock_roll), cash)
    owner[cash_key] = cash - amount
    if actor is not None:
        actor["wallet"] = money(actor.get("wallet")) - amount
    return amount


def _take_items(p, npc, owner, items_key):
    from .mochila import CATALOGO
    count = 0
    # Invalid mod records are preserved; only real catalogue objects transfer.
    for item in list(owner[items_key])[:64]:
        ident = item.get("id") if isinstance(item, dict) else item
        if not isinstance(ident, str) or ident not in CATALOGO:
            continue
        if not p.moc_meter(ident, robado=True, callar=True):
            p.moc_soltar(npc.x, npc.y, ident, True)
        owner[items_key].remove(item)
        count += 1
    return count


def _take_weapon(p, npc, actor):
    weapon = p.armas_d.get(getattr(npc, "arma", None))
    if weapon is None or weapon["id"] == "punos":
        return 0
    # A carried weapon has one finite standard magazine, not an endless reserve.
    rounds = min(10000000, money(getattr(npc, "_robbery_ammo", weapon.get("cargador", 0))))
    npc.arma, npc._robbery_ammo = None, 0
    if actor is not None:
        actor["person_weapon"] = None
    obj = Objeto("arma", weapon["nombre"], npc.x, npc.y)
    obj.arma, obj.valor = weapon["id"], rounds
    p.objetos.append(obj)
    p.recoger(obj)
    return 1


def rob_specific(p, npc):
    """Rob this real person, independent of the saved E filter."""
    if not enabled(p) or p.j.veh or getattr(p, "pasajero", None) is not None:
        return False
    if not _present(p, npc) or npc.dist(*p.pos()) >= 4.5:
        p.decir(text("Esa persona ya no está a tu lado.", "That person is no longer beside you."), True)
        return False
    if p.arma()["id"] == "punos":
        p.decir(text("Para atracar a alguien tienes que empuñar un arma.",
                     "You need to hold a weapon to rob someone."), True)
        return False
    if robbed(p, npc):
        p.decir(text("A esa persona ya le has quitado todo.", "You have already taken that person's belongings."), True)
        return False
    actor, owner, cash_key, items_key, cash = _pockets(p, npc)
    npc.atracado, npc._robbery_taken, npc.provocado = True, True, True
    if actor is not None:
        actor["robbery_taken"] = True
        actor["wallet"] = money(actor.get("wallet")) - cash
    owner[cash_key] = 0
    p.asustar(npc, 14, grito=1.0, callar=True)
    items = _take_items(p, npc, owner, items_key) + _take_weapon(p, npc, actor)
    if cash:
        p.hon_negro(cash)
        p.dar_dinero(cash)
    p.delito(2, "atraco", siempre=random.random() < 0.3)
    if cash or items:
        p.decir(text("Atracas a {name}: {cash} euros y {items} objetos.",
                     "You rob {name}: {cash} euros and {items} items.").format(name=npc.nombre, cash=cash, items=items), True)
    else:
        p.decir(text("{name} no lleva dinero ni objetos que puedas quitarle.",
                     "{name} carries no money or items you can take.").format(name=npc.nombre), True)
    return True


def attempt(p):
    if not enabled(p):
        return False
    if p.j.veh or getattr(p, "pasajero", None) is not None:
        return False
    selected = category(p)
    choices = [q for q in p.personas if can_rob(p, q, selected) and q.dist(*p.pos()) < 4.5]
    if not choices:
        p.decir(text("No hay personas a tu lado en: ", "No people beside you in: ") + label(selected) + ".", True)
        return False
    # An explicit nearby selection wins, while the saved category still applies.
    npc = p.objetivo if p.objetivo in choices else min(choices, key=lambda q: q.dist(*p.pos()))
    return rob_specific(p, npc)


def menu(p):
    from .menus import Menu, Opcion
    if not enabled(p):
        return None

    def choose(key):
        def action():
            p.cfg["robo_categoria"] = key
            p.cfg.guardar()
            p.app.cerrar(screen)
            p.decir(text("Categoría de atraco guardada: ", "Saved robbery category: ") + label(key)
                    + text(". Pulsa E junto a una persona de esa categoría.", ". Press E beside someone in that category."), True)
        return action

    help_text = text("Solo cambia a quién intenta atracar E. No atraca a nadie al elegir. Debes estar a pie, cerca y con un arma. El botín es limitado y atracar sigue siendo delito.",
                     "Only changes who E attempts to rob. Choosing does not rob anyone. Stand nearby on foot holding a weapon. Loot is finite and robbery remains a crime.")
    options = [Opcion(label(key) + (text("; seleccionada", "; selected") if key == category(p) else ""),
                      choose(key), ayuda=help_text) for key in CATEGORIES]
    screen = Menu(p.app, text("Categoría de atraco", "Robbery category"), options,
                  intro=text("Flechas para elegir, Intro para guardar y Escape para volver. Mayúsculas E abre esta lista.",
                             "Use arrows to choose, Enter to save and Escape to return. Shift E opens this list."))
    screen.i = CATEGORIES.index(category(p))
    p.app.abrir(screen)
    return screen
