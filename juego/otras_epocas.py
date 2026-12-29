"""Visitas desde la aplicación de viajes y desde el diario."""
from . import alianza_alienigena, archivo_epocas, cronicas_mundo, equitacion, espiritu_estado as E, magia, moda_historica, refugios_epocas, senderos
from .i18n import tr
from .menus import Menu, Opcion


def opcion(p):
    j, mundo = p.j, p.mundo

    def abrir():
        if p.j is not j or p.mundo is not mundo or not E.local(p) or p.transicion or p.app.partida is not p:
            return

        def filas():
            ops = []
            if not E.observador(p):
                ops.extend(equitacion.opciones(p))
                ops.extend(moda_historica.opciones(p))
                ops.extend(senderos.opciones(p))
                ops.extend(cronicas_mundo.opciones(p))
                ops.extend(magia.opciones(p))
                ops.extend(refugios_epocas.opciones(p))
                ops.extend(alianza_alienigena.opciones_orbita(p))
            return ops + archivo_epocas.opciones(p)

        p.app.abrir(Menu(p.app, tr("Vida de otras épocas"), filas, espiritu=E.observador(p)))

    o = Opcion(tr("Vida de otras épocas"), abrir, ayuda=tr("Elige montura, ropa, mapas o lecturas históricas."))
    o.grupo_movil = "ciudad"
    return o
