"""Formulario de los familiares iniciales del prólogo infantil."""
from juego.i18n import tr


def c(k, e, t="texto", **kw):
    campo = {"k": k, "e": e, "t": t}
    campo.update(kw)
    return campo


def aplicar(esquemas, secciones):
    esquemas["familiar_infancia"] = {
        "titulo": tr("Familiar de la infancia"),
        "resumen": lambda d: d.get("nombre") or d.get("id", ""),
        "campos": [
            c("id", tr("Identificador"), req=True),
            c("nombre", tr("Nombre del familiar"), req=True),
            c("nombre_rol", tr("El nombre es una etiqueta de parentesco"), "si_no",
              ayuda=tr("Asigna un nombre propio de los datos una sola vez. Conserva los nombres personales ya guardados.")),
            c("etiquetas_anteriores", tr("Etiquetas antiguas del familiar"), "textos"),
            c("hogar_adulto", tr("Vivienda familiar al llegar a la adultez"),
              ayuda=tr("Identificador de una vivienda existente. No sustituye cuidados, traslados ni otros domicilios guardados.")),
            c("propiedades_iniciales", tr("Viviendas de su propiedad"), "refs", ref="lugar",
              ayuda=tr("Selecciona las casas realmente propias. Repetir una casa en dos familiares declara cotitularidad: el superviviente conserva su parte. Un domicilio de cuidados o alquilado no es propiedad.")),
            c("genero", tr("Género"), "opcion", ops=[("h", tr("Masculino")), ("m", tr("Femenino"))]),
            c("rol", tr("Papel familiar"), "opcion", ops=[
                ("progenitor", tr("Progenitor")), ("tutor", tr("Tutor de respaldo"))]),
            c("edad", tr("Edad al nacer el protagonista"), "decimal", req=True, minimo=18, maximo=100),
            c("pareja_inicial", tr("Identificador de la pareja inicial"),
              ayuda=tr("Solo una pareja adulta declarada en ambos familiares; no se deduce por ser progenitores.")),
            c("pareja_consentida", tr("La pareja inicial es mutua"), "si_no"),
            c("afecto_texto", tr("Texto del momento familiar"), "largo"),
            c("afecto_animo", tr("Ánimo del momento familiar"), "decimal", minimo=0, maximo=3),
            c("dinero", tr("Dinero que lleva"), "entero", minimo=0),
            c("objetos", tr("Objetos que lleva"), "textos",
              ayuda=tr("Identificadores del catálogo de objetos de valor, uno por línea.")),
        ],
    }
    if not any(clave == "infancia_familia" for clave, _, _ in secciones):
        secciones.append(("infancia_familia", tr("Infancia: familia"), "familiar_infancia"))
