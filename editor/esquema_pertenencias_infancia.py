"""Objetos adicionales cuyo uso queda bloqueado hasta los dieciocho años."""
from juego.i18n import tr


def aplicar(esquemas, secciones):
    esquemas["pertenencia_infancia"] = {
        "titulo": tr("Objeto restringido durante la infancia"),
        "resumen": lambda d: d.get("objeto", ""),
        "campos": [
            {"k": "categoria", "e": tr("Inventario nativo"), "t": "opcion", "req": True,
             "ops": [("objetos", tr("Herramientas y equipo")), ("mochila", tr("Objetos de la mochila")),
                     ("comida", tr("Comida y bebida")), ("equipo", tr("Equipo personal"))],
             "ayuda": tr("Las armas reales, las sustancias y los artículos para adultos ya están restringidos por el juego.")},
            {"k": "objeto", "e": tr("Identificador del objeto"), "t": "texto", "req": True,
             "ayuda": tr("El identificador interno, no el nombre traducido. No cambia su propiedad ni su cantidad.")}
        ],
    }
    if not any(clave == "infancia_pertenencias" for clave, _, _ in secciones):
        secciones.append(("infancia_pertenencias", tr("Infancia: pertenencias restringidas"), "pertenencia_infancia"))
