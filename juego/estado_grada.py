"""Lo que la grada del estadio (grada.py) guarda del protagonista, en j.grada: la vuvuzela, el tambor, el veto y
las expulsiones, y lo que deja un partido que se para (partido_parado.py).

Las claves llevan delante gr_ y van sueltas dentro de «jugador», como las de los demás estados: una partida de antes las
lee como una partida nueva, sin vuvuzela y sin veto."""
from .subsistemas import Estado


class EstadoGrada(Estado):
    CAMPOS = (("vuvuzela", "gr_vuvuzela", False),        # tienes una vuvuzela
              ("vetado_hasta", "gr_vetado_hasta", -1),   # el último día en que no puedes entrar al estadio; -1, ninguno
              ("expulsiones", "gr_expulsiones", 0),      # las veces que te han echado del estadio
              ("ultima_expulsion", "gr_ultima_expulsion", -1),   # el día en que te echaron la última vez; -1, nunca
              ("tambor", "gr_tambor", False),            # tienes un tambor (tambor_grada.py)
              ("vales", "gr_vales", 0),                  # entradas de un partido que no se acabó, que valen para otro
              ("a_medias", "gr_a_medias", ""),           # «temporada:día» del último que se suspendió o se aplazó
              ("baja", "gr_baja", {}),                   # {"jugador", "hasta", "dias", "parte"}: el del Atlético que se lesionó
              ("calle_t", "gr_calle_t", -1))             # el minuto (día por 1440 más la hora) en que se miró la última vez si te dicen algo por la calle
