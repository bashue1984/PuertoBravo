"""Lo que guardan del protagonista las ampliaciones de sus negocios, la cabina de pintura de sus talleres, los encargos de
su funeraria y la última cuenta de cada negocio (ampliar_negocios.py, cabina_pintura.py, ataudes_distancia.py y
cuenta_negocio.py). Una partida de antes las lee vacías."""
from .subsistemas import Estado


class EstadoAmpliaciones(Estado):
    """j.ampliaciones (ampliar_negocios.py)."""
    CAMPOS = (("negocios", "amp_negocios", {}),)            # {id del negocio: {id de la ampliación: {"lista": día en que funciona, "revision": día, "averia": lo que cuesta arreglarla}}}


class EstadoCabina(Estado):
    """j.cabina (cabina_pintura.py)."""
    CAMPOS = (("talleres", "cab_talleres", {}),            # {id del taller: {"filtros": de 0 a 100, "pintados", "dia" y "hechos": los encargos de clientes ya hechos hoy}}
              ("mascarillas", "cab_mascarillas", 0),       # las que te quedan
              ("practica", "cab_practica", 0.0),           # de 0 a 100: tu mano con la pistola
              ("dia", "cab_dia", -1),                      # el último día que pintaste para un cliente, y cuántos llevas
              ("hoy", "cab_hoy", 0))


class EstadoAtaudes(Estado):
    """j.ataudes_distancia (ataudes_distancia.py)."""
    CAMPOS = (("pedidos", "fn_pedidos", []),)              # [{"local", "pieza" ("flores" para los ramos), "n", "minuto" en que llega}]


class EstadoCuentaNegocio(Estado):
    """j.cuenta_negocio (cuenta_negocio.py)."""
    CAMPOS = (("anoche", "cnt_anoche", {}),)               # {id del negocio: {"dia", "total", "lineas": [frases de la cuenta]}}
