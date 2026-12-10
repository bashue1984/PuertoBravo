"""Lo que bano.py guarda del protagonista, en j.bano (1.8.5, issue 114): las ganas de ir al baño, de 0 a 100."""
from .subsistemas import Estado


class EstadoBano(Estado):
    CAMPOS = (("ganas", "bano_ganas", 0.0),)
