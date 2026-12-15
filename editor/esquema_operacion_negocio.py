"""Mercancía comercial por clase de negocio y partida de entrega."""
from juego.i18n import tr
from .esquema_infancia import c


def aplicar(esquemas, secciones):
    titulo = tr("Mercancía de negocios reconvertidos")
    esquemas["operacion_negocio"] = {
        "titulo": titulo,
        "resumen": lambda d: d.get("nombre") or d.get("id", ""),
        "campos": [
            c("id", tr("Tipo de establecimiento o general"), req=True),
            c("nombre", tr("Nombre del lote"), req=True),
            c("coste", tr("Coste por lote"), "entero", minimo=1, req=True),
            c("venta", tr("Precio de venta por lote"), "entero", minimo=1, req=True),
        ],
    }
    secciones.append(("operacion_negocio", titulo, "operacion_negocio"))
