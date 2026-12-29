"""Implantes, técnicas psiónicas y hechizos para los mapas orbitales."""
from juego.i18n import tr


def aplicar(esquemas, secciones):
    titulo = tr("Biónica, psiónica y magia estelar")
    esquemas["poder_orbita"] = {
        "titulo": titulo,
        "resumen": lambda d: d.get("nombre", d.get("id", "")),
        "campos": [
            dict(k="id", e=tr("Identificador"), t="opcion", req=True, ops=[
                ("tobillos", tr("Tobillos de muelle")), ("coraza", tr("Coraza alveolar")),
                ("brazo", tr("Brazo de percusión")), ("pantalla", tr("Pantalla de inercia")),
                ("senda", tr("Senda improbable")), ("pulso", tr("Pulso vectorial")),
                ("remiendo", tr("Remiendo de aurora")), ("zancada", tr("Zancada orbital")),
                ("cometa", tr("Lanza de cometa"))]),
            dict(k="nombre", e=tr("Nombre"), t="texto", req=True),
            dict(k="fuerza", e=tr("Potencia del efecto"), t="entero", minimo=1, maximo=100, req=True),
            dict(k="aprendizaje", e=tr("Coste inicial en piezas para implantes o energía para poderes"),
                 t="entero", minimo=1, maximo=100, req=True),
            dict(k="coste", e=tr("Energía por uso. Cero para implantes"), t="entero", minimo=0, maximo=100, req=True),
            dict(k="duracion", e=tr("Turnos de efecto. Cero para implantes y curación"),
                 t="entero", minimo=0, maximo=100, req=True),
        ],
    }
    secciones.append(("poderes_orbita", titulo, "poder_orbita"))
