"""Esquema del editor para el día con tu pareja y las armas en casa (data/datos/pareja_dia.json; juego/pareja_dia.py y
armas_en_casa.py): los mensajes según lo que habéis vivido, los temas, las charlas y las respuestas de las conversaciones de
pareja en la banda, y lo que dicen y hacen los tuyos si entras en casa con un arma en la mano."""
from juego.i18n import tr
from juego import armas_en_casa, pareja_dia


def c(k, e, t="texto", ayuda="", **kw):
    d = {"k": k, "e": e, "t": t, "ayuda": ayuda}
    d.update(kw)
    return d


_HUECOS = tr(" Huecos: {n}, el nombre de la persona; {o} cambia si es hombre o mujer; {el}, él o ella; [o|a], según seas protagonista hombre o mujer.")
_TEXTOS = tr("Una por línea; se dice una al azar, sin repetir las últimas.") + _HUECOS
_G_DIA = tr("Los mensajes")
_G_VIVIDO = tr("Lo que cuenta como vivido")
_G_PIDE = tr("Si te pide un día tranquilo")
_G_CHARLA = tr("Hablar de lo vuestro")
_G_PAREJA = tr("Tu pareja")
_G_HIJOS = tr("Tus hijos")
_G_CUANDO = tr("Cuándo puede salir")
_PCT = tr("Por ciento, de 0 a 100.")

# clave: (etiqueta, grupo, ayuda, mínimo, máximo)
_NUM_DIA = {
    "pct_normal": (tr("Probabilidad de un mensaje el día que ha pasado algo, con mensajes normales"), _G_DIA, _PCT, 0, 100),
    "pct_pocos": (tr("La misma, con pocos mensajes"), _G_DIA, _PCT, 0, 100),
    "pct_muchos": (tr("La misma, con mensajes todos los días"), _G_DIA, _PCT, 0, 100),
    "no_repetir": (tr("Frases que recuerda para no repetirlas"), _G_DIA, "", 1, 500),
    "minutos_contigo": (tr("Minutos contigo para decir si le hiciste caso"), _G_PIDE, tr("Minutos del juego."), 0, 1440),
    "pide_bien": (tr("Lo que os une darle el día tranquilo que pidió"), _G_PIDE, tr("Mueve los altibajos de la pareja."), 0, 100),
    "pide_mal": (tr("Lo que os aleja meterle en otro lío"), _G_PIDE, "", 0, 100),
    "minutos_casa": (tr("Minutos juntos en casa para que hable de ello"), _G_VIVIDO, tr("Si no ha pasado nada más."), 1, 1440),
    "minutos_paseo": (tr("Minutos fuera juntos, sin peligro, para que hable del paseo"), _G_VIVIDO, "", 1, 1440),
    "minutos_fuera": (tr("Minutos contigo fuera de casa para que no haya podido limpiar"), _G_VIVIDO, "", 1, 1440),
    "abatidos_tiroteo": (tr("Veces que tienes que abatir a alguien para que sea un tiroteo"), _G_VIVIDO, "", 1, 100),
    "estrellas_persecucion": (tr("Estrellas de búsqueda para que sea una persecución"), _G_VIVIDO, "", 1, 6),
    "sin_verte_dias": (tr("Días sin veros para que te eche de menos"), _G_VIVIDO, tr("Si no vivís juntos."), 1, 365),
    "recuerdos": (tr("Momentos que guarda para recordarlos"), _G_CHARLA, "", 1, 500),
    "charlas_dia": (tr("Temas de los que se puede hablar cada día"), _G_CHARLA, "", 1, 20),
    "charla_afinidad": (tr("Relación que sube con cada tema"), _G_CHARLA, tr("Una vez al día por tema."), 0, 100),
    "respuesta_bien": (tr("Relación que sube si le gusta lo que contestas"), _G_CHARLA, "", 0, 100),
    "respuesta_mal": (tr("Relación que baja si no le gusta"), _G_CHARLA, "", 0, 100),
}
_FRASES_DIA = {
    "frases_contigo": (tr("Te lo dice a tu lado"), "{n} y {dice}"), "frases_movil": (tr("Te lo escribe"), "{n} y {dice}"),
    "frases_pide_bien": tr("Le diste el día tranquilo"), "frases_pide_mal": tr("Te pidió calma y hubo peligro"),
    "frases_charla_hoy": tr("Ya habéis hablado mucho hoy"), "frases_charla_nada": tr("No tiene nada que contar de ese tema"),
}
_NUM_ARMAS = {
    "aviso_dias": (tr("Días que dura el aviso"), _G_PAREJA, tr("La primera vez con un arma de fuego, avisa. Si vuelves a entrar así antes de estos días, es una falta."), 0, 365),
    "despierto_desde": (tr("Hora desde la que tus hijos te ven entrar"), _G_HIJOS, tr("De 0 a 23."), 0, 23),
    "despierto_hasta": (tr("Hora hasta la que tus hijos te ven entrar"), _G_HIJOS, tr("De 1 a 24."), 1, 24),
    "carino_susto": (tr("Cariño que baja si se asusta"), _G_HIJOS, "", 0, 100),
}
_FRASES_ARMAS = {"frases_queja": tr("Tu pareja se queja, sin más"), "frases_aviso": tr("Tu pareja te avisa")}


def _campos(aj, numeros, frases):
    campos = [c("id", tr("Identificador"), req=True, defecto="general", ayuda=tr("Déjalo en general: solo se usa el primero."))]
    for k, serie in aj._n.items():
        e, grupo, ayuda, minimo, maximo = numeros[k]
        campos.append(c(k, e, "entero", ayuda, minimo=minimo, maximo=maximo, grupo=grupo, defecto=int(serie)))
    for k in aj._l:
        e, huecos = frases[k] if isinstance(frases[k], tuple) else (frases[k], "{n}")
        campos.append(c(k, e, "textos", tr("Una por línea; se dice una al azar. Huecos: ") + huecos + "." + _HUECOS, grupo=tr("Frases")))
    return campos


_NOMBRES_HECHO = {
    "mision_bien": tr("Una misión que salió bien"), "mision_mal": tr("Una misión que salió mal"), "tiroteo": tr("Un tiroteo"), "persecucion": tr("Una persecución"),
    "herido": tr("Te hirieron"), "hospital": tr("Acabaste en el hospital"), "detenido": tr("Te detuvieron"), "barrio": tr("Ganasteis un barrio"),
    "dinero": tr("Ganaste mucho dinero"), "celos": tr("Te acercaste a otra persona delante"), "cita": tr("Una cita"), "viaje": tr("Un viaje a otra localidad"),
    "fiesta": tr("Una fiesta"), "lluvia": tr("Os pilló la lluvia"), "hijos": tr("Un rato con vuestros hijos"), "paseo": tr("Un día juntos sin nada especial"),
    "casa": tr("Un rato en casa"), "sin_verte": tr("Días sin veros"),
}
_HECHOS = [(k, _NOMBRES_HECHO[k]) for k in pareja_dia.HECHOS]
_SI_NO = [("si", tr("Sí")), ("no", tr("No"))]


def _condiciones():
    """Con quién y cuándo vale una frase: lo mismo para los mensajes y para las charlas."""
    return [
        c("caracteres", tr("Solo con estos caracteres ante la ley"), "textos", tr("Uno por línea: recto, prudente, atrevido o canalla. Vacío, cualquiera."), grupo=_G_CUANDO),
        c("afinidad_min", tr("Relación mínima"), "entero", tr("De 0 a 100."), minimo=0, maximo=100, grupo=_G_CUANDO),
        c("afinidad_max", tr("Relación máxima"), "entero", tr("De 0 a 100. Vacío, sin límite."), minimo=0, maximo=100, grupo=_G_CUANDO),
        c("convive", tr("Vivís juntos"), "opcion", "", ops=_SI_NO, grupo=_G_CUANDO),
        c("casados", tr("Estáis casados"), "opcion", "", ops=_SI_NO, grupo=_G_CUANDO),
        c("hijos", tr("Tenéis hijos menores"), "opcion", "", ops=_SI_NO, grupo=_G_CUANDO),
        c("banda", tr("Está en tu banda"), "opcion", "", ops=_SI_NO, grupo=_G_CUANDO),
        c("adultos", tr("Solo con el contenido para adultos"), "si_no", "", grupo=_G_CUANDO),
        c("peso", tr("Cuánto sale"), "decimal", tr("1 es lo normal; 2, el doble que las demás."), minimo=0.1, maximo=20, grupo=_G_CUANDO),
    ]


_RASGOS = [("confianza", tr("Su confianza en ti")), ("valores", tr("Sus valores")), ("estudios", tr("Sus estudios")), ("salud", tr("Su salud"))]

ESQUEMAS = {
    "ajuste_pareja_dia": {"titulo": tr("El día con tu pareja: números y frases"),
                          "resumen": lambda d: tr("Mensaje al {a} por ciento; {b} temas al día").format(a=d.get("pct_normal", 65), b=d.get("charlas_dia", 3)),
                          "campos": _campos(pareja_dia.AJ, _NUM_DIA, _FRASES_DIA)},
    "mensaje_pareja_dia": {"titulo": tr("Mensaje de tu pareja al acabar el día"), "resumen": lambda d: str((d.get("frases") or ["?"])[0])[:80], "campos": [
        c("id", tr("Identificador"), req=True, ayuda=tr("Con el de uno que ya existe, el de tu mod lo sustituye.")),
        c("hecho", tr("Qué habéis vivido"), "opcion", tr("Solo sale el día que ha pasado eso con tu pareja a tu lado."), ops=_HECHOS, defecto="paseo", req=True),
        c("frases", tr("Lo que dice"), "textos", _TEXTOS + tr(" Además, {dato}: la misión, la otra persona o la localidad; y {nino}, el nombre de un hijo."), req=True),
        c("chispa", tr("Lo que os acerca"), "entero", tr("Mueve los altibajos de la pareja. Negativo, os aleja."), minimo=-50, maximo=50, defecto=0),
        c("pide", tr("Te pide un día tranquilo"), "si_no", tr("Al día siguiente, hacerle caso le gusta y meterle en otro lío no.")),
        *_condiciones()]},
    "tema_charla_pareja": {"titulo": tr("Tema para hablar con tu pareja"), "resumen": lambda d: str(d.get("nombre", "?")), "campos": [
        c("id", tr("Identificador"), req=True, ayuda=tr("El que se pone en las charlas y en las respuestas.")),
        c("nombre", tr("Cómo sale en el menú"), req=True),
        c("ayuda", tr("Su ayuda con F1")),
        *_condiciones()]},
    "charla_pareja": {"titulo": tr("Charla con tu pareja"), "resumen": lambda d: str((d.get("frases") or ["?"])[0])[:80], "campos": [
        c("id", tr("Identificador"), req=True),
        c("tema", tr("Tema"), "ref", tr("En el menú, bajo ese tema."), ref="tema_charla_pareja", req=True),
        c("frases", tr("Lo que te cuenta"), "textos", _TEXTOS + tr(" Además, {nino}, el nombre de un hijo; y en un recuerdo, {dato} y {hace}."), req=True),
        c("recuerdo", tr("Recuerda algo que habéis vivido"), "opcion", tr("Solo sale si os ha pasado de verdad en la partida."),
          ops=[x for x in _HECHOS if x[0] not in ("sin_verte", "casa", "dinero")]),
        *_condiciones()]},
    "respuesta_charla_pareja": {"titulo": tr("Respuesta a tu pareja"), "resumen": lambda d: str(d.get("nombre", "?")), "campos": [
        c("id", tr("Identificador"), req=True),
        c("nombre", tr("Cómo sale en el menú"), req=True),
        c("ayuda", tr("Su ayuda con F1")),
        c("temas", tr("En qué temas sale"), "refs", tr("Vacío, en todos."), ref="tema_charla_pareja"),
        c("caracteres", tr("A quién le gusta"), "textos", tr("Uno por línea: recto, prudente, atrevido o canalla. Vacío, a cualquiera. A los demás les sienta mal.")),
        c("frases_bien", tr("Si le gusta"), "textos", _TEXTOS, req=True),
        c("frases_mal", tr("Si no le gusta"), "textos", _TEXTOS),
        c("adultos", tr("Solo con el contenido para adultos"), "si_no")]},
    "ajuste_armas_casa": {"titulo": tr("Entrar armado en casa: números y frases"),
                          "resumen": lambda d: tr("El aviso dura {a} días").format(a=d.get("aviso_dias", 30)),
                          "campos": _campos(armas_en_casa.AJ, _NUM_ARMAS, _FRASES_ARMAS)},
    "reaccion_arma_hijo": {"titulo": tr("Lo que hace un hijo si entras armado"), "resumen": lambda d: str((d.get("frases") or ["?"])[0])[:80], "campos": [
        c("id", tr("Identificador"), req=True),
        c("etapas", tr("A qué edades"), "textos", tr("Una por línea: nino, adolescente. Vacío, a cualquiera.")),
        c("arma", tr("Con qué arma"), "opcion", "", ops=[("fuego", tr("De fuego o explosiva")), ("blanca", tr("Un bate, una navaja y demás"))]),
        c("rasgo", tr("Según su carácter"), "opcion", tr("Vacío, da igual. Las que miran el carácter pasan delante de las demás."), ops=_RASGOS),
        c("desde", tr("Ese rasgo, desde"), "entero", tr("De 0 a 100."), minimo=0, maximo=100),
        c("hasta", tr("Ese rasgo, hasta"), "entero", tr("De 0 a 100."), minimo=0, maximo=100),
        c("frases", tr("Lo que hace"), "textos", _TEXTOS, req=True),
        c("susto", tr("Se asusta"), "si_no", tr("Además, te quiere un poco menos.")),
        c("efecto", tr("Lo que le deja"), "objeto", tr("Lo que cambia en cómo crece."), sub="rasgos_hijo")]},
}
SECCIONES = [("ajuste_pareja_dia", tr("El día con tu pareja: números y frases"), "ajuste_pareja_dia"),
             ("mensajes_pareja_dia", tr("El día con tu pareja: mensajes al acabar el día"), "mensaje_pareja_dia"),
             ("temas_charla_pareja", tr("Hablar de lo vuestro: temas"), "tema_charla_pareja"),
             ("charlas_pareja", tr("Hablar de lo vuestro: lo que te cuenta"), "charla_pareja"),
             ("respuestas_charla_pareja", tr("Hablar de lo vuestro: lo que contestas"), "respuesta_charla_pareja"),
             ("ajuste_armas_casa", tr("Entrar armado en casa: números y frases"), "ajuste_armas_casa"),
             ("reacciones_arma_hijos", tr("Entrar armado en casa: tus hijos"), "reaccion_arma_hijo")]


def aplicar(esquemas, secciones):
    esquemas.update(ESQUEMAS)
    pos = next((k for k, x in enumerate(secciones) if x[0] == "ceremonias"), len(secciones) - 1) + 1
    secciones[pos:pos] = SECCIONES
