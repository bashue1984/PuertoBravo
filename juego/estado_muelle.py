"""Lo que muelle_gente.py guarda del protagonista, en j.muelle (1.8.5, foro 979): el día y lo que has dicho en cada
publicación de los tuyos ese día, para no dar dos veces a «Me gusta»."""
from .subsistemas import Estado


class EstadoMuelle(Estado):
    CAMPOS = (("dia", "muelle_dia", -1),
              ("hechos", "muelle_hechos", {}))          # id de la publicación -> gusta, bonito o borde
