"""Esquema del editor para más de la familia (data/datos/familia_mas.json): la niñera fija y quien busca trabajo (juego/ninera_fija.py),
los nietos, el tiempo que te los dejan y los ratos con ellos (juego/nietos.py), los abuelos que cuidan (juego/abuelos_cuidan.py),
con qué te quedas al heredar (juego/herencia_eleccion.py) y los textos de la historia con el padre vivo (juego/padre_vivo.py)."""
from editor.esquema_vida_comun import _HUECOS, _ID, _PCT, _UNA, _campos, _nombre, c
from juego import abuelos_cuidan, herencia_eleccion, nietos, ninera_fija
from juego.i18n import tr

_CARINO = tr("De 0 a 100, como el cariño de un hijo.")
_TRATO = tr("De 0 a 100.")
_PUNTOS = tr("Puntos, sobre 100.")
_EUROS = tr("En euros.")
_DIAS = tr("Días del juego.")

_G_SUELDO = tr("El sueldo y el horario")
_G_TRATO = tr("El trato")
_G_IMPAGO = tr("Si no le pagas")
_G_SUBIDA = tr("Las subidas de sueldo")
_G_NACER = tr("Nacer")
_G_CONOCER = tr("Conocerle")
_G_PEDIR = tr("Cuando te piden cuidarlos")
_G_CUIDAR = tr("Mientras los cuidas")
_G_TU = tr("Lo que haces tú")
_G_CUMPLE = tr("El cumpleaños")
_G_ABUELOS = tr("Que digan que sí")
_G_EFECTO = tr("Lo que cambia")
_G_OFERTA = tr("Cuando se ofrecen")
_G_BANDA = tr("Dejar la banda")
_G_ENEMIGOS = tr("Dejar las enemistades")

# clave: (etiqueta, grupo, ayuda, mínimo, máximo)
_NUM_NINERA = {
    "pago_dias": (tr("Cada cuántos días cobra"), _G_SUELDO, _DIAS, 1, 60),
    "buscan": (tr("Cuántas personas buscan trabajo cada semana"), _G_SUELDO, tr("De las de la lista; cambian cada semana."), 1, 30),
    "media_hasta": (tr("Hora a la que acaba la media jornada"), _G_SUELDO, "", 9, 23), "completa_hasta": (tr("Hora a la que acaba la jornada completa"), _G_SUELDO, "", 9, 23),
    "media_pct": (tr("Lo que cobra con media jornada, por ciento de la completa"), _G_SUELDO, "", 1, 200),
    "finde_pct": (tr("Lo que cobra al día si viene también el fin de semana, por ciento de la completa"), _G_SUELDO, "", 1, 300),
    "trato_inicial": (tr("Trato con el que empieza"), _G_TRATO, _TRATO, 1, 100), "trato_pago": (tr("Trato que sube al pagarle a tiempo"), _G_TRATO, _PUNTOS, 0, 100),
    "trato_debe": (tr("Trato que baja cada día que no viene por no cobrar"), _G_IMPAGO, _PUNTOS, 0, 100), "trato_detalle": (tr("Trato que sube con un detalle"), _G_TRATO, _PUNTOS, 0, 100),
    "detalle_precio": (tr("Lo que cuesta un detalle"), _G_TRATO, _EUROS, 0, 100000), "detalle_dias": (tr("Días entre un detalle y otro"), _G_TRATO, _DIAS, 1, 60),
    "falla_menos": (tr("Cuánto menos falta con el mejor trato, por ciento"), _G_TRATO, _PCT, 0, 100),
    "pareja_reproche": (tr("Lo que se enfada tu pareja cada día sin niñera"), _G_IMPAGO, tr("Puntos de relación. Con cero, no dice nada."), 0, 100),
    "echa_carino": (tr("Cariño que pierden tus hijos si se va"), _G_IMPAGO, _PUNTOS, 0, 100), "echa_dias": (tr("Días en casa desde los que la echan de menos"), _G_IMPAGO, _DIAS, 1, 365),
    "reclama_dias": (tr("Días que tarda en reclamar lo que le debes"), _G_IMPAGO, _DIAS, 1, 365), "recargo_pct": (tr("Recargo al reclamar, por ciento"), _G_IMPAGO, "", 0, 500),
    "reclama_prestigio": (tr("Prestigio que pierdes cuando lo reclama"), _G_IMPAGO, _PUNTOS, 0, 100),
    "subida_dias": (tr("Días entre una petición de subida y otra"), _G_SUBIDA, _DIAS, 1, 365), "subida_pct": (tr("Lo que pide, por ciento del sueldo"), _G_SUBIDA, "", 1, 200),
    "subida_probabilidad": (tr("Probabilidad de que la pida cada día, pasados esos días"), _G_SUBIDA, _PCT, 0, 100),
    "subida_trato": (tr("Trato que sube o baja según lo que contestes"), _G_SUBIDA, _PUNTOS, 0, 100),
    "se_va_trato": (tr("Trato por debajo del que se marcha"), _G_TRATO, _TRATO, 0, 100),
}
_FR_NINERA = {
    "frases_contratas": (tr("Al contratarla"), "{quien}, {horario}, {euros}, {dias}"), "frases_llega": (tr("Cuando llega y estás en casa"), "{quien}"),
    "frases_falla": (tr("Un día que no puede venir"), "{quien}"), "frases_pagas": (tr("Al pagarle"), "{quien}, {euros}"), "frases_no_llega": (tr("El día de pago, si no te llega"), "{quien}, {euros}"),
    "frases_a_mano": (tr("El día de pago, si pagas a mano"), "{quien}, {euros}"), "frases_no_viene": (tr("No viene porque no ha cobrado"), "{quien}, {euros}"),
    "frases_pareja": (tr("Tu pareja te lo echa en cara"), "{pareja}, {quien}"), "frases_ultimo_aviso": (tr("El último aviso"), "{quien}, {euros}"),
    "frases_se_despide": (tr("Se despide sin cobrar"), "{quien}, {euros}"), "frases_reclama": (tr("Reclama lo que le debes"), "{quien}, {euros}"),
    "frases_saldada": (tr("Pagas lo que le debías a quien se fue"), "{quien}, {euros}"), "frases_vuelve": (tr("Pagas y vuelve"), "{quien}, {euros}"), "frases_detalle": (tr("Un detalle"), "{quien}"),
    "frases_despides": (tr("Al despedirla"), "{quien}, {euros}"), "frases_ya_mayores": (tr("Ya no hay niños pequeños"), "{quien}, {euros}"), "frases_subida": (tr("Pide una subida"), "{quien}, {euros}"),
    "frases_subida_si": (tr("Le dices que sí a la subida"), "{quien}, {euros}"), "frases_subida_mitad": (tr("Lo dejáis en la mitad"), "{quien}, {euros}"),
    "frases_subida_no": (tr("Le dices que no a la subida"), "{quien}"), "frases_se_va_mal": (tr("Se va por el mal trato"), "{quien}"),
    "frases_mala_fama": (tr("Nadie quiere trabajar para ti"), "{quien}, {euros}"),
}
_NUM_NIETOS = {
    "nace_pct": (tr("Probabilidad al día de que un hijo con pareja espere un bebé"), _G_NACER, _PCT, 0, 100), "pocos": (tr("Por cuánto se multiplica con la opción en pocos"), _G_NACER, "", 0.01, 10),
    "muchos": (tr("Por cuánto se multiplica con la opción en muchos"), _G_NACER, "", 0.01, 10), "por_hijo": (tr("Nietos como mucho de cada hijo"), _G_NACER, "", 1, 20),
    "separacion_dias": (tr("Días entre un nieto y el siguiente"), _G_NACER, _DIAS, 1, 365), "espera_dias": (tr("Días desde que te lo cuentan hasta que nace"), _G_NACER, _DIAS, 1, 365),
    "carino_inicial": (tr("Cariño con el que empieza"), _G_NACER, _CARINO, 1, 100), "hijo_animo": (tr("Ánimo que te da la noticia"), _G_NACER, _PUNTOS, 0, 100),
    "conocer_minutos": (tr("Minutos que dura la visita"), _G_CONOCER, "", 0, 1440), "conocer_carino": (tr("Cariño que da conocerle"), _G_CONOCER, _PUNTOS, 1, 100),
    "conocer_dias": (tr("Días que esperan antes de que les siente mal"), _G_CONOCER, _DIAS, 1, 365), "conocer_olvido": (tr("Cariño que pierde tu hijo si no vas"), _G_CONOCER, _PUNTOS, 0, 100),
    "pide_pct": (tr("Probabilidad al día de que cada hijo te lo pida"), _G_PEDIR, _PCT, 0, 100), "menudo": (tr("Por cuánto se multiplica con la opción en a menudo"), _G_PEDIR, "", 0.01, 10),
    "pide_carino": (tr("Cariño mínimo de tu hijo para pedírtelo"), _G_PEDIR, _CARINO, 0, 100), "no_carino": (tr("Cariño que baja al decir que no"), _G_PEDIR, _PUNTOS, 0, 100),
    "no_seguido": (tr("Cariño de más que baja por cada no seguido"), _G_PEDIR, _PUNTOS, 0, 100), "sin_respuesta": (tr("Cariño que baja si no contestas"), _G_PEDIR, _PUNTOS, 0, 100),
    "se_cansa": (tr("Noes seguidos tras los que deja de pedirlo"), _G_PEDIR, "", 1, 50), "se_cansa_dias": (tr("Días que deja de pedirlo"), _G_PEDIR, _DIAS, 1, 365),
    "menos_carino": (tr("Cariño que baja al ofrecer menos tiempo"), _G_PEDIR, _PUNTOS, 0, 100), "menos_acepta_pct": (tr("Probabilidad de que acepte menos tiempo"), _G_PEDIR, _PCT, 1, 100),
    "bien_hijo": (tr("Cariño que sube tu hijo si los cuidas bien"), _G_CUIDAR, _PUNTOS, 0, 100), "mal_hijo": (tr("Cariño que baja tu hijo si no les haces caso"), _G_CUIDAR, _PUNTOS, 0, 100),
    "mal_nieto": (tr("Cariño que baja cada nieto si no les haces caso"), _G_CUIDAR, _PUNTOS, 0, 100), "mal_dias": (tr("Días que tarda en fiarse otra vez"), _G_CUIDAR, _DIAS, 1, 365),
    "policia_estrellas": (tr("Nivel de búsqueda con el que vienen a por ellos"), _G_CUIDAR, "", 1, 5), "policia_hijo": (tr("Cariño que baja si vienen por la policía"), _G_CUIDAR, _PUNTOS, 0, 100),
    "pedir_carino": (tr("Cariño mínimo de tu hijo para que te los deje"), _G_TU, _CARINO, 0, 100), "salir_carino": (tr("Cariño mínimo de tu hijo para salir con ellos"), _G_TU, _CARINO, 0, 100),
    "llamar_carino": (tr("Cariño que da una llamada"), _G_TU, _PUNTOS, 0, 100), "cumple_minutos": (tr("Minutos que dura la fiesta"), _G_CUMPLE, "", 0, 1440),
    "cumple_carino": (tr("Cariño que da ir a la fiesta"), _G_CUMPLE, _PUNTOS, 1, 100), "cumple_llamada": (tr("Cariño que da llamar o mandar un regalo"), _G_CUMPLE, _PUNTOS, 1, 100),
    "cumple_dias": (tr("Días entre una fiesta de cumpleaños y otra"), _G_CUMPLE, tr("Crecen deprisa: los cumpleaños que caen antes no se celebran. Con cero, todos."), 0, 365),
    "cumple_olvido": (tr("Cariño que baja si se te olvida"), _G_CUMPLE, _PUNTOS, 0, 100), "ayuda_pareja": (tr("Ratos al día que pone quien vive contigo"), _G_CUIDAR, "", 0, 10),
    "ayuda_ninera": (tr("Ratos al día que pone tu niñera fija"), _G_CUIDAR, "", 0, 10),
}
_REGALO = tr("Uno por línea: nombre|precio|cariño que da.")
_FR_NIETOS = {
    "motivos": tr("Por qué te piden que los cuides, en minúscula, tras «te pide que cuides de ellos:»"), "regalos_nacer": tr("Regalos al conocerle. ") + _REGALO,
    "regalos_cumple": tr("Regalos de cumpleaños. ") + _REGALO, "frases_espera": (tr("Te cuentan que esperan un bebé"), "{pareja}"), "frases_espera_otro": (tr("Viene otro"), "{pareja}"),
    "frases_nace": (tr("Ha nacido"), "{nieto}"), "frases_conocer": (tr("Te abren la puerta, con un bebé"), "{padre}"), "frases_conocer_mayor": (tr("Te abren la puerta, con un niño ya mayor"), "{padre}"),
    "frases_brazos": (tr("Le coges en brazos"), "{padre}"), "frases_conocer_fin": tr("Al irte"), "frases_conocer_olvido": (tr("Aún no has ido a conocerle"), "{padre}"),
    "frases_pide": (tr("Te piden que los cuides"), "{ninos}, {tiempo}, {motivo}"), "frases_acepta": (tr("Dices que sí"), "{ninos}, {cuando}"), "frases_menos": (tr("Acepta menos tiempo"), "{antes}, {tiempo}"),
    "frases_menos_no": tr("No le vale menos tiempo"), "frases_no": tr("Dices que no"), "frases_no_seguido": tr("Dices que no otra vez"), "frases_sin_respuesta": tr("No contestaste"),
    "frases_se_cansa": tr("Deja de pedírtelo"), "frases_bien": (tr("Vuelven a por ellos: bien"), "{ninos}"), "frases_regular": (tr("Vuelven a por ellos: regular"), "{ninos}"),
    "frases_mal": (tr("Vuelven a por ellos: mal"), "{ninos}"), "frases_policia": (tr("Vienen por la policía"), "{ninos}"), "frases_quedan": (tr("Falta una hora"), "{ninos}"),
    "frases_pedir_si": (tr("Los pides y te los dejan"), "{ninos}, {cuando}"), "frases_pedir_no": tr("Los pides y hoy no"), "frases_pedir_mal": tr("Los pides y no se fían"),
    "frases_ayuda": (tr("Alguien te ha ayudado"), "{quien}, {ninos}"), "frases_cumple": (tr("El día de su cumpleaños"), "{que}, {anios}"), "frases_cumple_ir": tr("Llegas a la fiesta con el regalo"),
    "frases_cumple_velas": tr("Las velas"), "frases_cumple_fin": (tr("Abre tu regalo"), "{regalo}"), "frases_cumple_regalo": (tr("Le mandas el regalo"), "{regalo}"),
    "frases_cumple_llamada": tr("Le felicitas por teléfono"), "frases_cumple_olvido": tr("Se te olvidó"), "frases_llamada_bebe": (tr("Una llamada con un bebé"), "{padre}"),
    "frases_llamada": tr("Una llamada con un niño"), "frases_llamada_mayor": tr("Una llamada con un adolescente o un adulto"), "frases_mayor": (tr("Cumple la mayoría de edad"), "{que}"),
    "frases_relevo_hijos": tr("Al seguir como su madre o su padre, con uno"), "frases_relevo_hijos_varios": (tr("Al seguir como su madre o su padre, con varios"), "{ninos}"),
    "frases_relevo_ex": (tr("Qué fue de su otra madre o su otro padre"), "{pareja}"), "frases_relevo_sobrinos": (tr("Los nietos que pasan a ser sobrinos o primos"), "{ninos}"),
}
_NUM_ABUELOS = {
    "carino_min": (tr("Cariño por debajo del que dicen que no"), _G_ABUELOS, _CARINO, 0, 100), "base_pct": (tr("Probabilidad de que digan que sí"), _G_ABUELOS, tr("Con cariño 50, para unas horas. Sube y baja con el cariño."), 1, 100),
    "seguido_dias": (tr("Días en que cuentan las veces que se lo pides"), _G_ABUELOS, _DIAS, 1, 60), "seguido_pct": (tr("Lo que baja por cada vez, por ciento"), _G_ABUELOS, _PCT, 0, 100),
    "largo_pct": (tr("Lo que baja por cada escalón de más tiempo, por ciento"), _G_ABUELOS, _PCT, 0, 100), "menos_pct": (tr("Probabilidad de que ofrezcan menos tiempo en vez de decir que no"), _G_ABUELOS, _PCT, 0, 100),
    "cansa_carino": (tr("Cariño que baja por cada vez seguida"), _G_EFECTO, _PUNTOS, 0, 100), "gusto_carino": (tr("Cariño que sube la primera vez de la semana"), _G_EFECTO, _PUNTOS, 0, 100),
    "hijo_carino": (tr("Cariño que traen tus hijos al volver"), _G_EFECTO, _PUNTOS, 0, 100), "hijo_cuidado": (tr("Cuidado que traen tus hijos al volver"), _G_EFECTO, _PUNTOS, 0, 100),
    "pareja_afinidad": (tr("Lo que mejora con tu pareja por el respiro"), _G_EFECTO, _PUNTOS, 0, 100), "oferta_pct": (tr("Probabilidad de que se ofrezcan un viernes o un sábado"), _G_OFERTA, _PCT, 0, 100),
    "oferta_no_carino": (tr("Cariño que baja si les dices que no"), _G_OFERTA, _PUNTOS, 0, 100), "oferta_si_carino": (tr("Cariño que sube si les dices que sí"), _G_OFERTA, _PUNTOS, 0, 100),
}
_FR_ABUELOS = {
    "frases_si": (tr("Dicen que sí"), "{quien}, {cuando}"), "frases_menos": (tr("Ofrecen menos tiempo"), "{quien}, {tiempo}, {cuando}"), "frases_no": (tr("Dicen que no"), "{quien}"),
    "frases_no_seguido": (tr("Dicen que no: se lo pides mucho"), "{quien}"), "frases_no_mal": (tr("Dicen que no: os lleváis mal"), "{quien}"), "frases_policia": (tr("Dicen que no: te busca la policía"), "{quien}"),
    "frases_vuelven": (tr("Los niños vuelven"), "{quien}, {ninos}"), "frases_pareja": (tr("Tu pareja y tú, a solas"), "{pareja}"), "frases_oferta": (tr("Se ofrecen"), "{quien}, {ninos}, {tiempo}"),
    "frases_oferta_si": (tr("Les dices que sí"), "{quien}, {cuando}"), "frases_oferta_no": (tr("Les dices que no"), "{quien}"),
}
_NUM_HERENCIA = {
    "banda_bien_pct": (tr("Probabilidad de despedirte bien de la banda"), _G_BANDA, _PCT, 0, 100), "banda_parte": (tr("Lo que te dan por cada uno de la banda, si os despedís bien"), _G_BANDA, _EUROS, 0, 1000000),
    "banda_horas": (tr("Horas que tardan en ir a por ti, si os despedís mal"), _G_BANDA, tr("Horas del juego."), 1, 720), "banda_gente": (tr("Cuántos van a por ti"), _G_BANDA, "", 1, 20),
    "sin_banda_prestigio": (tr("Prestigio que ganas al dejar la banda"), _G_BANDA, _PUNTOS, 0, 100),
    "guardan_pct": (tr("Probabilidad de que una banda no se lo crea si te quedas con la suya"), _G_ENEMIGOS, _PCT, 0, 100), "guardan_parte": (tr("Parte del odio que se queda entonces, por ciento"), _G_ENEMIGOS, _PCT, 0, 100),
}
_FR_HERENCIA = {
    "frases_banda_bien": (tr("Dejas la banda por las buenas"), "{segundo}, {euros}"), "frases_banda_mal": (tr("Dejas la banda y lo toman mal"), "{segundo}"), "frases_fama": tr("Dejas la fama"),
    "frases_enemigos": (tr("Dejas las enemistades"), "{d}"), "frases_enemigos_dudan": (tr("Dejas las enemistades y algunas bandas no se lo creen"), "{d}, {lista}"),
    "frases_contactos": (tr("Dejas los contactos"), "{d}"), "frases_nada": tr("Te quedas con todo"),
}

ESQUEMAS = {
    "ajuste_ninera_fija": {"titulo": tr("La niñera fija: números y frases"), "resumen": lambda d: tr("Cobra cada {a} días").format(a=d.get("pago_dias", 7)), "campos": _campos(ninera_fija.AJ, _NUM_NINERA, _FR_NINERA)},
    "ninera_persona": {"titulo": tr("Quien busca trabajo de niñera"), "resumen": lambda d: tr("{n}, {c}").format(n=_nombre(d), c=d.get("caracter", "")), "campos": [
        _ID, c("nombre", tr("Nombre"), req=True), c("genero", tr("Género"), "opcion", ops=[("m", tr("mujer")), ("h", tr("hombre"))], defecto="m"),
        c("caracter", tr("Su carácter"), req=True, ayuda=tr("En minúscula: cariñosa y habladora.")), c("desc", tr("Cómo es"), "largo", tr("Se lee con F1.")),
        c("sueldo", tr("Sueldo al día con jornada completa"), "entero", _EUROS, minimo=1, maximo=100000, defecto=45),
        c("carino", tr("Cariño que da a tus hijos cada día"), "decimal", minimo=-100, maximo=100, defecto=1), c("cuidado", tr("Cuidado que da a tus hijos cada día"), "decimal", minimo=-100, maximo=100, defecto=10),
        c("estudios", tr("Estudios que suma cada día"), "decimal", minimo=-100, maximo=100, defecto=0), c("falla_pct", tr("Probabilidad de que un día no venga"), "decimal", _PCT, minimo=0, maximo=100, defecto=5),
        c("paciencia", tr("Días sin cobrar que aguanta antes de despedirse"), "entero", minimo=1, maximo=60, defecto=3), c("cuentos", tr("Lo que cuenta del día"), "textos", tr("Una por línea; se dice una al azar."))]},
    "ajuste_nietos": {"titulo": tr("Los nietos: números y frases"), "resumen": lambda d: tr("Nacen al {a} por ciento cada día").format(a=d.get("nace_pct", 7)), "campos": _campos(nietos.AJ, _NUM_NIETOS, _FR_NIETOS)},
    "tiempo_nietos": {"titulo": tr("Tiempo que te dejan a los nietos"), "resumen": lambda d: tr("{n}: {h} horas").format(n=_nombre(d), h=d.get("horas", "?")), "campos": [
        _ID, c("nombre", tr("Nombre"), req=True, ayuda=tr("En minúscula, tras «te pide que los cuides»: una noche.")), c("horas", tr("Horas que están contigo"), "decimal", minimo=1, maximo=720, defecto=4),
        c("momentos", tr("Ratos con ellos que hacen falta"), "entero", minimo=0, maximo=50, defecto=1), c("carino", tr("Cariño que da a cada nieto"), "decimal", minimo=0, maximo=100, defecto=4),
        c("peso", tr("Con qué frecuencia lo piden"), "decimal", tr("Comparado con los demás."), minimo=0, maximo=100, defecto=1)]},
    "rato_nieto": {"titulo": tr("Rato con un nieto"), "resumen": _nombre, "campos": [
        _ID, c("nombre", tr("Cómo se dice en el menú"), req=True, ayuda=tr("Puede llevar {n}, el nombre.")), c("etapas", tr("Edades"), "textos", tr("Una por línea: bebe, nino o adolescente."), req=True),
        c("minutos", tr("Minutos que pasan"), "entero", minimo=0, maximo=600, defecto=30), c("carino", tr("Cariño que da"), "decimal", minimo=0, maximo=100, defecto=3),
        c("sonido", tr("Cómo suena"), "ref", ref="sonido"), c("ayuda", tr("Ayuda de F1"), "largo"), c("frases", tr("Lo que se cuenta"), "textos", _UNA + _HUECOS, req=True)]},
    "ajuste_abuelos_cuidan": {"titulo": tr("Los abuelos que cuidan: números y frases"), "resumen": lambda d: tr("Dicen que sí al {a} por ciento").format(a=d.get("base_pct", 70)),
                              "campos": _campos(abuelos_cuidan.AJ, _NUM_ABUELOS, _FR_ABUELOS)},
    "ajuste_herencia_eleccion": {"titulo": tr("Con qué te quedas al heredar: números y frases"), "resumen": lambda d: tr("La banda se despide bien al {a} por ciento").format(a=d.get("banda_bien_pct", 60)),
                                 "campos": _campos(herencia_eleccion.AJ, _NUM_HERENCIA, _FR_HERENCIA)},
    "texto_padre_vivo": {"titulo": tr("Texto de la historia con el padre vivo"), "resumen": lambda d: str(d.get("vivo", "?"))[:60], "campos": [
        _ID, c("texto", tr("El texto de la historia"), "largo", tr("Igual, letra por letra, que en la misión, el recuerdo o el lugar."), req=True),
        c("vivo", tr("Cómo se dice si el padre del protagonista está vivo"), "largo", tr("El de la Alameda es entonces su abuelo. Esta frase no suena grabada: la lee el lector."), req=True)]},
}

SECCIONES = [("ninera_fija", tr("La niñera fija: números y frases"), "ajuste_ninera_fija"), ("nineras_fijas", tr("La niñera fija: quién busca trabajo"), "ninera_persona"),
             ("nietos", tr("Los nietos: números y frases"), "ajuste_nietos"), ("tiempos_nietos", tr("Los nietos: cuánto tiempo te los dejan"), "tiempo_nietos"),
             ("ratos_nietos", tr("Los nietos: ratos con ellos"), "rato_nieto"), ("abuelos_cuidan", tr("Los abuelos que cuidan: números y frases"), "ajuste_abuelos_cuidan"),
             ("herencia_eleccion", tr("Con qué te quedas al heredar: números y frases"), "ajuste_herencia_eleccion"),
             ("textos_padre_vivo", tr("La historia con el padre vivo: textos"), "texto_padre_vivo")]


def aplicar(esquemas, secciones):
    esquemas.update(ESQUEMAS)
    pos = next((k for k, x in enumerate(secciones) if x[0] == "momentos_familia"), len(secciones) - 1) + 1
    secciones[pos:pos] = SECCIONES
