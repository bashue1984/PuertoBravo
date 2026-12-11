"""Actividades públicas y de mayores en edificios y espacios existentes."""
from juego.i18n import tr


def c(k, e, t="texto", **kw):
    return dict(k=k, e=e, t=t, **kw)


def aplicar(esquemas, secciones):
    esquemas["actividad_mayores"] = {
        "titulo": tr("Actividad pública o para mayores"),
        "resumen": lambda d: d.get("nombre") or d.get("id", ""),
        "campos": [
            c("id", tr("Identificador"), req=True),
            c("tipo", tr("Clase de actividad"), "opcion", req=True, ops=[
                ("tertulia", tr("Conversación")), ("paseo", tr("Descanso en el parque")),
                ("comida", tr("Comida gratuita")), ("mesa", tr("Juego de mesa nativo"))]),
            c("lugares", tr("Lugares existentes"), "textos", req=True),
            c("edad_min", tr("Edad mínima de participación"), "decimal", minimo=18, maximo=150,
              ayuda=tr("Sin indicar: 65 años. Las tertulias y el parque admiten adultos desde los 18; comida gratuita y juegos de mayores conservan el mínimo de 65.")),
            c("juego", tr("Identificador del juego de mesa")),
            c("nombre", tr("Nombre"), req=True), c("nombre_en", tr("Nombre en inglés")),
            c("ayuda", tr("Ayuda"), "largo"), c("ayuda_en", tr("Ayuda en inglés"), "largo"),
            c("texto", tr("Resultado"), "largo"), c("texto_en", tr("Resultado en inglés"), "largo"),
            c("minutos", tr("Minutos del mundo"), "entero", minimo=0, maximo=1440,
              ayuda=tr("Cero solo para juegos de mesa, que conservan sus propias reglas.")),
            c("animo", tr("Mejora del ánimo"), "decimal", minimo=0, maximo=100),
            c("hambre", tr("Hambre que quita"), "decimal", minimo=0, maximo=100),
            c("sed", tr("Sed que quita"), "decimal", minimo=0, maximo=100),
        ],
    }
    if not any(k == "actividades_mayores" for k, _, _ in secciones):
        secciones.append(("actividades_mayores", tr("Actividades públicas y de mayores"), "actividad_mayores"))
