"""Lo que votar.py guarda del protagonista, en j.votar (1.8.5, issue 114): las elecciones a las que se refiere, a quién
ha votado y cómo va lo de la mesa electoral («», «no», «toca», «formado», «hecha» o «faltado»)."""
from .subsistemas import Estado


class EstadoVotar(Estado):
    CAMPOS = (("eleccion", "voto_eleccion", 0),          # el día de esas elecciones
              ("votado", "voto_a", ""),                  # el candidato al que has votado
              ("mesa", "voto_mesa", ""),                 # el sorteo de la mesa y lo que has hecho
              ("cargo", "voto_cargo", ""))               # presidente o vocal
