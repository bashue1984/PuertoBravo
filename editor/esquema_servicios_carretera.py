"""Servicios independientes junto a los comercios de carretera."""
from juego.i18n import tr


def aplicar(esquemas, c):
    esquemas["lugar"]["campos"].append(
        c("servicio_carretera", tr("Servicio independiente de carretera"), "opcion",
          tr("El surtidor y el alojamiento cobran por separado del negocio de comida. Solo se atiende a quien está presente en el servicio."),
          ops=[("", tr("Sin servicio independiente")), ("surtidor", tr("Surtidor de carretera")),
               ("descanso", tr("Alojamiento de carretera"))],
          si=lambda d: d.get("tipo") in ("tienda", "hotel")))
