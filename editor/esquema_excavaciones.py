"""Ficha de un hallazgo. Se agrupan por yacimiento, de más reciente a más antiguo."""
from juego.i18n import tr


def agregar(esquemas, secciones):
    titulo = tr("Excavaciones arqueológicas")
    esquemas["pieza_excavada"] = dict(titulo=titulo, campos=[
        dict(k="id", e=tr("Identificador"), t="texto", req=True),
        dict(k="sitio", e=tr("Yacimiento"), t="texto", req=True,
             ayuda=tr("Usa el mismo nombre en todas las capas del mismo lugar.")),
        dict(k="anio", e=tr("Año de origen"), t="entero", req=True, defecto=1250, minimo=-300000, maximo=9999,
             ayuda=tr("Usa números negativos antes de nuestra era. El año cero no es válido.")),
        dict(k="sector", e=tr("Zona del hallazgo"), t="opcion", req=True,
             ops=[("oeste", tr("Oeste")), ("centro", tr("Centro")), ("este", tr("Este"))]),
        dict(k="pista", e=tr("Pista del plano"), t="texto", req=True),
        dict(k="rasgo", e=tr("Descripción para identificar la pieza"), t="texto", req=True),
        dict(k="nombre", e=tr("Nombre de la pieza"), t="texto", req=True),
        dict(k="alternativas", e=tr("Dos identificaciones incorrectas"), t="textos", req=True,
             ayuda=tr("Escribe un nombre distinto por línea.")),
        dict(k="detalle", e=tr("Historia de la pieza"), t="texto", req=True),
        dict(k="sonido", e=tr("Sonido de la reconstrucción"), t="texto", req=True,
             ayuda=tr("Identificador de un sonido instalado, sin extensión.")),
    ])
    secciones.append(("excavaciones", titulo, "pieza_excavada"))
