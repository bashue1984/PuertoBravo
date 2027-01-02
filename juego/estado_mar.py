"""Lo que se guarda del mar: tu libro de capturas (pesca_capturas.py), lo que llevas vivido en alta mar (mar_abierto.py) y la
tripulación pirata en la que estés (piratas.py). Cada protagonista de la partida tiene lo suyo; una partida de antes lo lee
vacío y sigue igual."""
from .subsistemas import Estado


class EstadoCapturas(Estado):
    """El libro de capturas."""
    CAMPOS = (("especies", "pz_especies", {}),             # {nombre del pez: {"n", "kg", "cm", "valor", "dia", "mapa"}}, el mejor de cada una
              ("pizarra", "pz_pizarra", []))               # las especies cuyo récord de la lonja es tuyo


class EstadoMarAbierto(Estado):
    """Alta mar."""
    CAMPOS = (("fuerza", "am_fuerza", 1),                  # cómo está la mar, de 0 (calma) a 4 (temporal)
              ("cambia", "am_cambia", -1.0),               # el minuto de la partida en que puede cambiar
              ("viene", "am_viene", None),                 # {"cuando": minuto, "fuerza"}: lo que ya se ve venir
              ("rumbo_ola", "am_rumbo_ola", 200.0),        # de dónde vienen las olas, en grados
              ("faro", "am_faro", True),                   # la radiobaliza de la costa, encendida o apagada por ti
              ("salidas", "am_salidas", 0),                # las veces que has pasado a alta mar
              ("lejos", "am_lejos", 0),                    # lo más lejos que has estado de la costa, en metros
              ("explicado", "am_explicado", False))        # ya te han contado cómo va esto


class EstadoPiratas(Estado):
    """La tripulación."""
    CAMPOS = (("nombre", "pr_nombre", ""),                 # la tripulación en la que estás; vacío, en ninguna
              ("desde", "pr_desde", -1),                   # el día en que entraste
              ("rango", "pr_rango", ""),                   # el id de tu rango (piratas_rangos)
              ("meritos", "pr_meritos", 0.0),              # lo que llevas para subir de rango
              ("lealtad", "pr_lealtad", 0.0),              # de 0 a 100: lo que se fían de ti
              ("sospecha", "pr_sospecha", 0.0),            # de 0 a 100: lo que se huelen de lo que les escondes
              ("contacto", "pr_contacto", False),          # ya te han hablado de ellos
              ("prueba", "pr_prueba", None),               # {"desde": día}: la prueba de entrada, pendiente
              ("golpes", "pr_golpes", {}),                 # {tipo de golpe: las veces que ha salido bien}
              ("fallados", "pr_fallados", 0),
              ("dia_golpe", "pr_dia_golpe", -1),           # el día del último golpe
              ("hoy", "pr_hoy", 0),                        # los golpes de ese día
              ("ultimo", "pr_ultimo", -1),                 # el último día que hiciste algo por ellos
              ("botin", "pr_botin", 0),                    # lo que llevas ganado con ellos
              ("escondido", "pr_escondido", 0),            # lo que te has quedado sin decirlo
              ("encima", "pr_encima", None),               # {"valor", "golpe"}: el botín a bordo, sin repartir
              ("aviso", "pr_aviso", -1),                   # hasta qué día tienes para arreglarlo; -1, sin aviso
              ("compa", "pr_compa", []),                   # los compañeros: [{"n", "g", "lealtad", "charla"}]
              ("uno_tuyo", "pr_uno_tuyo", ""),             # el de tu propia banda que va contigo
              ("ronda", "pr_ronda", -1),                   # el último día que invitaste
              ("trato", "pr_trato", 0),                    # 0, nada; 1, hablaste con la guardia costera; 2, ya los has entregado
              ("venganza", "pr_venganza", -1),             # desde qué día pueden venir a por ti; -1, nadie viene
              ("voto", "pr_voto", -1),                     # hasta qué día no puedes volver a pedir la votación
              ("vetado", "pr_vetado", -1),                 # hasta qué día no te dejan volver
              ("limpio", "pr_limpio", -1),                 # hasta qué día la guardia costera mira para otro lado
              ("historial", "pr_historial", []))           # [{"nombre", "desde", "hasta", "rango", "como"}]
