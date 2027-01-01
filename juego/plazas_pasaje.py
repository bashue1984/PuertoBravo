"""Identidades de las plazas que viajan con el jugador o con su billete."""


def ocupar(v, q):
    if q not in getattr(v, "pasajeros", ()):
        v.pasajeros = [*getattr(v, "pasajeros", ()), q]
    if q not in getattr(v, "_pasaje_invitados", ()):
        v.__dict__.setdefault("_pasaje_invitados", []).append(q)
    q.veh = v


def viajeros(estado):
    yield from estado.get("equipo", {}).values()
    yield from estado.get("invitados", ())


def en_trayecto(p):
    """F puede cerrar la cubierta mientras el billete sigue en la pila."""
    salas = getattr(p, "_salas_transporte", {})
    for pantalla in p.app.pila:
        if getattr(pantalla, "_titular_pasaje", None) is p.j:
            yield from viajeros(salas.get(pantalla, {}))
