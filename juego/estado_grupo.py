"""Lo que grupo_golpes.py guarda del protagonista, en j.grupo: si tienes un grupo pequeño en vez de una banda, los trabajos que
lleváis, el golpe planeado y quién se ofrece. La gente del grupo está donde la de la banda (j.banda y j.banda_gente).

Las claves llevan delante gr_ y van sueltas dentro de «jugador»: una partida de antes las lee como una nueva, sin grupo."""
from .subsistemas import Estado


class EstadoGrupo(Estado):
    CAMPOS = (("activo", "gr_activo", False),
              ("desde", "gr_desde", 0),                     # el día en que lo formaste
              ("golpes", "gr_golpes", 0),                   # los golpes y traslados que han salido bien: con la opción, cada uno abre una plaza
              ("ultimo", "gr_ultimo", 0),                   # el día del último trabajo, bien o mal
              ("plan", "gr_plan", None),                    # el golpe planeado: {"lugar", "papeles": {id de quien: papel}}
              ("negados", "gr_negados", []),                # los conocidos que han dicho que no
              ("vistos", "gr_vistos", []),                  # los que ya han entrado de los que se ofrecen: no se ofrecen otra vez
              ("traslado_dia", "gr_traslado_dia", 0),       # el día desde el que hay otro traslado
              ("avisado", "gr_avisado", -1),                # el día del traslado del que ya se te avisó
              ("preguntado", "gr_preguntado", False))       # ya se te ha preguntado qué hacer con el barrio que has ganado
