"""Lo que se guarda de los temblores de tierra (temblores.py), en j.temblores. Una partida de antes se lee como una nueva:
sin temblores pasados ni por venir."""
from .subsistemas import Estado


class EstadoTemblores(Estado):
    CAMPOS = (("ultimo", "tem_ultimo", -99),          # el día del último temblor
              ("previsto", "tem_previsto", {}),       # {"cuando": minuto absoluto, "fuerza": 1 a 3, "mapa": localidad}: el que va a venir
              ("replicas", "tem_replicas", []),       # los que vienen detrás, en orden: lo mismo que el previsto
              ("danos", "tem_danos", {}))             # {lugar tuyo: día en que queda arreglado solo}
