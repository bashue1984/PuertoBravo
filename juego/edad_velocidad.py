"""Ajuste compartido de edad: no adelanta el reloj ni cambia una condena."""
import math

from .menus import Opcion
from .i18n import tr

PREAJUSTES = (.01, .1, 1.0, 12.0, 365.0, 3650.0)


def numero(valor, defecto=1.0):
    try:
        n = float(valor)
        return n if math.isfinite(n) else defecto
    except (ValueError, TypeError, OverflowError):
        return defecto


def velocidad(p):
    d = getattr(getattr(getattr(p, "j", None), "infancia", None), "datos", {})
    if d.get("inicio_prision") and d.get("fase") == "infancia":
        return 1.0
    return min(3650., max(.01, numero(p.cfg["velocidad_edad"])))


def cambiar(app, direccion):
    actual = min(range(len(PREAJUSTES)),
                 key=lambda n: abs(PREAJUSTES[n] - numero(app.cfg["velocidad_edad"])))
    app.cfg["velocidad_edad"] = PREAJUSTES[(actual + (1 if direccion > 0 else -1)) % len(PREAJUSTES)]


def _cuerpo(j):
    d = getattr(j, "ciclo_vida", None)
    return d.get("jugador") if isinstance(d, dict) else None


def _firma(p):
    return getattr(getattr(getattr(p, "sis", None), "posesion", None), "generacion", None)


def opcion(p, pantalla, valida=None):
    # La cárcel ordinaria puede abrirse antes del primer paso del ciclo vital.
    # Se carga aquí para no introducir C/NN en los imports iniciales del menú.
    from . import ciclo_vida
    j, cuerpo, firma = p.j, ciclo_vida.cuerpo(p), _firma(p)
    ident = cuerpo.get("id") if isinstance(cuerpo, dict) else None

    def ajustar(direccion):
        actual = _cuerpo(p.j)
        if (p.app.partida is not p or p.j is not j or actual is not cuerpo
                or isinstance(actual, dict) and actual.get("id") != ident
                or _firma(p) != firma or getattr(p, "en_servidor", False)
                or not p.app.pila or p.app.pila[-1] is not pantalla()
                or valida is not None and not valida()):
            return False
        cambiar(p.app, direccion)
        return True

    return Opcion(lambda: tr("Velocidad de envejecimiento: {valor}").format(valor=velocidad(p)),
                  ajuste=ajustar,
                  ayuda=tr("Izquierda y derecha cambian cuánto envejecen las personas por cada día del calendario. "
                           "1.0 significa un día de edad por cada día de calendario: envejecimiento normal. "
                           "Este ajuste no adelanta el reloj ni cumple la condena. La inmortalidad conserva su efecto."))
