"""Progreso persistente de una infancia jugable."""
import copy

from .subsistemas import Estado


class EstadoInfancia(Estado):
    CAMPOS = (("datos", "infancia_datos", {}),)

    def de_dict(self, d):
        datos = d.get("infancia_datos", {})
        self.datos = copy.deepcopy(datos) if isinstance(datos, dict) else {}


def activa(p):
    estado = getattr(getattr(p, "j", None), "infancia", None)
    datos = getattr(estado, "datos", None)
    return isinstance(datos, dict) and datos.get("fase") in ("infancia", "transicion")


def prision(p):
    estado = getattr(getattr(p, "j", None), "infancia", None)
    datos = getattr(estado, "datos", None)
    return isinstance(datos, dict) and datos.get("fase") == "prision"


def en_curso(p):
    """El prólogo adulto también mantiene el calendario vital, sin bloquear controles."""
    return activa(p) or prision(p)


def prision_jugable(p):
    """Solo el recorrido de la condena vigente, sin saltos de tiempo ni menús caducados."""
    s = getattr(p, "_combate_interior", None)
    return bool(prision(p) and getattr(s, "prologo", False) and getattr(s, "ingreso", None) is not None
                and not p.j.infancia.datos.get("prision_rapida")
                and p.app.pila and s.vigente_en(p.app.pila[-1]))
