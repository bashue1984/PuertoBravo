"""Lo que locales_perdidos.py guarda del protagonista, en j.locales_perdidos: los negocios que te han quitado y puedes recuperar.

La clave lleva delante lp_ y va suelta dentro de «jugador»: una partida de antes la lee como una nueva, sin ninguno."""
from .subsistemas import Estado


class EstadoLocalesPerdidos(Estado):
    # [{lugar, motivo: banda, juez o barrio, banda, barrio, dueno, dia, estado: cómo lo tenías, espera: día del juzgado, intentos: de asalto}]
    CAMPOS = (("lista", "lp_lista", []),)
