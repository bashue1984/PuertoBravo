"""Áreas de carretera con una propiedad y una caja comunes."""
from juego.i18n import tr


def aplicar(esquemas, secciones):
    esquemas["area_servicio"] = {
        "titulo": tr("Área de servicio completa"),
        "resumen": lambda d: d.get("id", ""),
        "campos": [
            dict(k="id", e=tr("Identificador"), t="texto", req=True),
            dict(k="negocio", e=tr("Mostrador principal y propietario"), t="ref", ref="lugar", req=True),
            dict(k="instalaciones", e=tr("Instalaciones de la misma área"), t="refs", ref="lugar", req=True),
            dict(k="oficios", e=tr("Identificadores de los oficios del área"), t="textos", req=True),
        ],
    }
    secciones.append(("areas_servicio", tr("Áreas de servicio completas"), "area_servicio"))

    secciones.append(("oficios_jugados_carretera", tr("Oficios de las áreas de servicio"), "oficio_jugado"))
