"""Esquema del editor para «Tu familia en peligro» (1.8.3, issue 83; data/datos/familia_peligro.json;
juego/familia_peligro.py): sus números, sus frases, los motivos, los sitios de entrega y los escondites, y los avisos de la
escalada."""
from juego.i18n import tr
from juego import familia_peligro


def c(k, e, t="texto", ayuda="", **kw):
    d = {"k": k, "e": e, "t": t, "ayuda": ayuda}
    d.update(kw)
    return d


_P = tr("De 0 a 100, por ciento.")
_E = tr("En euros.")
_H = tr("Horas del reloj del juego.")
_D = tr("Días del juego.")
_PT = tr("Puntos de riesgo. El riesgo de cada medianoche es la suma, y se multiplica por «Lo que convierte el riesgo en probabilidad».")

_G1 = tr("El riesgo")
_G2 = tr("Lo que lo baja")
_G3 = tr("Cuándo empieza")
_G4 = tr("La escalada")
_G5 = tr("Proteger y mandar fuera")
_G6 = tr("Hablar, adelantarte y denunciar")
_G7 = tr("El rescate")
_G8 = tr("La policía")
_G9 = tr("Las consecuencias")

# clave: (etiqueta, grupo, ayuda, mínimo, máximo)
_NUM = {
    "pts_barrio": (tr("Por cada barrio que le quitaste a una banda"), _G1, _PT, 0, 100),
    "pts_barrios_max": (tr("Como mucho, por los barrios de una banda"), _G1, _PT, 0, 500),
    "pts_enemistad": (tr("Una banda que va a por ti"), _G1, tr("Con la relación en menos 30 o peor."), 0, 100),
    "pts_enemistad_fuerte": (tr("Una banda que te la tiene jurada"), _G1, tr("Con la relación en menos 60 o peor."), 0, 100),
    "pts_guerra": (tr("Una banda en guerra contigo"), _G1, tr("Un asalto de la reconquista o una guerra de barrios en marcha."), 0, 100),
    "pts_conspira": (tr("Una banda que conspira contra lo tuyo"), _G1, _PT, 0, 100),
    "pts_rival": (tr("Cada rival que te la tiene jurada"), _G1, _PT, 0, 100),
    "pts_rival_fama": (tr("De más por cada vez que se te escapó"), _G1, _PT, 0, 100),
    "pts_temen": (tr("Si en la calle te temen"), _G1, tr("Fama de 50 o más."), 0, 100),
    "pts_leyenda": (tr("Si eres una leyenda"), _G1, tr("Fama de 90 o más."), 0, 100),
    "pts_estrella": (tr("Por cada estrella de búsqueda"), _G1, _PT, 0, 100),
    "pts_venganza": (tr("Por cada poderoso que se quiere vengar"), _G1, _PT, 0, 100),
    "pts_chantaje": (tr("Por cada secreto con el que chantajeaste"), _G1, _PT, 0, 100),
    "pts_chantaje_max": (tr("Como mucho, por los chantajes"), _G1, _PT, 0, 500),
    "pts_chivato": (tr("Una banda que sabe que hablaste con la policía"), _G1, _PT, 0, 100),
    "respeto_rep": (tr("Desde esta relación, una banda te respeta y no va a por los tuyos"), _G1, tr("De menos 100 a 100."), 1, 100),
    "calle_dias": (tr("Días sin delitos para contar que has dejado la calle"), _G2, _D, 1, 365),
    "calle_pct": (tr("Riesgo que queda si has dejado la calle"), _G2, _P, 0, 100),
    "lejos_pct": (tr("Riesgo que queda si tu familia vive lejos"), _G2, tr("En otra localidad que no es una ciudad, sin barrios tuyos ni de quien os amenaza."), 0, 100),
    "proteger_pct": (tr("Riesgo que queda con alguien protegiendo la casa"), _G2, _P, 0, 100),
    "escala": (tr("Lo que convierte el riesgo en probabilidad"), _G3, tr("La probabilidad de cada medianoche es el riesgo por esto: 0,5 hace que 30 puntos sean un 15 por ciento."), 0.01, 10),
    "prob_max": (tr("Probabilidad, como mucho, de que empiece una amenaza"), _G3, _P, 1, 100),
    "pocas": (tr("Lo que multiplica con «pocas veces»"), _G3, tr("Opciones, Tu familia en peligro."), 0.01, 10),
    "a_menudo": (tr("Lo que multiplica con «a menudo»"), _G3, "", 0.01, 10),
    "calma_min": (tr("Días de calma, como poco, tras una amenaza"), _G3, _D, 0, 365),
    "calma_max": (tr("Días de calma, como mucho"), _G3, _D, 1, 365),
    "informante_base": (tr("Probabilidad de que te avisen al empezar"), _G3, _P, 0, 100),
    "informante_por": (tr("Lo que suma cada informante"), _G3, tr("Los informantes de Territorios, Defensa de tus barrios."), 0, 100),
    "avisos": (tr("Avisos antes del secuestro"), _G4, tr("Del 1 al 3: cada uno más claro que el anterior."), 1, 3),
    "escala_min": (tr("Días entre un aviso y el siguiente, como poco"), _G4, _D, 0, 30),
    "escala_max": (tr("Días entre avisos, como mucho"), _G4, _D, 1, 30),
    "aviso_hora_min": (tr("Hora, como pronto, de un aviso"), _G4, tr("De 0 a 23."), 0, 23),
    "aviso_hora_max": (tr("Hora, como tarde, de un aviso"), _G4, "", 0, 23.9),
    "secuestro_hora_min": (tr("Hora, como pronto, del secuestro"), _G4, "", 0, 23),
    "secuestro_hora_max": (tr("Hora, como tarde, del secuestro"), _G4, "", 0, 23.9),
    "proteger_euros": (tr("Lo que cuesta cada día que alguien protege la casa"), _G5, _E, 0, 100000),
    "proteger_frustra": (tr("Probabilidad de que pare el secuestro"), _G5, _P, 0, 100),
    "proteger_lealtad": (tr("Lo que suma cada punto de su lealtad"), _G5, tr("Con 0,4, alguien de lealtad 100 suma 40."), 0, 5),
    "vende_lealtad": (tr("Por debajo de esta lealtad, puede venderte"), _G5, tr("De 0 a 100."), 0, 100),
    "vende_prob": (tr("Probabilidad de que te venda"), _G5, _P, 0, 100),
    "fuera_dias": (tr("Días que tu familia se va fuera"), _G5, _D, 1, 60),
    "fuera_afinidad": (tr("Afinidad que pierde tu pareja cada día fuera"), _G5, "", 0, 100),
    "fuera_carino": (tr("Cariño que pierde cada hijo cada día fuera"), _G5, "", 0, 100),
    "fuera_animo": (tr("Ánimo que pierdes cada día sin ellos"), _G5, "", 0, 100),
    "hablar_euros": (tr("Lo que piden por dejar en paz a los tuyos"), _G6, tr("En euros; sube con tu fama."), 0, 1000000),
    "hablar_ok": (tr("Probabilidad de que acepten"), _G6, tr("Sube o baja con cómo te llevas con esa banda."), 0, 100),
    "hablar_rep": (tr("Lo que mejora la relación con la banda si aceptan"), _G6, "", 0, 100),
    "denuncia_dias": (tr("Días que la policía vigila tu casa tras denunciar"), _G6, _D, 1, 60),
    "denuncia_vigilancia": (tr("Lo que sube la vigilancia de fondo al denunciar"), _G6, "", 0, 100),
    "adelantar_enemigos": (tr("Enemigos en su escondite al adelantarte"), _G6, "", 2, 20),
    "adelantar_paga": (tr("Lo que te llevas del escondite"), _G6, _E, 0, 100000),
    "adelantar_rep": (tr("Lo que empeora la relación con la banda al golpearla"), _G6, "", 0, 100),
    "jefe_pct": (tr("Probabilidad de que esté su jefe"), _G6, _P, 0, 100),
    "rescate_pct": (tr("Parte de lo que tienes que piden de rescate"), _G7, tr("Por ciento de tu dinero encima, en el banco y lo que valen tus negocios."), 1, 500),
    "rescate_min": (tr("Rescate, como poco"), _G7, _E, 1, 10000000),
    "rescate_max": (tr("Rescate, como mucho"), _G7, _E, 1, 10000000),
    "negocio_valor": (tr("Lo que cuenta cada negocio tuyo"), _G7, _E, 0, 10000000),
    "plazo_horas": (tr("Plazo para pagar"), _G7, _H, 1, 240),
    "negocia_rebaja": (tr("Rebaja al negociar"), _G7, _P, 0, 90),
    "negocia_temen": (tr("Rebaja de más si te temen"), _G7, _P, 0, 90),
    "negocia_leyenda": (tr("Rebaja de más si eres una leyenda"), _G7, _P, 0, 90),
    "negocia_endurece": (tr("Probabilidad de que endurezcan el plazo al negociar"), _G7, tr("La mitad si te temen."), 0, 100),
    "endurece_horas": (tr("Horas que quitan al plazo cuando se enfadan"), _G7, _H, 1, 240),
    "entrega_desde": (tr("Hora desde la que se entrega el dinero"), _G7, tr("De 0 a 23: la entrega es de noche."), 0, 23),
    "entrega_hasta": (tr("Hora hasta la que se entrega"), _G7, tr("De 0 a 23."), 0, 23),
    "entrega_metros": (tr("Metros del sitio a los que se deja la bolsa"), _G7, "", 1, 100),
    "entrega_mal": (tr("Probabilidad de que salga mal con policía o escolta"), _G7, _P, 0, 100),
    "rescate_oleada1": (tr("Enemigos en la primera oleada del rescate"), _G7, "", 1, 20),
    "rescate_oleada2": (tr("Enemigos en la segunda oleada"), _G7, tr("Con cero, solo hay una."), 0, 20),
    "rescate_aparte": (tr("Metros del cuarto aparte donde está tu familiar"), _G7, tr("Lejos de la pelea; con cero, en el mismo sitio."), 0, 100),
    "policia_base": (tr("Probabilidad de que la policía le rescate"), _G8, _P, 0, 100),
    "policia_estrella": (tr("Lo que resta cada estrella de búsqueda"), _G8, _P, 0, 100),
    "policia_prestigio": (tr("Lo que suma cada tramo de prestigio"), _G8, tr("De 0, te evitan, a 3, ejemplar."), 0, 100),
    "policia_vigilancia": (tr("Lo que sube la vigilancia de fondo al llamarles"), _G8, "", 0, 100),
    "policia_inspeccion": (tr("Probabilidad de una inspección en tus negocios"), _G8, _P, 0, 100),
    "policia_rep_banda": (tr("Lo que empeora la relación con la banda"), _G8, tr("Saben que hablaste."), 0, 100),
    "chivato_dias": (tr("Días que la banda te lo tiene en cuenta"), _G8, _D, 1, 365),
    "afinidad_pago": (tr("Afinidad con tu pareja si pagas"), _G9, tr("Con un hijo, la mitad."), 0, 100),
    "afinidad_rescate": (tr("Afinidad si le rescatas"), _G9, "", 0, 100),
    "afinidad_policia": (tr("Afinidad si le rescata la policía"), _G9, "", 0, 100),
    "afinidad_vencido": (tr("Afinidad si se acaba el plazo"), _G9, tr("Negativo: lo que pierde."), -100, 100),
    "ruptura_afinidad": (tr("Por debajo de esta afinidad, tu pareja te deja"), _G9, tr("Solo si se acaba el plazo."), 0, 100),
    "animo_pago": (tr("Ánimo si pagas"), _G9, tr("Negativo: lo que baja."), -100, 100),
    "animo_rescate": (tr("Ánimo si le rescatas"), _G9, "", -100, 100),
    "animo_policia": (tr("Ánimo si le rescata la policía"), _G9, "", -100, 100),
    "animo_vencido": (tr("Ánimo si se acaba el plazo"), _G9, "", -100, 100),
    "fama_rescate": (tr("Fama que ganas al rescatarle"), _G9, "", 0, 100),
    "fama_vencido": (tr("Fama que pierdes si se acaba el plazo"), _G9, "", 0, 100),
    "alarma_hijo": (tr("Alarma de los servicios sociales si se llevan a un hijo"), _G9, tr("Desde el umbral de familia.json, intervienen."), 0, 200),
    "alarma_vencido": (tr("Alarma de más si se acaba el plazo"), _G9, "", 0, 200),
    "carino_vencido": (tr("Cariño de tu hijo si se acaba el plazo"), _G9, tr("Negativo: lo que pierde."), -100, 100),
    "peticion_dias": (tr("Días para cumplir lo que te pide tu pareja"), _G9, _D, 1, 60),
    "peticion_si": (tr("Afinidad al prometérselo"), _G9, "", 0, 100),
    "peticion_cumple": (tr("Afinidad al cumplirlo"), _G9, "", 0, 100),
    "peticion_falla": (tr("Afinidad que pierde si no lo cumples"), _G9, "", 0, 100),
    "peticion_no": (tr("Afinidad que pierde si le dices que no"), _G9, "", 0, 100),
}
_ENTEROS = ("calle_dias", "calma_min", "calma_max", "avisos", "escala_min", "escala_max", "fuera_dias", "denuncia_dias", "adelantar_enemigos",
            "rescate_oleada1", "rescate_oleada2", "chivato_dias", "peticion_dias", "entrega_desde", "entrega_hasta")

_HQ = tr("{quien} quien os amenaza")
_HN = tr("{n} la persona amenazada, con {o}, {lo} y {el} si es hombre o mujer, niño o niña")
_FRASES = {
    "motivo_barrios": (tr("Motivo: le quitaste barrios"), tr("En minúscula, sigue a «porque». {n}, cuántos.")),
    "motivo_enemistad": (tr("Motivo: estáis enfrentados"), tr("En minúscula, sigue a «porque».")),
    "motivo_guerra": (tr("Motivo: estáis en guerra"), ""),
    "motivo_conspira": (tr("Motivo: ya conspiraban"), ""),
    "motivo_rival": (tr("Motivo de un rival"), tr("{donde}, dónde empezó lo vuestro.")),
    "motivo_fama": (tr("Motivo: tu fama"), ""),
    "motivo_chivato": (tr("Motivo: hablaste con la policía"), ""),
    "sitios_fuera": (tr("Adónde se va tu familia unos días"), tr("Uno por línea, en minúscula: a casa de sus padres, en el pueblo.")),
    "tipos_entrega": (tr("Tipos de lugar donde se entrega el rescate"), tr("Uno por línea: monumento, muelle, estacion... Se elige uno de la localidad de tu familia.")),
    "tipos_escondite": (tr("Tipos de lugar que sirven de escondite"), tr("Uno por línea: escondite, desguace, muelle... Si no hay ninguno, cualquier otro lugar.")),
    "frases_informante": (tr("Tus informantes te avisan"), _HQ + ", " + _HN + ", {motivo}"),
    "frases_amenaza_cede": (tr("La amenaza se acaba sola"), _HQ),
    "frases_pista_movil": (tr("Dónde está lo que puedes hacer"), tr("Se añade a cada aviso. Empieza con un espacio.")),
    "frases_voz_h": (tr("Cómo se dice la voz de un hombre"), tr("Con su artículo y en mayúscula: Una voz de hombre.")),
    "frases_voz_m": (tr("Cómo se dice la voz de una mujer"), ""),
    "frases_secuestro_pareja": (tr("La llamada: se han llevado a tu pareja"), _HN + ", {voz}, {euros}, {horas}"),
    "frases_secuestro_hijo": (tr("La llamada: se han llevado a tu hijo"), _HN + ", {voz}, {euros}, {horas}. " + tr("Nada violento ni que asuste de más.")),
    "frases_frustrado": (tr("Quien protege la casa para el golpe"), tr("{guardian}, ") + _HQ),
    "frases_vendido": (tr("Quien protege la casa te vende"), tr("{guardian}, ") + _HQ),
    "frases_fuera_nadie": (tr("Vienen y tu familia está fuera"), ""),
    "frases_policia_protege": (tr("La policía que vigila tu casa les para"), _HQ),
    "frases_pagar_elegir": (tr("Te dicen dónde y cuándo pagar"), tr("{lugar}, {desde}, {hasta}, {euros}, {pa} (o o a, según seas)")),
    "frases_entrega_dia": (tr("Llegas de día"), "{desde}, {hasta}"),
    "frases_entrega_sin_dinero": (tr("Llegas sin el dinero encima"), "{euros}"),
    "frases_entrega_vehiculo": (tr("Llegas en un vehículo"), ""),
    "frases_entrega_ok": (tr("La entrega sale bien"), "{lugar}, " + _HN),
    "frases_entrega_mal": (tr("La entrega sale mal"), tr("{voz}, {con} (con quién has venido), {pa}")),
    "frases_negocia_ok": (tr("Negocias y rebajan"), "{voz}, {euros}"),
    "frases_negocia_mal": (tr("Negocias y endurecen el plazo"), "{voz}, {horas}"),
    "frases_policia_ok": (tr("La policía le rescata"), _HN),
    "frases_policia_mal": (tr("La policía no da con ellos"), "{voz}"),
    "frases_policia_investiga": (tr("La policía mira tu vida"), ""),
    "frases_rescatado": (tr("Liberas a tu pareja en el rescate"), _HN),
    "frases_rescatado_hijo": (tr("Liberas a tu hijo en el rescate"), _HN),
    "frases_vuelve_casa": (tr("De vuelta en casa"), _HN),
    "frases_vencido": (tr("Se acaba el plazo y le sueltan"), _HN + ", {sitio}. " + tr("Sin daño: nada violento ni morboso.")),
    "frases_vencido_fama": (tr("La calle dice que no protegiste a los tuyos"), ""),
    "frases_retenido": (tr("Sigue secuestrado: dónde se decide cómo traerle"), tr("{n} la persona secuestrada, {quien} quien la tiene, {horas} el plazo que queda. Sin marcas de género: una frase que valga para cualquiera.")),
    "frases_casa_vacia": (tr("Entras en casa con tu pareja secuestrada"), tr("Sin huecos. Detrás se dice con quién sigue y el plazo.")),
    "frases_no_contesta": (tr("Llamas a quien está secuestrado"), tr("{n} la persona secuestrada. Detrás se dice con quién sigue y el plazo.")),
    "frases_te_deja": (tr("Tu pareja te deja"), _HN),
    "frases_peticion_calle": (tr("Tu pareja te pide que dejes la calle"), _HN),
    "frases_peticion_lejos": (tr("Tu pareja te pide que os vayáis lejos"), _HN),
    "frases_peticion_si": (tr("Se lo prometes"), _HN),
    "frases_peticion_no": (tr("Le dices que no"), _HN),
    "frases_peticion_cumple": (tr("Lo cumples"), _HN),
    "frases_peticion_falla": (tr("No lo cumples"), _HN),
    "frases_hijo_pregunta": (tr("Tu hijo pregunta"), tr("{n} tu hijo o tu hija, con {o}")),
    "frases_proteger": (tr("Alguien protege la casa"), "{guardian}, {euros}"),
    "frases_proteger_fin": (tr("Deja de protegerla"), "{guardian}"),
    "frases_proteger_impago": (tr("No te llega para pagarle"), "{guardian}"),
    "frases_fuera": (tr("Tu familia se va fuera"), "{sitio}"),
    "frases_fuera_vuelve": (tr("Tu familia vuelve"), ""),
    "frases_fuera_nota": (tr("Tu pareja echa de menos su casa"), _HN),
    "frases_hablar_ok": (tr("Hablas con ellos y aceptan"), _HQ),
    "frases_hablar_no": (tr("Hablas con ellos y no aceptan"), _HQ),
    "frases_adelanta_ok": (tr("Te adelantas y acabas con su escondite"), _HQ),
    "frases_denuncia": (tr("Denuncias en comisaría"), ""),
}


def _campos():
    aj = familia_peligro.AJ
    campos = [c("id", tr("Identificador"), req=True, defecto="general", ayuda=tr("Déjalo en general: solo se usa el primero."))]
    for k, serie in aj._n.items():
        e, grupo, ayuda, minimo, maximo = _NUM[k]
        ent = k in _ENTEROS
        campos.append(c(k, e, "entero" if ent else "decimal", ayuda, minimo=minimo, maximo=maximo, grupo=grupo,
                        defecto=int(serie) if ent or float(serie).is_integer() else serie))
    for k in aj._l:
        e, huecos = _FRASES[k]
        ayuda = huecos if k.startswith(("sitios_", "tipos_")) else (tr("Una por línea; se dice una al azar. ") + (tr("Huecos: ") + huecos + "." if huecos else "")).strip()
        campos.append(c(k, e, "textos", ayuda, grupo=tr("Frases y listas")))
    return campos


ESQUEMAS = {
    "ajuste_familia_peligro": {"titulo": tr("Tu familia en peligro: números y frases"),
                               "resumen": lambda d: tr('Rescate del {a} por ciento, {b} horas de plazo').format(a=d.get("rescate_pct", 35), b=d.get("plazo_horas", 24)),
                               "campos": _campos()},
    "aviso_familia": {"titulo": tr("Un aviso de que tu familia está en peligro"), "resumen": lambda d: f"{d.get('nivel', 1)}: {d.get('nombre', d.get('id', '?'))}", "campos": [
        c("id", tr("Identificador"), req=True),
        c("nombre", tr("Nombre"), ayuda=tr("Para reconocerlo en el editor: Un sobre bajo la puerta.")),
        c("nivel", tr("Lo claro que es"), "entero", tr("1, el primero y más vago; 2, más claro; 3, ya va en serio."), minimo=1, maximo=3, defecto=1),
        c("para", tr("A quién le pasa"), "opcion", tr("Si amenazan a tu pareja salen los de tu pareja y los de casa; si es a tu hijo, los de tu hijo y los de casa."),
          ops=[("casa", tr("En casa")), ("pareja", tr("A tu pareja")), ("hijo", tr("A tu hijo o tu hija"))]),
        c("sonido", tr("Sonido"), ayuda=tr("El identificador de un sonido del juego: fp_sobre, fp_llamada_muda, fp_coche_sigue, fp_rondando... Con fp_rondando y cerca de casa, suena allí.")),
        c("frases", tr("Lo que pasa"), "textos", tr("Una por línea; se dice una al azar. Huecos: {n} la persona amenazada, {quien} quien amenaza, {casa} tu casa, {o}, {lo} y {el}.")),
    ]},
}
SECCIONES = [("familia_peligro", tr("Tu familia en peligro: números y frases"), "ajuste_familia_peligro"),
             ("avisos_familia", tr("Tu familia en peligro: los avisos"), "aviso_familia")]


def aplicar(esquemas, secciones):
    esquemas.update(ESQUEMAS)
    pos = next((k for k, x in enumerate(secciones) if x[0] == "momentos_familia"), len(secciones) - 1) + 1
    secciones[pos:pos] = SECCIONES
