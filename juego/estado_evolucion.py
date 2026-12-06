"""Lo que guardan del protagonista las mecánicas nuevas de la 1.8.5 que salieron del foro (mensajes 1012 y 1013) y del
estudio de otros juegos accesibles: cada una en su Estado, en j.<nombre> (juego/subsistemas.py)."""
from .subsistemas import Estado


class EstadoJoyas(Estado):
    """j.joyas (joyas_puestas.py): las joyas del joyero que llevas puestas, las que has regalado y quien las lleva."""
    CAMPOS = (("puestas", "jp_puestas", {}),          # {ranura: uid de la pieza del joyero}
              ("regaladas", "jp_regaladas", {}),      # {pid: [pieza]}: lo que le has regalado, que lleva puesto
              ("dia_prestigio", "jp_dia_prestigio", -1),   # el último día en que tu elegancia te dio prestigio
              ("robadas", "jp_robadas", []),          # las que te han quitado de un tirón: [{"pieza", "dia"}], por si aparecen
              ("t_robo", "jp_t_robo", 0.0))           # minutos de juego hasta la próxima vez que se mira el riesgo


class EstadoArsenal(Estado):
    """j.arsenal (arsenal_banda.py): el armero de tu banda y el equipo de cada miembro."""
    CAMPOS = (("armas", "ars_armas", {}),             # {id del arma: cuántas}
              ("municion", "ars_municion", {}),       # {id del arma: balas}
              ("equipo", "ars_equipo", {}),           # {id del miembro: {"pri": id, "sec": id, "balas": n}}
              ("historial", "ars_historial", []))     # los últimos movimientos: [texto]


class EstadoTallerArmas(Estado):
    """j.taller_armas (taller_modelos.py): las existencias por modelo del taller oculto, la cola y las mejoras."""
    CAMPOS = (("stock", "tam_stock", {}),             # {modelo: cuántas hechas}
              ("cola", "tam_cola", []),               # [{"modelo", "n", "hechas", "horas"}]: lo que se fabrica, en orden
              ("mejoras", "tam_mejoras", []),         # los ids de las mejoras compradas
              ("destino", "tam_destino", {}),         # {modelo: "pedido" | "venta" | "banda"}
              ("ventas", "tam_ventas", []),           # el historial: [texto]
              ("clientes", "tam_clientes", {}),       # {banda: pedidos cumplidos}: los fieles repiten
              ("armadas", "tam_armadas", {}))         # {banda: armas que les has vendido}: les da fuerza


class EstadoAscensos(Estado):
    """j.ascensos (ascensos.py): quién espera un ascenso que no cabe, desde cuándo, y lo que le has prometido."""
    CAMPOS = (("esperan", "asc_esperan", {}),         # {id del miembro: día desde el que espera}
              ("grados", "asc_grados", {}),           # {id del miembro: grado dentro de su rango}
              ("promesa", "asc_promesa", {}),         # {id del miembro: día en que le prometiste el siguiente hueco}
              ("aviso", "asc_aviso", -1))             # el último día en que se avisó de quién espera


class EstadoAvisos(Estado):
    """j.avisos (avisos_juego.py): el último parte de la noche y los retos de la semana."""
    CAMPOS = (("parte", "av_parte", []),              # lo que pasó la última medianoche, una cosa por línea
              ("parte_dia", "av_parte_dia", -1),
              ("retos", "av_retos", []),              # [{"id", "n", "euros", "base", "hecho"}]
              ("semana", "av_semana", -1))            # el día en que empezaron los retos de esta semana


class EstadoApagones(Estado):
    """j.apagones (apagones.py): el apagón de hoy, si lo hay."""
    CAMPOS = (("mapa", "apg_mapa", ""),
              ("barrio", "apg_barrio", ""),           # el barrio sin luz, o nada
              ("desde", "apg_desde", 0),              # minuto absoluto de la partida (día × 1440 + minuto)
              ("hasta", "apg_hasta", 0),
              ("dicho", "apg_dicho", 0))              # 0, aún no se ha dicho; 1, se ha dicho que empieza; 2, que vuelve la luz


class EstadoSedes(Estado):
    """j.sedes (sedes_banda.py): las sedes de tu banda en el mapa, el asalto que se prepara y el libro de la caja."""
    CAMPOS = (("lista", "sb_lista", []),              # [{"uid", "tipo", "mapa", "barrio", "resistencia", "mando"}]
              ("xy", "sb_xy", {}),                    # {id del lugar: [x, y]}: dónde quedó cada sede y cada base rival
              ("asalto", "sb_asalto", {}),            # {"uid", "rival", "minuto"}: el asalto que se prepara
              ("libro", "sb_libro", []),              # los últimos movimientos de la caja
              ("droga_caja", "sb_droga_caja", False),  # lo que traen los que venden, a la caja
              ("fiesta", "sb_fiesta", -1),            # el día de la última fiesta
              ("celebrado", "sb_celebrado", {}))      # {id del miembro: día en que celebrasteis su cumpleaños}


class EstadoSeguridad(Estado):
    """j.seguridad (seguridad_privada.py): la seguridad contratada en tus casas y negocios, y las ampliaciones de los almacenes."""
    CAMPOS = (("contratos", "seg_contratos", {}),     # {id del lugar: id del escalón}
              ("ampliado", "seg_ampliado", {}))       # {"almacen" o "sotano": veces ampliado}


class EstadoTalentos(Estado):
    """j.talentos (habilidades_mas.py): los talentos que has elegido."""
    CAMPOS = (("elegidos", "tal_elegidos", []),)


class EstadoMascotasMas(Estado):
    """j.mascotas_mas (mascotas_mas.py): tu perro esperando o vigilando, su salud y tu gato."""
    CAMPOS = (("espera", "mm_espera", None),          # [x, y] donde le has dicho que espere, o None
              ("vigila", "mm_vigila", False),         # espera vigilando tu coche
              ("enfermo", "mm_enfermo", False),
              ("vacuna", "mm_vacuna", -1),            # hasta qué día está vacunado
              ("gato", "mm_gato", {}))                # {"nombre", "vinculo", "hambre"}, o vacío


class EstadoDesgaste(Estado):
    """j.desgaste (desgaste.py): lo limpias que están tus armas y las averías de tus casas y negocios."""
    CAMPOS = (("armas", "dg_armas", {}),              # {id del arma: de 0 a 100}
              ("avisar", "dg_avisar", ""),            # el arma de la que avisar al acabar la pelea
              ("locales", "dg_locales", {}))          # {id del lugar: la avería}


class EstadoMercado(Estado):
    """j.mercado_vivo (mercado_vivo.py): lo que has vendido estos días, que baja su precio."""
    CAMPOS = (("ventas", "mv_ventas", {}),)


class EstadoNegocios(Estado):
    """j.negocios_vida (negocios_vida.py): la plantilla con nombres, la especialidad de cada negocio y quién falta hoy."""
    CAMPOS = (("plantilla", "nv_plantilla", {}),      # {id del negocio: [{"n", "g", "turno", "animo"}]}
              ("especialidad", "nv_especialidad", {}),
              ("faltan", "nv_faltan", {}))


class EstadoMundoAbierto(Estado):
    """j.mundo_abierto (mundo_abierto.py): las localidades que ya se han abierto."""
    CAMPOS = (("abiertas", "ma_abiertas", []),)
