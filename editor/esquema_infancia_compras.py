"""Destinos y lista positiva de comida para las compras narradas en familia."""
from juego.i18n import tr


def aplicar(esquemas, secciones):
    esquemas["compra_infancia"] = {
        "titulo": tr("Compra acompañada durante la infancia"),
        "resumen": lambda d: d.get("id", ""),
        "campos": [
            dict(k="id", e=tr("Actividad infantil correspondiente"), t="ref", ref="actividad_infancia", req=True),
            dict(k="lugar", e=tr("Lugar de la compra"), t="ref", ref="lugar", req=True),
            dict(k="servicio", e=tr("Mostrador existente"), t="ref", ref="comercio_historico", req=True),
            dict(k="productos", e=tr("Comida permitida"), t="refs", ref="producto", req=True,
                 ayuda=tr("Lista positiva de alimentos sin alcohol, cafeína ni efectos restringidos. Solo permite compras para llevar, con existencias y precios del mostrador real.")),
        ],
    }
    if not any(k == "infancia_compras" for k, _, _ in secciones):
        secciones.append(("infancia_compras", tr("Infancia: compras acompañadas"), "compra_infancia"))
