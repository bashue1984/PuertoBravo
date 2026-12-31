"""Uso personal de existencias del jugador, sin afectar compras, ventas ni entregas."""


def conservar(p):
    return p.truco("consumibles_infinitos")


def usar(p, clave, bolsa="objetos"):
    """Exige una unidad incluso con el truco. No repone ni crea existencias."""
    inventario = getattr(p.j, bolsa)
    cantidad = int(inventario.get(clave, 0) or 0)
    if cantidad <= 0:
        return False
    if not conservar(p):
        inventario[clave] = cantidad - 1
    return True
