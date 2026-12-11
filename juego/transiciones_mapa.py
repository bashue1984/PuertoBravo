"""La localidad compartida por la calle y sus interiores persistentes."""
from .i18n import tr


def localidad(mundo):
    return getattr(mundo, "localidad", None) or mundo.id


def trabajo_al_cambiar(p, mapa_id):
    """Conservar el turno dentro de la localidad; mantener las salidas nativas."""
    destino = p.mapas[mapa_id]
    if localidad(p.mundo) == localidad(destino):
        return
    if p.trabajo and p.trabajo["tipo"] == "limpieza":
        if p.trabajo.get("fase") != "zarpar":
            p.terminar_trabajo(p.limpieza_resumen(p.trabajo, tr("Al salir de la localidad se acaba el trabajo.")))
    elif p.trabajo and p.trabajo["tipo"] != "camion":
        p.terminar_trabajo(tr("Al salir de la localidad se acaba el trabajo."))
