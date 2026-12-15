"""Mejoras permanentes disponibles para una ficha del inventario del juego."""

SIN_SILENCIADOR = ("escopeta", "escopeta_combate", "ametralladora", "minigun", "lanzacohetes", "ballesta")


def pendientes(a, mio):
    """Reglas compartidas por la tienda y el truco, sin modificar el catálogo ni el objeto."""
    if a.get("tipo") != "fuego":
        return ()
    faltan = []
    if not mio.get("silenciador") and a.get("ruido", 2) > 0 and a["id"] not in SIN_SILENCIADOR and not a.get("sin_silenciador"):
        faltan.append("silenciador")
    if not mio.get("ampliado") and a.get("cargador", 0) > 1:
        faltan.append("ampliado")
    return tuple(faltan)
