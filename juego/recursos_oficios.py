"""Parámetros editables para reparto, envases y recuperación."""
import math

from .ajustes import Ajustes


class Recursos(Ajustes):
    def __call__(self, k):
        n = super().__call__(k)
        if not isinstance(n, (int, float)) or isinstance(n, bool) or not math.isfinite(n) or n < 0:
            return self._n[k]
        return min(n, 1000000)


AJ = Recursos("oficios_recursos", {
    "bateria_kwh": 20, "autonomia_m": 45000, "carga_kw": 7, "precio_kwh": .5,
    "radio_carga": 20, "velocidad_reparto": 6, "fianza_envase": 1,
    "hora_salida": 480, "edad_repartidor": 30,
    "reparacion_pct": 20, "componentes_reparacion": 25, "minutos_reparacion": 15,
}, {
    "modelos_electricos": ["flotador_leche"],
    "nombres_reparto": ["Elena", "Gabriel"], "generos_reparto": ["m", "h"],
    "muebles": ["mueble_silla", "mueble_mesa"],
})
