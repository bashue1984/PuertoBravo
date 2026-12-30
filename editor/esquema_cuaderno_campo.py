"""Edición de tarifas, oferta y duración de los programas de campo."""
from juego.i18n import tr


def agregar(esquemas, secciones):
    titulo = tr("Investigación de campo y documentales")
    campos = [dict(k="id", e=tr("Identificador"), t="texto", req=True), dict(k="nombre", e=tr("Nombre"), t="texto", req=True)]
    for k, texto, inicial, tope in (
            ("nota", tr("Apunte"), 55, 10000), ("pelicula", tr("Filmación"), 140, 10000),
            ("muestra", tr("Muestra"), 200, 10000), ("arqueologia", tr("Hallazgo"), 425, 10000),
            ("documental", tr("Documental"), 250, 10000), ("cruce", tr("Factor entre planetas"), 3, 10),
            ("interes", tr("Interés de la entidad en porcentaje"), 130, 300), ("escenas", tr("Escenas por programa"), 8, 20)):
        campos.append(dict(k=k, e=texto, t="entero", minimo=1, maximo=tope, defecto=inicial, req=True))
    esquemas["cuaderno_campo"] = dict(titulo=titulo, campos=campos)
    secciones.append(("cuaderno_campo", titulo, "cuaderno_campo"))
