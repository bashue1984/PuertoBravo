"""Compra que lleva un NPC: lotes nativos dentro de su bolsillo finito."""
import copy
import math


CLAVE = "compra_lotes"


def guardados(q):
    b = getattr(q, "tr_bolsillo", None)
    return b.get(CLAVE, []) if isinstance(b, dict) else []


def cantidad(lotes):
    if not isinstance(lotes, list):
        return None
    total = 0
    for lote in lotes:
        n = lote.get("n", 1) if isinstance(lote, dict) else 1
        if not isinstance(n, int) or isinstance(n, bool) or n < 0:
            return None
        total += n
    return total


def valido(p, lote):
    """Lo desconocido se conserva; no se convierte en un producto inventado."""
    if (not isinstance(lote, dict) or not isinstance(lote.get("n"), int) or isinstance(lote["n"], bool)
            or lote["n"] <= 0 or not isinstance(lote.get("cad", 0), int)
            or isinstance(lote.get("cad", 0), bool) or lote.get("cad", 0) < 0):
        return False
    for k in ("hambre", "sed", "salud", "animo"):
        n = lote.get(k, 0)
        if not isinstance(n, (int, float)) or isinstance(n, bool) or not math.isfinite(n):
            return False
    return p.lote_info(lote) is not None


def meter(p, lotes, lote):
    """La unión nativa no inspecciona registros de mods que no reconoce."""
    conocidos = [x for x in lotes if valido(p, x)]
    anterior = len(conocidos)
    p._meter(conocidos, lote)
    if len(conocidos) > anterior:
        lotes.append(conocidos[-1])


def separar(p, lotes):
    if not isinstance(lotes, list):
        return [], lotes
    validos, restantes = [], []
    for lote in lotes:
        (validos if valido(p, lote) else restantes).append(copy.deepcopy(lote))
    return validos, restantes
