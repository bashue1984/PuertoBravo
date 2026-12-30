"""Aplica una cantidad a las cuentas que ya guarda el jugador."""
from . import credito_estudios as CE


def _cuentas(p):
    h = p.hon()
    return ((h, "deuda", max(0, int(h["deuda"]))),
            (h, "embargo", max(0, int(h["embargo"]))),
            (p.j.universidad, CE.CLAVE, CE.saldo(p)))


def saldo(p):
    return sum(n for _, _, n in _cuentas(p))


def abonar(p, importe):
    """Devuelve el sobrante para que el pagador lo entregue en efectivo o en el peculio."""
    resto = max(0, int(importe))
    for cuenta, clave, n in _cuentas(p):
        if not resto:
            break
        if not n:
            continue
        cuota = min(n, resto)
        cuenta[clave] = n - cuota
        if clave == "deuda" and cuota == n:
            cuenta["impagos"] = 0
        resto -= cuota
    return resto
