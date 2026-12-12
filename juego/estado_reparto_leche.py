"""Cuentas del reparto y contrato personal, sin referencias a objetos de ejecución."""
import copy

from .subsistemas import Estado


class EstadoRepartoLeche(Estado):
    CAMPOS = (("datos", "reparto_leche_datos", {}),)

    def de_dict(self, d):
        datos = d.get("reparto_leche_datos", {})
        self.datos = copy.deepcopy(datos) if isinstance(datos, dict) else {"_invalido": True}
