"""Servicios sin mostrador: se pide el vehículo a una sede propia de esta localidad."""
from . import acceso_propietarios


def sede_local(p, oficio):
    for l in p.mundo.lugares.values():
        if oficio == "taxi":
            ofrece = l.tipo == "taxi" or l.get("especial") == "taxis"
        elif oficio == "grua":
            ofrece = l.get("especial") == "gruas"
        elif oficio == "viajes":
            ofrece = l.tipo == "aeropuerto"
        else:
            modelo = p.vehiculo_oficio_del_lugar(l)
            ofrece = modelo and modelo.get("trabajo") == oficio
        if ofrece and acceso_propietarios.permite(p, l):
            return l
    return None
