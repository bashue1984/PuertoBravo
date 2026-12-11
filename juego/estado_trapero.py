"""Estado persistente del trapero: caja y existencias del mundo, no copias del jugador."""
import copy

from .subsistemas import Estado


class EstadoTrapero(Estado):
    CAMPOS = (("datos", "trapero_datos", {}),)

    def de_dict(self, d):
        # Un estado mal formado se conserva para rechazarlo; nunca reinicia la caja.
        self.datos = copy.deepcopy(d.get("trapero_datos", {}))
