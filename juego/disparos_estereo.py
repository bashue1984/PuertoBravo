"""Tus disparos en estéreo, sin colocarlos en el espacio.

Lo que disparas tú suena pegado a ti: no viene de ningún punto del mapa, así que no hay nada que poner a la izquierda ni a la
derecha. De serie suena en mono, como siempre. Con la opción, suena tal como viene en su archivo, con su anchura, y vale con
los dos motores de sonido: el envolvente reproduce un sonido estéreo directo a los dos oídos, sin pasarlo por la sala. Los
disparos de los demás siguen viniendo de donde están, y el eco que devuelve la calle, también.

Las copias en estéreo las carga packs.cargar con «@estereo» detrás del nombre (también las de las tomas) solo si la opción
está puesta; audio.Mezclador.sonar las elige con `copia`."""
from .i18n import tr

PREFIJOS = ("disparo_", "lanzagranadas", "cohete")
ESTEREO = "@estereo"            # el mismo final que packs.ESTEREO
MODOS = ("no", "si", "sin_eco")


def es_disparo(nombre):
    return nombre.startswith(PREFIJOS)


def puesto(cfg):
    return cfg["disparos_estereo"] != "no"


def con_eco(cfg, nombre, xy):
    """¿Le pone el juego el eco del sitio a este disparo? A los tuyos en estéreo, no si se ha pedido sin eco."""
    return xy is not None or cfg["disparos_estereo"] != "sin_eco" or not es_disparo(nombre)


def copia(muestra):
    """El nombre de la copia en estéreo de un sonido o de una de sus tomas."""
    return (muestra[0], muestra[1] + ESTEREO) if isinstance(muestra, tuple) else muestra + ESTEREO


def opciones(app, lista_p):
    op = lista_p("disparos_estereo", tr("Tus disparos en estéreo"),
                 {"no": tr("no, como siempre"), "si": tr("sí, con el eco del sitio"), "sin_eco": tr("sí, tal como están grabados")},
                 tr("Lo que disparas tú suena pegado a ti, sin venir de ningún lado. Con no, que es lo de serie, suena en mono. Con sí, suena en estéreo, tal como viene en el pack de sonidos, "
                    "y el juego le añade el eco de la calle o del local donde estás. Con tal como están grabados, también en estéreo y sin ese eco: para los packs que ya traen el suyo. "
                    "Los disparos de los demás no cambian: siguen sonando donde están, que es como se sabe de dónde vienen. Vale con los dos motores de sonido. "
                    "Se nota con los disparos que están grabados en estéreo, como los del pack Modelado físico o los que pongas tú: los de serie y los de los demás packs son mono, y suenan igual con cualquier valor."))
    ajuste = op.ajuste

    def cambia(d):
        ajuste(d)
        app.recargar_sonidos()
    op.ajuste = cambia
    return [op]
