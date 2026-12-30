"""Platos servidos con la cosecha de la lonja. Se cobra y se descuenta una sola ración."""
from . import comedor_local, comercio_fauna, venta_marisco as VM
from .i18n import tr


def opciones(p, l, origen, comprar, factor):
    if not comercio_fauna.restaurante(p, l):
        return []

    def carta():
        for ident, nombre, n, importe in VM.ofertas(p):
            precio = max(1, int(importe * factor(p, l)))
            if ident in ("ostra", "mejillon", "vieira", "almeja"):
                plato = tr("Cazuela de {nombre} con hierbas")
            elif ident in VM.MARISCO:
                plato = tr("Arroz con {nombre}")
            else:
                plato = tr("Lomo de {nombre} con patatas")
            yield ident, plato.format(nombre=nombre), n, precio

    cultivo = comedor_local.carta_limitada(
        p, origen, tr("Pescado y marisco de criadero"),
        tr("Platos de las granjas acuícolas mientras queden raciones en la red de restaurantes."),
        tr("Se ha agotado la cosecha. Abastece al restaurante en la lonja."),
        carta, lambda ident: VM.consumir(p, ident), lambda: VM.local(p), comprar)
    return cultivo + comercio_fauna.opciones(p, origen, lambda: factor(p, l))
