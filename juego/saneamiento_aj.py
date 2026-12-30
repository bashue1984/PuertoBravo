"""Ajustes y condiciones de acceso comunes a los turnos y los cubos de cada edificio."""
from . import espiritu_estado, posesion_estado
from .ajustes import Ajustes
from .estado_redes import disponible

AJ = Ajustes("saneamiento", {
    "capacidad": 6, "acumulacion": 2, "minutos": 5, "paga": 15,
    "radio": 8, "radio_vehiculo": 12,
})


def activo(p):
    return (disponible(p) and p.j.salud > 0 and espiritu_estado.puede_actuar(p)
            and not espiritu_estado.en_espiritu(p) and not posesion_estado.activa(p))
