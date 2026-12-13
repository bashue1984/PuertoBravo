"""Datos de lotes abstractos y recursos del taller histórico."""
from juego.i18n import tr


def aplicar(esquemas, secciones):
    campos = [
        dict(k="id", e=tr("Identificador"), t="texto", req=True),
        dict(k="sustancia", e=tr("Sustancia"), t="ref", ref="sustancia", req=True),
        dict(k="epoca", e=tr("Época de origen"), t="opcion", ops=[("1929", "1929"), ("presente", tr("Presente"))], req=True),
        dict(k="lugar", e=tr("Lugar del taller"), t="texto", req=True,
             ayuda=tr("Identificador de un lugar opcional de su época. Si el mapa no está instalado, no aparece el trabajador.")),
        dict(k="nombre", e=tr("Nombre del boticario"), t="texto", req=True),
    ]
    for clave, titulo in (
        ("edad", tr("Edad del boticario")), ("bolsillo_inicial", tr("Dinero inicial del boticario")),
        ("caja_inicial", tr("Caja inicial del taller")), ("material_inicial", tr("Material inicial del taller")),
        ("material", tr("Material por lote")), ("coste", tr("Coste de trabajo por lote")),
        ("unidades", tr("Unidades ficticias por lote")), ("minutos", tr("Minutos de trabajo por lote")),
        ("precio_material", tr("Precio del material abstracto")),
    ):
        campos.append(dict(k=clave, e=titulo, t="entero", minimo=18 if clave == "edad" else 0,
                           maximo=1000000, req=True))
    esquemas["produccion_sustancias"] = {"titulo": tr("Producción histórica de sustancias"),
        "resumen": lambda d: d.get("id", ""), "campos": campos}
    secciones.append(("produccion_sustancias", tr("Producción histórica de sustancias"), "produccion_sustancias"))
