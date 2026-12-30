"""Los identificadores de las modalidades corresponden a los reglamentos de cada motor."""
from juego.i18n import tr


def agregar(esquemas, secciones):
    for clave, titulo, clases in (
        ("encuentros_mundo", tr("Deportes y juegos del mundo"), ("deporte", "tablero", "plaza", "aurora_fisico", "aurora_ingenio")),
        ("sabores_mundo", tr("Cocina de otras culturas"), ("plato",)),
        ("relatos_mundo", tr("Cine y relatos de otras culturas"), ("cine", "escena")),
    ):
        campos = [
            dict(k="id", e=tr("Identificador"), t="texto", req=True),
            dict(k="nombre", e=tr("Nombre"), t="texto", req=True),
            dict(k="origen", e=tr("Tradición o lugar"), t="texto", req=True),
            dict(k="desde", e=tr("Primer año en el juego"), t="entero", minimo=-250000000, maximo=9999, req=True),
            dict(k="motor", e=tr("Tipo de actividad"), t="opcion", ops=[(c, c) for c in clases], req=True),
        ]
        if clave == "encuentros_mundo":
            campos += [
                dict(k="modalidad", e=tr("Reglamento base"), t="texto", req=True,
                     ayuda=tr("Copia la modalidad de una actividad del mismo tipo.")),
                dict(k="reglas", e=tr("Instrucciones de juego"), t="texto", req=True),
            ]
        else:
            campos += [
                dict(k="precio", e=tr("Precio"), t="entero", minimo=1, maximo=10000, req=True),
                dict(k="alien", e=tr("Nativo de Aurora"), t="si_no", req=True),
            ]
            if clave == "sabores_mundo":
                campos.append(dict(k="detalle", e=tr("Descripción del plato"), t="texto", req=True))
                for k, etiqueta in (("hambre", tr("Hambre")), ("sed", tr("Sed")), ("salud", tr("Salud"))):
                    campos.append(dict(k=k, e=etiqueta, t="entero", minimo=0, maximo=100, req=True))
            else:
                campos.append(dict(k="escenas", e=tr("Escenas narradas, de dos a veinte"), t="textos", req=True))
        esquemas[clave] = dict(titulo=titulo, campos=campos)
        secciones.append((clave, titulo, clave))
