"""Fuentes físicas de estrés y actitudes personales."""
from juego.i18n import tr
from .esquema_infancia import c


def aplicar(esquemas, secciones):
    esquemas["estres_personas"] = {
        "titulo": tr("Estrés de las personas"),
        "resumen": lambda d: d.get("id", ""),
        "campos": [
            c("id", tr("Identificador"), req=True),
            c("radio_peligro", tr("Radio del ruido peligroso"), "decimal", minimo=0.1, maximo=10000),
            c("radio_dolor", tr("Radio del dolor"), "decimal", minimo=0.1, maximo=10000),
            c("delito", tr("Estrés por delito"), "decimal", minimo=0.1, maximo=100),
            c("actitudes_npc", tr("Actitudes de los NPC"), "textos"),
            c("fuentes", tr("Prefijos de sonido y fuentes"), "textos"),
        ],
    }
    secciones.append(("estres_personas", tr("Estrés de las personas"), "estres_personas"))
