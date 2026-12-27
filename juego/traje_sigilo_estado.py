"""Lectura del traje de un actor sin crear equipo, identidades ni expedientes."""
import math

from . import espiritu_estado as E

ID = "traje_sigilo"
TRUCO = "traje_sigilo_inagotable"
DURACION = 24 * 60


def ficha(actor):
    equipo = actor.get("equipo_especial") if isinstance(actor, dict) else getattr(actor, "equipo_especial", None)
    traje = equipo.get(ID) if isinstance(equipo, dict) else None
    return traje if isinstance(traje, dict) else {}


def minutos(actor):
    n = ficha(actor).get("minutos")
    return n if type(n) in (float, int) and 0 < n <= DURACION and math.isfinite(n) else 0


def activo(p, actor=None):
    """La protección reside en quien lleva puesto el traje, nunca en el vehículo ni en un observador."""
    actor = getattr(p, "j", None) if actor is None else actor
    return (ficha(actor).get("puesto") is True and not getattr(actor, "muerto", False)
            and minutos(actor) > 0 and E.local(p))
