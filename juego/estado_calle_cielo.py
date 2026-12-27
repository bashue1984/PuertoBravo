"""Lo que se guarda de las máscaras (mascaras.py) y de cuando te secuestra una banda (captura.py)."""
from .subsistemas import Estado


class EstadoMascaras(Estado):
    CAMPOS = (
        ("tienes", "mascaras_tienes", {}),        # {id: usos que le quedan}
        ("puesta", "mascaras_puesta", ""),        # la que llevas
        ("banda", "mascaras_banda", 0),           # los golpes que aguanta el juego de los tuyos
    )


class EstadoCaptura(Estado):
    CAMPOS = (
        ("ultimo", "captura_ultimo", -99),        # el último día que te cogieron o lo intentaron
        ("preso", "captura_preso", {}),           # {"banda", "lugar", "horas", "cuerdas", "pista", "cosas"}: mientras te tienen
        ("cosas", "captura_cosas", {}),           # {"banda", "lugar", "hasta", "armas", "dinero"}: lo que te quitaron y sigue allí
    )
