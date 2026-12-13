"""Costes y recetas de los anexos de producción temporal."""
from juego.i18n import tr


def aplicar(esquemas, secciones):
    campos = [dict(k="id", e=tr("Identificador"), t="texto", req=True)]
    enteros = ("instalacion_precio", "muestra_precio", "material_precio", "material_tope",
               "lote_tope", "material_valor", "material_maximo", "arma_material", "banco_precio")
    nombres = {
        "instalacion_precio": tr("Precio de instalar el anexo"),
        "banco_precio": tr("Precio del banco de armas"),
        "banco_horas": tr("Horas de instalar el banco de armas"),
        "muestra_precio": tr("Precio del estudio de una muestra"),
        "material_precio": tr("Precio de un lote de material"),
        "material_tope": tr("Lotes de material que caben"),
        "lote_tope": tr("Unidades máximas por encargo"),
        "material_valor": tr("Valor cubierto por un lote de material"),
        "material_maximo": tr("Material máximo por objeto"),
        "arma_material": tr("Material de un plano de arma nuevo"),
        "instalacion_horas": tr("Horas de instalación"),
        "muestra_horas": tr("Horas del estudio de una muestra"),
        "horas_unidad": tr("Horas por unidad de producto"),
        "arma_horas": tr("Horas de un plano de arma nuevo"),
    }
    for clave, nombre in nombres.items():
        campos.append(dict(k=clave, e=nombre, t="entero" if clave in enteros else "decimal", minimo=1))
    esquemas["produccion_objetos"] = dict(titulo=tr("Anexos de producción temporal"),
                                         resumen=lambda d: d.get("id", ""), campos=campos)
    esquemas["receta_produccion_objetos"] = {
        "titulo": tr("Receta de un plano compartido"), "resumen": lambda d: d.get("objeto", ""),
        "campos": [
            dict(k="id", e=tr("Identificador"), t="texto", req=True),
            dict(k="categoria", e=tr("Categoría"), t="opcion", req=True,
                 ops=[("objeto", tr("Objeto")), ("producto", tr("Producto")), ("arma", tr("Arma"))]),
            dict(k="objeto", e=tr("Identificador del objeto"), t="texto", req=True),
            dict(k="material", e=tr("Lotes de material"), t="entero", minimo=1, req=True),
            dict(k="horas", e=tr("Horas por unidad"), t="decimal", minimo=0.01, req=True),
        ],
    }
    for fila in (("produccion_objetos", tr("Anexos de producción temporal"), "produccion_objetos"),
                 ("recetas_produccion_objetos", tr("Recetas de producción"), "receta_produccion_objetos")):
        if not any(k == fila[0] for k, _, _ in secciones):
            secciones.append(fila)
