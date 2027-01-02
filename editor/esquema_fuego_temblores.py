"""Esquema del editor para el fuego que se extiende (juego/fuego_vecino.py) y los temblores de tierra (juego/temblores.py):
las secciones «fuego_vecino» y «temblores» de data/datos/calle_cielo.json."""
from juego.i18n import tr
from juego import fuego_vecino, temblores
from .esquema_policia_equipo import _campos_de

_PCT = tr("Por ciento.")
_SEG = tr("En segundos de juego real, no del reloj de la partida.")
_G_LIM = tr("Hasta dónde llega el fuego")
_G_RIT = tr("Cada cuánto salta")
_G_FGE = tr("La gente")
_G_CUA = tr("Cuándo tiembla")
_G_SAC = tr("El aviso y la sacudida")
_G_DAN = tr("Lo que te hace")
_G_REP = tr("Las réplicas")
_G_CAS = tr("Los daños en tus casas y negocios")

# clave: (etiqueta, grupo, ayuda, mínimo, máximo)
_FUEGO = {
    "fuegos_poco": (tr("Con «poco», fuegos a la vez como mucho"), _G_LIM, "", 1, 30), "fuegos_normal": (tr("Con «normal», fuegos a la vez"), _G_LIM, "", 1, 30),
    "fuegos_mucho": (tr("Con «mucho», fuegos a la vez"), _G_LIM, tr("Muchos a la vez pueden ir lentos en un equipo modesto."), 1, 30),
    "saltos_poco": (tr("Con «poco», saltos desde el primer fuego"), _G_LIM, "", 1, 20), "saltos_normal": (tr("Con «normal», saltos desde el primer fuego"), _G_LIM, "", 1, 20),
    "saltos_mucho": (tr("Con «mucho», saltos desde el primer fuego"), _G_LIM, "", 1, 20),
    "total_poco": (tr("Con «poco», saltos en todo el incendio"), _G_LIM, "", 1, 200), "total_normal": (tr("Con «normal», saltos en todo el incendio"), _G_LIM, "", 1, 200),
    "total_mucho": (tr("Con «mucho», saltos en todo el incendio"), _G_LIM, "", 1, 200),
    "alcance": (tr("Metros a los que puede saltar"), _G_LIM, "", 1, 30), "hijo_segundos": (tr("Segundos que dura un fuego nacido de otro"), _G_LIM, _SEG, 5, 600),
    "cada_poco": (tr("Con «poco», segundos entre intentos de saltar"), _G_RIT, _SEG, 1, 600), "cada_normal": (tr("Con «normal», segundos entre intentos"), _G_RIT, "", 1, 600),
    "cada_mucho": (tr("Con «mucho», segundos entre intentos"), _G_RIT, "", 1, 600),
    "lluvia_frena": (tr("Veces más despacio que se extiende con lluvia"), _G_RIT, "", 1, 50),
    "calle_pct": (tr("Sin vehículo ni fachada al lado, probabilidad de saltar a algo de la acera"), _G_RIT, _PCT, 0, 100),
    "explosion_poco": (tr("Con «poco», explosiones de cada cien que dejan un fuego"), _G_RIT, _PCT, 0, 100), "explosion_normal": (tr("Con «normal», explosiones que dejan un fuego"), _G_RIT, _PCT, 0, 100),
    "explosion_mucho": (tr("Con «mucho», explosiones que dejan un fuego"), _G_RIT, _PCT, 0, 100),
    "gente_metros": (tr("Metros a los que la gente huye del fuego"), _G_FGE, "", 1, 100), "quema_metros": (tr("Metros a los que quema a un peatón"), _G_FGE, "", 0.5, 20),
    "quema_gente": (tr("Salud que le quita cada segundo"), _G_FGE, "", 0, 100), "gente_suelo": (tr("Salud que siempre le queda"), _G_FGE, tr("El fuego no mata a un peatón."), 0, 100),
    "aviso_metros": (tr("Metros hasta los que se te dice a qué salta"), _G_FGE, "", 1, 500),
}
_ET_FUEGO = {"frases_vehiculo": tr("El fuego alcanza un vehículo"), "frases_fachada": tr("Prende una fachada"), "frases_calle": tr("Salta a algo de la calle"),
             "frases_tuya": tr("La fachada es de una propiedad tuya"), "frases_consejo": tr("El consejo, una vez por incendio")}
_TEMBLOR = {
    "dias_min": (tr("Días entre un temblor y otro, como poco"), _G_CUA, "", 1, 1000), "pct_leves": (tr("Con «leves», probabilidad cada día"), _G_CUA, _PCT, 0, 100),
    "pct_normales": (tr("Con «normales», probabilidad cada día"), _G_CUA, _PCT, 0, 100), "pct_fuertes": (tr("Con «fuertes», probabilidad cada día"), _G_CUA, _PCT, 0, 100),
    "hora_desde": (tr("Hora desde la que puede venir"), _G_CUA, "", 1, 23), "hora_hasta": (tr("Hora hasta la que puede venir"), _G_CUA, "", 1, 24),
    "plazo_minutos": (tr("Minutos de la partida que espera si no es buen momento"), _G_CUA, tr("En una misión, en el mar o con la policía detrás. Después pasa de largo."), 1, 1440),
    "aviso_segundos": (tr("Segundos de aviso antes de un temblor"), _G_SAC, _SEG, 1, 60), "aviso_replica": (tr("Segundos de aviso antes de una réplica"), _G_SAC, _SEG, 1, 60),
    "dura_1": (tr("Segundos que dura uno leve"), _G_SAC, "", 1, 120), "dura_2": (tr("Segundos que dura uno medio"), _G_SAC, "", 1, 120), "dura_3": (tr("Segundos que dura uno fuerte"), _G_SAC, "", 1, 120),
    "golpe_cada": (tr("Segundos entre sacudidas"), _G_SAC, "", 0.5, 30),
    "dano_1": (tr("Salud que quita lo que cae en uno leve"), _G_DAN, tr("Solo junto a una fachada."), 0, 100), "dano_2": (tr("Salud que quita en uno medio"), _G_DAN, "", 0, 100),
    "dano_3": (tr("Salud que quita en uno fuerte"), _G_DAN, "", 0, 100), "pared_metros": (tr("Metros de una fachada a los que te puede caer algo"), _G_DAN, "", 0.5, 20),
    "agachado_pct": (tr("Golpe que te llevas si te has agachado"), _G_DAN, _PCT, 0, 100), "caida_pct": (tr("Probabilidad de caerte si corres"), _G_DAN, _PCT, 0, 100),
    "caida_dano": (tr("Salud que quita la caída"), _G_DAN, "", 0, 100), "salud_suelo": (tr("Salud de la que no baja"), _G_DAN, tr("Un temblor nunca te mata."), 1, 100),
    "vehiculo_dano": (tr("Daño al vehículo si vas deprisa"), _G_DAN, tr("Por la fuerza del temblor, de 1 a 3."), 0, 1000), "vehiculo_vel": (tr("Metros por segundo desde los que es ir deprisa"), _G_DAN, "", 1, 100),
    "vehiculo_suelo_pct": (tr("Estado del que no baja el vehículo"), _G_DAN, _PCT, 1, 100), "animo_bien": (tr("Ánimo que da haberlo hecho bien"), _G_DAN, "", 0, 100),
    "dentro_pct": (tr("Probabilidad de llevarte un golpe si te pilla dentro de un sitio"), _G_DAN, _PCT, 0, 100), "fuego_pct": (tr("Probabilidad de que uno fuerte prenda fuego a algo"), _G_DAN, tr("Solo si el fuego se extiende, en Opciones."), 0, 100),
    "replicas_1": (tr("Réplicas de uno leve, como mucho"), _G_REP, "", 0, 20), "replicas_2": (tr("Réplicas de uno medio, como mucho"), _G_REP, "", 0, 20), "replicas_3": (tr("Réplicas de uno fuerte, como mucho"), _G_REP, "", 0, 20),
    "replica_min": (tr("Minutos de la partida hasta la primera, como poco"), _G_REP, "", 1, 10000), "replica_max": (tr("Minutos hasta la última, como mucho"), _G_REP, "", 1, 10000),
    "danos_1": (tr("Con uno leve, probabilidad de grietas en cada propiedad"), _G_CAS, _PCT, 0, 100), "danos_2": (tr("Con uno medio"), _G_CAS, _PCT, 0, 100), "danos_3": (tr("Con uno fuerte"), _G_CAS, _PCT, 0, 100),
    "danos_max": (tr("Propiedades dañadas a la vez, como mucho"), _G_CAS, "", 0, 100), "arreglo_min": (tr("Días hasta que se arreglan solas, como poco"), _G_CAS, "", 1, 365),
    "arreglo_max": (tr("Días hasta que se arreglan solas, como mucho"), _G_CAS, "", 1, 365), "arreglo_seguro": (tr("Días con el seguro de hogar"), _G_CAS, "", 1, 365),
}
_ET_TEMBLOR = {"frases_aviso": tr("El aviso"), "frases_aviso_replica": tr("El aviso de una réplica"), "frases_que_hacer": tr("Qué hacer, a pie"), "frases_que_hacer_coche": tr("Qué hacer, en un vehículo"),
               "frases_empieza_1": tr("Empieza uno leve"), "frases_empieza_2": tr("Empieza uno medio"), "frases_empieza_3": tr("Empieza uno fuerte"), "frases_cascote": tr("Te cae algo encima"),
               "frases_cascote_agachado": tr("Te cae algo, agachado o agachada"), "frases_caida": tr("Te caes por correr"), "frases_coche": tr("Ibas deprisa en un vehículo"),
               "frases_acaba_bien": tr("Acaba y no te ha pasado nada"), "frases_acaba": tr("Acaba y te has llevado algún golpe"), "frases_replicas": tr("Puede haber réplicas"),
               "frases_dentro": tr("Te pilla dentro de un sitio"), "frases_dentro_golpe": tr("Te pilla dentro y te llevas un golpe"), "frases_dano": tr("Una propiedad tuya con grietas"),
               "frases_dano_seguro": tr("Con grietas y seguro de hogar"), "frases_arreglado": tr("Ya está arreglada"), "frases_pareja": tr("Te escribe tu pareja"), "frases_diario": tr("En tu diario"),
               "frases_idea": tr("En «Qué puedo hacer ahora»")}

ESQUEMAS = {
    "ajuste_fuego_vecino": {"titulo": tr("El fuego que se extiende"),
                            "resumen": lambda d: tr("Con «normal», {n} fuegos a la vez como mucho").format(n=d.get("fuegos_normal", 4)),
                            "campos": _campos_de(fuego_vecino.AJ, _FUEGO, ("quema_metros", "lluvia_frena"), etiquetas=_ET_FUEGO,
                                                 listas={"averia": (tr("La avería que queda en una propiedad tuya"), tr("Una por línea, con su artículo: la fachada quemada."))},
                                                 huecos={"frases_vehiculo": "{que}, {donde}", "frases_fachada": "{que}, {donde}", "frases_calle": "{donde}", "frases_tuya": "{lugar}"})},
    "ajuste_temblores": {"titulo": tr("Los temblores de tierra"),
                         "resumen": lambda d: tr("Cada {n} días como poco").format(n=d.get("dias_min", 8)),
                         "campos": _campos_de(temblores.AJ, _TEMBLOR, ("golpe_cada", "pared_metros"), etiquetas=_ET_TEMBLOR,
                                              listas={"averia": (tr("La avería que queda en una propiedad tuya"), tr("Una por línea, con su artículo: las grietas del temblor.")),
                                                      "catastrofe": (tr("Cómo se llama en el rescate y la reconstrucción"), tr("Una por línea, con su artículo: el temblor."))},
                                              huecos={"frases_que_hacer": "{s}", "frases_que_hacer_coche": "{s}", "frases_replicas": "{hora}", "frases_idea": "{hora}", "frases_dano": "{lugar}, {dias}",
                                                      "frases_dano_seguro": "{lugar}", "frases_arreglado": "{lugar}", "frases_pareja": "{n}"})},
}
SECCIONES = [("fuego_vecino", tr("El fuego que se extiende"), "ajuste_fuego_vecino"), ("temblores", tr("Los temblores de tierra"), "ajuste_temblores")]


def aplicar(esquemas, secciones):
    esquemas.update(ESQUEMAS)
    nuevas = [x for x in SECCIONES if not any(s[0] == x[0] for s in secciones)]
    pos = next((k for k, x in enumerate(secciones) if x[0] == "captura_bandas"), len(secciones) - 1) + 1
    secciones[pos:pos] = nuevas
