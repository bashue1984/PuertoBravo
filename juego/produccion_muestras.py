"""Una muestra real del inventario, nunca una copia de la carga temporal."""
import copy
from dataclasses import dataclass

from . import empresa_temporal as ET, movilidad_personal as MP


@dataclass(eq=False)
class Muestra:
    categoria: str
    ident: str
    clase: str
    fuente: object
    valor: object


def muestras(p):
    filas = []
    for ident, arma in p.j.armas.items():
        if ident not in ("punos", "pies") and isinstance(arma, dict):
            filas.append(Muestra("arma", ident, "arma", arma, copy.deepcopy(arma)))
    for clase, categoria, bolsa in (("util", "objeto", p.j.objetos), ("sustancia", "sustancia", p.j.sustancias)):
        for ident, n in bolsa.items():
            if isinstance(n, int) and not isinstance(n, bool) and n > 0:
                filas.append(Muestra(categoria, ident, clase, bolsa, n))
    for cosa in p.j.mochila:
        if isinstance(cosa, dict):
            filas.append(Muestra("objeto", cosa.get("id"), "valor", cosa, copy.deepcopy(cosa)))
    for lote in p.j.encima:
        if (isinstance(lote, dict) and isinstance(lote.get("n"), int) and lote["n"] > 0
                and not lote.get("plato") and (not lote.get("cad") or p.dia <= lote["cad"])):
            filas.append(Muestra("producto", lote.get("id"), "producto", lote, copy.deepcopy(lote)))
    return [x for x in filas if ET.definicion(p, x.categoria, x.ident) is not None]


def vigente(p, m):
    if not isinstance(m, Muestra) or ET.definicion(p, m.categoria, m.ident) is None:
        return False
    if m.clase == "arma":
        return m.ident not in ("punos", "pies") and p.j.armas.get(m.ident) is m.fuente and m.fuente == m.valor
    if m.clase in ("util", "sustancia"):
        bolsa = p.j.objetos if m.clase == "util" else p.j.sustancias
        return (bolsa is m.fuente and bolsa.get(m.ident) == m.valor and m.valor > 0
                and not (m.clase == "util" and m.ident == "jetpack" and MP.activo(p)))
    bolsa = p.j.mochila if m.clase == "valor" else p.j.encima
    return (any(x is m.fuente for x in bolsa) and m.fuente == m.valor
            and (m.clase != "producto" or not m.fuente.get("cad") or p.dia <= m.fuente["cad"]))


def consumir(p, m):
    """Debe llamarse después de revalidar la operación y antes de confirmar su plano."""
    if not vigente(p, m):
        return False
    if m.clase == "arma":
        del p.j.armas[m.ident]
        if p.j.arma == m.ident:
            p.j.arma = "punos"
    elif m.clase in ("util", "sustancia"):
        if m.clase == "util" and m.ident == "jetpack" and m.valor == 1:
            MP._estado(p)["combustible"] = 0.
        if m.valor == 1:
            del m.fuente[m.ident]
        else:
            m.fuente[m.ident] -= 1
    elif m.clase == "valor":
        p.j.mochila[:] = [x for x in p.j.mochila if x is not m.fuente]
    elif m.fuente["n"] == 1:
        p.j.encima[:] = [x for x in p.j.encima if x is not m.fuente]
    else:
        m.fuente["n"] -= 1
    return True
