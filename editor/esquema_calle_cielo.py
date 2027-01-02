"""Esquema del editor para la calle, la policía y el cielo (data/datos/calle_cielo.json, 1.8.9): los avisos de policía que se
quedan a medias (juego/aviso_pendientes.py), el helicóptero que dispara (juego/helicoptero_ataque.py), los aparatos que
cruzan el cielo (juego/cielo_ambiente.py), el fondo de los barrios (juego/ambiente_barrios.py), los nombres de los peatones (juego/nombres_gente.py) y cruzarte por la calle con
gente que conoces (juego/gente_conocida.py). También huir a nado (juego/huida_agua.py), los asaltos a casas y comercios
(juego/asaltos.py), llamar al 112 por uno de ellos (juego/aviso_112.py), taparse la cara (juego/mascaras.py), cómo lo ven
los demás (juego/cara_tapada.py) y que te secuestre una banda (juego/captura.py)."""
from juego.i18n import tr
from juego import ambiente_barrios, asaltos, aviso_112, aviso_pendientes, captura, cara_tapada, cielo_ambiente, gente_conocida, helicoptero_ataque, huida_agua, mascaras, nombres_gente
from .esquema_policia_equipo import _campos_de, c

_G_CIERRE = tr("El cierre de un aviso que no avanza")
_G_CUANDO = tr("Cuándo dispara")
_G_TIRO = tr("La ráfaga")
_G_CADA = tr("Cada cuánto")
_G_VUELO = tr("El vuelo")
_PCT = tr("Por ciento.")
_SEG = tr("En segundos de juego real, no del reloj de la partida.")

# clave: (etiqueta, grupo, ayuda, mínimo, máximo)
_AVISO = {
    "plazo_largo": (tr("Segundos sin avances con «mucha paciencia»"), _G_CIERRE, "", 5, 7200),
    "plazo_normal": (tr("Segundos sin avances con «sí»"), _G_CIERRE, "", 5, 7200),
    "plazo_corto": (tr("Segundos sin avances con «enseguida»"), _G_CIERRE, "", 5, 7200),
    "plazo_aviso": (tr("Segundos antes del cierre en que avisa la central"), _G_CIERRE, tr("0, sin aviso."), 0, 600),
    "paga_cierre": (tr("Lo que se cobra si el aviso se cierra solo, por ciento"), _G_CIERRE, "", 0, 100),
    "gps_metros": (tr("Metros a partir de los que el GPS te lleva a quien queda"), _G_CIERRE, tr("Más cerca, no hace falta."), 1, 500),
}
_HELI = {
    "nivel": (tr("Nivel de búsqueda desde el que dispara"), _G_CUANDO, tr("El 5 es el más alto. El helicóptero llega con el nivel que dicen los ajustes de la calle."), 1, 5),
    "primera_espera": (tr("Segundos desde que te localiza hasta el primer aviso"), _G_CUANDO, "", 0, 600),
    "espera_normal": (tr("Segundos entre ráfagas con la policía normal"), _G_CUANDO, "", 1, 600),
    "espera_dura": (tr("Segundos entre ráfagas con la policía dura"), _G_CUANDO, "", 1, 600),
    "espera_implacable": (tr("Segundos entre ráfagas con la policía implacable"), _G_CUANDO, "", 1, 600),
    "aviso_normal": (tr("Segundos para ponerte a cubierto con la policía normal"), _G_CUANDO, "", 1, 60),
    "aviso_dura": (tr("Segundos para ponerte a cubierto con la policía dura"), _G_CUANDO, "", 1, 60),
    "aviso_implacable": (tr("Segundos para ponerte a cubierto con la policía implacable"), _G_CUANDO, "", 1, 60),
    "tiros": (tr("Balas de cada ráfaga"), _G_TIRO, "", 1, 50),
    "tiro_cada": (tr("Segundos entre bala y bala"), _G_TIRO, "", 0.02, 5),
    "acierto_normal": (tr("Probabilidad de que acierte cada bala con la policía normal"), _G_TIRO, _PCT, 0, 100),
    "acierto_dura": (tr("Probabilidad de que acierte cada bala con la policía dura"), _G_TIRO, _PCT, 0, 100),
    "acierto_implacable": (tr("Probabilidad de que acierte cada bala con la policía implacable"), _G_TIRO, _PCT, 0, 100),
    "dano_normal": (tr("Daño de cada bala con la policía normal"), _G_TIRO, tr("De los 100 de salud, antes de la dificultad y el chaleco."), 1, 100),
    "dano_dura": (tr("Daño de cada bala con la policía dura"), _G_TIRO, "", 1, 100),
    "dano_implacable": (tr("Daño de cada bala con la policía implacable"), _G_TIRO, "", 1, 100),
    "agachado": (tr("Acierto si estás agachado o agachada, por ciento del normal"), _G_TIRO, "", 0, 100),
    "vehiculo_dano": (tr("Daño al vehículo en el que vas, por ciento del de la bala"), _G_TIRO, "", 1, 1000),
    "vehiculo_pasa": (tr("Probabilidad de que la bala que da al vehículo te roce a ti"), _G_TIRO, _PCT, 0, 100),
}
_CIELO = {
    "pocos_min": (tr("Con «pocos», segundos entre uno y otro, como poco"), _G_CADA, _SEG, 5, 36000),
    "pocos_max": (tr("Con «pocos», como mucho"), _G_CADA, "", 5, 36000),
    "normal_min": (tr("Con «normal», como poco"), _G_CADA, "", 5, 36000),
    "normal_max": (tr("Con «normal», como mucho"), _G_CADA, "", 5, 36000),
    "muchos_min": (tr("Con «muchos», como poco"), _G_CADA, "", 5, 36000),
    "muchos_max": (tr("Con «muchos», como mucho"), _G_CADA, "", 5, 36000),
    "dentro_espera": (tr("Segundos que espera si no es buen momento"), _G_CADA, tr("Dentro de un sitio, con la policía detrás o volando tú."), 1, 3600),
    "recorrido": (tr("Metros a los que se le empieza y se le deja de oír"), _G_VUELO, "", 100, 5000),
    "desvio_max": (tr("Metros a los que pasa de ti, como mucho"), _G_VUELO, tr("0, siempre justo por encima."), 0, 1000),
}
_G_NUM = tr("Números")
_EUR = tr("En euros.")
_AGUA = {
    "nivel": (tr("Nivel de búsqueda desde el que te siguen por el agua"), _G_CUANDO, "", 1, 5),
    "llega_2": (tr("Segundos que tarda la primera lancha con nivel 2"), _G_CUANDO, "", 0, 600),
    "llega_3": (tr("Segundos con nivel 3"), _G_CUANDO, "", 0, 600),
    "llega_4": (tr("Segundos con nivel 4"), _G_CUANDO, "", 0, 600),
    "llega_5": (tr("Segundos con nivel 5"), _G_CUANDO, "", 0, 600),
    "suave_llega": (tr("Por cuánto se multiplican con «suave»"), _G_CUANDO, "", 1, 10),
    "lanchas_2": (tr("Lanchas a la vez con nivel 2"), _G_NUM, "", 1, 8),
    "lanchas_3": (tr("Lanchas con nivel 3"), _G_NUM, "", 1, 8),
    "lanchas_4": (tr("Lanchas con nivel 4"), _G_NUM, "", 1, 8),
    "lanchas_5": (tr("Lanchas con nivel 5"), _G_NUM, "", 1, 8),
    "disparan_nivel": (tr("Nivel desde el que disparan"), _G_CUANDO, "", 1, 6),
    "heli_nivel": (tr("Nivel desde el que acude el helicóptero"), _G_CUANDO, "", 1, 6),
    "oculto_segundos": (tr("Segundos bajo el agua para que dejen de verte"), _G_NUM, "", 0, 60),
    "buceo_ritmo": (tr("Cuánto más deprisa les despistas bajo el agua, veces"), _G_NUM, "", 1, 20),
    "propulsor_ritmo": (tr("Y con el propulsor"), _G_NUM, "", 1, 20),
    "coger_metros": (tr("Metros a los que una lancha te puede sacar del agua"), _G_NUM, "", 1, 50),
    "coger_segundos": (tr("Segundos a tu lado para sacarte"), _G_NUM, "", 1, 60),
}
_ASALTOS = {
    "metros_min": (tr("Metros del sitio más cercano que vale"), _G_NUM, "", 0, 500),
    "metros_max": (tr("Metros del más lejano"), _G_NUM, "", 10, 2000),
    "puerta": (tr("Metros alrededor de la puerta donde están"), _G_NUM, "", 1, 50),
    "pocos": (tr("Cuánto salen con «pocos», frente a normales"), _G_CADA, "", 0.01, 1),
    "muchos": (tr("Y con «muchos»"), _G_CADA, "", 1, 20),
    "opinion_barrio": (tr("Lo que sube la opinión del barrio"), _G_NUM, "", 0, 100),
    "prestigio": (tr("Prestigio que da"), _G_NUM, "", 0, 100),
}
_A112 = {
    "cerca_metros": (tr("Metros a los que estás delante y lo ves pasar de verdad"), _G_NUM, tr("Más lejos, lo resuelve la patrulla al llegar."), 5, 200),
    "llega_metros": (tr("Metros a los que la patrulla ya ha llegado"), _G_NUM, "", 5, 200),
    "detienen_pct": (tr("Veces que los detienen"), _G_NUM, _PCT, 0, 100),
    "prestigio": (tr("Prestigio por avisar"), _G_NUM, "", 0, 100),
    "prestigio_nota": (tr("Prestigio por dar parte después"), _G_NUM, "", 0, 100),
    "nota_segundos": (tr("Segundos después en que aún toman nota"), _G_NUM, _SEG, 0, 36000),
    "margen_segundos": (tr("Segundos de más que dura el asalto si va una patrulla"), _G_NUM, _SEG, 0, 600),
}
_CARA = {
    "comenta_metros": (tr("Metros a los que alguien lo comenta"), _G_NUM, "", 1, 60),
    "comenta_min": (tr("Segundos entre comentarios, como poco"), _G_CADA, _SEG, 1, 3600),
    "comenta_max": (tr("Y como mucho"), _G_CADA, _SEG, 1, 3600),
    "se_aparta_pct": (tr("Veces que, en vez de comentarlo, se aleja de ti"), _G_NUM, _PCT, 0, 100),
    "tregua_segundos": (tr("Segundos sin que te lo pida otro agente"), _G_NUM, _SEG, 0, 36000),
    "excusa_pct": (tr("Veces que cuela la excusa"), _G_NUM, _PCT, 0, 100),
    "excusa_frio_pct": (tr("Veces que cuela en invierno"), _G_NUM, _PCT, 0, 100),
    "se_queda_pct": (tr("Veces que el agente se queda con tu cara"), _G_NUM, _PCT, 0, 100),
    "se_queda_prestigio": (tr("Prestigio que pierdes entonces"), _G_NUM, "", 0, 100),
    "control_busqueda": (tr("Nivel de búsqueda si te niegas en un control"), _G_NUM, "", 1, 5),
}
_ET_A112 = {"frases_llamas": tr("Llamas por un asalto a un sitio"), "frases_llamas_tuyo": tr("Llamas y el sitio es tuyo"), "frases_llamas_calle": tr("Llamas por algo en plena calle"), "frases_ya": tr("Llamas otra vez"),
            "frases_detienen": tr("Los detienen"), "frases_escapan": tr("Se les escapan"), "frases_tuyo_bien": tr("Y era tuyo"), "frases_es_tuyo": tr("Detrás del aviso del asalto, si es tuyo"),
            "frases_nota": tr("Das parte de un asalto que ya ha pasado"), "frases_nota_robo": tr("Das parte de un robo en tu casa")}
_ET_CARA = {"frases_comenta": tr("La gente lo comenta"), "frases_comenta_frio": tr("Lo comenta, en invierno"), "frases_aparta": tr("Alguien se aleja"), "frases_conocido": tr("Un conocido no sabe quién eres"),
            "frases_agente_pide": tr("El agente te lo pide"), "frases_descubierto": tr("Te descubres"), "frases_se_queda": tr("Te descubres y se queda con tu cara"), "frases_excusa_cuela": tr("La excusa cuela"),
            "frases_excusa_no": tr("La excusa no cuela"), "frases_ni_caso": tr("No le haces caso"), "frases_control": tr("En un control"), "frases_control_bien": tr("En un control, te descubres"),
            "frases_control_mal": tr("En un control, te niegas")}
_MASCARAS = {
    "facil_tapa": (tr("Lo que tapan de más en fácil"), _G_NUM, _PCT, 0, 100),
    "facil_gasta": (tr("Lo que se gastan en fácil, frente a normal"), _G_NUM, "", 0.01, 1),
    "minimo_puntos": (tr("Puntos de búsqueda desde los que cuenta un delito"), _G_NUM, tr("Lo menor ni gasta la máscara ni hace que te reconozcan."), 0, 100),
    "gasta_cada": (tr("Segundos entre un desgaste y el siguiente"), _G_NUM, _SEG, 0, 600),
    "reconocen_pct": (tr("Probabilidad de que un vecino te reconozca a cara descubierta"), _G_NUM, _PCT, 0, 100),
    "reconocen_cada": (tr("Segundos entre una vez y otra"), _G_NUM, _SEG, 0, 36000),
    "opinion": (tr("Lo que baja la opinión del barrio"), _G_NUM, "", 0, 100),
    "prestigio": (tr("Prestigio que se pierde"), _G_NUM, "", 0, 100),
    "sin_banda_pct": (tr("Probabilidad de que reconozcan a los tuyos si van a cara descubierta"), _G_NUM, _PCT, 0, 100),
    "vigilancia_pct": (tr("Lo que sube la vigilancia con la cara tapada, por ciento de lo normal"), _G_NUM, "", 0, 100),
    "agente_metros": (tr("Metros a los que un agente se fija en ti"), _G_NUM, "", 1, 100),
    "agente_segundos": (tr("Segundos para alejarte de él"), _G_NUM, "", 1, 120),
    "agente_busqueda": (tr("Nivel de búsqueda si no lo haces"), _G_NUM, tr("0, ninguno."), 0, 5),
    "banda_precio": (tr("Lo que cuesta el juego para los tuyos"), _G_NUM, _EUR, 0, 1000000),
    "banda_usos": (tr("Veces que aguanta"), _G_NUM, "", 1, 1000),
}
_G_CELDA = tr("En el escondite")
_CAPTURA = {
    "odio": (tr("Cómo te tienes que llevar con la banda, como mucho"), _G_CUANDO, tr("De -100 a 0: cuanto más bajo, más te tiene que odiar."), -100, 0),
    "dias_rara": (tr("Días de calma con «rara vez»"), _G_CUANDO, "", 1, 1000),
    "dias_normal": (tr("Días de calma con «normal»"), _G_CUANDO, "", 1, 1000),
    "dias_a_menudo": (tr("Días de calma con «a menudo»"), _G_CUANDO, "", 1, 1000),
    "hora_pct": (tr("Probabilidad en cada hora del juego, pasados esos días"), _G_CUANDO, _PCT, 0.1, 100),
    "son": (tr("Cuántos te salen al paso"), _G_CUANDO, "", 1, 8),
    "correr_pct": (tr("Probabilidad de dejarles atrás corriendo"), _G_CUANDO, _PCT, 1, 100),
    "dinero_pct": (tr("Lo que te quitan de lo que llevas encima"), _G_CELDA, _PCT, 0, 100),
    "dinero_tope": (tr("Y como mucho"), _G_CELDA, _EUR, 1, 10000000),
    "cosas_dias": (tr("Días que guardan tus cosas"), _G_CELDA, "", 0, 365),
    "cuerda_min": (tr("Lo que se afloja la cuerda en una hora, como poco"), _G_CELDA, _PCT, 1, 100),
    "cuerda_max": (tr("Y como mucho"), _G_CELDA, _PCT, 1, 100),
    "cuerda_pillan_pct": (tr("Probabilidad de que te pillen aflojándola"), _G_CELDA, _PCT, 0, 100),
    "escuchar": (tr("Lo que suma escuchar a tus probabilidades"), _G_CELDA, _PCT, 1, 100),
    "pista_tope": (tr("Lo que puede sumar en total"), _G_CELDA, _PCT, 1, 100),
    "escapar_pct": (tr("Probabilidad de escapar por detrás"), _G_CELDA, _PCT, 1, 100),
    "cosas_pct": (tr("Probabilidad de encontrar tus cosas"), _G_CELDA, _PCT, 1, 100),
    "arma_pct": (tr("Probabilidad de quitarle el arma a uno"), _G_CELDA, _PCT, 1, 100),
    "golpe": (tr("Salud que quita un golpe"), _G_CELDA, "", 0, 100),
    "aguantar_pct": (tr("Lo que quita si callas y aguantas, por ciento"), _G_CELDA, "", 1, 100),
    "salud_minima": (tr("Salud de la que no bajan los golpes"), _G_CELDA, "", 1, 100),
    "pago_minimo": (tr("Lo que piden por soltarte, como poco"), _G_CELDA, _EUR, 1, 10000000),
    "pago_por_odio": (tr("Y por cada punto de odio"), _G_CELDA, _EUR, 1, 1000000),
    "pago_calma": (tr("Cuánto se calman si pagas"), _G_CELDA, "", 0, 200),
    "rescate_desde": (tr("Horas desde las que tu banda puede dar contigo"), _G_CELDA, "", 1, 1000),
    "rescate_pct": (tr("Probabilidad en cada hora con una lealtad media de 50"), _G_CELDA, _PCT, 0, 100),
    "suelta_horas": (tr("Horas tras las que te sueltan, salvo en duro"), _G_CELDA, "", 1, 1000),
    "mata_horas": (tr("En duro, horas desde las que pueden matarte"), _G_CELDA, "", 1, 1000),
    "mata_pct": (tr("Y la probabilidad en cada hora"), _G_CELDA, _PCT, 0, 100),
    "guardias": (tr("Cuántos quedan fuera al quitarle el arma a uno"), _G_CELDA, "", 1, 8),
    "rescate_rep": (tr("Lo que empeora con la banda si te rescatan"), _G_CELDA, "", 0, 200),
}
_ET_AGUA = {"radio_agua": tr("Por la radio: huyes a nado"), "radio_perdido": tr("Por la radio: te dan por ahogado"), "frases_sigue": tr("Sin radio: te siguen por el agua"),
            "frases_oculto": tr("Bajo el agua ya no te ven"), "frases_perdido": tr("Sin radio: te pierden"), "frases_coger": tr("Una lancha está a tu lado"), "frases_cogido": tr("Te sacan del agua")}
_ET_ASALTOS = {"frases_barrio": tr("El barrio lo agradece"), "frases_tuyo": tr("El sitio era tuyo")}
_ET_MASCARAS = {"frases_comprar": tr("Al comprarla"), "frases_poner": tr("Al ponértela"), "frases_quitar": tr("Al quitártela"), "frases_rota": tr("Se rompe"), "frases_tapado": tr("Te ven, pero no saben quién eres"),
                "frases_reconocido": tr("Un vecino te reconoce"), "frases_banda": tr("Reconocen a los tuyos"), "frases_agente": tr("Un agente se fija en ti"),
                "frases_agente_busca": tr("El agente va a por ti"), "frases_banda_poner": tr("Los tuyos se tapan también")}
_ET_CAPTURA = {"frases_paso": tr("Te salen al paso"), "frases_corres": tr("Les dejas atrás"), "frases_cogido": tr("Te cogen corriendo"), "frases_vas": tr("Vas con ellos"), "frases_encierro": tr("Dentro del escondite"),
               "frases_amenaza": tr("Te amenazan"), "frases_golpe": tr("Te pegan"), "frases_cuerda": tr("La cuerda cede"), "frases_cuerda_pillan": tr("Te pillan con la cuerda"), "frases_libre": tr("Te sueltas"),
               "frases_escuchar": tr("Escuchas"), "frases_escapas": tr("Escapas"), "frases_fallas": tr("Te sale mal"), "frases_cosas": tr("Encuentras tus cosas"), "frases_arma": tr("Le quitas el arma a uno"),
               "frases_pagas": tr("Pagas y te sueltan"), "frases_no_pagas": tr("No tienes para pagar"), "frases_rescate": tr("Llegan los tuyos"), "frases_sueltan": tr("Se cansan y te sueltan"),
               "frases_mueres": tr("Acaban contigo"), "frases_quedan": tr("Tus cosas siguen allí"), "frases_perdidas": tr("Se reparten tus cosas"), "frases_recuperas": tr("Recuperas tus cosas")}
_G_FUNDIDO = tr("El paso de un fondo a otro")
_AMBIENTE = {
    "suave": (tr("Con «suave», segundos que tarda en cambiar"), _G_FUNDIDO, "", 0.1, 60),
    "muy_suave": (tr("Con «muy suave», segundos que tarda en cambiar"), _G_FUNDIDO, "", 0.1, 120),
    "salientes": (tr("Cuántos fondos pueden estar apagándose a la vez"), _G_FUNDIDO, tr("Si cruzas varios barrios seguidos, los más antiguos se retiran enseguida."), 1, 6),
    "retirada": (tr("Segundos en que se retira uno que sobra"), _G_FUNDIDO, "", 0.05, 10),
}
_NOMBRES = {
    "pocos": (tr("Peatones con nombre con «unos pocos»"), tr("Cuántos"), _PCT, 1, 100),
    "mitad": (tr("Peatones con nombre con «la mitad»"), tr("Cuántos"), _PCT, 1, 100),
    "todos": (tr("Peatones con nombre con «todos los que se pueda»"), tr("Cuántos"), _PCT, 1, 100),
    "repaso": (tr("Segundos entre repaso y repaso, por si cambia la lista"), tr("Cuántos"), "", 0.2, 60),
}
_G_TRATO = tr("Lo que cambia entre vosotros")
_CONOCIDA = {
    "espera_pocas": (tr("Segundos entre un cruce y otro con «pocas veces»"), _G_CADA, _SEG, 1, 36000),
    "espera_normal": (tr("Segundos entre un cruce y otro con «normal»"), _G_CADA, "", 1, 36000),
    "espera_muchas": (tr("Segundos entre un cruce y otro con «a menudo»"), _G_CADA, "", 1, 36000),
    "prob": (tr("Pasado ese tiempo, probabilidad de que lo sea cada peatón nuevo"), _G_CADA, _PCT, 0, 100),
    "desde": (tr("Hora desde la que salen"), _G_CADA, "", 0, 23),
    "hasta": (tr("Hora hasta la que salen"), _G_CADA, "", 1, 24),
    "avisa_metros": (tr("Metros a los que se dice que está cerca"), _G_CADA, "", 2, 200),
    "al_lado_metros": (tr("Metros a los que se considera que estáis juntos"), _G_TRATO, "", 1, 50),
    "afinidad": (tr("Afinidad por saludar a alguien de tu Vida social"), _G_TRATO, tr("Una vez al día por persona."), 0, 100),
    "amistad": (tr("Amistad por saludar a alguien de tus conocidos"), _G_TRATO, tr("Una vez al día por persona."), 0, 100),
    "culpa_segundos": (tr("Segundos tras atacar en los que un golpe se toma por tuyo"), _G_TRATO, "", 0.1, 60),
    "susto_segundos": (tr("Segundos desde que le haces daño hasta que se dice lo que ha pasado"), _G_TRATO, "", 0.1, 60),
}
_ET_AVISO = {"frases_cierre_aviso": tr("Antes de cerrarlo"), "frases_cierre": tr("Al cerrarlo"), "frases_cierre_rendidos": tr("Los rendidos que se lleva una unidad"),
             "frases_cierre_escapan": tr("Los que se escapan")}
_ET_HELI = {"frases_aviso": tr("Lo que dice el altavoz antes de disparar"), "frases_consejo": tr("Qué hacer, yendo a pie"), "frases_consejo_coche": tr("Qué hacer, yendo en un vehículo"),
            "frases_sin_tiro": tr("Si estás a cubierto y no dispara"), "frases_dispara": tr("Al disparar"), "frases_falla": tr("Si no te da ninguna bala")}
_ET_CONOCIDA = {
    "frases_cruce": tr("Al tener cerca a la persona"), "frases_saludo_amable": tr("Te saluda alguien amable"), "frases_saludo_hablador": tr("Te saluda alguien hablador"),
    "frases_saludo_seco": tr("Te saluda alguien seco"), "frases_saludo_timido": tr("Te saluda alguien tímido"), "frases_saludo_chulo": tr("Te saluda alguien chulo"),
    "frases_saludo_pareja": tr("Te saluda tu pareja"), "frases_saludo_otra_vez": tr("Si le saludas otra vez"), "frases_despedida": tr("Al despedirte"),
    "frases_ataque": tr("Si le haces daño y es de tu Vida social"), "frases_ataque_conocido": tr("Si le haces daño y es de tus conocidos"),
    "frases_grave": tr("Si le tumbas y sobrevive"), "frases_muere": tr("Si le matas"),
}

ESQUEMAS = {
    "ajuste_aviso_pendientes": {"titulo": tr("De agente: los avisos que se quedan a medias"),
                                "resumen": lambda d: tr("Se cierran a los {n} segundos sin avances").format(n=d.get("plazo_normal", 240)),
                                "campos": _campos_de(aviso_pendientes.AJ, _AVISO, etiquetas=_ET_AVISO,
                                                     huecos={"frases_cierre_aviso": "{s}", "frases_cierre_rendidos": "{nombres}", "frases_cierre_escapan": "{nombres}"})},
    "ajuste_helicoptero_ataque": {"titulo": tr("El helicóptero de la policía que dispara"),
                                  "resumen": lambda d: tr("Avisa {n} segundos antes, con la policía normal").format(n=d.get("aviso_normal", 6)),
                                  "campos": _campos_de(helicoptero_ataque.AJ, _HELI, etiquetas=_ET_HELI,
                                                       huecos={"frases_consejo": "{s}", "frases_consejo_coche": "{s}"})},
    "ajuste_cielo_ambiente": {"titulo": tr("Aviones y helicópteros que pasan: cada cuánto"),
                              "resumen": lambda d: tr("Con «normal», entre {a} y {b} segundos").format(a=d.get("normal_min", 240), b=d.get("normal_max", 540)),
                              "campos": _campos_de(cielo_ambiente.AJ, _CIELO)},
    "ajuste_ambiente_barrios": {"titulo": tr("Ambiente de los barrios: cómo se pasa de uno a otro"),
                                "resumen": lambda d: tr("Con «suave», {n} segundos").format(n=d.get("suave", 3)),
                                "campos": _campos_de(ambiente_barrios.AJ, _AMBIENTE, ("suave", "muy_suave", "retirada"))},
    "aparato_cielo": {"titulo": tr("Aparato que cruza el cielo"), "resumen": lambda d: d.get("nombre") or d.get("id", ""), "campos": [
        c("id", tr("Identificador"), req=True),
        c("nombre", tr("Nombre"), req=True),
        c("sonido", tr("Sonido"), "ref", tr("Suena en bucle mientras pasa."), ref="sonido", req=True, defecto="avion_cielo"),
        c("velocidad", tr("Metros por segundo"), "entero", minimo=1, maximo=400, defecto=60),
        c("altura", tr("Altura a la que se le oye, en metros"), "entero", minimo=1, maximo=1000, defecto=60),
        c("volumen", tr("Volumen, por ciento"), "entero", minimo=1, maximo=100, defecto=80),
        c("tono", tr("Tono del sonido"), "decimal", tr("1 es el suyo; menos, más grave."), minimo=0.3, maximo=2.0, defecto=1.0),
        c("peso", tr("Cuántas veces sale frente a los demás"), "decimal", tr("El doble de peso, el doble de veces."), minimo=0.1, maximo=100, defecto=1.0),
        c("frase", tr("Lo que se dice cuando pasa"), ayuda=tr("Hueco: {hacia}, el punto cardinal hacia el que va. Vacía, no se dice nada.")),
    ]},
    "ajuste_persecucion_agua": {"titulo": tr("Huir a nado de la policía"),
                                "resumen": lambda d: tr("Te siguen desde el nivel {n}").format(n=d.get("nivel", 2)),
                                "campos": _campos_de(huida_agua.AJ, _AGUA, ("suave_llega", "oculto_segundos", "buceo_ritmo", "propulsor_ritmo"), etiquetas=_ET_AGUA)},
    "ajuste_asaltos_locales": {"titulo": tr("Asaltos a casas y comercios: números y frases"),
                               "resumen": lambda d: tr("Hasta a {n} metros").format(n=d.get("metros_max", 170)),
                               "campos": _campos_de(asaltos.AJ, _ASALTOS, ("muchos",), etiquetas=_ET_ASALTOS)},
    "ajuste_aviso_112": {"titulo": tr("Llamar al 112 por un atraco lejano"),
                         "resumen": lambda d: tr("Los detienen {n} de cada cien veces").format(n=d.get("detienen_pct", 80)),
                         "campos": _campos_de(aviso_112.AJ, _A112, ("prestigio", "prestigio_nota"), etiquetas=_ET_A112,
                                              huecos={"frases_llamas": "{lugar}, {tiempo}", "frases_llamas_tuyo": "{lugar}, {tiempo}", "frases_llamas_calle": "{tiempo}", "frases_ya": "{tiempo}", "frases_nota_robo": "{lugar}"})},
    "ajuste_cara_tapada": {"titulo": tr("Con la cara tapada: la gente, los agentes y los controles"),
                           "resumen": lambda d: tr("La excusa cuela {n} de cada cien veces").format(n=d.get("excusa_pct", 25)),
                           "campos": _campos_de(cara_tapada.AJ, _CARA, ("se_queda_prestigio",), etiquetas=_ET_CARA, huecos={"frases_conocido": "{nombre}"})},
    "ajuste_mascaras": {"titulo": tr("Pasamontañas y máscaras: números y frases"),
                        "resumen": lambda d: tr("A cara descubierta te reconocen {n} de cada cien veces").format(n=d.get("reconocen_pct", 25)),
                        "campos": _campos_de(mascaras.AJ, _MASCARAS, listas={"tipos_ropa": (tr("Tipos de sitio donde se compran a las claras"), tr("Uno por línea: ropa...")),
                                                                                "tipos_contrabando": (tr("Tipos de sitio donde se compran sin preguntas"), tr("Uno por línea: contrabando, proveedor..."))},
                                             etiquetas=_ET_MASCARAS, huecos={"frases_comprar": "{euros}", "frases_poner": "{mascara}", "frases_quitar": "{mascara}", "frases_rota": "{mascara}"})},
    "mascara": {"titulo": tr("Con qué taparse la cara"), "resumen": lambda d: d.get("nombre") or d.get("id", ""), "campos": [
        c("id", tr("Identificador"), req=True),
        c("nombre", tr("Nombre, con su artículo"), req=True, ayuda=tr("Como va en las frases: un pasamontañas, una braga de cuello y una gorra.")),
        c("desc", tr("Cómo es"), "largo", tr("Se oye con F1.")),
        c("precio", tr("Precio"), "entero", _EUR, minimo=0, maximo=1000000, defecto=35),
        c("usos", tr("Veces que aguanta"), "entero", tr("Cada delito que alguien ve gasta una."), minimo=1, maximo=1000, defecto=8),
        c("tapa", tr("Cuánto tapa, por ciento"), "entero", tr("Las veces de cada cien que quien te ve no sabe quién eras."), minimo=0, maximo=100, defecto=70),
        c("donde", tr("Dónde se compra"), "opcion", ops=[("todas", tr("En los dos sitios")), ("ropa", tr("Solo en la tienda de ropa")), ("contrabando", tr("Solo en el contrabando"))], defecto="todas"),
    ]},
    "ajuste_captura_bandas": {"titulo": tr("Que una banda te secuestre a ti"),
                              "resumen": lambda d: tr("Con «normal», cada {n} días o más").format(n=d.get("dias_normal", 14)),
                              "campos": _campos_de(captura.AJ, _CAPTURA, listas={"tipos_escondite": (tr("Tipos de sitio donde te encierran"), tr("Uno por línea: desguace, contrabando..."))}, etiquetas=_ET_CAPTURA,
                                                   huecos={"frases_paso": "{n}, {banda}", "frases_encierro": "{banda}, {euros}", "frases_arma": "{n}", "frases_rescate": "{n}", "frases_quedan": "{d}",
                                                           "frases_perdidas": "{banda}"})},
    "ajuste_nombres_gente": {"titulo": tr("Peatones con los nombres del jugador"),
                             "resumen": lambda d: tr("Con «unos pocos», {n} de cada cien").format(n=d.get("pocos", 20)),
                             "campos": _campos_de(nombres_gente.AJ, _NOMBRES, ("repaso",))},
    "ajuste_gente_conocida": {"titulo": tr("Cruzarte por la calle con gente que conoces"),
                              "resumen": lambda d: tr("Con «normal», cada {n} segundos o más").format(n=d.get("espera_normal", 600)),
                              "campos": _campos_de(gente_conocida.AJ, _CONOCIDA, ("culpa_segundos", "susto_segundos"), etiquetas=_ET_CONOCIDA,
                                                   huecos=dict({k: "{n}, {o}" for k in gente_conocida.AJ._l}, frases_cruce="{quien}, {donde}"))},
}
SECCIONES = [("aviso_pendientes", tr("De agente: los avisos que se quedan a medias"), "ajuste_aviso_pendientes"),
             ("helicoptero_ataque", tr("El helicóptero de la policía que dispara"), "ajuste_helicoptero_ataque"),
             ("ambiente_barrios", tr("Ambiente de los barrios: cómo se pasa de uno a otro"), "ajuste_ambiente_barrios"),
             ("cielo_ambiente", tr("Aviones y helicópteros que pasan: cada cuánto"), "ajuste_cielo_ambiente"),
             ("aparatos_cielo", tr("Aviones y helicópteros que pasan: cuáles"), "aparato_cielo"),
             ("nombres_gente", tr("Peatones con los nombres del jugador"), "ajuste_nombres_gente"),
             ("gente_conocida", tr("Cruzarte por la calle con gente que conoces"), "ajuste_gente_conocida"),
             ("persecucion_agua", tr("Huir a nado de la policía"), "ajuste_persecucion_agua"),
             ("asaltos_locales", tr("Asaltos a casas y comercios: números y frases"), "ajuste_asaltos_locales"),
             ("mascaras", tr("Pasamontañas y máscaras: números y frases"), "ajuste_mascaras"),
             ("mascaras_tipos", tr("Pasamontañas y máscaras: cuáles hay"), "mascara"),
             ("aviso_112", tr("Llamar al 112 por un atraco lejano"), "ajuste_aviso_112"),
             ("cara_tapada", tr("Con la cara tapada: la gente, los agentes y los controles"), "ajuste_cara_tapada"),
             ("captura_bandas", tr("Que una banda te secuestre a ti"), "ajuste_captura_bandas")]


def aplicar(esquemas, secciones):
    esquemas.update(ESQUEMAS)
    nuevas = [x for x in SECCIONES if not any(s[0] == x[0] for s in secciones)]
    pos = next((k for k, x in enumerate(secciones) if x[0] == "policia_dureza"), len(secciones) - 1) + 1
    secciones[pos:pos] = nuevas
