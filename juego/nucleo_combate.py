"""Adaptadores reales de combate del núcleo, antes de crédito o efectos de daño."""
from . import nucleo_estado as NE, trucos as T


def golpe(p, autor, victima, dano):
    if dano <= 0 or NE.unidos(p, autor, victima):
        return 0.0 if NE.unidos(p, autor, victima) else dano
    enemigo = (not getattr(victima, "inofensivo", False)
               and (getattr(victima, "hostil", False) or getattr(victima, "tipo", None) in ("enemigo", "banda")))
    if (enemigo and NE.compartido(p, autor, "espiritu_letal")
            and p.truco_espiritu() >= T.AJ("espiritu_max")):
        return max(dano, getattr(victima, "salud", 0) + 1)
    return dano
