"""Intro solo actúa a distancia sobre una elección del jugador en esta partida."""
from . import pacifismo, seleccion_robo as seleccion, titular_distante, vehiculos_inventario as VI
from .entidades import Vehiculo
from .mundo import Lugar


def usar(p):
    if not VI.conversion.local(p) or p.transicion or getattr(p, "_combate_interior", None):
        return False
    hay, elegido = seleccion.estado(p)
    ruta = seleccion.ruta_elegida(p)
    if ruta or not hay:
        # Una dirección elegida por la persona, nunca el destino automático de una misión.
        gps = p.gps or {}
        if gps.get("auto") or not gps.get("consulta_lugar") or gps.get("consulta_hecha"):
            return False
        if titular_distante.anunciar(p, p.lugares.get(gps["consulta_lugar"])):
            gps["consulta_hecha"] = True
            return True
        return False
    marca = p._seleccion_explicita
    if marca.get("intro_hecho") or elegido is None:
        return False
    if isinstance(elegido, Vehiculo) and elegido is not p.j.veh:
        # Otra pulsación puede usar la puerta o el objeto que está a los pies del jugador.
        marca["intro_hecho"] = True
        modelo = (getattr(elegido, "_truco_modelo", None) or elegido.modelo)["id"]
        if (not VI.en_inventario(p, modelo) and pacifismo.activo(p)
                and not p.es_mio(elegido) and not p._vehiculo_autorizado(elegido)):
            pacifismo.avisar(p)
        else:
            VI.guardar_seleccion(p, elegido)
        return True
    if isinstance(elegido, Lugar) and titular_distante.anunciar(p, elegido):
        marca["intro_hecho"] = True
        return True
    return False
