"""Esquema del editor para el arte de crear caos (1.8.4, issue 92; data/datos/caos.json y juego/caos.py): golpear y
destrozar vehículos y atacar a la gente de la calle, con sus consecuencias. Los sucesos «vandalismo» y «coche_quemado»
se editan con los demás sucesos del crimen, y los titulares con los del periódico."""
from juego.i18n import tr
from juego import caos


def c(k, e, t="texto", ayuda="", **kw):
    d = {"k": k, "e": e, "t": t, "ayuda": ayuda}
    d.update(kw)
    return d


_G_VEH = tr("Golpear vehículos")
_G_DENTRO = tr("Quien va dentro y el dueño")
_G_GENTE = tr("La gente a la que atacas")
_G_LEY = tr("La ley y el seguro")
_G_VIDA = tr("Fama, prestigio, conciencia y enemistades")
_G_OPC = tr("Los grados de las opciones")
_PCT = tr("Por ciento, de 0 a 100.")
_PESO = tr("Peso de esta reacción frente a las demás: cuanto más, más a menudo. Cero: nunca.")

# clave: (etiqueta, grupo, ayuda, mínimo, máximo)
_NUMEROS = {
    "factor_punos": (tr("Daño de un puñetazo a un vehículo, multiplicador"), _G_VEH, tr("Sobre el daño de los puños."), 0.01, 10),
    "factor_cuerpo": (tr("Daño de un arma cuerpo a cuerpo a un vehículo, multiplicador"), _G_VEH, "", 0.01, 10),
    "factor_bala": (tr("Daño de una bala a un vehículo, multiplicador"), _G_VEH, "", 0.01, 10),
    "margen_coche": (tr("Metros de más para alcanzar un coche a golpes"), _G_VEH, tr("Un coche es grande: se le alcanza algo más lejos que a una persona."), 0, 10),
    "fijar_aparcados_metros": (tr("Metros hasta los que se fijan los aparcados con Mayúsculas Q"), _G_VEH, "", 0, 300),
    "mano_prob": (tr("Probabilidad de hacerte daño en la mano al golpear un coche con los puños"), _G_VEH, _PCT, 0, 100),
    "mano_dano": (tr("Daño que te haces en la mano"), _G_VEH, "", 0, 50),
    "cristal_prob_punos": (tr("Probabilidad de romper un cristal de un puñetazo"), _G_VEH, _PCT, 0, 100),
    "cristal_prob": (tr("Y con un arma cuerpo a cuerpo"), _G_VEH, _PCT, 0, 100),
    "cristal_prob_bala": (tr("Y de un disparo"), _G_VEH, _PCT, 0, 100),
    "cristales": (tr("Cristales que tiene un vehículo"), _G_VEH, "", 0, 20),
    "alarma_prob": (tr("Probabilidad de que salte la alarma de un aparcado que no la tenía puesta"), _G_VEH, _PCT, 0, 100),
    "alarma_segundos": (tr("Segundos que suena la alarma"), _G_VEH, "", 1, 600),
    "humo_pct": (tr("Vida que le queda al vehículo cuando empieza a echar humo"), _G_VEH, _PCT, 0, 100),
    "conductor_huye": (tr("El conductor o la conductora huye en el coche"), _G_DENTRO, _PESO, 0, 1000),
    "conductor_baja": (tr("Se baja y huye a pie"), _G_DENTRO, _PESO, 0, 1000),
    "conductor_ataca": (tr("Se baja a pegarte"), _G_DENTRO, _PESO, 0, 1000),
    "conductor_llama": (tr("Se encierra y llama a la policía"), _G_DENTRO, _PESO, 0, 1000),
    "conductor_bate_prob": (tr("Probabilidad de que quien se baja a pegarte lleve un bate"), _G_DENTRO, _PCT, 0, 100),
    "con_arma_valor": (tr("Con un arma de fuego en tu mano, lo que queda de las ganas de plantarte cara"), _G_DENTRO, _PCT, 0, 100),
    "huye_vel": (tr("Velocidad a la que huye en el coche"), _G_DENTRO, "", 1, 60),
    "dueno_prob": (tr("Probabilidad de que salga el dueño o la dueña de un aparcado"), _G_DENTRO, _PCT, 0, 100),
    "dueno_alarma_prob": (tr("Probabilidad de más si suena la alarma"), _G_DENTRO, _PCT, 0, 100),
    "dueno_min": (tr("Segundos hasta que sale, como poco"), _G_DENTRO, "", 0, 300),
    "dueno_max": (tr("Y como mucho"), _G_DENTRO, "", 0, 300),
    "dueno_radio": (tr("Metros a los que tienes que seguir para que te vea"), _G_DENTRO, "", 1, 500),
    "dueno_encara": (tr("El dueño o la dueña te encara"), _G_DENTRO, _PESO, 0, 1000),
    "dueno_llama": (tr("Llama a la policía"), _G_DENTRO, _PESO, 0, 1000),
    "dueno_graba": (tr("Te graba con el móvil"), _G_DENTRO, _PESO, 0, 1000),
    "peaton_huye": (tr("La persona atacada huye"), _G_GENTE, _PESO, 0, 1000),
    "peaton_defiende": (tr("Se defiende a puñetazos"), _G_GENTE, _PESO, 0, 1000),
    "peaton_auxilio": (tr("Grita pidiendo auxilio"), _G_GENTE, _PESO, 0, 1000),
    "valiente_caracter": (tr("Carácter desde el que alguien es valiente y se defiende el doble"), _G_GENTE, _PCT, 0, 100),
    "mayor_edad": (tr("Edad desde la que nadie se pelea"), _G_GENTE, "", 1, 120),
    "rendirse_pct": (tr("Vida a la que quien se defiende se rinde y huye"), _G_GENTE, _PCT, 0, 100),
    "herido_pct": (tr("Vida por debajo de la cual alguien puede quedarse en el suelo pidiendo una ambulancia"), _G_GENTE, _PCT, 0, 100),
    "herido_prob": (tr("Probabilidad de quedarse en el suelo"), _G_GENTE, _PCT, 0, 100),
    "intervenir_prob": (tr("Probabilidad de que otro peatón se meta por medio"), _G_GENTE, _PCT, 0, 100),
    "intervenir_radio": (tr("Metros a los que tiene que estar"), _G_GENTE, "", 1, 200),
    "graban_prob": (tr("Probabilidad de que alguien grabe la escena"), _G_GENTE, _PCT, 0, 100),
    "llamada_segundos": (tr("Segundos hasta que una llamada llega a la policía"), _G_LEY, "", 1, 600),
    "danos_pct_valor": (tr("Lo que cuesta reparar un vehículo destrozado del todo, por ciento de lo que vale"), _G_LEY, _PCT, 1, 100),
    "precio_serie": (tr("Lo que vale un vehículo sin precio en los datos"), _G_LEY, "", 1, 10000000),
    "leve_euros": (tr("Euros de destrozo a partir de los que los daños son graves"), _G_LEY, "", 1, 10000000),
    "puntos_leve": (tr("Puntos de búsqueda de unos daños leves a un vehículo"), _G_LEY, tr("Solo si alguien lo ve. Una estrella son 1 punto; dos, 4."), 0, 100),
    "puntos_grave": (tr("Puntos de búsqueda de unos destrozos graves"), _G_LEY, "", 0, 100),
    "puntos_incendio": (tr("Puntos de búsqueda de quemar un vehículo"), _G_LEY, "", 0, 100),
    "puntos_patrulla": (tr("Puntos de búsqueda de golpear o quemar un coche patrulla"), _G_LEY, tr("Esto lo ve siempre la policía."), 0, 100),
    "puntos_ocupante": (tr("Puntos de búsqueda si el coche explota con alguien dentro"), _G_LEY, "", 0, 100),
    "puntos_denuncia": (tr("Puntos de búsqueda de una denuncia por teléfono"), _G_LEY, "", 0, 100),
    "denuncia_victima_prob": (tr("Probabilidad de que la víctima denuncie si nadie lo vio"), _G_LEY, _PCT, 0, 100),
    "reconocer_prob": (tr("Probabilidad de que te reconozcan por la grabación de alguien"), _G_LEY, _PCT, 0, 100),
    "seguro_pct": (tr("Lo que te reclama la aseguradora si te han reconocido, por ciento del destrozo"), _G_LEY, _PCT, 0, 100),
    "fama_vehiculo": (tr("Fama en la calle que sube por destrozar un vehículo"), _G_VIDA, "", 0, 50),
    "fama_peaton": (tr("Y por atacar a alguien de la calle"), _G_VIDA, "", 0, 50),
    "fama_quemado": (tr("Y por quemar un vehículo"), _G_VIDA, "", 0, 50),
    "prestigio_vehiculo": (tr("Aprecio de los vecinos que baja por destrozar un vehículo"), _G_VIDA, "", 0, 50),
    "prestigio_peaton": (tr("Y por atacar a alguien"), _G_VIDA, "", 0, 50),
    "sospecha_vehiculo": (tr("Sospecha de tu doble vida por destrozar un vehículo"), _G_VIDA, "", 0, 100),
    "sospecha_peaton": (tr("Y por atacar a alguien"), _G_VIDA, "", 0, 100),
    "estres_vehiculo": (tr("Estrés por destrozar un vehículo"), _G_VIDA, "", 0, 100),
    "estres_peaton": (tr("Y por atacar a alguien"), _G_VIDA, "", 0, 100),
    "conciencia_prob": (tr("Probabilidad de que hable la voz de la conciencia"), _G_VIDA, _PCT, 0, 100),
    "conciencia_cada": (tr("Segundos como poco entre dos veces"), _G_VIDA, "", 1, 3600),
    "rencor_prob": (tr("Probabilidad de que quien te reconoce te la tenga jurada"), _G_VIDA, _PCT, 0, 100),
    "rencor_dias": (tr("Días que dura el rencor"), _G_VIDA, "", 1, 365),
    "rencor_max": (tr("Rencores a la vez, como mucho"), _G_VIDA, "", 1, 50),
    "rencor_cada": (tr("Segundos entre dos ocasiones de cruzarte con quien te la tiene jurada"), _G_VIDA, "", 1, 3600),
    "rencor_encuentro_prob": (tr("Probabilidad de cruzártelo en su barrio en cada ocasión"), _G_VIDA, _PCT, 0, 100),
    "rencor_encara": (tr("Probabilidad de que te encare en vez de denunciarte"), _G_VIDA, _PCT, 0, 100),
    "suave": (tr("Multiplicador de las consecuencias suaves"), _G_OPC, "", 0, 10),
    "dura": (tr("Multiplicador de las consecuencias duras"), _G_OPC, "", 0.01, 10),
    "valientes_factor": (tr("Multiplicador de quien planta cara con la gente valiente"), _G_OPC, "", 0.01, 10),
    "aviso_cada": (tr("Segundos como poco entre dos avisos del estado de un vehículo"), _G_OPC, "", 0.5, 120),
}
_FRASES = {
    "frases_abollado": (tr("Al quedar abollado un vehículo"), "{coche}"),
    "frases_destrozado": (tr("Al quedar destrozado"), "{coche}"),
    "frases_humo": (tr("Al empezar a echar humo"), "{coche}"),
    "frases_alarma": (tr("Al saltar la alarma"), "{coche}"),
    "frases_mano": (tr("Al hacerte daño en la mano"), ""),
    "frases_conductor_huye": (tr("Quien conduce huye en el coche"), "{h:él|ella}, {o}"),
    "frases_conductor_baja": (tr("Se baja y huye a pie"), "{h:él|ella}, {o}"),
    "frases_conductor_ataca": (tr("Se baja a pegarte"), "{h:él|ella}, {o}"),
    "frases_conductor_llama": (tr("Se encierra y llama a la policía"), "{h:él|ella}, {o}"),
    "frases_dueno_sale": (tr("Sale el dueño o la dueña"), "{quien}, {Quien}, {coche}, {h:él|ella}"),
    "frases_dueno_encara": (tr("El dueño o la dueña te encara"), "{h:él|ella}, {o}"),
    "frases_dueno_llama": (tr("Llama a la policía"), "{h:él|ella}, {o}"),
    "frases_dueno_graba": (tr("Te graba con el móvil"), "{h:él|ella}, {o}"),
    "frases_denuncia": (tr("Cuando una llamada llega a la policía"), ""),
    "frases_peaton_defiende": (tr("Quien atacas se defiende"), "{quien}, {Quien}, {o}"),
    "frases_peaton_auxilio": (tr("Pide auxilio a gritos"), "{quien}, {Quien}, {o}"),
    "frases_peaton_rinde": (tr("Quien se defendía se rinde y huye"), "{quien}, {Quien}, {o}"),
    "frases_herido": (tr("Se queda en el suelo pidiendo una ambulancia"), "{quien}, {Quien}, {o}"),
    "frases_interviene": (tr("Otro peatón se mete por medio"), tr("{quien}, {Quien}; {lo} es la o de quien atacas: déjalo o déjala")),
    "frases_graban": (tr("Alguien graba la escena"), ""),
    "frases_ocupante": (tr("El coche explota con alguien dentro"), "{coche}, {h:él|ella}, {o}"),
    "frases_conciencia": (tr("La voz de la conciencia"), ""),
    "frases_seguro": (tr("La carta de la aseguradora, a medianoche"), "{quien}, {euros}"),
    "frases_indemnizacion": (tr("Al detenerte, lo que pagas a la aseguradora (empieza con un espacio)"), "{euros}"),
    "frases_rencor_aparece": (tr("Quien te la tiene jurada te reconoce en la calle"), "{quien}, {Quien}, {que}"),
    "frases_rencor_encara": (tr("Y viene a por ti"), ""),
    "frases_rencor_denuncia": (tr("O te denuncia"), ""),
    "que_peaton": (tr("Lo que le hiciste, si le atacaste: va tras «eres quien me»"), ""),
    "que_coche": (tr("Lo que le hiciste, si le destrozaste el coche"), ""),
    "frases_solo_sin_conexion": (tr("En un servidor, al intentarlo"), ""),
    "frases_reconocido": (tr("Cuando te reconocen por una grabación"), ""),
}
_ENTEROS = ("fijar_aparcados_metros", "mano_prob", "cristal_prob_punos", "cristal_prob", "cristal_prob_bala", "cristales", "alarma_prob", "alarma_segundos", "humo_pct",
            "danos_pct_valor", "precio_serie", "leve_euros", "conductor_huye", "conductor_baja", "conductor_ataca", "conductor_llama", "conductor_bate_prob",
            "con_arma_valor", "dueno_prob", "dueno_alarma_prob", "dueno_radio", "dueno_encara", "dueno_llama", "dueno_graba", "llamada_segundos",
            "peaton_huye", "peaton_defiende", "peaton_auxilio", "valiente_caracter", "mayor_edad", "rendirse_pct", "herido_pct", "herido_prob",
            "intervenir_prob", "intervenir_radio", "graban_prob", "denuncia_victima_prob", "reconocer_prob", "seguro_pct", "conciencia_prob", "conciencia_cada",
            "rencor_prob", "rencor_dias", "rencor_max", "rencor_cada", "rencor_encuentro_prob", "rencor_encara")


def _campos_ajuste():
    campos = [c("id", tr("Identificador"), req=True, defecto="general", ayuda=tr("Déjalo en general: solo se usa el primero."))]
    for k, serie in caos.AJ._n.items():
        e, grupo, ayuda, minimo, maximo = _NUMEROS[k]
        campos.append(c(k, e, "entero" if k in _ENTEROS else "decimal", ayuda, minimo=minimo, maximo=maximo, grupo=grupo,
                        defecto=int(serie) if float(serie).is_integer() else serie))
    for k in caos.AJ._l:
        e, huecos = _FRASES[k]
        campos.append(c(k, e, "textos", (tr("Una por línea; se dice una al azar. ") + (tr("Huecos: ") + huecos + "." if huecos else "")).strip(), grupo=tr("Frases")))
    return campos


ESQUEMAS = {
    "ajuste_caos": {"titulo": tr("El caos: destrozar vehículos y atacar a la gente"),
                    "resumen": lambda d: tr("Daños graves desde {v} euros").format(v=d.get("leve_euros", 400)), "campos": _campos_ajuste()},
}
SECCIONES = [("caos", tr("El caos: destrozar vehículos y atacar a la gente"), "ajuste_caos")]


def aplicar(esquemas, secciones):
    esquemas.update(ESQUEMAS)
    pos = next((k for k, x in enumerate(secciones) if x[0] == "piezas_joyeria"), len(secciones) - 1) + 1
    secciones[pos:pos] = SECCIONES
