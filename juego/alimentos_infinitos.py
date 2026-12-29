"""Reservas del jugador local. Cada lote conserva su identidad y su cantidad real."""
from . import comida_lotes as CL, espiritu_estado as EE, infancia_pertenencias as IP, pacifismo
from .partida_local import local


TRUCO = "alimentos_infinitos"


def activo(p):
    return local(p) and p.truco(TRUCO)


def propio(p, lotes):
    return lotes is p.j.encima or any(lotes is lista for lista in p.j.despensa.values())


def cubre(p, lote):
    """Evita extender la reserva a la bolsa de un NPC o a una ración entregada."""
    if not activo(p) or not CL.alimento(p, lote):
        return False
    return any(x is lote for lotes in (p.j.encima, *p.j.despensa.values())
               if isinstance(lotes, list) for x in lotes)


def estados(p):
    if (not activo(p) or not EE.puede_actuar(p) or IP.menor(p)
            or p.sis.infancia.activa() or p.j.salud <= 0):
        return ()
    if pacifismo.activo(p) or not p.sis.comida_peligrosa.permitido():
        return ("fresca",)
    return ("fresca", "podrida", "envenenada", "ambas")


def lote(p, producto, estado="fresca"):
    """Una unidad nativa. Ni las marcas ni el lote dependen del menú que se abrió."""
    if estado not in estados(p) or p.producto(producto.get("id")) != producto:
        return None
    racion = p._lote_de(producto)
    if not CL.alimento(p, racion):
        return None
    if estado in ("podrida", "ambas"):
        racion["cad"] = int(p.dia) - 1 or -1
    if estado in ("envenenada", "ambas"):
        p.sis.comida_peligrosa.marcar(racion)
    return racion


def gastar(p, lotes, lote, cantidad=1):
    """Come, comparte o lanza una porción sin multiplicar las existencias físicas."""
    if activo(p) and propio(p, lotes) and CL.alimento(p, lote):
        return
    lote["n"] = int(lote["n"]) - cantidad
    if lote["n"] <= 0:
        lotes.remove(lote)


def reiniciar_dia(p):
    """El cambio de época mueve el calendario sin transcurrir días de consumo."""
    d = getattr(p.j, "trucos", None)
    if d and TRUCO in d.get("activos", ()):
        d["alimentos_dia"] = p.dia


def dia(p):
    """Desplaza los vencimientos por los días de juego, sin rejuvenecer lo podrido."""
    d = getattr(p.j, "trucos", None)
    if not d or TRUCO not in d.get("activos", ()):
        return
    antes = d.get("alimentos_dia", p.dia)
    d["alimentos_dia"] = p.dia
    if not isinstance(antes, int) or p.dia <= antes or not activo(p):
        return
    for lotes in (p.j.encima, *p.j.despensa.values()):
        if not isinstance(lotes, list):
            continue
        for x in lotes:
            cad = x.get("cad") if isinstance(x, dict) else None
            if isinstance(cad, int) and cad > 0 and cad >= antes and CL.alimento(p, x):
                x["cad"] += p.dia - antes
