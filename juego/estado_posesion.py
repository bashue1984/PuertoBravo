"""Referencias de posesión; el cuerpo y sus bienes pertenecen al NPC."""
from .subsistemas import Estado


class EstadoPosesion(Estado):
    CAMPOS = (("datos", "posesion_datos", {}), ("mundos", "posesion_mundos", {}))
