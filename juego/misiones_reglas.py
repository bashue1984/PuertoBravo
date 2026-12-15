"""Reglas puras de las misiones, sus condiciones y sus recompensas."""
from .i18n import tr


KARMA_MAX = 100                  # «karma» de una recompensa: cuánto cambia tu prestigio entre los vecinos, de -100 a 100


def karma_de(r):
    """El karma de una recompensa, con su signo y dentro de los topes; 0 si no tiene o no es un número."""
    try:
        return max(-KARMA_MAX, min(KARMA_MAX, float((r or {}).get("karma") or 0)))
    except (TypeError, ValueError):
        return 0.0


def paso_seguro(pasos, k):
    """¿Se puede poner un punto de control al empezar el paso k? No, si a esas alturas llevas un vehículo de la misión
    que todavía hay que entregar: al volver, ese vehículo ya no existiría."""
    pendiente = False
    for p in pasos[:k]:
        if p["tipo"] == "robar":
            pendiente = True
        elif p["tipo"] == "entregar":
            pendiente = False
    return not pendiente


def tiempo_limite(seg):
    """El tiempo de un paso dicho con palabras: «dos minutos y medio» se queda en «2 minutos y 30 segundos»."""
    m, sg = divmod(int(round(seg)), 60)
    if not m:
        return tr('{s} segundos').format(s=sg)
    if not sg:
        return tr('un minuto') if m == 1 else tr('{m} minutos').format(m=m)
    return tr('un minuto y {s} segundos').format(s=sg) if m == 1 else tr('{m} minutos y {s} segundos').format(m=m, s=sg)


def pares_cruce(valor):
    """«concejal:1, trono:3», o una lista de eso, como pares (decisión, opción). Lo que no se entienda, se salta."""
    if not valor:
        return []
    trozos = valor.replace(";", ",").split(",") if isinstance(valor, str) else list(valor)
    pares = []
    for t in trozos:
        try:
            c, o = str(t).split(":")
            if c.strip():
                pares.append((c.strip(), int(o)))
        except ValueError:
            continue
    return pares


def grupos_alguna(valor):
    """«fd2 fd3 fd4; vd2 vd3», o una lista de listas: de cada grupo hay que haber completado al menos una misión."""
    if not valor:
        return []
    if isinstance(valor, str):
        return [g.split() for g in valor.split(";") if g.split()]
    return [g.split() if isinstance(g, str) else list(g) for g in valor if g]
