"""Identidad de raciones y conservación de comida caducada; sin efectos de combate."""
from . import defensa_propia


def activo(p):
    return defensa_propia.local(p) and bool(p.cfg["comida_peligrosa"])


def alimento(p, lote):
    info = p.lote_info(lote) if isinstance(lote, dict) else None
    return bool(info and not info.get("aseo") and not info.get("perfume")
                and not (info.get("cafeina") and not info.get("hambre") and not info.get("sed") and not info.get("bebida")))


def caducado(p, lote):
    return bool(lote.get("cad") and p.dia > int(lote["cad"]))


def conservar(p, lote):
    return activo(p) and alimento(p, lote)


def alterada(lote):
    marca = lote.get("comida_alterada")
    return isinstance(marca, dict) and isinstance(marca.get("id"), str) and bool(marca["id"])


def maldita(lote):
    return alterada(lote) and lote["comida_alterada"].get("tipo") == "maldicion_brava"


def envenenado(lote):
    return alterada(lote) and not maldita(lote)
