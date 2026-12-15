"""Lo que guarda del protagonista el trabajo en la funeraria (issue 168): el coche fúnebre, el sepulturero, el taller de
ataúdes y tu propia funeraria, en j.funeraria (juego/subsistemas.py)."""
from .subsistemas import Estado


class EstadoFuneraria(Estado):
    """j.funeraria (coche_funebre.py, sepulturero.py, carpinteria_ataudes.py y funeraria_propia.py)."""
    CAMPOS = (("coche", "fn_coche", {}),             # {"servicios", "region", "impecables", "tarde"}: tus servicios con el coche fúnebre
              ("sepulturero", "fn_sepulturero", {}),  # {"dia", "noche": último día de cada turno, "turnos", "bien"}
              ("carpinteria", "fn_carpinteria", {}),  # {"dia": día de los encargos, "encargos": [...], "hechos", "buenos", "taller": True si montaste el tuyo}
              ("casas", "fn_casas", {}),             # {id de tu funeraria: {"ataudes": {pieza: n}, "flores", "familias", "perdidas", "precinto", "atendidas", "dia"}}
              ("investigacion", "fn_investigacion", 0.0),  # de 0 a 100: lo que la policía sabe de los encargos que no salen en los libros
              ("turbios", "fn_turbios", {}))         # {"dia": último encargo, "hechos": cuántos}
