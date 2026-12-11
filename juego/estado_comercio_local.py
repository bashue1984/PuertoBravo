"""Existencias y caja del mundo: sobreviven a los cambios de protagonista."""
import copy

from .subsistemas import Estado


class EstadoComercioLocal(Estado):
    CAMPOS = (("datos", "comercio_local_datos", {}),)

    def de_dict(self, d):
        datos = d.get("comercio_local_datos", {})
        self.datos = copy.deepcopy(datos) if isinstance(datos, dict) else {}
