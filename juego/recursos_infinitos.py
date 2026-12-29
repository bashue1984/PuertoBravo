"""Agua de la parcela y suministros de construcción del personaje local.

Las reservas infinitas cubren el coste, nunca crean existencias para la venta.
Las expediciones sí añaden recursos reales, también con los trucos puestos.
"""
from .partida_local import local


MATERIAL = "materiales_obra"
COMPONENTES = "componentes_vehiculo"


def agua(p):
    return local(p) and p.truco("agua_infinita")


def materiales(p):
    return local(p) and p.truco("materiales_infinitos")


def piezas(p):
    return local(p) and p.truco("piezas_infinitas")


def ayuda(p, ident):
    return next((t.get("ayuda", "") for t in p.datos.get("trucos", [])
                 if isinstance(t, dict) and t.get("id") == ident), "")


_RECURSOS = {"agua": (agua, None), "materiales": (materiales, MATERIAL), "piezas": (piezas, COMPONENTES)}


def _cantidad(n):
    return type(n) is int and n >= 0


def _existencias(p, clave):
    if clave == "agua":
        return p.sis.agua_campo.dotacion()
    return p.j.objetos.get(_RECURSOS[clave][1], 0)


def disponible(p, clave):
    """Saldo real, sin sumar lo que cubra un truco."""
    n = _existencias(p, clave)
    return n if _cantidad(n) else 0


def _operacion(p, cantidades, *, abono=False, aplicar=False):
    if not local(p) or not all(_cantidad(n) for n in cantidades):
        return False
    cambios = {}
    for clave, n in zip(_RECURSOS, cantidades, strict=True):
        ilimitado, objeto = _RECURSOS[clave]
        if not n or not abono and ilimitado(p):
            continue
        saldo = _existencias(p, clave)
        if not _cantidad(saldo) or not abono and saldo < n:
            return False
        cambios[objeto] = saldo + n if abono else saldo - n
    if aplicar:
        for objeto, n in cambios.items():
            if objeto is None:
                p.j.agua_campo.dotacion = n
            else:
                p.j.objetos[objeto] = n
    return True


def hay(p, *, agua=0, materiales=0, piezas=0):
    return _operacion(p, (agua, materiales, piezas))


def gastar(p, *, agua=0, materiales=0, piezas=0):
    """Verifica de nuevo todos los costes antes de tocar la primera reserva."""
    return _operacion(p, (agua, materiales, piezas), aplicar=True)


def abastecer(p, *, agua=0, materiales=0, piezas=0):
    return _operacion(p, (agua, materiales, piezas), abono=True, aplicar=True)
