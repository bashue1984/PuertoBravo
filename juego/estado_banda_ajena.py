"""Lo que banda_ajena.py guarda del protagonista, en j.banda_ajena: la banda en la que has entrado (que no es la tuya), tu
rango y tu respeto dentro, tus compañeros, lo que les debes, las invitaciones y el golpe al jefe.

Las claves llevan delante bj_ y van sueltas dentro de «jugador», como las de los demás estados: una partida de antes las
lee como una partida nueva, sin banda ninguna. Cada protagonista de la partida tiene las suyas."""
from .subsistemas import Estado


class EstadoBandaAjena(Estado):
    CAMPOS = (("banda", "bj_banda", ""),                    # la banda en la que estás; vacío, en ninguna
              ("desde", "bj_desde", -1),                    # el día en que entraste
              ("rango", "bj_rango", ""),                    # el id de tu rango (banda_ajena_rangos)
              ("puntos", "bj_puntos", 0.0),                 # lo que llevas ganado para subir de rango
              ("respeto", "bj_respeto", 0.0),               # de 0 a 100: lo que te respetan dentro
              ("gente", "bj_gente", []),                    # [{"id", "n", "g", "c", "lealtad", "charla", "apuro"}]
              ("deuda", "bj_deuda", 0),                     # la parte de lo que ganas que aún no has entregado
              ("deuda_dia", "bj_deuda_dia", -1),            # desde qué día la debes
              ("negro", "bj_negro", None),                  # el dinero sin justificar que llevabas la última medianoche
              ("hechos", "bj_hechos", {}),                  # {"dia", "ids"}: los encargos de hoy
              ("cumplidos", "bj_cumplidos", 0),
              ("fallados", "bj_fallados", 0),
              ("ultimo", "bj_ultimo", -1),                  # el último día que hiciste algo por la banda
              ("ronda", "bj_ronda", -1),                    # el último día que invitaste a una ronda
              ("refuerzos", "bj_refuerzos", -1),            # el último día que llamaste a los tuyos
              ("traiciones", "bj_traiciones", 0),           # los suyos que has tumbado estando dentro
              ("rivales", "bj_rivales", {}),                # {"dia", "n"}: enemigos de la banda tumbados hoy
              ("aviso", "bj_aviso", -1),                    # hasta qué día tienes para recuperar el respeto; -1, sin aviso
              ("invitacion", "bj_invitacion", None),        # {"banda", "hasta", "como"}
              ("proxima", "bj_proxima", 0),                 # desde qué día puede volver a llegar una invitación
              ("rechazadas", "bj_rechazadas", {}),          # {banda: hasta qué día no te vuelve a llamar}
              ("vetos", "bj_vetos", {}),                    # {banda: hasta qué día no te dejan entrar}
              ("prueba", "bj_prueba", None),                # {"banda", "encargo", "desde"}: la prueba de entrada
              ("escapes", "bj_escapes", 0),                 # las veces que has dado esquinazo a la policía
              ("golpe", "bj_golpe", None),                  # {"hechos": [ids], "sospecha", "avisado"}
              ("cuarteles", "bj_cuarteles", {}),            # {banda: el id del sitio donde se la encuentra}
              ("tomadas", "bj_tomadas", []),                # las bandas que ya son tuyas: no andan por ahí como rivales
              ("historial", "bj_historial", []))            # [{"banda", "desde", "hasta", "rango", "como"}]
