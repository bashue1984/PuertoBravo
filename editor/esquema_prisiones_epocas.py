"""Prisiones locales de los capítulos, años de guerra y sectores de Meridiano."""
from juego.i18n import tr


def aplicar(esquemas, secciones):
    nombre = tr("Prisión de época")
    esquemas["prision_epoca"] = dict(titulo=nombre, resumen=lambda d: d.get("nombre", d.get("id", "")), campos=[
        dict(k="id", e=tr("Identificador"), t="texto", req=True),
        dict(k="nombre", e=tr("Nombre"), t="texto", req=True),
        dict(k="guardia", e=tr("Guardia de la prisión"), t="texto", req=True),
        dict(k="presa", e=tr("Persona encarcelada"), t="texto", req=True),
        dict(k="filas", e=tr("Mapa"), t="textos", req=True),
        dict(k="turnos", e=tr("Turnos de condena"), t="entero", minimo=1, maximo=30, req=True),
    ])
    secciones.append(("prisiones_epocas", nombre, "prision_epoca"))
