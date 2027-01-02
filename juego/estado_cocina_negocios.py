"""Lo que guarda el protagonista de las cocinas de sus negocios (cocina_negocios.py) y de los encargos de comida
(encargos_comida.py). Una partida de antes las lee vacías: sus bares y restaurantes empiezan con género al abrirla."""
from .subsistemas import Estado


class EstadoCocinaNegocios(Estado):
    """j.cocina_negocios: el género de la cocina de cada negocio, en raciones."""
    CAMPOS = (("locales", "cne_locales", {}),         # {id del negocio: {"lotes": [{"id", "n", "cad", "cal"}], "visto", "fuera", "prov", "repone", "propio"...}}
              ("stats", "cne_stats", {}))             # {"platos", "tirado", "propio"}: lo servido, lo echado a perder y lo que has puesto tú


class EstadoEncargosComida(Estado):
    """j.encargos_comida: lo que te piden que cocines para otros."""
    CAMPOS = (("lista", "ecm_lista", []),              # [{"uid", "cliente", "lugar", "receta", "n", "pago", "hasta", "aceptado", "listo": [{"n", "nota"}]}]
              ("fama", "ecm_fama", {}),                # {id del cliente: de -100 a 100}: lo que piensa de tu cocina
              ("num", "ecm_num", 0),                   # el número del último encargo
              ("ultima", "ecm_ultima", -1),            # la última hora de juego en que se miró si llega uno
              ("stats", "ecm_stats", {}))              # {"hechos", "fallados", "raciones", "euros"}
