"""Consultas de catálogo sin cargar el mundo ni crear talleres."""
import math

from . import empresa_temporal as ET, espiritu_estado as E
from .i18n import tr


def numero(d, clave, defecto=0):
    n = d.get(clave, defecto)
    return n if isinstance(n, (int, float)) and not isinstance(n, bool) and math.isfinite(n) and n >= 0 else defecto


def recetas(p):
    return [r for r in p.datos.get("produccion_sustancias", [])
            if isinstance(r, dict) and isinstance(r.get("sustancia"), str) and r.get("id")]


def receta(p, ident):
    return next((r for r in recetas(p) if r["sustancia"] == ident), None)


def epoca(p):
    return "1929" if getattr(p.mundo, "epoca", None) == 1929 else "presente"


def disponible(p, sustancia):
    r = receta(p, sustancia.get("id"))
    return (r is None or E.local(p) and
            (epoca(p) == str(r.get("epoca")) or ET.conocido(p, "sustancia", sustancia["id"])))


def habilitada(p, sustancia):
    return (p.cfg["produccion_sustancias_historicas"] and p.modo_adulto()
            and receta(p, sustancia.get("id")) is not None and disponible(p, sustancia))


def fabricable(p, sustancia):
    return E.puede_actuar(p) and habilitada(p, sustancia)


def opciones(si_no):
    return [si_no("produccion_sustancias_historicas", tr("Producción histórica de sustancias"),
        tr("Permite los lotes abstractos en laboratorios y el trabajo de boticarios adultos en 1929. Los materiales, el dinero y las existencias son finitos. Un lote realmente terminado deja su descubrimiento en las épocas conectadas. No contiene recetas reales."))]


