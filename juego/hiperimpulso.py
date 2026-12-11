"""Portable, purchased equipment for local instant landings; not a protection cheat."""
from .defensa_propia import local
from .i18n import tr
from .menus import Opcion
from . import infancia_pertenencias as IP
from .estado_infancia import activa as infancia_activa

OBJETO = "hiperimpulsor"
PRICE = 250000  # Fictional equipment: a game-balance price, not a real-world valuation.


def tiene(p):
    cantidad = p.j.objetos.get(OBJETO, 0)
    return isinstance(cantidad, (int, float)) and cantidad > 0


def disponible(p):
    return (local(p) and tiene(p) and IP.permitido(p, "objetos", OBJETO)
            and not infancia_activa(p) and p.j.salud > 0 and not p.transicion
            and getattr(p.app, "partida", p) is p)


def comprar(p):
    if (not local(p) or p.j.salud <= 0 or p.transicion
            or getattr(p.app, "partida", p) is not p):
        return False
    if tiene(p):
        p.decir(tr("You already carry a portable hyperdrive."), True)
        return False
    if p.caida or p.vuelo_alt() > 0:
        p.decir(tr("Land before buying a hyperdrive."), True)
        return False
    if not p.pagar(PRICE):
        return False
    p.j.objetos[OBJETO] = 1
    p.decir(tr("Portable hyperdrive purchased. In Options, Movement and driving, select Hyperdrive under Descent with F. It works with your occupied vehicle or jetpack."), True)
    return True


def ayuda():
    return tr("Carry this unit to use instant landing with your occupied vehicle or jetpack. Select Hyperdrive in Options, Movement and driving, Descent with F. It stays with you when you leave a vehicle. Landing permissions still apply, and it grants no damage protection.")


def opciones_tienda(p):
    if not local(p) or tiene(p):
        return []
    jugador, mundo, posicion, vehiculo = p.j, p.mundo, p.pos(), p.j.veh
    def comprar_aqui():
        if (p.j is not jugador or p.mundo is not mundo or p.pos() != posicion
                or p.j.veh is not vehiculo):
            return False
        return comprar(p)
    return [Opcion(tr("Buy portable hyperdrive: {price} euros").format(price=PRICE),
                   comprar_aqui, ayuda=ayuda())]


def opciones_inventario(p):
    return [Opcion(tr("Portable hyperdrive"), ayuda=ayuda())] if tiene(p) else []
