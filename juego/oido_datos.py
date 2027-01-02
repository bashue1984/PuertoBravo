"""Los números, las frases y las tablas de los oficios que se trabajan de oído: electricista, cerrajero, veterinario, operador
de la centralita de emergencias y locutor de radio. Salen de data/datos/oficios_oido.json y se editan en el editor
(esquema_oficios_oido.py). Aquí, además, lo que eligió quien juega en Opciones: la dificultad, el reloj, si se dice con
palabras lo que suena y las consecuencias."""
from .ajustes import Ajustes
from .i18n import tr

DIFICULTADES = ("facil", "normal", "dificil")
RELOJES = ("con_tiempo", "mucho", "sin_prisa")
CONSECUENCIAS = ("no", "suaves", "normales")

AJ = Ajustes("ajuste_oficios_oido", {
    # cuánto trabajo trae una jornada, según la dificultad
    "casos_facil": 2, "casos_normal": 3, "casos_dificil": 4,
    "circuitos_facil": 4, "circuitos_normal": 6, "circuitos_dificil": 8, "averias_facil": 1, "averias_normal": 2, "averias_dificil": 3,
    "pines_facil": 3, "pines_normal": 4, "pines_dificil": 5, "alturas": 8, "intentos": 3,
    "llamadas_facil": 4, "llamadas_normal": 6, "llamadas_dificil": 8, "tramos_facil": 4, "tramos_normal": 6, "tramos_dificil": 8,
    # el tiempo, en segundos de verdad
    "reloj_electricista": 150, "reloj_cerrajero": 150, "reloj_veterinario": 150, "aviso_reloj": 15, "reloj_facil_pct": 150, "reloj_dificil_pct": 75, "reloj_mucho_pct": 200,
    "linea_espera": 80, "llamada_cada": 25, "unidad_ocupada": 45, "accion_segundos": 3, "cancion_segundos": 14, "entrada_bien": 0.8, "entrada_regular": 1.8, "silencio_max": 5,
    "fragmento_segundos": 5,
    # la nota, de 0 a 100
    "nota_palabras": 5, "nota_error": 20, "nota_sano": 10, "nota_tarde": 30, "nota_calambre": 25, "nota_rota": 40, "nota_mordisco": 20, "nota_repetir": 10,
    "bien_desde": 60,
    # el dinero, los ascensos y la antigüedad
    "paga_minima_pct": 40, "categoria_pct": 15, "aprendiz_pct": 60, "antiguedad_cada": 10, "antiguedad_pct": 3, "antiguedad_max_pct": 30,
    "prestigio_bien": 0.6, "prestigio_mal": 1, "animo_bien": 2, "multa_rota": 60, "seguidores": 15,
    # los accidentes y los errores graves
    "calambre_salud": 14, "mordisco_salud": 8, "nervios_accion": 14, "nervios_calma": 22, "baja_accidentes": 2, "baja_dias": 2, "baja_paga": 40,
    "grave_prestigio": 4, "grave_animo": 8, "graves_suspension": 2, "suspension_dias": 3, "ladron_antecedente_pct": 35,
    # lo que sirve fuera del trabajo
    "cerradura_precio": 90, "cerradura_dias": 60, "cerradura_robo_pct": 50, "ganzua_ruido_pct": 50, "emisora_reputacion": 2,
}, {
    "averias_electricas_casa": [tr("un problema con la luz"), tr("la caldera rota")],
    "frases_aprendiz": [tr("Sin el título trabajas de aprendiz: lo fácil, con alguien al lado, y se cobra menos.")],
    "frases_otro_caso": [tr("Siguiente aviso."), tr("Al siguiente.")],
    "frases_reloj": [tr("Se te acaba el tiempo."), tr("Hay que ir terminando.")],
    "frases_tarde": [tr("Has tardado demasiado. Lo termina otra persona."), tr("No da tiempo a más. Te mandan a otro sitio.")],
    "frases_fin": [tr("Acaba tu jornada de {oficio}. Trabajos bien hechos: {bien} de {total}. Nota: {nota} de 100. Cobras {euros}.")],
    "frases_fin_nada": [tr("Te vas sin terminar ningún trabajo. Hoy no cobras.")],
    "frases_sube": [tr("Te has hecho un nombre: desde hoy eres {categoria}, y cobras más.")],
    "frases_falta_titulo": [tr("Ya tienes experiencia para ser {categoria}, pero te falta el título: {titulo}.")],
    "frases_baja": [tr("El médico te da la baja hasta el día {dia}. Cobras {euros} de baja y tu contrato no corre mientras tanto.")],
    "frases_de_baja": [tr("Estás de baja hasta el día {dia}: ahora toca recuperarse.")],
    "frases_suspension": [tr("Por lo que ha pasado hoy no te dejan trabajar hasta el día {dia}.")],
    "frases_suspendido": [tr("No te dejan volver al trabajo hasta el día {dia}.")],
    "frases_hoy_ya": [tr("Hoy ya has hecho tu jornada. Mañana, otra.")],
    "frases_electricista": [tr("Te pones los guantes y abres el cuadro. Cada circuito zumba a su manera.")],
    "frases_calambre": [tr("¡Calambrazo! Había corriente. Te tiemblan las manos.")],
    "frases_luz_bien": [tr("Das la luz y no salta nada. Todo zumba como debe.")],
    "frases_luz_mal": [tr("Das la luz y algo sigue sonando mal. Queda avería.")],
    "frases_cerrajero": [tr("Metes la ganzúa. Sube cada pin despacio hasta que haga clic.")],
    "frases_abre": [tr("La cerradura gira y la puerta se abre.")],
    "frases_no_gira": [tr("No gira: algún pin no está en su sitio. La cerradura se resiente.")],
    "frases_rota": [tr("La cerradura se parte. La cambias por una nueva, y sale de tu paga.")],
    "frases_abres_dueno": [tr("Era su casa. Te da las gracias y te invita a un café.")],
    "frases_abres_ladron": [tr("No era su casa. Por la noche la vacían, y los vecinos recuerdan quién abrió la puerta.")],
    "frases_niegas_dueno": [tr("Era su casa de verdad. Se queda en la calle y llama a otro cerrajero, muy enfadado con tu empresa.")],
    "frases_niegas_ladron": [tr("Sale corriendo al ver que llamas a la policía. Los vecinos te lo agradecen.")],
    "frases_ladron_antecedente": [tr("La policía cree que lo sabías. Queda en tu ficha.")],
    "frases_veterinario": [tr("Pones al animal en la mesa. Escúchalo sin asustarlo.")],
    "frases_calma": [tr("Lo acaricias y le hablas bajito. Se tranquiliza."), tr("Le rascas detrás de la oreja y respira más despacio.")],
    "frases_nervioso": [tr("Se está poniendo nervioso.")],
    "frases_ataque": [tr("¡No aguanta más y te hace daño! Le das un momento.")],
    "frases_cura_bien": [tr("Acertaste. Ya se le nota mejor."), tr("El tratamiento le va bien. Su familia respira.")],
    "frases_cura_mal": [tr("No era eso. Sigue malo y tiene que volver."), tr("Ese no era su mal. Otra persona del equipo lo corrige.")],
    "frases_muere": [tr("El error era grave. El animal no lo supera, y su familia se va llorando.")],
    "frases_dosis_mal": [tr("La dosis no era esa. Lo pillan a tiempo, pero pasa una mala noche.")],
    "frases_centralita": [tr("Te pones los cascos. La centralita parpadea.")],
    "frases_suena": [tr("Entra una llamada por la línea {n}."), tr("Línea {n}: llamada nueva.")],
    "frases_histeria": [tr("No se le entiende: está fuera de sí. Hay que tranquilizar a esa persona.")],
    "frases_tranquila": [tr("«Respire. Estoy aquí». Ahora se le entiende.")],
    "frases_salen": [tr("{unidad}, en camino a {lugar}.")],
    "frases_llegan_bien": [tr("La unidad llega a tiempo. «Todo controlado, centralita».")],
    "frases_unidad_mal": [tr("Mandaste a quien no era. Hubo que avisar a otra unidad, con retraso.")],
    "frases_lugar_mal": [tr("Allí no pasaba nada. Era en otro sitio, y se perdió un tiempo precioso.")],
    "frases_ocupada": [tr("No queda ninguna libre de {unidad}. Espera o elige otra.")],
    "frases_cuelga": [tr("La línea {n} se corta. Nadie ha atendido a tiempo.")],
    "frases_muerte": [tr("Más tarde lo oyes por la emisora: alguien ha muerto. Se te queda dentro.")],
    "frases_broma_bien": [tr("Era una broma. Cuelgas y dejas la línea libre.")],
    "frases_broma_mal": [tr("Cuelgas a alguien que necesitaba ayuda.")],
    "frases_broma_unidad": [tr("Era una broma: la unidad vuelve de vacío.")],
    "frases_locutor": [tr("Se enciende la luz roja. El estudio se queda en silencio. Estás en el aire.")],
    "frases_entrada_bien": [tr("Entras justo al acabar la canción. Suena a radio de verdad.")],
    "frases_entrada_regular": [tr("Entras casi a tiempo. Se nota un poco.")],
    "frases_pisas": [tr("Pisas la canción. En el control se tapan la cara.")],
    "frases_silencio": [tr("Silencio en antena. Se hace eterno.")],
    "frases_nivel_bien": [tr("Tu voz y la música van a la par.")],
    "frases_nivel_bajo": [tr("Apenas se te oye por debajo de la música.")],
    "frases_nivel_alto": [tr("Tu voz satura: la gente baja el volumen.")],
    "frases_cortas_bien": [tr("Cortas la llamada a tiempo. Nadie ha oído nada raro.")],
    "frases_cortas_mal": [tr("Cortas a alguien que no decía nada malo. Llueven las quejas.")],
    "frases_no_cortas": [tr("Lo ha oído toda la ciudad. El director te llama al despacho.")],
    "frases_escuchas": [tr("Le das las gracias y pasas a otra cosa.")],
    "frases_seguidores": [tr("La gente habla de tu programa: {n} seguidores más.")],
    "frases_arreglo_propio": [tr("Arreglado con tus manos: {averia}. No te cuesta nada.")],
    "frases_cerradura": [tr("Pones una cerradura nueva en {casa}. Será más difícil que entren a robar.")],
}, cero=("nota_palabras", "nota_error", "nota_sano", "nota_tarde", "nota_calambre", "nota_rota", "nota_mordisco", "nota_repetir", "categoria_pct", "antiguedad_pct",
         "prestigio_bien", "prestigio_mal", "animo_bien", "multa_rota", "seguidores", "calambre_salud", "mordisco_salud", "baja_paga", "grave_prestigio", "grave_animo",
         "ladron_antecedente_pct", "cerradura_robo_pct", "ganzua_ruido_pct", "emisora_reputacion", "accion_segundos", "paga_minima_pct"))

TABLAS = ("oficios_oido", "averias_electricas", "casos_cerrajero", "pacientes_veterinario", "males_animales", "llamadas_emergencia", "tramos_radio", "empresas_oficio")
_DATOS = {k: [] for k in TABLAS}


def configurar(d):
    for k in TABLAS:
        _DATOS[k] = [x for x in d.get(k) or [] if isinstance(x, dict) and x.get("id")]


def tabla(k):
    return _DATOS[k]


def oficio(ident):
    return next((o for o in _DATOS["oficios_oido"] if o["id"] == ident), None)


def num(d, k, serie=0.0):
    """Un número de una ficha de los datos, o el de serie si falta o viene mal."""
    try:
        return float(d.get(k, serie))
    except (TypeError, ValueError):
        return float(serie)


# ---------------------------------------------------------------------- lo elegido en Opciones
def dificultad(p):
    v = p.cfg["oido_dificultad"]
    return v if v in DIFICULTADES else "normal"


def segun(p, clave, dif=None):
    """Un número que cambia con la dificultad: clave_facil, clave_normal o clave_dificil."""
    return AJ.entero(f"{clave}_{dif or dificultad(p)}")


def sin_prisa(p):
    return p.cfg["oido_reloj"] == "sin_prisa"


def factor_reloj(p, dif=None):
    f = {"facil": AJ("reloj_facil_pct"), "dificil": AJ("reloj_dificil_pct")}.get(dif or dificultad(p), 100.0) / 100.0
    return f * (AJ("reloj_mucho_pct") / 100.0 if p.cfg["oido_reloj"] == "mucho" else 1.0)


def siempre_palabras(p):
    return p.cfg["oido_palabras"] == "siempre"


def consecuencias(p):
    """Cuánto pesan los accidentes y los errores graves: 0, la mitad o todo."""
    return {"no": 0.0, "suaves": 0.5}.get(p.cfg["oido_consecuencias"], 1.0)
