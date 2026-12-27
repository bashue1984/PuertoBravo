"""Recoge objetos existentes con sus callbacks y sin cambiar la posición del jugador."""
from contextlib import contextmanager

AUSENTE = object()
TIPOS = frozenset(("dinero", "municion", "arma", "valor", "casete", "mision",
                   "placa_policia", "casquillos", "mascota"))


@contextmanager
def capacidad(p):
    anterior = getattr(p, "_recogida_automatica_capacidad", AUSENTE)
    p._recogida_automatica_capacidad = bool(p.truco("recoger_todo"))
    try:
        yield
    finally:
        if anterior is AUSENTE:
            p.__dict__.pop("_recogida_automatica_capacidad", None)
        else:
            p._recogida_automatica_capacidad = anterior


def recoger(p):
    if not p.truco("recoger_todo"):
        return
    jugador, mapa = p.j, p.mundo
    with capacidad(p):
        for o in list(p.objetos):
            if p.j is not jugador or p.mundo is not mapa or not p.truco("recoger_todo"):
                break
            if (o not in p.objetos or getattr(o, "recogido", False) or o.tipo not in TIPOS
                    or getattr(o, "tr_obstaculo", None) is not None):
                continue
            if o.tipo == "mision" and (getattr(p, "mision", None) or {}).get("abriendo"):
                continue
            if o.tipo == "placa_policia" and p.truco("excluir_placas"):
                continue
            p.recoger(o)
    # La habitación y la calle pertenecen al mapa cargado, pero conservan listas
    # separadas. Los callbacks exteriores usan su contexto nativo, nunca la sala.
    escena = getattr(p, "_combate_interior", None)
    if (p.j is jugador and p.mundo is mapa and escena is not None
            and getattr(escena, "_contexto", None) is not None and not escena.terminada):
        escena.guardado(lambda: recoger(p))
