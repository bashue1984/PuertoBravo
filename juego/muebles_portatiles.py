"""Estado físico de muebles portátiles; los instalados siguen en su casa."""
import math

from .recursos_oficios import AJ


def es_mueble(x):
    return isinstance(x, dict) and x.get("id") in AJ.lista("muebles")


def condicion(x):
    n = x.get("condicion", 100)
    return max(0., min(100., n)) if isinstance(n, (int, float)) and not isinstance(n, bool) and math.isfinite(n) else 0.


def factor(x):
    return condicion(x) / 100 if es_mueble(x) else 1.
