"""Edades y textos del alma y la reencarnación."""
from juego.i18n import tr


def aplicar(esquemas, secciones):
    esquemas["espiritu"] = {
        "titulo": tr("Alma y reencarnación"),
        "resumen": lambda d: d.get("id", ""),
        "campos": [
            dict(k="id", e=tr("Identificador"), t="texto", req=True),
            dict(k="edad_nueva", e=tr("Edad del nuevo cuerpo"), t="entero", minimo=18, maximo=100),
            dict(k="edad_espiritu", e=tr("Edad de la forma espiritual completa"), t="entero", minimo=65, maximo=1000),
            dict(k="doblamientos", e=tr("Reencarnaciones hasta los valores ilimitados"), t="entero", minimo=1, maximo=10),
            dict(k="frases_entrada", e=tr("Entrada en espíritu"), t="textos"),
            dict(k="frases_revelacion", e=tr("Revelación de las vidas paralelas"), t="textos"),
            dict(k="frases_reencarnar", e=tr("Reencarnación; hueco: {edad}"), t="textos"),
        ],
    }
    secciones.append(("espiritu", tr("Alma y reencarnación"), "espiritu"))
