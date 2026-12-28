"""La calidad viaja con cada unidad real, también al guardar, perder o trasladar mercancía."""
from . import espiritu_estado as E, infancia_pertenencias as IP, pacifismo
from .i18n import tr


PREFIJO = "ultra:"


def permitido(p):
    return p.modo_adulto() and E.puede_actuar(p) and not IP.menor(p)


def activo(p):
    return E.local(p) and p.truco("laboratorio_ultra") and not pacifismo.activo(p) and permitido(p)


def clave(ident):
    return PREFIJO + ident


def buscar(catalogo, ident):
    """El catálogo original tiene prioridad. No se añade mercancía a las tiendas o a los sorteos."""
    original = next((s for s in catalogo if s["id"] == ident), None)
    if original is not None or not isinstance(ident, str) or not ident.startswith(PREFIJO):
        return original
    base = ident[len(PREFIJO):]
    origen = next((s for s in catalogo if s["id"] == base and not s.get("legal")), None)
    if origen is None:
        return None
    return dict(origen, id=ident, base_ultra=base,
                nombre=tr("{nombre} de calidad ultra").format(nombre=origen["nombre"]))


def existencias(p):
    """Solo muestra variantes que están en la mochila, sin comprar ni clonar una tanda."""
    catalogo = p.dato_adulto("sustancias")
    for s in catalogo:
        yield s
        ident = clave(s["id"])
        if p.j.sustancias.get(ident, 0) > 0:
            variante = buscar(catalogo, ident)
            if variante and variante.get("base_ultra"):
                yield variante


def precio(p, s, normal):
    # Primero se redondea la venta normal, igual que en una partida antigua.
    return normal * 2 if s.get("base_ultra") and activo(p) else normal


def precio_proveedor(p, s, lugar):
    referencia, _ = p.precio_sustancia(s["id"], lugar)
    return precio(p, s, int(referencia * .85))
