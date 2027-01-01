"""Visitas desde la aplicación de viajes y desde el diario."""
from . import alianza_alienigena, archivo_epocas, cronicas_mundo, equitacion, espiritu_estado as E, magia, moda_historica, refugios_epocas, senderos
from .i18n import tr
from . import cenit, epocas, grimorio_marli, psionica, prisiones_epocas, reliquias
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
                ops.extend(senderos.opciones(p, prisiones_epocas.acceso))
                ops.extend(cronicas_mundo.opciones(p))
                ops.extend(reliquias.opcion(p, epocas.actual(p), lambda: p.j is j and p.mundo is mundo))
                if epocas.actual(p) == 1929:
                    ops.extend(prisiones_epocas.opciones(p, 1929, menu, lambda: p.j is j and p.mundo is mundo))
                ops.extend(magia.opciones(p))
                ops.extend(grimorio_marli.opcion(p))
                ops.extend(psionica.opcion(p))
                ops.extend(refugios_epocas.opciones(p))
                ops.extend(alianza_alienigena.opciones_orbita(p))
                ops.extend(cenit.opcion(p))
            return ops + archivo_epocas.opciones(p)

        menu = Menu(p.app, tr("Vida de otras épocas"), [], espiritu=E.observador(p))
        menu._fuente = filas
        p.app.abrir(menu)

    o = Opcion(tr("Vida de otras épocas"), abrir, ayuda=tr("Elige montura, ropa, mapas o lecturas históricas."))
    o.grupo_movil = "ciudad"
    return o
