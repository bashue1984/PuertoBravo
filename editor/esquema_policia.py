"""Esquema del editor para las persecuciones más listas (1.8.0, issue 56): controles, pinchos, perros, unidades
especiales y la radio de la policía; y el trabajo de cazarrecompensas con su gente buscada."""
from juego.i18n import tr
from juego import persecucion, recompensas


def c(k, e, t="texto", ayuda="", **kw):
    d = {"k": k, "e": e, "t": t, "ayuda": ayuda}
    d.update(kw)
    return d


CONTROLES, PINCHOS, PERROS, ESPECIALES, RADIO = tr("Controles"), tr("Pinchos"), tr("Perros"), tr("Unidades especiales"), tr("Radio")
JURISDICCION = tr("Jurisdicción")
# clave: (etiqueta, pestaña, ayuda, mínimo, máximo). La pestaña General no se pone: es la primera.
_NUMEROS = {
    "control_nivel": (tr("Nivel de búsqueda desde el que hay controles de carretera"), CONTROLES, tr("De 1 a 5. Solo yendo en un vehículo por la calle."), 1, 5),
    "control_cada_min": (tr("Segundos entre un control y el siguiente, como poco"), CONTROLES, tr("También lo que tarda el primero desde que llegas a ese nivel."), 5, 900),
    "control_cada_max": (tr("Y como mucho"), CONTROLES, "", 5, 900),
    "control_distancia_min": (tr("Metros por delante a los que se monta, como poco"), CONTROLES, tr("Siempre entre dos cruces, para que puedas desviarte en el de antes."), 50, 1000),
    "control_distancia_max": (tr("Y como mucho"), CONTROLES, "", 50, 1500),
    "control_aviso_1": (tr("Metros a los que se vuelve a avisar"), CONTROLES, tr("El primer aviso es al montarlo, con los metros que falten."), 10, 1000),
    "control_aviso_2": (tr("Y metros del último aviso"), CONTROLES, "", 10, 1000),
    "control_radio": (tr("Metros a los que se choca con el control"), CONTROLES, "", 2, 20),
    "control_romper_vel": (tr("Velocidad para romperlo, en metros por segundo"), CONTROLES, tr("Catorce son unos cincuenta kilómetros por hora. Más despacio, te estrellas y te quedas parado."), 1, 60),
    "control_dano": (tr("Daño que le hace al vehículo romperlo"), CONTROLES, tr("Lo reduce la suspensión del taller. Estrellarse despacio hace un tercio."), 0, 500),
    "control_frena": (tr("Velocidad que te queda al romperlo, por ciento"), CONTROLES, "", 1, 100),
    "control_busqueda": (tr("Puntos de búsqueda que suma romperlo"), CONTROLES, tr("El nivel 2 empieza en 4 puntos, el 3 en 8, el 4 en 13 y el 5 en 20."), 0, 20),
    "control_despliegue": (tr("Metros a los que salen los agentes si te paras cerca"), CONTROLES, "", 5, 200),
    "control_agentes": (tr("Agentes que salen del control"), CONTROLES, "", 0, 8),
    "control_vida": (tr("Segundos que dura montado"), CONTROLES, tr("Si te alejas mucho antes, lo levantan."), 10, 900),
    "control_lejos": (tr("Metros a los que, si te alejas, lo levantan"), CONTROLES, "", 100, 3000),
    "pinchos_nivel": (tr("Nivel de búsqueda desde el que tiran pinchos"), PINCHOS, tr("De 1 a 5."), 1, 5),
    "pinchos_cada_min": (tr("Segundos entre una banda y la siguiente, como poco"), PINCHOS, "", 5, 900),
    "pinchos_cada_max": (tr("Y como mucho"), PINCHOS, "", 5, 900),
    "pinchos_distancia_min": (tr("Metros por delante a los que la tiran, como poco"), PINCHOS, tr("Siempre en tu carril: se esquiva cambiando de carril o girando."), 15, 500),
    "pinchos_distancia_max": (tr("Y como mucho"), PINCHOS, "", 15, 800),
    "pinchos_prob": (tr("De cada cien veces que se pisan, cuántas revienta una rueda"), PINCHOS, tr("Con ruedas corrientes. Los neumáticos reforzados del taller lo bajan."), 0, 100),
    "pinchos_velocidad": (tr("Velocidad máxima con la rueda reventada, por ciento"), PINCHOS, "", 5, 100),
    "pinchos_frenos": (tr("Lo que frena con la rueda reventada, por ciento"), PINCHOS, "", 5, 100),
    "pinchos_tiron": (tr("Lo que tira hacia un lado en conducción libre, en grados por segundo"), PINCHOS, "", 0, 90),
    "pinchos_vida": (tr("Segundos que se queda tendida"), PINCHOS, "", 5, 600),
    "perro_nivel": (tr("Nivel de búsqueda desde el que sueltan un perro"), PERROS, tr("Solo a pie."), 1, 5),
    "perro_llega_min": (tr("Segundos hasta que lo sueltan, como poco"), PERROS, "", 1, 600),
    "perro_llega_max": (tr("Y como mucho"), PERROS, "", 1, 600),
    "perro_distancia": (tr("Metros a los que sale, si no hay agentes cerca"), PERROS, "", 10, 300),
    "perro_vel": (tr("Lo que corre, en metros por segundo"), PERROS, tr("Corriendo, tú vas a seis."), 1, 20),
    "perro_vel_cansado": (tr("Lo que corre cuando se cansa"), PERROS, "", 1, 20),
    "perro_aguante": (tr("Segundos que corre antes de cansarse"), PERROS, "", 1, 600),
    "perro_pierde": (tr("Metros a los que te pierde"), PERROS, "", 10, 500),
    "perro_dano": (tr("Daño de cada mordisco"), PERROS, "", 0, 100),
    "perro_frena": (tr("Velocidad que te deja al morderte, por ciento"), PERROS, "", 5, 100),
    "perro_frena_seg": (tr("Segundos que te frena"), PERROS, "", 0.5, 60),
    "perro_derriba": (tr("De cada cien mordiscos, cuántos te tiran al suelo"), PERROS, "", 0, 100),
    "perro_derribo_seg": (tr("Segundos en el suelo"), PERROS, "", 0.5, 20),
    "perro_muerde_cada": (tr("Segundos entre mordisco y mordisco"), PERROS, "", 0.5, 30),
    "perro_salud": (tr("Salud del perro"), PERROS, "", 1, 500),
    "perro_busqueda": (tr("Puntos de búsqueda que suma herirle"), PERROS, "", 0, 20),
    "perro_pienso": (tr("Si llevas pienso, de cada cien veces, cuántas se para a comérselo"), PERROS, "", 0, 100),
    "perro_come": (tr("Segundos que se entretiene comiendo"), PERROS, "", 1, 120),
    "perro_vuelve": (tr("Segundos hasta que sale otro perro"), PERROS, "", 1, 900),
    "especial_nivel": (tr("Nivel de búsqueda desde el que llegan furgones blindados"), ESPECIALES, tr("De serie, el 5, el más alto."), 1, 5),
    "especial_primero": (tr("Segundos hasta que llega el primero"), ESPECIALES, "", 0, 900),
    "especial_cada": (tr("Segundos entre uno y otro"), ESPECIALES, "", 5, 900),
    "especial_max": (tr("Cuántos a la vez como mucho"), ESPECIALES, "", 0, 6),
    "especial_blindaje": (tr("Lo que aguantan, por ciento de lo que aguanta el modelo"), ESPECIALES, "", 10, 1000),
    "salidas_nivel": (tr("Nivel de búsqueda desde el que cortan las salidas de la localidad"), ESPECIALES, "", 1, 5),
    "lancha_nivel": (tr("Nivel de búsqueda con el que te persiguen lanchas si huyes por mar"), ESPECIALES, tr("Con este nivel, zarpar no acaba con la búsqueda."), 1, 5),
    "lancha_primero": (tr("Segundos hasta que sale la primera lancha"), ESPECIALES, "", 0, 900),
    "lancha_cada": (tr("Segundos entre una lancha y la siguiente"), ESPECIALES, "", 5, 900),
    "lancha_max": (tr("Lanchas a la vez como mucho"), ESPECIALES, "", 0, 6),
    "lancha_distancia": (tr("Metros a los que sale"), ESPECIALES, "", 50, 1000),
    "lancha_vel": (tr("Lo que corre, en metros por segundo"), ESPECIALES, tr("La lancha rápida Marlín va a veintisiete."), 1, 60),
    "lancha_salud": (tr("Lo que aguanta"), ESPECIALES, "", 1, 2000),
    "lancha_alcance": (tr("Metros a los que te disparan"), ESPECIALES, "", 5, 300),
    "lancha_disparo_cada": (tr("Segundos entre disparo y disparo"), ESPECIALES, "", 0.3, 60),
    "lancha_dano": (tr("Daño de cada acierto"), ESPECIALES, "", 0, 200),
    "lancha_punteria": (tr("Puntería, por ciento"), ESPECIALES, "", 0, 100),
    "lancha_contacto": (tr("Metros a los que una lancha no te deja despistar a la policía"), ESPECIALES, "", 10, 1000),
    "radio_cada_min": (tr("Segundos entre dos avisos de la radio, como poco"), RADIO, tr("Lo que dice de ti mientras te buscan. Los controles, los pinchos y los refuerzos se dicen al momento."), 3, 600),
    "radio_cada_max": (tr("Y como mucho"), RADIO, "", 3, 600),
    "radio_hueco": (tr("Segundos que deja la radio entre frase y frase"), RADIO, tr("Lo que no corre prisa no pisa a lo último que dijo."), 0.5, 120),
    "jurisdiccion_seg": (tr("Segundos buscado donde no hay policía hasta que la búsqueda se pierde"), JURISDICCION,
                         tr("En una localidad sin policía, o en el mar sin lanchas detrás, nadie te persigue: pasado este tiempo el juego dice que te has ido de su jurisdicción "
                            "y la búsqueda se acaba, y con ella el paso de la misión que esperaba a que despistaras a la policía. Se quita con la opción «La búsqueda se pierde donde no hay policía»."), 1, 600),
}
_ENTEROS = {"control_nivel", "pinchos_nivel", "perro_nivel", "especial_nivel", "salidas_nivel", "lancha_nivel", "control_agentes", "especial_max", "lancha_max"}
# clave: (etiqueta, pestaña, huecos o ayuda, tipo de referencia si es una lista de identificadores)
_LISTAS = {
    "colores": (tr("Colores de los vehículos, para la radio"), RADIO, tr("Uno por línea. Que valgan igual para un coche que para una moto: gris, azul, granate..."), None),
    "radio_vehiculos": (tr("Vehículos en los que se oye la radio sin escáner"), RADIO, tr("Los coches de la policía. En el de tu turno de agente, no."), "modelo"),
    "nombres_perro": (tr("Nombres de los perros policía"), PERROS, tr("Uno por línea."), None),
    "tipos_especial": (tr("Tipos de enemigo de las unidades especiales"), ESPECIALES, tr("Sus armas, su salud y su vehículo salen de su ficha en Tipos de enemigo."), "tipo_enemigo"),
    "nombres_especial": (tr("Cómo se llama el furgón blindado"), ESPECIALES, tr("Uno por línea."), None),
    "lancha_modelos": (tr("Modelos de las lanchas de la policía"), ESPECIALES, tr("Se usa el primero que exista."), "modelo"),
    "nombres_lancha": (tr("Cómo se llaman las lanchas"), ESPECIALES, tr("Uno por línea."), None),
    "frases_control": (tr("Se monta un control"), CONTROLES, "{metros}, {calle}, {tramo}", None),
    "frases_control_cerca": (tr("Te acercas al control"), CONTROLES, "{metros}, {calle}", None),
    "frases_control_roto": (tr("Rompes el control"), CONTROLES, "", None),
    "frases_control_choque": (tr("Te estrellas contra el control"), CONTROLES, "", None),
    "frases_salidas": (tr("Cortan las salidas de la localidad"), ESPECIALES, "{localidad}", None),
    "frases_salida_cerca": (tr("Te acercas a una salida cortada"), ESPECIALES, "{destino}, {metros}", None),
    "frases_salida_cortada": (tr("Intentas salir por una salida cortada"), ESPECIALES, "{salida}", None),
    "frases_pinchos": (tr("Tiran una banda de pinchos"), PINCHOS, "{metros}, {calle}", None),
    "frases_pinchos_revienta": (tr("Revienta una rueda"), PINCHOS, "", None),
    "frases_pinchos_aguanta": (tr("Los neumáticos reforzados aguantan"), PINCHOS, "", None),
    "frases_perro": (tr("Sueltan un perro"), PERROS, "{perro}, {situar}", None),
    "frases_perro_muerde": (tr("Te muerde"), PERROS, "{perro}", None),
    "frases_perro_derriba": (tr("Te tira al suelo"), PERROS, "{perro}", None),
    "frases_perro_cansado": (tr("Se cansa"), PERROS, "{perro}", None),
    "frases_perro_pienso": (tr("Se para a comerse el pienso"), PERROS, "{perro}", None),
    "frases_perro_pierde": (tr("Te pierde"), PERROS, "{perro}", None),
    "frases_perro_puerta": (tr("Se queda en la puerta al entrar en un edificio"), PERROS, "{perro}", None),
    "frases_perro_abatido": (tr("Lo abates"), PERROS, "{perro}", None),
    "frases_especial": (tr("Llega un furgón blindado"), ESPECIALES, "{nombre}, {situar}", None),
    "frases_lancha": (tr("Sale una lancha"), ESPECIALES, "{nombre}, {situar}", None),
    "frases_mar": (tr("Huyes por mar y te siguen buscando"), ESPECIALES, "", None),
    "frases_servidor": (tr("En un servidor con policía común"), tr("General"), "", None),
    "radio_vehiculo": (tr("Te ven en un vehículo"), RADIO, "{vehiculo}, {color}, {dir}, {calle}", None),
    "radio_pie": (tr("Te ven a pie"), RADIO, "{ropa}, {dir}, {calle}", None),
    "radio_quieto": (tr("Te ven parado"), RADIO, "{calle}", None),
    "radio_mar": (tr("Te ven en el mar"), RADIO, "{vehiculo}, {donde}", None),
    "radio_sin_contacto": (tr("Te han perdido de vista"), RADIO, "{calle}", None),
    "radio_perdido": (tr("Se acaba la búsqueda"), RADIO, "", None),
    "radio_control": (tr("Montan un control"), RADIO, "{calle}, {tramo}", None),
    "radio_control_roto": (tr("Has roto el control"), RADIO, "{calle}", None),
    "radio_control_choque": (tr("Te has estrellado contra el control"), RADIO, "{calle}", None),
    "radio_control_levanta": (tr("Levantan el control"), RADIO, "{calle}", None),
    "radio_salidas": (tr("Cortan las salidas"), RADIO, "{localidad}", None),
    "radio_pinchos": (tr("Tiran los pinchos"), RADIO, "{calle}", None),
    "radio_pinchos_ok": (tr("Te han reventado una rueda"), RADIO, "{calle}", None),
    "radio_refuerzos": (tr("Mandan refuerzos"), RADIO, "{calle}", None),
    "radio_perro": (tr("Sueltan un perro"), RADIO, "{perro}, {calle}", None),
    "radio_perro_pierde": (tr("El perro pierde el rastro"), RADIO, "", None),
    "radio_especial": (tr("Sale la unidad especial"), RADIO, "{calle}", None),
    "radio_lancha": (tr("Sale una lancha"), RADIO, "{donde}", None),
    "radio_helicoptero": (tr("Despega el helicóptero"), RADIO, "{calle}", None),
    "frases_jurisdiccion": (tr("Te buscan donde no hay policía y la búsqueda se pierde"), JURISDICCION, "{localidad}, {jurisdiccion}", None),
    "frases_frontera": (tr("Cambias de localidad y los pierdes en la frontera"), JURISDICCION, "{origen}, {destino}", None),
    "frases_relevo": (tr("Cambias de localidad y la policía de allí toma el relevo"), JURISDICCION, "{destino}, {jurisdiccion}, {nivel}", None),
    "frases_control_frontera": (tr("Cambias de localidad y te espera un control en la entrada"), JURISDICCION, "{destino}, {jurisdiccion}, {nivel}", None),
    "radio_sin_unidades": (tr("Radio: donde no hay policía, no hay unidades"), RADIO, "{localidad}, {jurisdiccion}", None),
    "radio_relevo": (tr("Radio: el sospechoso llega de otra localidad"), RADIO, "{origen}, {calle}, {jurisdiccion}", None),
}
_NUMEROS_CAZA = {
    "por_dia": (tr("Buscados en el tablón de cada localidad, cada día"), tr("General"), "", 0, 20),
    "plazo_dias": (tr("Días que tienes para atraparle"), tr("General"), "", 1, 60),
    "vuelve_dias": (tr("Días hasta que vuelve al tablón alguien que ya has entregado"), tr("General"), "", 0, 365),
    "variacion": (tr("Lo que cambia la recompensa de un día a otro, por ciento"), tr("General"), "", 0, 90),
    "radio_aparece": (tr("Metros a los que aparece cuando llegas a su sitio"), tr("En la calle"), tr("Su sitio es un punto de una acera del barrio, distinto cada vez."), 10, 400),
    "radio_reacciona": (tr("Metros a los que te ve y huye o se defiende"), tr("En la calle"), "", 3, 200),
    "escapa_metros": (tr("Metros a los que se escapa"), tr("En la calle"), "", 30, 2000),
    "huye_prob": (tr("De cada cien poco peligrosos, cuántos huyen"), tr("En la calle"), tr("Los peligrosos se defienden siempre."), 0, 100),
    "escoltas_por_peligro": (tr("Compinches por cada grado de peligro por encima del primero"), tr("En la calle"), "", 0, 6),
    "alto_prob": (tr("De cada cien veces que das el alto, cuántas se rinde"), tr("Atraparle"), tr("Baja con su peligro y con cada vez que se lo das."), 0, 100),
    "alto_arma": (tr("Y cuántas más si empuñas un arma de fuego"), tr("Atraparle"), "", 0, 100),
    "ciudadania_vivo": (tr("Prestigio entre los vecinos que ganas entregándole vivo"), tr("Atraparle"), "", 0, 50),
    "ciudadania_muerto": (tr("Prestigio que pierdes si cae"), tr("Atraparle"), "", 0, 50),
    "reputacion_muerto": (tr("Fama en la calle que ganas si cae"), tr("Atraparle"), "", 0, 50),
    "zona_inicial": (tr("Metros a la redonda de la zona de búsqueda que marca el GPS al aceptar"), tr("Encontrarle"), tr("La zona contiene su escondite; las pistas la estrechan."), 30, 1000),
    "zona_minima": (tr("Metros a la redonda a los que se queda la zona, como poco"), tr("Encontrarle"), tr("Conviene que sea menos que los metros a los que aparece."), 10, 500),
    "zona_reduce": (tr("Tanto por ciento que queda de la zona con cada pista"), tr("Encontrarle"), tr("Con 50, cada pista la deja en la mitad."), 10, 95),
    "pista_segundos": (tr("Segundos entre una pista y otra mientras buscas por la zona"), tr("Encontrarle"), tr("Si llegas al centro de la zona y no está, la pista llega enseguida. Preguntando a la gente, al momento."), 5, 600),
    "radio_cerca": (tr("Metros a los que oyes su rastro y te avisan de que está cerca"), tr("Encontrarle"), "", 10, 1000),
}
_ENTEROS_CAZA = {"por_dia", "plazo_dias", "vuelve_dias", "escoltas_por_peligro"}
_FRASES_CAZA = {
    "frases_acepta": (tr("Aceptas el encargo"), "{alias}, {barrio}"), "frases_zona": (tr("Llegas a su barrio"), "{alias}, {barrio}, {desc}"),
    "frases_visto": (tr("Le encuentras"), "{alias}, {situar}"), "frases_huye": (tr("Echa a correr"), "{alias}"), "frases_pelea": (tr("Se defiende"), "{alias}"),
    "frases_rinde": (tr("Se rinde"), "{alias}"), "frases_no_obedece": (tr("No obedece al alto"), "{alias}"), "frases_esposas": (tr("Le esposas"), "{alias}, {euros}"),
    "frases_muerto": (tr("Cae"), "{alias}, {euros}"), "frases_escapa": (tr("Se te escapa"), "{alias}"), "frases_caduca": (tr("Se pasa el plazo"), "{alias}"),
    "frases_dejar": (tr("Dejas el encargo"), "{alias}"), "frases_buscado": (tr("Te buscan a ti"), ""),
    "frases_pista": (tr("Un vecino te da una pista"), "{alias}, {donde}, {radio}"), "frases_pregunta_si": (tr("Preguntas a alguien en su zona"), "{alias}, {donde}, {radio}"),
    "frases_pregunta_lejos": (tr("Preguntas a alguien lejos de su zona"), "{alias}, {barrio}"), "frases_pregunta_ya": (tr("Vuelves a preguntar a la misma persona"), ""),
    "frases_cerca": (tr("Estás muy cerca de su escondite"), "{alias}, {metros}"),
}


def _numero(k, serie, e, grupo, ayuda, minimo, maximo, enteros):
    return c(k, e, "entero" if k in enteros else "decimal", ayuda, minimo=minimo, maximo=maximo,
             defecto=int(serie) if float(serie).is_integer() else serie, **({} if grupo == tr("General") else {"grupo": grupo}))


def _campos_persecucion():
    campos = [c("id", tr("Identificador"), req=True, defecto="general", ayuda=tr("Déjalo en general: solo se usa el primero."))]
    for k, serie in persecucion.AJ._n.items():
        e, grupo, ayuda, minimo, maximo = _NUMEROS[k]
        campos.append(_numero(k, serie, e, grupo, ayuda, minimo, maximo, _ENTEROS))
    for k in persecucion.AJ._l:
        e, grupo, huecos, ref = _LISTAS[k]
        extra = {} if grupo == tr("General") else {"grupo": grupo}
        if ref:
            campos.append(c(k, e, "refs", huecos, ref=ref, **extra))
        elif huecos.startswith("{"):
            campos.append(c(k, e, "textos", tr("Una por línea; se dice una al azar. Huecos: ") + huecos + tr(". Las de la radio pueden llevar también {unidad} y {unidad2}, dos números de patrulla."), **extra))
        else:
            campos.append(c(k, e, "textos", huecos or tr("Una por línea; se dice una al azar."), **extra))
    return campos


def _campos_caza():
    campos = [c("id", tr("Identificador"), req=True, defecto="general", ayuda=tr("Déjalo en general: solo se usa el primero."))]
    for k, serie in recompensas.AJ._n.items():
        e, grupo, ayuda, minimo, maximo = _NUMEROS_CAZA[k]
        campos.append(_numero(k, serie, e, grupo, ayuda, minimo, maximo, _ENTEROS_CAZA))
    for k in recompensas.AJ._l:
        e, huecos = _FRASES_CAZA[k]
        campos.append(c(k, e, "textos", tr("Una por línea; se dice una al azar.") + (tr(" Huecos: ") + huecos + "." if huecos else ""), grupo=tr("Frases")))
    return campos


ESQUEMAS = {
    "ajuste_policia_persecucion": {
        "titulo": tr("Persecuciones: controles, pinchos, perros, unidades especiales y radio"),
        "resumen": lambda d: tr('Controles desde el nivel {a}, pinchos desde el {b}, perros desde el {e}').format(a=d.get("control_nivel", 3), b=d.get("pinchos_nivel", 3), e=d.get("perro_nivel", 3)),
        "campos": _campos_persecucion()},
    "ajuste_cazarrecompensas": {
        "titulo": tr("Cazarrecompensas: números y frases"),
        "resumen": lambda d: tr('{n} buscados al día; {p} días de plazo').format(n=d.get("por_dia", 3), p=d.get("plazo_dias", 2)),
        "campos": _campos_caza()},
    "buscado": {"titulo": tr("Persona buscada del tablón de recompensas"),
                "resumen": lambda d: tr('{alias}, {nombre}: vivo {vivo} euros').format(alias=d.get("alias", "?"), nombre=d.get("nombre", "?"), vivo=d.get("vivo", "?")), "campos": [
        c("id", tr("Identificador"), req=True, ayuda=tr("Una palabra sin espacios. Si coincide con uno del juego, lo cambia; si es nuevo, sale también en el tablón.")),
        c("nombre", tr("Nombre y apellido"), req=True),
        c("alias", tr("Mote"), req=True, ayuda=tr("Como se le nombra en el tablón y en lo que se dice: el Tuerto, la Gata...")),
        c("genero", tr("Es un hombre o una mujer"), "opcion", tr("Para su voz."), defecto="h", ops=[("h", tr("Un hombre")), ("m", tr("Una mujer"))]),
        c("delito", tr("Por qué le buscan"), req=True, ayuda=tr("Se lee tras «buscado por», en minúscula: atracos a gasolineras...")),
        c("desc", tr("Cómo es, para reconocerle"), "largo", tr("Se lee en el tablón y al llegar a su barrio."), req=True),
        c("peligro", tr("Lo peligroso que es, de 1 a 3"), "entero", tr("Con 1, a veces echa a correr. Con 2 o 3 se defiende siempre, y con 3 lleva compinches."), minimo=1, maximo=3, defecto=1),
        c("clase", tr("Tipo de enemigo"), "ref", tr("Opcional: su salud y su puntería salen de su ficha. El arma de abajo manda sobre la de la ficha."), ref="tipo_enemigo"),
        c("arma", tr("Arma que lleva"), "ref", ref="arma"),
        c("salud", tr("Salud"), "entero", tr("Se rinde cuando le queda poca, sin caer, si no le das demasiado fuerte."), minimo=1, maximo=1000, defecto=70),
        c("vivo", tr("Recompensa si lo entregas vivo, en euros"), "entero", minimo=0, defecto=1000),
        c("muerto", tr("Recompensa si cae, en euros"), "entero", tr("Lo normal es que sea menos que vivo."), minimo=0, defecto=500),
        c("mapas", tr("Solo en el tablón de estas localidades"), "refs", tr("Sin marcar ninguna, sale en el de todas."), ref="mapa"),
    ]},
}
SECCIONES = [("policia_persecucion", tr("Persecuciones: controles, pinchos, perros, unidades especiales y radio"), "ajuste_policia_persecucion"),
             ("cazarrecompensas", tr("Cazarrecompensas: números y frases"), "ajuste_cazarrecompensas"),
             ("buscados", tr("Gente buscada del tablón de recompensas"), "buscado")]
assert set(_NUMEROS) == set(persecucion.AJ._n) and set(_LISTAS) == set(persecucion.AJ._l)
assert set(_NUMEROS_CAZA) == set(recompensas.AJ._n) and set(_FRASES_CAZA) == set(recompensas.AJ._l)


def aplicar(esquemas, secciones):
    esquemas.update(ESQUEMAS)
    pos = next(k for k, x in enumerate(secciones) if x[0] == "avisos_policia") + 1
    secciones[pos:pos] = SECCIONES
