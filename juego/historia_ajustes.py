"""Parámetros y contenido de las vidas históricas."""
import math

from .ajustes import Ajustes
from .i18n import tr

AJ = Ajustes("historica", {
    "edad": 18, "dias_obra": 30, "precio_obra": 12000, "dias_gestacion": 270,
    "afinidad_cita": 15, "afinidad_pareja": 70, "minutos_cita": 60,
    "afinidad_inicial": 40, "edad_padres_futuro": 36, "distancia_lugar": 25,
}, {
    "nombres_pareja_m": ["Elena"], "nombres_pareja_h": ["Julián"],
    "apellidos_pareja": ["Vidal"], "otros_nombres": ["Teresa", "Gabriel"],
    "otros_apellidos": ["Soler"], "nombres_padres": ["Diego", "Isabel"],
    "finales": ["ncf1", "ncf2", "ncf3", "ncf4", "ncf5", "ncf6", "nce1"],
    "lugares_hogar": ["pb1929_casa_familiar"], "lugares_vecinos": ["pb1929_casa_soler"],
    "hospitales": ["pb1929_hospital"],
})


def numero(clave, minimo=0, maximo=1000000):
    n = AJ(clave)
    return max(minimo, min(maximo, n)) if math.isfinite(n) else AJ._n[clave]


def texto(es, **valores):
    return tr(es).format(**valores)
