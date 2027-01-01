"""Salida explícita de una cabina ferroviaria al vehículo físico del truco de vuelo."""
from .i18n import tr


MODELOS = {"tren": "ferro_regional", "tranvia": "ferro_tranvia", "mercancias": "ferro_mercancias"}


def permitido(c):
    p = c.p
    return (not c.sv.get("prestamo_nucleo") and not c.hecho and c.terminando is None
            and c in p.app.pila and p.app.partida is p
            and p.j.veh is None and not p.transicion and p.j.salud > 0
            and not p.en_servidor and not p.online_activo() and not p.es_anfitrion()
            and getattr(p.app, "enlace", None) is None and p.truco("volar_con_cualquiera"))


def sacar(c):
    from .trucos_servicio_ferro import sacar as continuar
    return continuar(c)


def opciones(c, Opcion):
    if not permitido(c):
        return []
    return [Opcion(tr("Salir de la línea y volar con {nombre}").format(nombre=c.mod["nombre"]), lambda: sacar(c),
                   ayuda=tr("Solo parado en un andén. Conservas el servicio, los viajeros, la carga y el horario. J permite atender la parada real, volver a la vía o dejar el servicio con confirmación. Las señales de la vía no se aplican al vuelo."))]


from .trucos_servicio_ferro import guardar, cargar, paso, menu_j, siguiente  # noqa: E402,F401
