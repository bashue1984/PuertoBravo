"""Esquema del editor para las ventanillas del vehículo y desarmar con los puños (1.8.5, foro 976; data/datos/vida_cotidiana.json,
secciones «ventanillas» y «desarme»; juego/ventanillas.py y juego/desarme.py)."""
from juego.i18n import tr
from juego import desarme, ventanillas


def c(k, e, t="texto", ayuda="", **kw):
    d = {"k": k, "e": e, "t": t, "ayuda": ayuda}
    d.update(kw)
    return d


_PCT = tr("Por ciento, de 0 a 100.")
_G_CARA = tr("La cara tapada y el sonido")
_G_BANDA = tr("La banda que exige bajarlas")
_G_CONTROL = tr("El control policial")
_G_HABLAR = tr("Hablar y escuchar por la ventanilla")
_G_GOLPES = tr("Los golpes a mano contra tu vehículo")
_G_PROB = tr("Cuándo sale")
_G_FALLO = tr("Si falla")

# clave: (etiqueta, grupo, ayuda, mínimo, máximo)
_NUM_VENTANILLAS = {
    "banda_ve_tintado": (tr("Metros a los que un pandillero te reconoce con las lunas tintadas y las ventanillas subidas"), _G_CARA, tr("Sin ellas, a unos 26."), 0, 100),
    "amortiguar_poco": (tr("Cuánto se amortigua la calle con «un poco amortiguada», de 0 a 1"), _G_CARA, "", 0, 1),
    "amortiguar_normal": (tr("Y con «amortiguada»"), _G_CARA, "", 0, 1),
    "amortiguar_mucho": (tr("Y con «muy amortiguada»"), _G_CARA, "", 0, 1),
    "exige_metros": (tr("Metros a los que un pandillero te exige bajar la ventanilla"), _G_BANDA, "", 1, 100),
    "exige_kmh": (tr("Velocidad por debajo de la que te lo exige, en kilómetros por hora"), _G_BANDA, "", 1, 200),
    "exige_pct": (tr("Probabilidad de que te lo exija, cada vez que se mira"), _G_BANDA, _PCT, 0, 100),
    "exige_segundos": (tr("Segundos que tienes para bajarla"), _G_BANDA, "", 1, 60),
    "exige_espera": (tr("Segundos hasta que otro te lo pueda volver a exigir"), _G_BANDA, "", 1, 3600),
    "exige_radio_fuego": (tr("Metros alrededor en los que la banda abre fuego si no la bajas"), _G_BANDA, "", 1, 200),
    "exige_pesada_pct": (tr("Probabilidad de que saque un arma pesada"), _G_BANDA, _PCT, 0, 100),
    "control_cada": (tr("Segundos de conducir entre un intento de control y el siguiente"), _G_CONTROL, "", 10, 3600),
    "control_pct": (tr("Probabilidad de que haya control en cada intento"), _G_CONTROL, _PCT, 0, 100),
    "control_segundos": (tr("Segundos que tienes para parar y bajar la ventanilla"), _G_CONTROL, "", 1, 120),
    "control_delito": (tr("Búsqueda que sube si te saltas el control"), _G_CONTROL, "", 0.5, 5),
    "hablar_kmh": (tr("Velocidad por debajo de la que se puede hablar por la ventanilla, en kilómetros por hora"), _G_HABLAR, "", 0, 50),
    "escucha_cada": (tr("Segundos parado entre una cosa que oyes y la siguiente"), _G_HABLAR, "", 5, 3600),
    "escucha_pct": (tr("Probabilidad de oír algo, si hay gente cerca"), _G_HABLAR, _PCT, 0, 100),
    "escucha_metros": (tr("Metros a los que oyes a la gente"), _G_HABLAR, "", 1, 50),
    "golpe_kmh": (tr("Velocidad a partir de la que los golpes a mano fallan siempre, en kilómetros por hora"), _G_GOLPES, tr("Más despacio, fallan a veces."), 1, 200),
    "golpe_bajada_pct": (tr("Probabilidad de que te alcancen con la ventanilla bajada"), _G_GOLPES, _PCT, 0, 100),
    "golpe_abierto_pct": (tr("Y en una moto, una bicicleta o un descapotable"), _G_GOLPES, _PCT, 0, 100),
    "golpe_chapa": (tr("Parte del daño del golpe que se lleva el vehículo, de 0 a 1"), _G_GOLPES, "", 0, 1),
    "golpe_suave": (tr("Multiplicador de todo eso con «te protege más»"), _G_GOLPES, "", 0, 1),
}
_LISTAS_VENTANILLAS = {"armas_pesadas": (tr("Armas pesadas que puede sacar la banda"), tr("Una por línea, con el identificador del arma."))}
_FRASES_VENTANILLAS = {
    "frases_baja": (tr("Bajas las ventanillas"), ""), "frases_sube": (tr("Subes las ventanillas"), ""), "frases_sin": (tr("El vehículo no tiene ventanillas"), ""), "frases_disparo_cerrada": (tr("Quieres disparar con la ventanilla subida"), ""),
    "frases_exige": (tr("La banda te exige bajarla"), "{banda}"), "frases_exige_ok": (tr("La bajas y te dejan pasar"), ""),
    "frases_exige_fuego": (tr("No la bajas y abren fuego"), ""), "frases_exige_pesada": (tr("Uno saca un arma pesada"), "{arma}"),
    "frases_control": (tr("Empieza el control policial"), ""), "frases_control_ok": (tr("Todo en orden"), ""),
    "frases_control_sin_carne": (tr("Sin carné"), ""), "frases_control_huye": (tr("Te saltas el control"), ""),
    "frases_escucha": (tr("Lo que oyes por la ventanilla"), "{texto}"), "frases_hablar_lejos": (tr("No hay nadie junto al coche"), ""),
    "frases_golpe_chapa": (tr("La primera vez que la chapa para un golpe"), ""),
}
_NUM_DESARME = {
    "alcance": (tr("Metros a los que puedes quitarle el arma a alguien"), _G_PROB, "", 0.5, 10),
    "base_pct": (tr("Probabilidad de que salga, de partida"), _G_PROB, _PCT, 0, 100),
    "fuerza_pct": (tr("Lo que suma tu fuerza: por ciento por cada punto de fuerza por encima de lo normal"), _G_PROB, "", 0, 200),
    "combate_pct": (tr("Lo que suma cada combate de boxeo o de artes marciales ganado"), _G_PROB, "", 0, 50),
    "combates_max": (tr("Combates ganados que cuentan como mucho"), _G_PROB, "", 0, 100),
    "gas_pct": (tr("Lo que suma si está cegado por el gas pimienta"), _G_PROB, "", 0, 100),
    "ebrio_pct": (tr("Lo que suma si va borracho"), _G_PROB, "", 0, 100),
    "banda_pct": (tr("Lo que resta si es un pandillero"), _G_PROB, "", 0, 100),
    "blanca_pct": (tr("Lo que resta si lleva un arma blanca"), _G_PROB, "", 0, 100),
    "facil": (tr("Multiplicador con «fácil»"), _G_PROB, "", 1, 5),
    "dificil": (tr("Multiplicador con «difícil»"), _G_PROB, "", 0.05, 1),
    "minimo_pct": (tr("Probabilidad como poco"), _G_PROB, _PCT, 0, 100),
    "maximo_pct": (tr("Probabilidad como mucho"), _G_PROB, _PCT, 1, 100),
    "huye_pct": (tr("Probabilidad de que huya al quedarse sin arma"), _G_PROB, _PCT, 0, 100),
    "fallo_dano": (tr("Salud que pierdes si falla"), _G_FALLO, "", 0, 100),
    "fallo_blanca": (tr("Multiplicador de ese daño con un arma blanca"), _G_FALLO, "", 1, 10),
    "espera": (tr("Segundos hasta poder intentarlo otra vez"), _G_FALLO, "", 0.2, 30),
}
_FRASES_DESARME = {
    "frases_ok": (tr("Le quitas el arma"), "{arma}, {nombre}"), "frases_huye": (tr("Y echa a correr"), "{nombre}"),
    "frases_fallo": (tr("Falla y te alcanza"), "{nombre}"), "frases_nadie": (tr("Nadie con un arma a tu alcance"), ""),
    "frases_espera": (tr("Aún recuperando el equilibrio"), ""),
}
_ENTEROS = ("banda_ve_tintado", "exige_metros", "exige_kmh", "exige_segundos", "exige_espera", "exige_radio_fuego", "control_cada", "control_segundos",
            "hablar_kmh", "escucha_cada", "escucha_metros", "golpe_kmh", "combates_max")


def _campos(modulo, numeros, frases, listas=None):
    campos = [c("id", tr("Identificador"), req=True, defecto="general", ayuda=tr("Déjalo en general: solo se usa el primero."))]
    for k, serie in modulo.AJ._n.items():
        e, grupo, ayuda, minimo, maximo = numeros[k]
        entero = k in _ENTEROS or k.endswith("_pct")
        campos.append(c(k, e, "entero" if entero else "decimal", ayuda, minimo=minimo, maximo=maximo, grupo=grupo,
                        defecto=int(serie) if float(serie).is_integer() else serie))
    for k in modulo.AJ._l:
        if listas and k in listas:
            e, ayuda = listas[k]
            campos.append(c(k, e, "textos", ayuda, grupo=tr("Armas")))
            continue
        e, huecos = frases[k]
        campos.append(c(k, e, "textos", (tr("Una por línea; se dice una al azar. ") + (tr("Huecos: ") + huecos + "." if huecos else "")).strip(), grupo=tr("Frases")))
    return campos


ESQUEMAS = {
    "ajuste_ventanillas": {"titulo": tr("Las ventanillas del vehículo: números y frases"),
                           "resumen": lambda d: tr("Control policial cada {n} segundos, como mucho").format(n=d.get("control_cada", 150)),
                           "campos": _campos(ventanillas, _NUM_VENTANILLAS, _FRASES_VENTANILLAS, _LISTAS_VENTANILLAS)},
    "ajuste_desarme": {"titulo": tr("Desarmar a quien te ataca: números y frases"),
                       "resumen": lambda d: tr("Sale el {n} por ciento de las veces, de partida").format(n=d.get("base_pct", 35)),
                       "campos": _campos(desarme, _NUM_DESARME, _FRASES_DESARME)},
}
SECCIONES = [("ventanillas", tr("Las ventanillas del vehículo"), "ajuste_ventanillas"),
             ("desarme", tr("Desarmar a quien te ataca"), "ajuste_desarme")]


def aplicar(esquemas, secciones):
    esquemas.update(ESQUEMAS)
    pos = next((k for k, x in enumerate(secciones) if x[0] == "venta_casa"), len(secciones) - 1) + 1
    secciones[pos:pos] = SECCIONES
