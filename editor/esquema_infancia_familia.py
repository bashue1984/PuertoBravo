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
