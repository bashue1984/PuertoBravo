"""Cuidados voluntarios de mayores del protagonista actual."""
import copy

from .subsistemas import Estado


class EstadoCuidadosMayores(Estado):
    CAMPOS = (("datos", "cuidados_mayores_datos", {}),)

    def de_dict(self, d):
        valor = d.get("cuidados_mayores_datos", {})
        self.datos = copy.deepcopy(valor) if isinstance(valor, dict) else {}
