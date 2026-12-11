"""Progreso persistente de una infancia jugable."""
import copy

from .subsistemas import Estado


class EstadoInfancia(Estado):
    CAMPOS = (("datos", "infancia", {}),)

    def de_dict(self, d):
        datos = d.get("infancia", {})
        self.datos = copy.deepcopy(datos) if isinstance(datos, dict) else {}


def activa(p):
    estado = getattr(getattr(p, "j", None), "infancia", None)
    datos = getattr(estado, "datos", None)
    return isinstance(datos, dict) and datos.get("fase") in ("infancia", "transicion")
