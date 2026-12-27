"""Ajustes compartidos de trucos sin cargar el mundo ni sus controles."""
import math

from .ajustes import Ajustes
from .i18n import tr

# configurar() rellena esta lista sin sustituirla. El catálogo y las consultas
# del mundo necesitan la misma referencia incluso al arrancar por separado.
ARMAS = []             # la mina, el lanzallamas y el extintor (armas_trucos)


def _num(v, serie=0.0):
    try:
        n = float(v)
        return n if math.isfinite(n) else serie
    except (TypeError, ValueError):
        return serie


def umbral_espiritu():
    """Un mod puede ampliar el depósito sin aplazar la ventaja de los cien puntos."""
    return min(100.0, AJ("espiritu_max"))


AJ = Ajustes("ajustes_trucos", {
    "obstaculos_max": 12, "obstaculos_radio": 3, "obstaculos_delante": 4, "obstaculos_explosion": 6, "obstaculos_dano": 80,
    "lanzamiento_metros": 25, "lanzamiento_velocidad": 35,
    "conflictos_radio": 60, "conflictos_escuadra": 3, "conflictos_inicio": 45, "conflictos_descanso": 180, "conflictos_noticias_max": 40,
    "helicoptero_ataque_cada": 1.2, "helicoptero_ataque_dano": 12, "helicoptero_ataque_alcance": 120, "helicoptero_ataque_precision": 65,
    "policia_rebelde_bajas": 3, "policia_rebelde_escalada": 2, "policia_rebelde_max": 4, "policia_rebelde_radio": 55,
    "policia_rebelde_cada": 1.2, "policia_rebelde_dano_pct": 60,
    "robo_dinero_min": 5, "robo_dinero_max": 70, "conversion_persona_euros": 1000,
    "velocidad_inicial": 25, "velocidad_min": 0, "velocidad_max": 500, "espiritu_max": 100,
    "crecer_dano": 2, "crecer_salud": 1, "crecer_practica": 60, "comer_dano": 1, "comer_salud": 1, "comer_practica": 30,
    "contacto_metros": 2, "recoger_cada": 0.5, "aliados_metros": 120, "aliados_velocidad": 16,
    "mina_armado": 1, "mina_radio": 1.8, "mina_dano": 220, "mina_explosion": 7, "mina_metros_vehiculo": 12, "mina_testigos": 30,
    "llama_metros": 9, "llama_dano": 16, "llama_fuego_pct": 35, "extintor_metros": 7, "extintor_fuerza": 35,
    "propaga_segundos": 18, "propaga_metros": 9, "fuegos_max": 14, "fuego_vida_max": 900,
    "prensa_estrellas": 3, "prensa_metros": 45, "medico_espera": 12, "medico_dura": 25,
    "periodico_precio": 2, "periodicos_max": 12, "noticias_max": 30, "plazos_recargo": 10,
    "mercado_compra_pct": 55, "mercado_venta_pct": 35, "mercado_lotes": 6, "mercado_estado_min": 45, "vender_pct": 60,
    "npc_sueldo_min": 40, "npc_sueldo_max": 160, "npc_comida": 15, "npc_estudio": 90, "npc_gimnasio": 25, "npc_negocio_pct": 12,
    "muerte_banda_metros": 40, "tienda_horas": 8,
}, {
    "noticias_policia_rebelde": [tr("{agente} ha atacado a {victima}; la policía busca al agente rebelde.")],
    "policia_rebelde_armas": ["uzi", "escopeta", "fusil", "minigun"],
    "frases_marcada": [tr("Esta partida queda marcada con trucos: desde ahora no gana logros.")],
    "frases_prensa_llega": [tr("Se oye un helicóptero de la tele por encima: Canal Bravo sigue la persecución en directo."),
                            tr("Un helicóptero de la prensa se pone encima de la persecución. Te están sacando en directo.")],
    "frases_prensa_directo": [tr("En la radio de un coche: «Seguimos en directo la persecución por {barrio}».") ,
                              tr("El helicóptero de la tele baja un poco: «{barrio}, la persecución sigue»."),
                              tr("Desde el aire, el reportero cuenta que vas hacia el {rumbo}.")],
    "frases_prensa_se_va": [tr("El helicóptero de la prensa se retira: la persecución ha terminado.")],
    "noticias_persecucion": [tr("Persecución en directo por {barrio}: la policía tuvo que dejarlo.") , tr("Canal Bravo emitió en directo una persecución por {barrio}.")],
    "frases_medico_llega": [tr("Llega un helicóptero médico y se posa cerca de {nombre}.")],
    "frases_medico_se_va": [tr("El helicóptero médico despega con el herido hacia el hospital.")],
    "noticias_medico": [tr("Un helicóptero médico atendió a una persona herida en {barrio}.")],
    "noticias_fuego": [tr("Un incendio se extiende por {barrio}. Los bomberos piden que nadie se acerque.")],
    "noticias_mina": [tr("Una explosión en {barrio}: la policía habla de un artefacto incendiario.")],
    "noticias_negocio": [tr("{nombre} se queda con {negocio}. Dicen que lleva años ahorrando.")],
    "noticias_estudio": [tr("{nombre} termina sus estudios y lo celebra con los amigos.")],
    "noticias_mercado": [tr("Se vende de segunda mano un {modelo} en {sitio}: los compradores hacen cola.")],
    "noticias_guerra": [tr("La guerra por {barrio} sigue abierta: nadie da su brazo a torcer.")],
})
