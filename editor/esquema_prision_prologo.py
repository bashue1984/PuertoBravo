"""Datos de la condena y puntos físicos del prólogo adulto."""
from juego.i18n import tr
from .esquema_infancia import c


def aplicar(esquemas, secciones):
    esquemas["prision_prologo"] = {
        "titulo": tr("Prisión del prólogo"),
        "resumen": lambda d: d.get("nombre") or d.get("id", ""),
        "campos": [
            c("id", tr("Identificador"), req=True),
            c("nombre", tr("Nombre")),
            c("dias", tr("Días de condena"), "entero", minimo=1, maximo=36500),
            c("edad_presos", tr("Edad inicial de los presos"), "decimal", minimo=18, maximo=120),
            c("economato", tr("Productos del economato, identificadores separados por comas")),
            c("maximo_economato", tr("Máximo de cada producto del economato por compra"), "entero", minimo=1, maximo=100000),
            c("juicio", tr("Texto del juicio"), "largo"),
            c("veredicto", tr("Texto del veredicto"), "largo"),
            c("ayuda", tr("Ayuda del recinto"), "largo"),
            c("accion", tr("Servicio de prisión"), "opcion", ops=[
                ("", tr("Configuración de la condena")), ("celda", tr("Celda")),
                ("patio", tr("Patio")), ("comedor", tr("Comedor")),
                ("taller", tr("Taller")), ("visitas", tr("Locutorio")),
                ("oficina", tr("Oficina"))]),
            c("guardia", tr("Personal de vigilancia"), "opcion", ops=[
                ("", tr("Sin guardia")), ("m", tr("Funcionaria")), ("h", tr("Funcionario"))]),
            c("x", tr("Coordenada X"), "decimal", minimo=38, maximo=62),
            c("y", tr("Coordenada Y"), "decimal", minimo=38, maximo=62),
        ],
    }
    secciones.append(("prision_prologo", tr("Prisión del prólogo"), "prision_prologo"))
