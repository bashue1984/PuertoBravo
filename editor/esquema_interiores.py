"""Puertas y plantas de un edificio que conservan su ubicación al guardar."""
from juego.i18n import tr


def aplicar(esquemas, c, tipos_lugar):
    mapa = esquemas["mapa"]["campos"]
    tipo = next(x for x in mapa if x["k"] == "tipo")
    tipo["ops"].append(("interior", tr("Interior permanente")))
    mapa.extend([
        c("sin_conexion", tr("Solo en partidas locales"), "si_no",
          tr("No se publica en el mundo del servidor ni cambia su huella. Sus lugares se excluyen también.")),
        c("localidad", tr("Localidad a la que pertenece el interior"), "ref",
          tr("Las plantas del mismo edificio pertenecen a la localidad exterior. Cruzarlas no termina un trabajo de esa localidad."),
          ref="mapa", si=lambda d: d.get("tipo") == "interior"),
        c("edificio_id", tr("Entrada principal del edificio"), "ref",
          tr("El lugar exterior que identifica este edificio y su horario."),
          ref="lugar", si=lambda d: d.get("tipo") == "interior"),
    ])
    esquemas["lugar"]["campos"].extend([
        c("sin_conexion", tr("Solo en partidas locales"), "si_no",
          tr("Este lugar no se publica en el mundo del servidor ni cambia su huella.")),
        c("puerta_interior", tr("Puerta de un interior permanente"), "si_no",
          tr("Une dos puertas reales con lugar de llegada. Las escaleras, el ascensor y la salida siguen disponibles tras el cierre."),
          si=lambda d: d.get("tipo") == "salida" and d.get("a_pie")),
        c("codigo_puerta", tr("Código de la puerta exterior"), "texto",
          tr("Cuatro cifras de juego. F1 las lee en el teclado de la entrada. Deja el campo vacío para una puerta normal. La salida siempre queda libre."),
          si=lambda d: d.get("tipo") == "salida" and d.get("puerta_interior")),
        c("edificio_id", tr("Entrada principal del edificio"), "ref",
          tr("El lugar exterior que identifica este edificio y su horario."), ref="lugar"),
        c("horario_tipo", tr("Usar el horario de este tipo de local"), "opcion",
          tr("Vacío: usa el tipo del lugar. Permite que una entrada conserve su función de puerta y tenga horario de comercio."),
          ops=tipos_lugar),
    ])
