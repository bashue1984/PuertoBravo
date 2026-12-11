"""Progreso persistente de una infancia jugable."""
import copy

from .subsistemas import Estado


class EstadoInfancia(Estado):
    CAMPOS = (("datos", "infancia", {}),)

    def de_dict(self, d):
        datos = d.get("infancia", {})
        self.datos = copy.deepcopy(datos) if isinstance(datos, dict) else {}
