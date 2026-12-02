"""Esquema del editor para la vida en las iglesias (versión 1.8.1; data/datos/iglesias.json, juego/iglesias.py): los números
y las frases, las iglesias con su sacerdote, sus misas, su patrón y su coro, los sermones, lo que se puede confesar, las
penitencias y la congregación que sirve de tapadera."""
from juego.i18n import tr
from juego import iglesias


def c(k, e, t="texto", ayuda="", **kw):
    d = {"k": k, "e": e, "t": t, "ayuda": ayuda}
    d.update(kw)
    return d


_G_MISA = tr("La misa")
_G_DINERO = tr("Velas, rezos y donativos")
_G_CONF = tr("Confesión y penitencia")
_G_CEP = tr("El cepillo")
_G_EVENTOS = tr("Bautizos, funerales, fiestas y coro")
_G_BODA = tr("La boda")

# clave: (etiqueta, grupo, ayuda, mínimo, máximo)
_NUMEROS = {
    "misa_antes": (tr("Minutos antes de la misa en que ya se puede entrar a oírla"), _G_MISA, "", 0, 120),
    "misa_tarde": (tr("Minutos después de empezar en que aún se llega"), _G_MISA, "", 0, 120),
    "misa_horas": (tr("Horas que dura la misa"), _G_MISA, tr("Lo que pasa el reloj del juego al acabar. Si sales antes, una parte."), 0.1, 6),
    "esperar_max": (tr("Horas que se puede esperar sentado a la misa siguiente"), _G_MISA, "", 0.25, 24),
    "abre": (tr("Hora a la que abre una iglesia que no dice la suya"), _G_MISA, "", 0, 23),
    "cierra": (tr("Hora a la que cierra"), _G_MISA, "", 1, 24),
    "seg_corto": (tr("Segundos reales de un momento corto de la ceremonia"), _G_MISA, tr("Lo que se espera antes de pasar al siguiente. Con Intro se pasa antes."), 0.5, 60),
    "seg_medio": (tr("Segundos de un momento normal"), _G_MISA, "", 0.5, 60),
    "seg_largo": (tr("Segundos de un momento largo"), _G_MISA, "", 0.5, 120),
    "misa_animo": (tr("Ánimo que da oír misa entera, una vez al día"), _G_MISA, "", 0, 100),
    "comunion_animo": (tr("Ánimo que da comulgar, una vez al día"), _G_MISA, "", 0, 100),
    "bendicion_animo": (tr("Ánimo que da acercarse a recibir la bendición"), _G_MISA, "", 0, 100),
    "paz_animo": (tr("Ánimo que da dar la paz"), _G_MISA, "", 0, 100),
    "donativo_prestigio_euros": (tr("Euros de donativo por cada paso de prestigio"), _G_DINERO, "", 1, 100000),
    "donativo_prestigio": (tr("Prestigio de cada paso"), _G_DINERO, "", 0, 100),
    "donativo_prestigio_max": (tr("Prestigio que dan los donativos, como mucho, al día"), _G_DINERO, "", 0, 100),
    "vela_precio": (tr("Precio de una vela"), _G_DINERO, tr("Con cero, gratis."), 0, 1000),
    "vela_animo": (tr("Ánimo que da encender una vela, una vez al día"), _G_DINERO, "", 0, 100),
    "rezar_minutos": (tr("Minutos que se pasan rezando en silencio"), _G_DINERO, "", 1, 600),
    "rezar_animo": (tr("Ánimo que da rezar, una vez al día"), _G_DINERO, "", 0, 100),
    "confesion_animo": (tr("Ánimo que da confesarse de algo, una vez al día"), _G_CONF, "", 0, 100),
    "confesion_antes": (tr("Minutos antes de la misa en que el sacerdote ya no confiesa"), _G_CONF, tr("Con la opción de serie. También mientras se puede entrar a la misa ya empezada."), 0, 240),
    "pequenas_animo": (tr("Ánimo que da confesar solo las pequeñas cosas"), _G_CONF, "", 0, 100),
    "penitencia_dias": (tr("Días que dura una penitencia sin cumplir"), _G_CONF, tr("Luego se pasa sola, sin castigo."), 1, 365),
    "penitencia_prestigio": (tr("Prestigio que da cumplir la penitencia"), _G_CONF, "", 0, 100),
    "penitencia_animo": (tr("Ánimo que da cumplir la penitencia"), _G_CONF, "", 0, 100),
    "cepillo_inicial": (tr("Euros que hay en el cepillo de una iglesia al empezar"), _G_CEP, "", 0, 100000),
    "cepillo_dia": (tr("Euros que entran cada día en el cepillo"), _G_CEP, "", 0, 100000),
    "cepillo_max": (tr("Euros que caben, como mucho, en el cepillo"), _G_CEP, "", 1, 1000000),
    "cepillo_puntos": (tr("Puntos de búsqueda si te ven forzarlo"), _G_CEP, "", 0.1, 100),
    "cepillo_prestigio": (tr("Prestigio que pierdes si te ven"), _G_CEP, "", 0, 100),
    "cepillo_visto_pct": (tr("Probabilidad de que te vean, por ciento"), _G_CEP, "", 0, 100),
    "cepillo_visto_misa_pct": (tr("Y durante la misa"), _G_CEP, "", 0, 100),
    "cepillo_fama": (tr("Fama en la calle desde la que aparece la opción de forzarlo"), _G_CEP, tr("Para que solo lo encuentre quien va por el lado oscuro."), 0, 100),
    "bautizo_pct": (tr("Probabilidad de un bautizo cada día en cada iglesia, por ciento"), _G_EVENTOS, "", 0, 100),
    "funeral_pct": (tr("Probabilidad de un funeral cada día, por ciento"), _G_EVENTOS, "", 0, 100),
    "bautizo_hora": (tr("Hora de los bautizos"), _G_EVENTOS, "", 0, 23),
    "funeral_hora": (tr("Hora de los funerales"), _G_EVENTOS, "", 0, 23),
    "evento_horas": (tr("Horas en que aún se llega a un bautizo o un funeral"), _G_EVENTOS, "", 0.25, 12),
    "bautizo_animo": (tr("Ánimo que da felicitar a la familia de un bautizo"), _G_EVENTOS, "", 0, 100),
    "funeral_prestigio": (tr("Prestigio que da dar el pésame en un funeral"), _G_EVENTOS, "", 0, 100),
    "ceremonia_horas": (tr("Horas que dura un bautizo o un funeral"), _G_EVENTOS, "", 0.1, 12),
    "procesion_minutos": (tr("Minutos que dura la procesión"), _G_EVENTOS, "", 5, 600),
    "procesion_oir": (tr("Metros a los que se oye la banda de la procesión"), _G_EVENTOS, "", 10, 2000),
    "procesion_animo": (tr("Ánimo que da acompañar la procesión"), _G_EVENTOS, "", 0, 100),
    "procesion_prestigio": (tr("Prestigio que da acompañar la procesión"), _G_EVENTOS, "", 0, 100),
    "campanas_oir": (tr("Metros a los que se oyen las campanas que llaman a misa"), _G_EVENTOS, "", 10, 2000),
    "coro_animo": (tr("Ánimo que da un ensayo del coro"), _G_EVENTOS, "", 0, 100),
    "coro_prestigio": (tr("Prestigio que da un ensayo del coro"), _G_EVENTOS, "", 0, 100),
    "coro_horas": (tr("Horas que dura un ensayo del coro"), _G_EVENTOS, "", 0.25, 12),
    "boda_precio": (tr("Precio de la boda en una iglesia que no dice el suyo"), _G_BODA, "", 0, 1000000),
    "boda_horas": (tr("Horas que dura la boda con la celebración"), _G_BODA, "", 0.5, 24),
    "boda_dias_max": (tr("Días entre los que se puede elegir la fecha"), _G_BODA, "", 1, 60),
    "boda_hora": (tr("Hora de las bodas"), _G_BODA, "", 0, 23),
    "boda_tarde": (tr("Horas de margen para llegar a tu boda"), _G_BODA, "", 0.25, 12),
    "boda_prestigio": (tr("Prestigio que da la boda por la iglesia, además del de la boda sencilla"), _G_BODA, "", 0, 100),
    "boda_falta_afinidad": (tr("Relación que se pierde si faltáis a vuestra boda"), _G_BODA, "", 0, 100),
}
_FRASES = {
    "frases_entrar": (tr("Al entrar en la iglesia"), "{iglesia}"), "frases_cerrada": (tr("La iglesia está cerrada"), "{iglesia} y {abre}"),
    "horas_misa": (tr("El horario de misas"), "{laborables} y {domingos}"),
    "frases_misa_campanas": (tr("Misa: las campanas"), ""), "frases_misa_entrada": (tr("Misa: la entrada del sacerdote"), "{cura}"),
    "frases_misa_canto": (tr("Misa: el canto de entrada"), ""), "colecta_cantidades": (tr("Cantidades que se ofrecen en la colecta y en el cepillo, en euros"), ""),
    "frases_misa_saludo": (tr("Misa: el saludo del sacerdote"), "{cura}"), "frases_misa_respuesta": (tr("Misa: la respuesta de la asamblea"), ""),
    "frases_misa_perdon": (tr("Misa: el acto penitencial"), ""), "frases_misa_lectura": (tr("Misa: la primera lectura"), ""),
    "frases_misa_fin_lectura": (tr("Misa: el final de la lectura"), ""), "frases_misa_salmo": (tr("Misa: el salmo"), ""),
    "frases_misa_evangelio": (tr("Misa: el evangelio"), "{cura}"), "frases_misa_homilia": (tr("Misa: empieza la homilía"), "{cura}"),
    "frases_misa_credo": (tr("Misa: el credo"), ""), "frases_misa_colecta": (tr("Misa: la colecta"), ""),
    "frases_misa_colecta_das": (tr("Misa: das en la colecta"), "{euros}"), "frases_misa_colecta_nada": (tr("Misa: no das nada"), ""),
    "frases_misa_consagracion": (tr("Misa: la consagración"), "{cura}"), "frases_misa_padrenuestro": (tr("Misa: el padrenuestro"), ""),
    "frases_misa_paz": (tr("Misa: la paz"), ""), "frases_misa_paz_das": (tr("Misa: das la paz"), ""),
    "frases_misa_comunion_aviso": (tr("Misa: el aviso antes de la comunión"), "{cura}"), "frases_misa_comunion": (tr("Misa: comulgas"), "{cura}"),
    "frases_misa_bendicion_sola": (tr("Misa: recibes solo la bendición"), "{cura}"), "frases_misa_comunion_no": (tr("Misa: te quedas en el banco"), ""),
    "frases_misa_bendicion": (tr("Misa: la bendición final"), "{cura}"), "frases_misa_salida": (tr("Misa: la salida"), ""),
    "frases_misa_sales_antes": (tr("Misa: sales antes"), ""), "frases_misa_fiesta": (tr("Misa mayor de las fiestas"), "{patron}"),
    "frases_misa_coro": (tr("Misa: cantas con el coro"), ""),
    "frases_confesion_inicio": (tr("Confesión: el saludo"), "{cura}"), "frases_confesion_misa": (tr("Confesión: ahora no, que va a empezar la misa"), "{cura}"), "frases_confesion_respuesta": (tr("Confesión: tu respuesta"), ""),
    "frases_confesion_pregunta": (tr("Confesión: la pregunta del sacerdote"), ""), "frases_confesion_nada": (tr("Confesión: no hay nada que contar"), ""),
    "frases_confesion_pequenas": (tr("Confesión: las pequeñas cosas"), ""), "frases_confesion_mientes": (tr("Confesión: mientes"), ""),
    "frases_confesion_calla": (tr("Confesión: te callas algo"), ""), "frases_confesion_absolucion": (tr("Confesión: la absolución"), "{cura}"),
    "frases_confesion_secreto": (tr("Confesión: el secreto"), ""), "frases_penitencia_cumplida": (tr("Penitencia cumplida"), "{cura}"),
    "frases_vela": (tr("Enciendes una vela"), "{patron}"), "frases_rezar": (tr("Rezas en silencio"), ""), "frases_donativo": (tr("Dejas un donativo"), "{euros}"),
    "frases_cepillo_robas": (tr("Fuerzas el cepillo"), "{euros}"), "frases_cepillo_visto": (tr("Te ven forzar el cepillo"), ""),
    "frases_cepillo_vacio": (tr("El cepillo está vacío"), ""),
    "frases_bautizo_anuncio": (tr("Anuncio de un bautizo"), "{hora}, {nombre} y {apellido}"), "frases_bautizo": (tr("El bautizo, momento a momento"), "{cura}, {nombre} y {apellido}"),
    "frases_funeral_anuncio": (tr("Anuncio de un funeral"), "{hora}, {nombre} y {apellido}"), "frases_funeral": (tr("El funeral, momento a momento"), "{cura}, {nombre} y {apellido}"),
    "frases_fiesta_anuncio": (tr("Anuncio de las fiestas"), "{patron}, {lugar}, {misa} y {procesion}"),
    "frases_procesion_empieza": (tr("Empieza la procesión"), "{patron} y {iglesia}"), "frases_procesion": (tr("La procesión, momento a momento"), "{patron}"),
    "frases_procesion_fin": (tr("Acaba la procesión"), "{iglesia}"), "frases_procesion_calle": (tr("La procesión se oye por la calle"), "{patron}"),
    "frases_coro_apuntarte": (tr("Te apuntas al coro"), "{dia} y {hora}"), "frases_coro_ensayo": (tr("El ensayo del coro, momento a momento"), "{patron}"),
    "frases_boda_fecha": (tr("Boda: se fija la fecha"), "{cura}, {dia}, {hora} y {iglesia}"), "frases_boda_campanas": (tr("Boda: las campanas"), ""),
    "frases_boda_entrada": (tr("Boda: la entrada"), "{pareja}"), "frases_boda_lectura": (tr("Boda: la lectura"), "{pareja}"),
    "frases_boda_homilia": (tr("Boda: la homilía"), "{cura}"), "frases_boda_votos": (tr("Boda: te toca decir los votos"), "{cura}"),
    "votos": (tr("Boda: los votos que puedes elegir"), ""), "frases_boda_votos_pareja": (tr("Boda: los votos de tu pareja"), "{pareja}"),
    "frases_boda_anillos": (tr("Boda: los anillos"), "{pareja}"), "frases_boda_declara": (tr("Boda: el sacerdote os declara casados"), "{cura}"),
    "frases_boda_beso": (tr("Boda: el beso"), "{pareja}"), "frases_boda_abrazo": (tr("Boda: el abrazo"), "{pareja}"),
    "frases_boda_arroz": (tr("Boda: el arroz a la salida"), ""), "frases_boda_hecha": (tr("Boda: ya estáis casados"), "{iglesia} y {pareja}"),
    "frases_boda_falta": (tr("Boda: faltasteis"), "{iglesia}, {pareja} y {cura}"),
    "charla_saludo": (tr("El sacerdote saluda, si su iglesia no dice lo suyo"), "{cura}"), "charla_fe": (tr("El sacerdote habla de la fe"), "{cura}"),
    "charla_consejo": (tr("El sacerdote da un consejo"), "{cura}"), "charla_vida": (tr("El sacerdote habla de su vida"), "{cura}"),
    "charla_boda": (tr("El sacerdote, cuando le decís que os queréis casar"), "{cura}"),
}
_ENTEROS = ("misa_antes", "misa_tarde", "abre", "cierra", "vela_precio", "rezar_minutos", "penitencia_dias", "cepillo_inicial", "cepillo_dia", "cepillo_max",
            "bautizo_hora", "funeral_hora", "procesion_minutos", "boda_precio", "boda_dias_max", "boda_hora", "donativo_prestigio_euros")


def _campos_ajuste():
    campos = [c("id", tr("Identificador"), req=True, defecto="general", ayuda=tr("Déjalo en general: solo se usa el primero."))]
    for k, serie in iglesias.AJ._n.items():
        e, grupo, ayuda, minimo, maximo = _NUMEROS[k]
        campos.append(c(k, e, "entero" if k in _ENTEROS else "decimal", ayuda, minimo=minimo, maximo=maximo, grupo=grupo,
                        defecto=int(serie) if float(serie).is_integer() else serie))
    for k in iglesias.AJ._l:
        e, huecos = _FRASES[k]
        campos.append(c(k, e, "textos", (tr("Una por línea; se dice una al azar. ") + (tr("Huecos: ") + huecos + "." if huecos else "")).strip(), grupo=tr("Frases")))
    return campos


DIAS = [(d, tr(d)) for d in iglesias.DIAS]
TIPOS_PENITENCIA = [("rezar", tr("Rezar en silencio en una iglesia")), ("limosna", tr("Una limosna en el cepillo o en la colecta")),
                    ("devolver", tr("Devolver: dejar dinero para los pobres")), ("voluntariado", tr("Un voluntariado en una asociación"))]
GRAVEDAD = tr("De 1, leve, a 3, muy grave.")
_HORAS = tr("Una hora por línea, como 19:00 o 9:30.")
_G_CURA = tr("El sacerdote")
_G_HORARIO = tr("Horario")
_G_FIESTA = tr("Fiestas, coro y bodas")
_G_CHARLA = tr("Lo que cuenta")

ESQUEMAS = {
    "ajuste_iglesia": {"titulo": tr("La vida en las iglesias: números y frases"),
                       "resumen": lambda d: tr('misa de {get} horas, boda de {get2} euros').format(get=d.get("misa_horas", 0.75), get2=d.get("boda_precio", 600)),
                       "campos": _campos_ajuste()},
    "iglesia": {"titulo": tr("Iglesia"), "resumen": lambda d: tr('{get}: {get2}').format(get=d.get("lugar", "?"), get2=d.get("cura", "?")), "campos": [
        c("id", tr("Identificador"), req=True),
        c("lugar", tr("Lugar del mapa"), "ref", tr("El lugar que ya está en el mapa: un monumento con campana. Al entrar, abre la iglesia."), ref="lugar", req=True),
        c("cura", tr("Nombre del sacerdote"), req=True, grupo=_G_CURA, ayuda=tr("Como se le nombra dentro de una frase, con su artículo: el padre Anselmo, o la pastora Marta.")),
        c("cura_genero", tr("Género"), "opcion", ops=[("h", tr("Hombre")), ("m", tr("Mujer"))], grupo=_G_CURA),
        c("cura_caracter", tr("Carácter"), grupo=_G_CURA, ayuda=tr("Una palabra: afable, sereno, culto. Para quien edita; lo que dice va en sus frases.")),
        c("cura_desc", tr("Cómo es"), "largo", tr("Se oye con F1 al hablar con él."), grupo=_G_CURA),
        c("abre", tr("Hora a la que abre"), "entero", minimo=0, maximo=23, defecto=8, grupo=_G_HORARIO),
        c("cierra", tr("Hora a la que cierra"), "entero", minimo=1, maximo=24, defecto=21, grupo=_G_HORARIO),
        c("misas", tr("Misas de lunes a viernes"), "textos", _HORAS, grupo=_G_HORARIO),
        c("misas_sabado", tr("Misas del sábado"), "textos", _HORAS + " " + tr("Sin ninguna, las de entre semana."), grupo=_G_HORARIO),
        c("misas_domingo", tr("Misas del domingo"), "textos", _HORAS + " " + tr("Sin ninguna, las de entre semana."), grupo=_G_HORARIO),
        c("solo_domingos", tr("Solo abre los domingos y en sus fiestas"), "si_no", tr("Como una ermita."), grupo=_G_HORARIO),
        c("patron", tr("Patrón, con su artículo si lo lleva"), grupo=_G_FIESTA, ayuda=tr("San Telmo, la Virgen de la Cumbre. Sin valor, no hay fiestas.")),
        c("fiesta_cada", tr("Cada cuántos días son las fiestas"), "entero", minimo=0, maximo=400, defecto=28, grupo=_G_FIESTA),
        c("fiesta_dia", tr("Día de las fiestas dentro de ese ciclo"), "entero", tr("El primer día de la partida es el 1, un lunes."), minimo=0, maximo=400, grupo=_G_FIESTA),
        c("fiesta_misa", tr("Hora de la misa mayor"), ayuda=tr("Como 12:00."), grupo=_G_FIESTA),
        c("procesion", tr("Hora de la procesión"), ayuda=tr("Como 19:00. Suena por las calles alrededor de la iglesia."), grupo=_G_FIESTA),
        c("coro_dia", tr("Día de ensayo del coro"), "opcion", tr("Sin valor, no tiene coro."), ops=DIAS, grupo=_G_FIESTA),
        c("coro_hora", tr("Hora del ensayo"), ayuda=tr("Como 20:00."), grupo=_G_FIESTA),
        c("boda_precio", tr("Precio de la boda aquí"), "entero", minimo=0, maximo=1000000, grupo=_G_FIESTA),
        c("sin_bodas", tr("Aquí no se celebran bodas"), "si_no", grupo=_G_FIESTA),
        c("charla_saludo", tr("Cómo saluda"), "textos", tr("Una por línea. Huecos: {cura}. Sin ninguna, las de serie."), grupo=_G_CHARLA),
        c("charla_iglesia", tr("Lo que cuenta de su iglesia"), "textos", tr("Una por línea. Sin ninguna, la descripción del lugar."), grupo=_G_CHARLA),
        c("charla_fe", tr("Lo que dice de la fe"), "textos", grupo=_G_CHARLA),
        c("charla_consejo", tr("Sus consejos"), "textos", grupo=_G_CHARLA),
        c("charla_vida", tr("Lo que cuenta de su vida"), "textos", grupo=_G_CHARLA),
        c("charla_boda", tr("Lo que dice cuando le contáis que os casáis"), "textos", grupo=_G_CHARLA)]},
    "sermon": {"titulo": tr("Sermón"), "resumen": lambda d: str(d.get("titulo", "?")), "campos": [
        c("id", tr("Identificador"), req=True), c("titulo", tr("De qué trata"), req=True),
        c("evangelio", tr("El evangelio que se lee antes"), ayuda=tr("Lo que se lee en la misa justo antes de este sermón, para que la homilía case con él. Huecos: {cura}, {iglesia} y {patron}. Vacío, uno de los de serie al azar.")),
        c("partes", tr("Lo que dice, por partes"), "textos", tr("Una parte por línea: se dicen en orden, con un rato entre una y otra. Huecos: {cura}, {iglesia} y {patron}."), req=True),
        c("iglesias", tr("Solo en estas iglesias"), "refs", tr("Sin marcar ninguna, en todas."), ref="iglesia")]},
    "pecado": {"titulo": tr("Lo que se puede confesar"), "resumen": lambda d: tr('{get}: {get2}').format(get=d.get("id", "?"), get2=d.get("stat", "?")), "campos": [
        c("id", tr("Identificador"), req=True),
        c("stat", tr("Estadística de la partida de la que sale"), req=True, ayuda=tr("Como enemigos, vehiculos_robados o atracos: lo que ha subido desde tu última confesión.")),
        c("minimo", tr("Cuánto tiene que haber subido para contarse"), "entero", minimo=1, maximo=1000000, defecto=1),
        c("gravedad", tr("Gravedad"), "entero", GRAVEDAD + " " + tr("Con algo de 2 o más sin confesar no se comulga, y decide la penitencia."), minimo=1, maximo=3, defecto=1, req=True),
        c("confiesas", tr("Lo que dices al confesarlo"), req=True, ayuda=tr("Huecos: {n}, cuánto.")),
        c("respuestas", tr("Lo que responde el sacerdote"), "textos", tr("Una por línea; se dice una al azar.")),
        c("devolver", tr("Hay algo que devolver"), "si_no", tr("La penitencia será devolver: dejar dinero para los pobres."))]},
    "penitencia": {"titulo": tr("Penitencia"), "resumen": lambda d: tr('{get}, gravedad {get2}').format(get=d.get("tipo", "?"), get2=d.get("gravedad", 1)), "campos": [
        c("id", tr("Identificador"), req=True),
        c("tipo", tr("Qué hay que hacer"), "opcion", ops=TIPOS_PENITENCIA, req=True, defecto="rezar"),
        c("gravedad", tr("Para qué gravedad"), "entero", GRAVEDAD, minimo=1, maximo=3, defecto=1, req=True),
        c("euros", tr("Euros, para una limosna o para devolver"), "entero", minimo=0, maximo=1000000),
        c("texto", tr("Cómo la dice el sacerdote"), req=True, ayuda=tr("Va detrás de «Como penitencia:». Huecos: {euros}."))]},
    "congregacion": {"titulo": tr("Congregación que sirve de tapadera"), "resumen": lambda d: str(d.get("nombre", "?")), "campos": [
        c("id", tr("Identificador"), req=True),
        c("lugar", tr("Lugar del mapa"), "ref", tr("Un lugar que ya está en el mapa. Solo abre su puerta a quien lleva dinero negro."), ref="lugar", req=True),
        c("nombre", tr("Nombre"), req=True, ayuda=tr("Inventado: no debe parecerse a ninguna confesión ni iglesia de verdad.")),
        c("fundador", tr("Quién la lleva"), ayuda=tr("Con su artículo: el hermano Teodoro.")),
        c("desc", tr("Cómo es"), "largo"),
        c("blanqueo_max", tr("Euros que admite al día"), "entero", minimo=1, maximo=10000000, defecto=4000),
        c("blanqueo_comision", tr("Comisión, por ciento"), "decimal", minimo=0, maximo=100, defecto=14),
        c("blanqueo_riesgo", tr("Probabilidad de que Hacienda haga preguntas, por ciento"), "decimal", minimo=0, maximo=100, defecto=5),
        c("inspeccion_pct", tr("Probabilidad de una inspección de la congregación, por ciento"), "decimal", minimo=0, maximo=100, defecto=6),
        c("multa", tr("Multa si hay inspección"), "entero", minimo=0, maximo=10000000, defecto=3000),
        c("cierre_dias", tr("Días que queda precintada"), "entero", minimo=0, maximo=365, defecto=5),
        c("prestigio_pillado", tr("Prestigio que pierdes si te pillan"), "decimal", minimo=0, maximo=100, defecto=5),
        c("frases_puerta", tr("Lo que se ve si no llevas dinero negro"), "textos", tr("Huecos: {nombre}.")),
        c("frases_presenta", tr("Cómo se presenta quien la lleva"), "textos", tr("Huecos: {nombre} y {fundador}.")),
        c("frases_donativo", tr("Al hacer un donativo"), "textos", tr("Huecos: {nombre} y {fundador}.")),
        c("frases_inspeccion", tr("Si hay inspección"), "textos", tr("Huecos: {nombre}, {multa} y {dias}.")),
        c("frases_cerrada", tr("Mientras está precintada"), "textos", tr("Huecos: {dias}."))]},
}
SECCIONES = [("vida_iglesia", tr("La vida en las iglesias: números y frases"), "ajuste_iglesia"), ("iglesias", tr("Iglesias y sus sacerdotes"), "iglesia"),
             ("sermones", tr("Sermones de la misa"), "sermon"), ("pecados", tr("Lo que se puede confesar"), "pecado"),
             ("penitencias", tr("Penitencias"), "penitencia"), ("congregaciones", tr("Congregaciones que sirven de tapadera"), "congregacion")]


def aplicar(esquemas, secciones):
    esquemas.update(ESQUEMAS)
    pos = next((k for k, x in enumerate(secciones) if x[0] == "basuras"), len(secciones) - 1) + 1
    secciones[pos:pos] = SECCIONES
