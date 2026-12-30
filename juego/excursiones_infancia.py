"""Salidas escolares con un catálogo cerrado, sin abrir los locales del mundo adulto."""
from . import colecciones_vivas as CV, conservacion_urbana as CU, estado_redes as ER
from . import ferias_vivas as FV, juguetes_infancia
from .i18n import tr


MUSEOS = {"visita_" + k: k for k in CV.CENTROS}
FERIAS = {"visita_" + k: k for k in FV.FIJOS + FV.GIRA}


def habilitada(s, ident):
    p = s.p
    if ident in MUSEOS:
        return ER.disponible(p) and p.cfg["colecciones_vivas"]
    if ident in FERIAS:
        return ER.disponible(p) and p.cfg["ferias_vivas"]
    if ident == juguetes_infancia.ID:
        return ER.disponible(p)
    return True


def abierta(s, p, ident):
    if not habilitada(s, ident):
        return False
    if ident in MUSEOS:
        k = MUSEOS[ident]
        return CU.abierto(p, k) and k in CV.destinos(p)
    if ident in FERIAS:
        k = FERIAS[ident]
        return CU.abierto(p, FV.solar(p.dia, k)) and k in FV.cartelera(p)
    if ident == juguetes_infancia.ID:
        return juguetes_infancia.disponible(s)
    return True


def confirmar(s, ident):
    """Solo al completarse la salida, una vez por actividad y año, sin otro avance del reloj."""
    p = s.p
    if ident in MUSEOS:
        k = MUSEOS[ident]
        centro = CV.destinos(p)[k]
        visitas = ER.zona(p).setdefault("visitas_escolares", {})
        n = visitas.get(k, 0)
        m = centro["muestras"][n % len(centro["muestras"])]
        visitas[k] = n + 1
        p.son(m["sonido"], cat="interfaz", vol=.45)
        return tr(m["nombre"]) + ". " + tr(m["texto"])
    if ident in FERIAS:
        return FV.infancia(p, FERIAS[ident])
    if ident == juguetes_infancia.ID:
        return juguetes_infancia.excursion(s)
    return ""
