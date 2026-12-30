"""Recetas y precios de la red de comercios."""
from juego.i18n import tr


def aplicar(esquemas, secciones):
    titulo = tr("Fábricas y tiendas locales")
    campos = []
    for k, e, ayuda in (
        ("id", tr("Producto"), tr("Usa un identificador único de producto.")),
        ("nombre", tr("Nombre"), tr("Nombre anunciado en el mostrador.")),
        ("planta", tr("Fábrica"), tr("Usa la clave de una planta existente.")),
        ("grupo", tr("Sección"), tr("Determina en qué tienda aparece.")),
        ("materiales", tr("Materias primas"), tr("Un identificador por unidad. Repite para gastar varias.")),
    ):
        campos.append(dict(k=k, e=e, t="textos" if k == "materiales" else "texto", req=True, ayuda=ayuda))
    for k, e, v in (
        ("desde", tr("Primer año"), 1850),
        ("unidades", tr("Producción por tanda"), 2),
        ("precio", tr("Precio de venta al público"), 40),
        ("coste", tr("Coste de la planta"), 2500),
    ):
        campos.append(dict(k=k, e=e, t="entero", minimo=-1000000 if k == "desde" else 1, maximo=1000000, defecto=v, req=True, ayuda=e))
    esquemas["industria"] = dict(titulo=titulo, campos=campos)
    secciones.append(("industrias", titulo, "industria"))
