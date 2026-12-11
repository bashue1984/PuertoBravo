"""Formularios de los estilos de combate sin armas."""
from juego.i18n import tr


def c(k, e, t="texto", ayuda="", **kw):
    campo = {"k": k, "e": e, "t": t, "ayuda": ayuda}
    campo.update(kw)
    return campo


def aplicar(esquemas, secciones):
    campos = [
        c("id", tr("Estilo sin armas"), "opcion", req=True,
          ops=[("patadas", tr("Patadas"))]),
        c("nombre", tr("Nombre"), req=True),
        c("desc", tr("Descripción"), "largo"),
        c("sonido", tr("Sonido del impacto"), "ref", ref="sonido"),
    ]
    for clave, etiqueta in (
        ("dano_factor", tr("Multiplicador del daño de los puños")),
        ("alcance_factor", tr("Multiplicador del alcance de los puños")),
        ("cadencia_factor", tr("Multiplicador del tiempo entre puñetazos")),
        ("precision_factor", tr("Multiplicador de la precisión de los puños")),
    ):
        campos.append(c(clave, etiqueta, "decimal", minimo=0.1, maximo=10, defecto=1.0,
                        ayuda=tr("Se aplica al valor de los puños del mundo actual. Uno lo conserva; "
                                 "un tiempo mayor entre golpes significa un ataque más lento.")))
    esquemas["estilo_sin_armas"] = {
        "titulo": tr("Estilo de combate sin armas"),
        "resumen": lambda d: d.get("nombre") or d.get("id", ""),
        "campos": campos,
    }
    if not any(clave == "combate_sin_armas" for clave, _, _ in secciones):
        secciones.append(("combate_sin_armas", tr("Combate sin armas"), "estilo_sin_armas"))
