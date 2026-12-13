"""Empresas con dos puertas físicas y un solo título entre épocas."""
from juego.i18n import tr


def aplicar(esquemas, c, secciones):
    esquemas["reserva_premisa"] = {
        "titulo": tr("Reserva de fachada"),
        "resumen": lambda d: str(d.get("bloque", "")) + " " + str(d.get("lado", "")),
        "campos": [
            c("bloque", tr("Manzana reservada"), "par", req=True),
            c("lado", tr("Lado de la manzana"), "opcion", req=True, ops=[
                ("N", tr("Norte")), ("S", tr("Sur")), ("E", tr("Este")), ("O", tr("Oeste"))]),
            c("pos", tr("Posición en la fachada"), "decimal", minimo=0, maximo=72, req=True),
            c("frente", tr("Anchura pública reservada"), "decimal", minimo=10, maximo=30, req=True),
            c("separacion", tr("Separación de otras puertas"), "decimal", minimo=10, maximo=30, req=True),
        ],
    }
    esquemas["premisa_epoca"] = {
        "titulo": tr("Segunda puerta entre épocas"),
        "resumen": lambda d: d.get("nombre", d.get("id", "")),
        "campos": [
            c("id", tr("Identificador"), req=True),
            c("nombre", tr("Nombre"), req=True),
            c("descripcion", tr("Descripción"), req=True),
            c("origen", tr("Empresa original"), "ref", ref="lugar", req=True),
            c("mapa", tr("Mapa de la segunda puerta"), "ref", ref="mapa", req=True),
            c("personal", tr("Nombre del dependiente"), req=True),
            c("reservas", tr("Fachadas alternativas en orden"), "lista", sub="reserva_premisa", req=True),
        ],
    }
    secciones.append(("premisas_epocas", tr("Puertas entre épocas"), "premisa_epoca"))
