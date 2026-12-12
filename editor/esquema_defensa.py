"""Esquema del editor para el gas pimienta (versión 1.8.1; juego/defensa.py): los números y las frases (sección defensa
de vida.json), lo que se añade a las armas (el tipo «defensa», los segundos que deja sin atacar y en qué más locales se
vende) y la clase de suceso «acoso», la de «De noche, alguien te sigue»."""
from juego.i18n import tr
from juego import defensa


def c(k, e, t="texto", ayuda="", **kw):
    d = {"k": k, "e": e, "t": t, "ayuda": ayuda}
    d.update(kw)
    return d


_G_ESPRAY = tr("El espray")
_G_LEY = tr("La ley")
_G_SUCESO = tr("De noche, alguien te sigue")

# clave: (etiqueta, grupo, ayuda, mínimo, máximo)
_NUMEROS = {
    "rebote_cerca": (tr("Metros a los que el gas te llega también a ti"), _G_ESPRAY, tr("A quemarropa: más cerca de esto, puede rebotarte."), 0.1, 10),
    "rebote_cerca_pct": (tr("Probabilidad de que te llegue a quemarropa, por ciento"), _G_ESPRAY, "", 0, 100),
    "viento_pct": (tr("Probabilidad de viento en contra en cada pulverización, por ciento"), _G_ESPRAY, tr("Con cero, el viento nunca te devuelve la nube."), 0, 100),
    "tos_propia": (tr("Segundos que toses tú si te llega"), _G_ESPRAY, "", 0.5, 60),
    "tos_cada": (tr("Segundos entre una tos tuya y la siguiente"), _G_ESPRAY, "", 0.3, 10),
    "tos_npc_cada": (tr("Segundos entre una tos de quien lo recibe y la siguiente"), _G_ESPRAY, "", 0.3, 10),
    "factor_ebrio": (tr("Cuánto le dura a quien va muy borracho o muy colocado, veces lo de serie"), _G_ESPRAY, tr("Menos de 1: le afecta menos. Vale también para ti si te llega."), 0.05, 1),
    "ebrio_noche_pct": (tr("De noche, quién va muy borracho o muy colocado, por ciento"), _G_ESPRAY, "", 0, 100),
    "deterioro_aguanta": (tr("Lo afectado que tienes que ir tú para notarlo menos, de 0 a 100"), _G_ESPRAY, tr("Con el contenido para adultos y las sustancias. Con cero, no cuenta."), 0, 100),
    "suelta_pct": (tr("Probabilidad de que suelte el arma que lleva, por ciento"), _G_ESPRAY, "", 0, 100),
    "huye_pct": (tr("Probabilidad de que huya al pasársele, por ciento"), _G_ESPRAY, tr("Un enemigo; quien te atraca por la calle usa la del suceso."), 0, 100),
    "delito_civil": (tr("Puntos de búsqueda por rociar sin motivo a alguien"), _G_LEY, tr("Con un punto ya sale la primera estrella, si alguien lo ve."), 0.1, 20),
    "delito_tope": (tr("Puntos de búsqueda hasta los que llega como mucho"), _G_LEY, tr("Para que una agresión leve no pase de una estrella: la segunda llega en 4."), 0.1, 3.99),
    "delito_agente": (tr("Puntos de búsqueda por rociar a un agente"), _G_LEY, "", 0.1, 20),
    "sigue_dist": (tr("Metros a los que te sigue"), _G_SUCESO, "", 2, 40),
    "sigue_segundos": (tr("Segundos que te sigue antes de acercarse"), _G_SUCESO, "", 3, 300),
    "vel_sigue": (tr("Metros por segundo a los que te sigue"), _G_SUCESO, "", 0.5, 6),
    "vel_acerca": (tr("Metros por segundo a los que se acerca"), _G_SUCESO, "", 0.5, 8),
    "encara_dist": (tr("Metros a los que te corta el paso"), _G_SUCESO, "", 0.5, 6),
    "escapa_dist": (tr("Metros a los que le has dado esquinazo"), _G_SUCESO, "", 10, 300),
    "refugio_dist": (tr("Metros de un sitio con gente a los que estás a salvo"), _G_SUCESO, tr("Los sitios están en la lista de abajo."), 1, 100),
    "grito_base_pct": (tr("Probabilidad de que se vaya si gritas, sin nadie cerca, por ciento"), _G_SUCESO, "", 0, 100),
    "grito_testigo_pct": (tr("Lo que suma cada persona que te oye"), _G_SUCESO, "", 0, 100),
    "grito_radio": (tr("Metros a los que te oyen gritar"), _G_SUCESO, "", 5, 300),
    "llamada_segundos": (tr("Segundos que tarda la patrulla si llamas al 112"), _G_SUCESO, "", 3, 600),
    "dar_pct": (tr("Lo que te quita si se lo das, por ciento de lo que llevas"), _G_SUCESO, "", 0, 100),
    "correr_pct": (tr("Probabilidad de dejarle atrás si echas a correr, por ciento"), _G_SUCESO, "", 0, 100),
    "acosador_ebrio_pct": (tr("Probabilidad de que vaya muy borracho o muy colocado, por ciento"), _G_SUCESO, "", 0, 100),
    "acosador_huye_pct": (tr("Probabilidad de que se vaya cuando se le pasa el gas, por ciento"), _G_SUCESO, tr("Vale también para quien te atraca por la calle."), 0, 100),
    "paso_cada": (tr("Segundos entre un paso suyo y el siguiente"), _G_SUCESO, "", 0.2, 3),
    "gracias_prestigio": (tr("Prestigio si acaba sin poder hacerte nada"), _G_SUCESO, "", 0, 100),
    "llamada_prestigio": (tr("Prestigio por llamar al 112"), _G_SUCESO, "", 0, 100),
    "pesada_a_veces_pct": (tr("De noche, quien te atraca lleva un arma pesada, por ciento, con «a veces»"), _G_SUCESO, tr("La opción «De noche, los atracadores van mejor armados»."), 0, 100),
    "pesada_a_menudo_pct": (tr("Y con «a menudo»"), _G_SUCESO, "", 0, 100),
    "pesada_madrugada": (tr("De madrugada, de las doce a las cinco, veces más a menudo"), _G_SUCESO, "", 0.1, 10),
}
_FRASES = {
    "frases_rocia": (tr("Le das con el espray"), "{nombre}"), "frases_falla": (tr("No le das"), "{nombre}"),
    "frases_lejos": (tr("Está demasiado lejos"), "{nombre}, {metros} y {alcance}"), "frases_nadie": (tr("No hay nadie al alcance"), "{alcance}"),
    "frases_vacio": (tr("El espray está vacío"), "{n}"), "frases_quedan": (tr("Te quedan pocas"), "{n}"), "frases_ultima": (tr("La última"), ""),
    "frases_rebote_cerca": (tr("Te llega a ti, a quemarropa"), ""), "frases_rebote_viento": (tr("Te llega a ti, con el viento en contra"), ""),
    "frases_suelta": (tr("Suelta lo que lleva"), "{arma}"), "frases_ebrio": (tr("Va muy borracho o muy colocado"), ""),
    "frases_recupera": (tr("Se le pasa"), "{nombre}"), "frases_huye": (tr("Se le pasa y se va"), "{nombre}"),
    "frases_defensa": (tr("La primera vez que te defiendes"), ""),
    "frases_servidor_jugador": (tr("En un servidor, contra otro jugador"), ""), "frases_servidor_comun": (tr("En un servidor, contra la gente del servidor"), ""),
    "frases_vehiculo": (tr("Desde un vehículo"), ""),
    "frases_acerca": (tr("Se acerca"), "{situar}"), "frases_encara": (tr("Te corta el paso"), ""),
    "frases_escapas": (tr("Le das esquinazo"), ""), "frases_refugio": (tr("Llegas a un sitio con gente"), "{lugar}"),
    "frases_grito_ok": (tr("Gritas y se va"), ""), "frases_grito_mal": (tr("Gritas y no te oye nadie"), ""),
    "frases_das": (tr("Le das lo que llevas"), "{euros}"), "frases_corres_ok": (tr("Echas a correr y le dejas atrás"), ""),
    "frases_corres_mal": (tr("Echas a correr y te alcanza"), "{euros}"), "frases_plantas": (tr("Le plantas cara"), ""),
    "frases_tras_gas": (tr("Después de rociarle"), ""), "frases_112": (tr("Llamas al 112 mientras te sigue"), ""),
    "frases_112_llega": (tr("Llega la patrulla"), ""), "frases_112_detienen": (tr("Llega la patrulla y aún no ve"), "{nombre}"),
    "frases_112_nada": (tr("Llamas al 112 sin que pase nada"), ""), "frases_112_auxilio": (tr("Llamas al 112 mientras te atacan"), ""),
    "frases_112_denuncia": (tr("Llamas al 112 después"), ""), "frases_112_ya": (tr("Ya habías llamado"), ""),
    "frases_fin_huye": (tr("Se ha ido"), ""),
    "frases_pesada": (tr("De noche, lleva un arma pesada"), "{arma}"),
}
_LISTAS = {"refugios": (tr("Tipos de lugar con luz y gente, donde estás a salvo"), tr("Uno por línea: comisaria, hospital, hotel, bar, taberna...")),
           "armas_noche": (tr("Armas pesadas que puede llevar quien te atraca de noche"), tr("Una por línea, con el identificador del arma: escopeta, subfusil, fusil..."))}
_ENTEROS = ()


def _campos_ajuste():
    campos = [c("id", tr("Identificador"), req=True, defecto="general", ayuda=tr("Déjalo en general: solo se usa el primero."))]
    for k, serie in defensa.AJ._n.items():
        e, grupo, ayuda, minimo, maximo = _NUMEROS[k]
        campos.append(c(k, e, "entero" if k in _ENTEROS else "decimal", ayuda, minimo=minimo, maximo=maximo, grupo=grupo,
                        defecto=int(serie) if float(serie).is_integer() else serie))
    for k in defensa.AJ._l:
        if k in _LISTAS:
            e, ayuda = _LISTAS[k]
            campos.append(c(k, e, "textos", ayuda, grupo=_G_SUCESO))
            continue
        e, huecos = _FRASES[k]
        campos.append(c(k, e, "textos", (tr("Una por línea; se dice una al azar. ") + (tr("Huecos: ") + huecos + "." if huecos else "")).strip(), grupo=tr("Frases")))
    return campos


DONDE_ARMA = [("armeria", tr("En las armerías")), ("tienda", tr("En las tiendas")), ("empenos", tr("En las casas de empeños")), ("farmacia", tr("En las farmacias"))]

ESQUEMAS = {
    "ajuste_defensa": {"titulo": tr("El gas pimienta: números y frases"),
                       "resumen": lambda d: tr('te sigue a {get} metros; la patrulla tarda {get2} segundos').format(get=d.get("sigue_dist", 9), get2=d.get("llamada_segundos", 25)),
                       "campos": _campos_ajuste()},
}
SECCIONES = [("defensa", tr("El gas pimienta: números y frases"), "ajuste_defensa")]


def _es(*tipos):
    return lambda d: d.get("tipo") in tipos


def _es_clase(*clases):
    return lambda d: d.get("clase", "objeto") in clases


def aplicar(esquemas, secciones):
    esquemas.update(ESQUEMAS)
    arma = esquemas["arma"]["campos"]
    for cp in arma:
        if cp["k"] == "tipo" and not any(v == "defensa" for v, _ in cp["ops"]):
            cp["ops"] = list(cp["ops"]) + [("defensa", tr("Espray de defensa: deja sin atacar unos segundos, sin hacer daño"))]
        elif cp["k"] == "cargador":
            cp["si"] = _es("fuego", "explosivo", "defensa")
            cp["ayuda"] = tr("En un espray de defensa, las pulverizaciones que trae: se repone comprando otro.")
        elif cp["k"] == "donde" and not any(v == "farmacia" for v, _ in cp["ops"]):
            cp["ops"] = list(cp["ops"]) + [("farmacia", tr("En las farmacias"))]
    if not any(cp["k"] == "aturde" for cp in arma):
        pos = next((k for k, cp in enumerate(arma) if cp["k"] == "cargador"), len(arma) - 1) + 1
        arma.insert(pos, c("aturde", tr("Segundos que deja sin poder atacar a quien lo recibe"), "decimal",
                           tr("Tose, no ve y no ataca ni persigue. A quien va muy borracho o muy colocado le dura menos."), minimo=1, maximo=120, defecto=12, si=_es("defensa")))
        pos = next((k for k, cp in enumerate(arma) if cp["k"] == "donde"), len(arma) - 1) + 1
        arma.insert(pos, c("tambien_en", tr("Se vende también en"), "refs", tr("Otros tipos de local. En una tienda que dice lo que vende, tiene que estar en su lista."), ref="donde_arma"))
        arma += [c("opcion", tr("Solo con esta opción"), "texto", tr("La clave de una opción de sí o no: con no, no se vende. Vacío: siempre.")),
                 c("sonido_da", tr("Sonido cuando da"), "texto", tr("Uno de los sonidos del juego. Vacío: el del espray."), si=_es("defensa")),
                 c("sin_rebote", tr("No te alcanza a ti"), "si_no", tr("Sin nube que te vuelva, como la aturdidora."), si=_es("defensa"))]
        for k, e in (("frases_rocia", tr("Lo que se dice al dar")), ("frases_falla", tr("Al fallar")), ("frases_vacio", tr("Al estar vacía")),
                     ("frases_quedan", tr("Las que quedan")), ("frases_ultima", tr("La última"))):
            arma.append(c(k, e, "texto", tr("Vacío: lo del espray. Huecos: {nombre}, {n}."), si=_es("defensa")))
    suceso = esquemas["suceso"]["campos"]
    for cp in suceso:
        if cp["k"] == "clase" and not any(v == "acoso" for v, _ in cp["ops"]):
            cp["ops"] = list(cp["ops"]) + [("acoso", tr("De noche, alguien te sigue: se puede huir, gritar, llamar al 112 o usar el espray"))]
            cp["ayuda"] = tr("El juego sabe llevar estas cuatro. Al cambiarla aparecen sus campos.")
        elif cp["k"] in ("enemigo", "nombre_enemigo", "armas", "salud", "gracias"):
            cp["si"] = _es_clase("atraco", "banda", "acoso")
    if not any(cp["k"] == "ayuda" for cp in suceso):
        pos = next((k for k, cp in enumerate(suceso) if cp["k"] == "violento"), 2) + 1
        suceso.insert(pos, c("ayuda", tr("Qué se dice de él en Opciones"), "largo", tr("Lo que oye el jugador con F1 en Qué sucesos callejeros salen. Sin valor, si tiene enemigos o no.")))
    pos = next((k for k, x in enumerate(secciones) if x[0] == "sucesos"), len(secciones) - 1) + 1
    secciones[pos:pos] = SECCIONES
