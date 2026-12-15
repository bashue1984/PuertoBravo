"""Estado persistente de las mecánicas locales de la edición comunitaria."""
from .subsistemas import Estado


class EstadoComunidad(Estado):
    CAMPOS = (
        ("herencia", "herencia_personaje", {}),
        ("ciclo_vida", "ciclo_vida", {}),
        ("equipo", "equipo_especial", {}),
        ("rehabilitaciones", "rehabilitaciones", {}),
        ("doble", "doble_jugador", {}),
        ("alma", "alma", {}),
        ("patrimonio", "patrimonio", {}),
        ("bienestar", "bienestar_social", {}),
        ("movilidad", "apoyos_movilidad", {}),
        ("empresa_temporal", "empresa_temporal", {}),
        ("produccion_sustancias", "produccion_sustancias", {}),
        ("comida", "comida_peligrosa", {}),
        ("nucleo", "nucleo_leal", {}),
        ("interiores", "interiores_fisicos", {}),
        ("herencias_hogares", "herencias_hogares", {}),
        ("negocios_operacion", "negocios_operacion_datos", {}),
        ("rutinas_vehiculos", "rutinas_vehiculos", {}),
        ("vuelos_npc", "vuelos_npc", {}),
        ("sobrenatural", "cronicas_sobrenaturales", {}),
        ("cabildos", "asambleas_civicas", {}),
        ("enlace_frente", "intercambio_frente", {}),
        ("ediciones", "ediciones_locales", {}),
    )
