"""Un inventario de mano para las dos vidas de una misma línea temporal."""
from . import carga_epocas


def compartir(p, origen, destino, dia):
    """Opera en la copia provisional de ambas fichas, antes de activar la nueva.

    Las piezas empaquetadas ya no están aquí. El manifiesto, las cajas de las
    casas y los saldos personales siguen sus propias reglas. El motor guarda
    el combustible del propulsor en Partida, compartida por ambas vidas.
    """
    for clave in ("objetos", "sustancias"):
        bolsa = destino.setdefault(clave, {})
        for ident, n in list(origen.get(clave, {}).items()):
            if n <= 0 or (ident == "jetpack" and bolsa.get(ident)):
                continue
            bolsa[ident] = bolsa.get(ident, 0) + n
            del origen[clave][ident]
    for pieza in origen.get("encima", []):
        carga_epocas._caducidad(p, {"tipo": "producto", "datos": pieza}, {"dia": dia})
    for clave in ("mochila", "encima", "pescado"):
        destino.setdefault(clave, []).extend(origen.pop(clave, []))
        origen[clave] = []
    for clave in ("material", "paracaidas"):
        destino[clave] = destino.get(clave, 0) + origen.get(clave, 0)
        origen[clave] = 0
    for clave in ("mochila_grande", "equipo_buceo"):
        if origen.get(clave) and not destino.get(clave):
            destino[clave], origen[clave] = True, False
    # El inventario admite una ficha por modelo. Con dos ejemplares, cada
    # vida conserva el suyo con sus propios datos en vez de sobrescribirlo.
    equipo = destino["armas"]
    for ident, datos in list(origen["armas"].items()):
        if ident in ("punos", "pies") or ident in equipo:
            continue
        equipo[ident] = datos
        del origen["armas"][ident]
        for clave, vacio in (("arma", "punos"), ("arma_guardada", "")):
            if origen.get(clave) == ident:
                destino[clave], origen[clave] = ident, vacio
