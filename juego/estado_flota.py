"""Garaje portátil del protagonista. Los viajes y los préstamos conservan la misma ficha."""
from .subsistemas import Estado


class EstadoFlota(Estado):
    CAMPOS = (("unidades", "vehiculos_inventario", {}),)
