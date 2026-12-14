"""Catálogo de planos y anexos de producción; las definiciones originales no cambian."""
import math

from . import empresa_temporal as ET, espiritu_estado as E, epocas
from . import negocio_legalidad as NL
from .ajustes import Ajustes
from .i18n import tr

AJ = Ajustes("produccion_objetos", {
    "instalacion_precio": 5000, "instalacion_horas": 4, "banco_precio": 3000, "banco_horas": 2,
    "muestra_precio": 250, "muestra_horas": 1,
    "material_precio": 5, "material_tope": 10000, "lote_tope": 100,
    "material_valor": 50, "material_maximo": 1000, "horas_unidad": 1,
    "arma_material": 5, "arma_horas": 6,
})


def activo(p):
    return E.local(p) and p.cfg["produccion_temporal"]


def propio(p, l):
    return (l is not None and p.lugares.get(l.id) is l
            and (l.id in p.j.propiedades or l.id in p.imp()["locales"]
                 or p.j.locales.get(l.id, {}).get("modo") == "propio"))


def taller(p, l):
    if l is None:
        return None
    d = ET.consultar(p).get("talleres", {}).get(l.id)
    return d if isinstance(d, dict) and d.get("epoca") == ("1929" if epocas.de_lugar(p, l) == 1929 else "presente") else None


def anexo_armas(p, l):
    d = taller(p, l)
    return bool(d and d.get("armas") and activo(p) and propio(p, l) and epocas.de_aqui(p, l))


def anexos_armas(p):
    if not activo(p):
        return []
    return [l for ident in ET.consultar(p).get("talleres", {})
            if (l := p.lugares.get(ident)) is not None and anexo_armas(p, l)]


def lugar_armas(p, l):
    return (l is not None and p.lugares.get(l.id) is l and propio(p, l) and not NL.legalizado(p, l)
            and epocas.de_aqui(p, l) and (l.tipo == "taller_armas" or anexo_armas(p, l)))


def receta(p, categoria, ident):
    d = ET.definicion(p, categoria, ident)
    if categoria not in ("objeto", "producto", "arma") or d is None or categoria == "arma" and ident in ("punos", "pies"):
        return None
    fila = next((x for x in p.datos.get("recetas_produccion_objetos", [])
                 if x.get("categoria") == categoria and x.get("objeto") == ident), None)
    if fila is not None:
        material, horas = fila.get("material"), fila.get("horas")
    elif categoria == "arma":
        material, horas = AJ.entero("arma_material"), AJ("arma_horas")
    else:
        valor = d.get("precio", d.get("valor", 1))
        if not isinstance(valor, (int, float)) or not math.isfinite(valor):
            return None
        material = min(AJ.entero("material_maximo"), max(1, math.ceil(valor / AJ("material_valor"))))
        horas = AJ("horas_unidad")
    if (isinstance(material, bool) or not isinstance(material, int) or material <= 0
            or isinstance(horas, bool) or not isinstance(horas, (int, float))
            or not math.isfinite(horas) or horas <= 0):
        return None
    return {"id": ident, "categoria": tr("planos compartidos"), "material": material, "horas": horas}


def modelos_nuevos(p, existentes):
    if not activo(p):
        return []
    ids = {x["id"] for x in existentes}
    return [r for ident in p.armas_d if ident not in ("punos", "pies") and ident not in ids
            and ET.conocido(p, "arma", ident) and (r := receta(p, "arma", ident))]


def disponible_arma(p, ident):
    d = p.armas_d.get(ident)
    return d is not None and (not activo(p) or epocas.se_vende_aqui(p, d, "arma"))
