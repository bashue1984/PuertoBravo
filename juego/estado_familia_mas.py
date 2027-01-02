"""Lo que guardan del protagonista la niñera fija (ninera_fija.py, en j.ninera_fija), los nietos (nietos.py, en j.nietos) y los
abuelos que se quedan con tus hijos (abuelos_cuidan.py, en j.abuelos)."""
from .subsistemas import Estado


class EstadoNineraFija(Estado):
    CAMPOS = (("contrato", "nfj_contrato", {}),      # {"id", "jornada", "desde", "sueldo", "debe", "prox", "impago", "trato", "auto", "subida", "detalle"}
              ("hoy", "nfj_hoy", {}),                # {"dia", "viene", "cuenta"}: si viene hoy y lo que ha hecho con los niños
              ("deudas", "nfj_deudas", {}),          # lo que quedó a deber a quien se despidió: {id: {"euros", "dia"}}
              ("peticion", "nfj_peticion", {}))      # la subida que te pide: {"uid", "euros", "dia"}


class EstadoNietos(Estado):
    CAMPOS = (("gente", "nie_gente", []),            # tus nietos: fichas como las de un hijo, con "de" (id de tu hijo), "otro" y "visto"
              ("espera", "nie_espera", {}),          # los que vienen en camino: {id de tu hijo: {"dia", "otro"}}
              ("contigo", "nie_contigo", {}),        # los que cuidas ahora: {"hijo", "ids", "fin", "tipo", "momentos", "hechos"}
              ("peticion", "nie_peticion", {}),      # lo que te pide tu hijo: {"uid", "hijo", "tipo", "motivo", "dia"}
              ("negado", "nie_negado", {}),          # cuántas veces seguidas le has dicho que no: {id de tu hijo: [veces, día]}
              ("mal", "nie_mal", {}),                # el último día que los cuidaste mal: {id de tu hijo: día}
              ("pedido", "nie_pedido", {}),          # el último día que le pediste que te los dejara
              ("sigue", "nie_sigue", 0))             # el número del último nieto


class EstadoAbuelos(Estado):
    CAMPOS = (("con", "abu_con", {}),                # quién se ha quedado con tus hijos: {id del hijo: {"quien", "hasta", "tipo"}}
              ("veces", "abu_veces", {}),            # los días en que se lo has pedido a cada uno
              ("oferta", "abu_oferta", {}))          # si se ofrecen ellos: {"uid", "quien", "tipo", "dia"}
