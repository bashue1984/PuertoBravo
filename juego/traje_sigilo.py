"""Traje de sigilo de uso personal. Se lleva encima de la ropa, sin sustituirla ni cambiar su estado."""
import math
from itertools import chain

from . import espiritu_estado as E, nucleo_estado as NE, posesion_estado as PE, traje_sigilo_estado as T
from .formato import euros
from .i18n import tr
from .menus import Opcion


def precio(p):
    return max(1, int(p.precio(T.ID, 50)))


def _estrenar(actor):
    if not isinstance(getattr(actor, "equipo_especial", None), dict):
        actor.equipo_especial = {}
    actor.equipo_especial[T.ID] = {"puesto": True, "minutos": T.DURACION}


def comprar_npc(p, q, l, bolsillo):
    """Un cliente de la tienda usa su propia cartera, la misma que para comer o pagar servicios."""
    if (not E.local(p) or q is p.j or q not in p.personas or q.muerto or q.salud <= 0 or q.hostil
            or T.minutos(q) or l.tipo != "ropa" or p.mundo.lugares.get(l.id) is not l
            or q.dist(l.x, l.y) > 2.5 or PE.controlado(p, q)):
        return False
    coste = precio(p)
    dinero = bolsillo.get("dinero")
    if type(dinero) not in (float, int) or not math.isfinite(dinero) or dinero < coste:
        return False
    bolsillo["dinero"] -= coste
    if hasattr(q, "dinero"):
        q.dinero = bolsillo["dinero"]
    _estrenar(q)
    q.necesidades_compras = getattr(q, "necesidades_compras", 0) + 1
    return True


def opciones(p, tienda=None):
    j = p.j
    if not E.local(p) or PE.activa(p) or (tienda is None and not T.minutos(j)):
        return []

    def texto():
        if not T.minutos(j):
            return tr("Comprar y ponerte el traje de sigilo por {precio}").format(precio=euros(precio(p)))
        accion = tr("Quitarte el traje de sigilo") if T.activo(p) else tr("Ponerte el traje de sigilo")
        return tr("{accion}. Autonomía: {minutos} minutos").format(
            accion=accion, minutos=math.ceil(T.minutos(j)))

    def usar():
        menu = p.app.pila[-1] if p.app.pila else None
        if (p.j is not j or not E.local(p) or not E.puede_actuar(p) or PE.activa(p) or j.salud <= 0
                or opcion not in getattr(menu, "opciones", ())):
            return
        if tienda is not None and p.mundo.lugares.get(tienda.id) is not tienda and getattr(p, "_local", None) is not tienda:
            return
        if T.minutos(j):
            traje = T.ficha(j)
            traje["puesto"] = not T.activo(p)
        elif (tienda is None or tienda.tipo != "ropa" or not p.pagar_sin_fiar(precio(p))):
            return
        else:
            _estrenar(j)
        p.son("menu_ok", cat="interfaz")
        menu.refrescar(False)
        p.decir(tr("Traje de sigilo activado.") if T.activo(p) else tr("Traje de sigilo guardado."), True)

    opcion = Opcion(texto, usar, ayuda=tr("Te oculta y evita que dejes huellas dactilares o pisadas. Dura 24 horas de uso. Puedes quitártelo en Inventario, Salud y protección. Cuando se agote, compra otro en una tienda de ropa."))
    return [opcion]


def paso(p, minutos):
    """Usa el tiempo de juego, incluidas las horas saltadas. Un pasajero solo consume una vez."""
    if minutos <= 0 or not math.isfinite(minutos) or not E.local(p):
        return
    vistos = set()
    ocupantes = (q for v in p.vehiculos if not v.muerto
                 for q in chain(getattr(v, "pasajeros", ()), (getattr(v, "conductor", None),)) if q is not None)
    for q in chain((p.j,), p.personas, ocupantes):
        equipo = getattr(q, "equipo_especial", None)
        if (not isinstance(equipo, dict) or T.ID not in equipo or id(q) in vistos
                or getattr(q, "muerto", False) or not T.activo(p, q)):
            continue
        vistos.add(id(q))
        protegido = p.truco_fuente(T.TRUCO) if q is p.j else NE.compartido(p, q, T.TRUCO)
        if protegido:
            continue
        restante = T.minutos(q) - minutos
        if restante > 0:
            equipo[T.ID]["minutos"] = restante
        else:
            del equipo[T.ID]
            if q is p.j:
                p.son("error", cat="interfaz")
                p.decir(tr("El traje de sigilo se ha agotado. Vuelves a ser visible."), True)
