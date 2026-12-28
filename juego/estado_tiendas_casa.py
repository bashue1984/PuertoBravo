"""Lo que se guarda del calzado que se gasta (ropa_usada.py) y de lo sucia que está cada casa tuya (casa_limpia.py), y de los
patios (patio_casa.py)."""
from .subsistemas import Estado


class EstadoTiendasCasa(Estado):
    CAMPOS = (
        ("calzado", "calzado_gasto", {}),         # {par en minúsculas: desgaste, de 0 a 100}
        ("roto_dicho", "ropa_rota_dicha", []),    # lo que ya se ha dicho que está inservible, para no repetirlo
        ("casas", "casas_suciedad", {}),          # {id de la casa: {id de la tarea: suciedad, de 0 a 100}}
        ("casa_usada", "casas_usadas", {}),       # {id de la casa: último día que entraste}
        ("casa_dias", "casas_dias", {}),          # {"animo": día, "pareja": día}: lo que solo cuenta una vez al día
    )


class EstadoPatioCasa(Estado):
    CAMPOS = (
        ("casas", "patios_casas", {}),            # {id de la casa: {"bancales", "gallinero", "gallinas", "huevos", "grano", "flores"}}
        ("descanso", "patio_descanso", 0),        # el último día que te subió el ánimo sentarte en uno
    )
