"""Esquema del editor para mudarte a casa de tu pareja (1.8.3, issue 83; data/datos/mudanza.json; juego/mudanza.py): sus
números y sus frases, las viviendas de las parejas y las normas de su casa. Añade además a la ficha de las personas
(contenido para adultos) y a los perfiles de Brava Cita su vivienda, el nombre y la descripción de su casa, junto a qué
lugar está y sus normas."""
from juego.i18n import tr
from juego import mudanza


def c(k, e, t="texto", ayuda="", **kw):
    d = {"k": k, "e": e, "t": t, "ayuda": ayuda}
    d.update(kw)
    return d


_G_PED = tr("Pedirlo y contestar")
_G_GAS = tr("Los gastos")
_G_NOR = tr("Las normas")
_G_IRS = tr("Irte y los regalos")

# clave: (etiqueta, grupo, ayuda, mínimo, máximo)
_NUM = {
    "afinidad_minima": (tr("Relación con la que acepta o te lo pide"), _G_PED, tr("De 0 a 100. A cada persona le varía un poco, siempre igual en cada partida."), 0, 100),
    "afinidad_variacion": (tr("Cuánto varía esa relación de una persona a otra"), _G_PED, tr("Arriba o abajo, en puntos."), 0, 50),
    "citas_minimas": (tr("Citas que hacen falta"), _G_PED, "", 0, 100),
    "conviviendo_rebaja": (tr("Relación de menos que hace falta si ya vivís juntos"), _G_PED, tr("Si vive contigo en una casa tuya, cuesta menos dar el paso."), 0, 100),
    "espera_dias": (tr("Días hasta volver a hablarlo"), _G_PED, tr("Tras pedírselo, o tras contestarle."), 0, 365),
    "pide_prob": (tr("Probabilidad de que te lo pida cada medianoche, por ciento"), _G_PED, tr("Con la opción «también te lo pide tu pareja». Con cero, nunca lo pide."), 0, 100),
    "pide_dias_pareja": (tr("Días de pareja antes de pedírtelo"), _G_PED, "", 0, 365),
    "pide_nunca_factor": (tr("Multiplica esa probabilidad si no deja su casa por nadie"), _G_PED, tr("Quien nunca se mudaría a la tuya prefiere que vengas tú."), 0.1, 10),
    "pide_conviviendo_factor": (tr("Multiplica esa probabilidad si ya vivís juntos en tu casa"), _G_PED, "", 0.1, 10),
    "plazo_dias": (tr("Días que tienes para contestarle"), _G_PED, "", 1, 60),
    "tiempo_dias": (tr("Días de más si le pides tiempo"), _G_PED, tr("Una sola vez."), 1, 60),
    "aceptar_afinidad": (tr("Relación que sube al decirle que sí"), _G_PED, "", 0, 100),
    "aceptar_animo": (tr("Ánimo que sube al decirle que sí"), _G_PED, "", 0, 100),
    "rechazar_afinidad": (tr("Relación que baja al decirle que no"), _G_PED, "", 0, 100),
    "tiempo_afinidad": (tr("Relación que baja al pedirle tiempo"), _G_PED, "", 0, 100),
    "olvido_afinidad": (tr("Relación que baja si no le contestas a tiempo"), _G_PED, "", 0, 100),
    "gasto_dias": (tr("Cada cuántos días pagas tu parte"), _G_GAS, "", 1, 60),
    "facturas_semana": (tr("Facturas de la casa cada vez, en euros"), _G_GAS, tr("Se suman al alquiler o la hipoteca de su vivienda."), 0, 100000),
    "pct_poco": (tr("Tu parte, por ciento, con «una parte pequeña»"), _G_GAS, "", 0, 100),
    "pct_mitad": (tr("Tu parte, por ciento, con «la mitad»"), _G_GAS, "", 0, 100),
    "pago_afinidad": (tr("Relación que sube al pagar"), _G_GAS, "", 0, 100),
    "impago_afinidad": (tr("Relación que baja si no te llega"), _G_GAS, "", 0, 100),
    "falta_afinidad": (tr("Relación que baja con cada norma incumplida"), _G_NOR, "", 0, 100),
    "faltas_suaves": (tr("Faltas hasta que te echa, con normas suaves"), _G_NOR, tr("Una antes, te avisa."), 1, 100),
    "faltas_normales": (tr("Faltas hasta que te echa, con normas normales"), _G_NOR, "", 1, 100),
    "faltas_estrictas": (tr("Faltas hasta que te echa, con normas estrictas"), _G_NOR, "", 1, 100),
    "perdon_dias": (tr("Días sin faltas para que se olvide de una"), _G_NOR, "", 0, 365),
    "normas_suaves": (tr("Normas que pone con normas suaves"), _G_NOR, "", 0, 10),
    "normas_normales": (tr("Normas que pone con normas normales"), _G_NOR, "", 0, 10),
    "normas_estrictas": (tr("Normas que pone con normas estrictas"), _G_NOR, "", 0, 10),
    "dormir_dias": (tr("Días sin pasar por casa para incumplir la de venir a dormir"), _G_NOR, "", 1, 60),
    "madrugada_desde": (tr("Hora desde la que es llegar de madrugada"), _G_NOR, "", 0, 23),
    "madrugada_hasta": (tr("Hora hasta la que es llegar de madrugada"), _G_NOR, "", 1, 24),
    "echar_afinidad": (tr("Relación que baja si te echa"), _G_IRS, "", 0, 100),
    "irte_afinidad": (tr("Relación que baja si te vas tú"), _G_IRS, "", 0, 100),
    "irte_animo": (tr("Ánimo que baja al irte o si te echa"), _G_IRS, "", 0, 100),
    "mueble_afinidad": (tr("Relación que sube al regalarle un mueble"), _G_IRS, "", 0, 100),
    "hijos_con_ella": (tr("Al irte, vuestros hijos se quedan en su casa"), _G_IRS, tr("1, sí: su custodia pasa a tu pareja hasta que se decida otra cosa. 0, no: la custodia sigue como estaba."), 0, 1),
}
_DECIMALES = ("pide_nunca_factor", "pide_conviviendo_factor")
_H = "{n}, {pa}, {p:él|ella}"
_FRASES = {
    "frases_propone": (tr("Te pide que te mudes a su casa"), _H + tr(" y {casa}")),
    "frases_propone_conviviendo": (tr("Te lo pide viviendo ya en tu casa"), _H + tr(" y {casa}")),
    "frases_contestar": (tr("Cómo contestarle"), "{dias}"),
    "frases_aceptas": (tr("Le dices que sí"), _H),
    "frases_tiempo": (tr("Le pides tiempo"), _H),
    "frases_rechazas": (tr("Le dices que no"), _H),
    "frases_olvido": (tr("No le contestas a tiempo"), _H),
    "frases_tu_si": (tr("Se lo pides tú y dice que sí"), _H + tr(" y {casa}")),
    "frases_tu_pronto": (tr("Se lo pides tú y aún es pronto"), _H),
    "frases_mudanza": (tr("La mudanza"), _H + tr(" y {casa}")),
    "frases_llaves": (tr("Las llaves y dónde sale su casa"), "{casa}"),
    "frases_recuerda": (tr("Lo que recuerda: la casa no es tuya"), _H + tr(" y {casa}")),
    "frases_normas": (tr("Te cuenta sus normas"), _H + tr(" y {normas}")),
    "frases_gastos": (tr("Pagas tu parte de los gastos"), _H + tr(", {casa} y {euros}")),
    "frases_impago": (tr("No te llega para tu parte"), _H + tr(", {casa} y {euros}")),
    "frases_aviso_echar": (tr("Te avisa: una más y te vas"), _H),
    "frases_echa": (tr("Te echa de su casa"), _H + tr(" y {casa}")),
    "frases_te_vas": (tr("Te vas tú"), _H + tr(" y {casa}")),
    "frases_te_vas_ruptura": (tr("Te vas porque lo habéis dejado"), _H + tr(" y {casa}")),
    "frases_vuelves": (tr("Vuelves a una casa tuya"), "{casa}"),
    "frases_sin_casa": (tr("No tienes casa a la que volver"), ""),
    "frases_hijos_se_quedan": (tr("Vuestros hijos se quedan en su casa"), _H + tr(" y {hijos}")),
    "frases_hijos_vienen": (tr("Vuestros hijos se vienen a su casa"), _H + tr(" y {casa}")),
    "frases_mueble": (tr("Le regalas un mueble"), _H + tr(", {mueble} y {casa}")),
    "frases_visita": (tr("En su puerta, si no vives allí"), _H + tr(" y {casa}")),
    "frases_no_esconder": (tr("En su casa no te escondes"), _H),
}


def _campos():
    aj = mudanza.AJ
    campos = [c("id", tr("Identificador"), req=True, defecto="general", ayuda=tr("Déjalo en general: solo se usa el primero."))]
    for k, serie in aj._n.items():
        e, grupo, ayuda, minimo, maximo = _NUM[k]
        campos.append(c(k, e, "decimal" if k in _DECIMALES else "entero", ayuda, minimo=minimo, maximo=maximo, grupo=grupo,
                        defecto=int(serie) if float(serie).is_integer() else serie))
    for k in aj._l:
        e, huecos = _FRASES[k]
        campos.append(c(k, e, "textos", (tr("Una por línea; se dice una al azar. ") + (tr("Huecos: ") + huecos + "." if huecos else "")
                                         + tr(" [o|a] cambia según seas protagonista hombre o mujer.")).strip(), grupo=tr("Frases")))
    return campos


ESQUEMAS = {
    "ajuste_mudanza": {"titulo": tr("Mudarte a casa de tu pareja: números y frases"),
                       "resumen": lambda d: tr("Con relación {a}, gastos cada {b} días").format(a=d.get("afinidad_minima", 72), b=d.get("gasto_dias", 7)),
                       "campos": _campos()},
    "vivienda_pareja": {"titulo": tr("Vivienda de una pareja"), "resumen": lambda d: str(d.get("nombre", "?")), "campos": [
        c("id", tr("Identificador"), req=True), c("nombre", tr("Qué es"), ayuda=tr("En minúscula: «piso de alquiler», «vive con sus padres». Se dice en su ficha y en la descripción."), req=True),
        c("ofrece", tr("Tiene casa que ofrecerte"), "si_no", tr("Con no, como quien vive con sus padres o comparte piso: no te puedes mudar con esa persona."), defecto=True),
        c("propia", tr("Es suya"), "si_no", tr("Con sí, es suya, pagada o con hipoteca; con no, de alquiler. Lo que paga cada semana es lo que cuenta.")),
        c("gasto_semana", tr("Alquiler o hipoteca cada vez, en euros"), "entero", tr("Sin las facturas, que están en los números. Tu parte depende de la opción de los gastos."), minimo=0, maximo=1000000, defecto=200),
        c("peso", tr("Cuánto sale a quien no lo dice en sus datos"), "decimal", tr("Más alto, más a menudo. Con cero, solo a quien lo diga."), minimo=0, maximo=1000, defecto=10),
        c("nombres", tr("Nombres de la casa"), "textos", tr("Uno por línea; a cada persona le toca uno, siempre el mismo. Huecos: {n} su nombre y {barrio}.")),
        c("descs", tr("Descripciones de la casa"), "textos", tr("Una por línea; a cada persona le toca una, siempre la misma. Huecos: {n} y {barrio}.")),
        c("motivo_no", tr("Lo que te dice si no tiene casa que ofrecer"), "textos", tr("Una por línea; se dice una al azar. Huecos: {n} y {pa}.")),
    ]},
    "norma_casa": {"titulo": tr("Norma de la casa de una pareja"), "resumen": lambda d: str(d.get("nombre", "?")), "campos": [
        c("id", tr("Qué norma"), "opcion", tr("Lo que mira el juego para saber si la incumples. Con el identificador de una que ya existe, la de tu mod la sustituye."), req=True,
          ops=[("armas", tr("Armas: llegar con un arma en la mano")), ("sustancias", tr("Sustancias: llegar con mercancía encima")),
               ("policia", tr("Policía: llegar con la policía buscándote")), ("visitas", tr("Visitas: llegar con alguien que no es tu pareja")),
               ("dormir", tr("Dormir: pasar días sin aparecer por casa")), ("madrugada", tr("Madrugada: llegar a las horas de la madrugada"))]),
        c("nombre", tr("Cómo se dice"), ayuda=tr("En minúscula, para la lista de sus normas: «nada de armas a la vista»."), req=True),
        c("grado", tr("Desde qué grado de normas la pone cualquiera"), "entero", tr("1, también con las suaves; 2, con las normales; 3, solo con las estrictas. Quien la tenga en sus datos la pone igual."), minimo=1, maximo=3, defecto=2),
        c("caracteres", tr("Caracteres o estilos que más la ponen"), "textos", tr("Uno por línea: amable, seco, timido, hablador, chulo, o un estilo de ropa como clasico o deportivo.")),
        c("frases_falta", tr("Lo que dice si la incumples"), "textos", tr("Una por línea; se dice una al azar. Huecos: {n} y {pa}.")),
    ]},
}
SECCIONES = [("mudanza", tr("Mudarte a casa de tu pareja: números y frases"), "ajuste_mudanza"),
             ("viviendas_pareja", tr("Mudarte a casa de tu pareja: viviendas"), "vivienda_pareja"),
             ("normas_casa", tr("Mudarte a casa de tu pareja: normas de la casa"), "norma_casa")]

_CAMPOS_CASA = [
    c("vivienda", tr("Su vivienda"), "ref", tr("Un piso o una casa, suya o de alquiler, o si vive con sus padres o comparte piso (Mudarte a casa de tu pareja: viviendas). "
                                            "Sin valor, el juego le da una, siempre la misma para esa persona."), ref="vivienda_pareja"),
    c("casa_nombre", tr("Nombre de su casa"), "texto", tr("Como sale en tus listas de sitios y en el GPS: «El piso de Lucía». Vacío, el de su vivienda.")),
    c("casa_desc", tr("Cómo es su casa"), "largo", tr("Vacío, la de su vivienda.")),
    c("casa_junto", tr("Su casa está junto a"), "ref", tr("Un lugar que ya existe; su casa sale en un hueco de la misma calle. Sin valor, junto a una casa de su barrio de siempre."), ref="lugar"),
    c("normas", tr("Sus normas de la casa"), "refs", tr("Las más importantes primero: con normas suaves pone la primera, con normales dos y con estrictas tres. "
                                                        "Si faltan, el juego las completa según su carácter."), ref="norma_casa"),
]


def aplicar(esquemas, secciones):
    esquemas.update(ESQUEMAS)
    for nombre in ("persona", "perfil_citas"):
        esq = esquemas.get(nombre)
        if esq is None:
            continue
        pos = next((k for k, x in enumerate(esq["campos"]) if x["k"] in ("convivir", "bio")), len(esq["campos"]) - 1) + 1
        for campo in _CAMPOS_CASA:
            if not any(x["k"] == campo["k"] for x in esq["campos"]):
                esq["campos"].insert(pos, dict(campo))
                pos += 1
    pos = next((k for k, x in enumerate(secciones) if x[0] == "momentos_familia"), len(secciones) - 1) + 1
    secciones[pos:pos] = SECCIONES
