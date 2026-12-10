"""El último nivel de deterioro (por sustancias) que se te ha dicho, en j.deterioro (adultos.py, _avisar_deterioro).

Antes era un atributo suelto, j.nivel_aviso, que Jugador.__init__ no creaba: se guardaba pero no se volvía a leer, y al
cargar una partida yendo afectado se repetía el aviso (issue 122, B8c). Ahora es un Estado (subsistemas.py) y se guarda
con la misma clave de siempre, "nivel_aviso"."""
from .subsistemas import Estado


class EstadoDeterioro(Estado):
    CAMPOS = (("nivel_aviso", "nivel_aviso", 0),)    # el nivel que ya se ha dicho, para no repetirlo
