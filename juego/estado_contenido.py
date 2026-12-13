"""Lo que guarda del protagonista el contenido en línea por perfiles (contenido_red.py, issues 154 y 155), en j.contenido.

Viaja dentro del personaje que guarda el servidor, que lo conserva aunque no lo entienda; el libro que manda es el del
servidor. La suma (cn_suma) la comprueba el servidor al guardar: si no cuadra, se queda con lo de antes."""
import hashlib
import json

from .subsistemas import Estado

CLAVES = ("cn_esquema", "cn_seq", "cn_hora", "cn_pend", "cn_ins", "cn_activos")       # las mismas que servidor/contenido.py


def suma(d):
    """La misma cuenta que servidor/contenido.suma_estado."""
    crudo = json.dumps({k: d.get(k) for k in CLAVES}, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=str)
    return hashlib.sha256(crudo.encode("utf-8")).hexdigest()[:12]


class EstadoContenido(Estado):
    """j.contenido: cuántas liquidaciones lleva, la que espera respuesta, la escena privada y los negocios propios apuntados."""
    CAMPOS = (("esquema", "cn_esquema", 1),
              ("seq", "cn_seq", 0),                    # el número de la última liquidación
              ("hora", "cn_hora", None),               # [día, hora] de la última liquidación
              ("pend", "cn_pend", []),                 # liquidaciones sin respuesta del servidor: se reenvían al volver
              ("ins", "cn_ins", None),                 # la escena privada en la que estás: {"id", "tipo"}
              ("activos", "cn_activos", []),           # los negocios propios que ya conoce el servidor
              ("suma_", "cn_suma", ""))

    def a_dict(self):
        d = super().a_dict()
        d["cn_suma"] = suma(d)
        return d
