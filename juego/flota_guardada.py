"""Traslado voluntario de vehículos ya adquiridos. No se venden modelos repetidos."""
from . import compras_flota, espiritu_estado, vehiculos_inventario as VI, vehicle_conversion
from .i18n import tr
from .menus import Opcion


def _almacenes(p):
    yield p.j.barcos, True
    for garaje in p.j.garajes.values():
        yield garaje, False
    for h in p.j.hangares.values():
        if isinstance(h, dict) and not h.get("debe"):
            yield h.get("naves", []), False
    yield p.mis_lejos, False


def _disponible(p):
    return vehicle_conversion.local(p) and not p.transicion and not espiritu_estado.observador(p)


def trasladar(p):
    """Una ficha solo sale de su almacén cuando su modelo tiene plaza en la mochila."""
    if not _disponible(p):
        return 0
    flota = VI.registros(p)
    antes = len(flota)
    for lista, barco in _almacenes(p):
        if not isinstance(lista, list):
            continue
        for d in lista[:]:
            if (not isinstance(d, dict) or d.get("ardiendo") or d.get("siniestro")
                    or d.get("modelo") in flota):
                continue
            f = compras_flota.desde_ficha(p, d, barco=barco)
            if not f:
                continue
            flota[f["modelo"]] = f
            lista.remove(d)
    for v in p.mis_vivos():
        if (v is not p.j.veh and not v.ocupado and not getattr(v, "pasajeros", None)
                and not getattr(v, "conductor", None) and not v.tag and abs(v.vel) < 1):
            VI.guardar_seleccion(p, v, anunciar=False)
    return len(flota) - antes


def opciones(p, menu):
    if not _disponible(p) or not (any(lista for lista, _ in _almacenes(p)) or p.mis_vivos()):
        return []
    j = p.j

    def traer():
        if not p.app.pila or p.app.pila[-1] is not menu() or p.j is not j or not _disponible(p):
            return
        n = trasladar(p)
        menu().refrescar(False)
        p.son("puerta_coche" if n else "error", cat="interfaz")
        p.decir(tr("Vehículos añadidos al inventario: {n}.").format(n=n) if n else
                tr("No hay modelos nuevos disponibles para guardar."), True)

    return [Opcion(tr("Guardar los vehículos que ya tienes"), traer,
                   ayuda=tr("Traslada al inventario un vehículo disponible de cada modelo desde muelles, garajes, hangares y la calle. Los repetidos se quedan donde están."))]
