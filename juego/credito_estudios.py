"""Matrículas y cursos de infancia. Solo se financia el importe que falta en efectivo."""
from . import espiritu_estado as E
from .formato import euros
from . import apoyo_economico as AE
from .i18n import tr
from .menus import Opcion

CLAVE = "deuda_infancia"


def saldo(p):
    expediente = getattr(p.j, "universidad", None)
    n = expediente.get(CLAVE) if isinstance(expediente, dict) else None
    return n if type(n) is int and n > 0 else 0


def financiar(s, precio):
    """Solo lo llama la escuela de infancia, después de comprobar que la clase está disponible."""
    p = s.p
    if (not E.local(p) or not E.puede_actuar(p) or s.datos.get("fase") != "infancia"
            or s.edad >= 18 or s._muerto()):
        return False
    precio = max(0, int(precio))
    if p.j.dinero < precio:
        AE.completar(p, precio)
    efectivo = min(precio, max(0, int(p.j.dinero)))
    if efectivo and not p.pagar_sin_fiar(efectivo):
        return False
    if efectivo < precio:
        p.uni()[CLAVE] = saldo(p) + precio - efectivo
    return True


def amortizar(p, ingreso, *, banco=False):
    """Solo sobre ingresos nuevos. Ni retirar del cajero ni recargar una partida cuenta como ganancia."""
    pendiente = saldo(p)
    if not pendiente or ingreso <= 0 or not E.local(p) or not E.puede_actuar(p):
        return 0
    pago = min(pendiente, int(ingreso), int(p.j.banco if banco else p.j.dinero))
    if pago <= 0:
        return 0
    p.j.universidad[CLAVE] = pendiente - pago
    if banco:
        p.j.banco -= pago
    else:
        p.j.dinero -= pago
    p.decir(tr("Pagas {pago} de tus estudios. Deuda pendiente: {saldo}.").format(
        pago=euros(pago), saldo=euros(pendiente - pago)))
    return pago


def texto(p):
    return tr("Deuda por estudios de infancia: {saldo}").format(saldo=euros(saldo(p)))


def opciones(p, menu):
    if not saldo(p) or not E.local(p):
        return []
    jugador = p.j

    def pagar():
        if (p.j is not jugador or not saldo(p) or not E.local(p) or not E.puede_actuar(p)
                or not p.app.pila or p.app.pila[-1] is not menu()):
            return
        if not amortizar(p, p.j.dinero):
            p.decir(tr("No llevas dinero para pagar tus estudios."), True)
        menu().refrescar(False)

    return [Opcion(lambda: texto(p), pagar,
                   ayuda=tr("El dinero que te falte para estudiar durante la infancia queda a deber sin intereses. Se descuenta de tus premios, ganancias y nóminas, incluido el dinero de los trucos. Intro paga ahora con el efectivo disponible."))]
