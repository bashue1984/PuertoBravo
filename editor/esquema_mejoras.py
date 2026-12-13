"""Esquema del editor para las mejoras del foro de la 1.8.2 (data/datos/mejoras_foro.json): ceder un negocio (juego/ceder.py,
issue 74), los guardias que reaccionan al robo (juego/robo_guardias.py) y la separación y el divorcio, con los regímenes
del matrimonio y los abogados (juego/divorcio.py), y el contrato prematrimonial y el juicio del divorcio (1.8.6,
juego/contrato_boda.py)."""
from juego.i18n import tr
from juego import ceder, contrato_boda, divorcio, robo_guardias


def c(k, e, t="texto", ayuda="", **kw):
    d = {"k": k, "e": e, "t": t, "ayuda": ayuda}
    d.update(kw)
    return d


_G_MARCA = tr("La marca que dejas")
_G_PAGO = tr("Lo que te pagan")
_G_NOMBRE = tr("Lo que gana tu nombre")
_G_SERVIDOR = tr("En un servidor en línea")
_G_SEP = tr("La separación y la reconciliación")
_G_TRAMITE = tr("Los trámites y la firma")
_G_REPARTO = tr("El reparto y la pensión")
_G_ROBO = tr("Los vigilantes")
_G_PIDE = tr("Lo que pide tu pareja")
_G_NEGOCIA = tr("Negociar, negarse y proponer")
_G_JUICIO = tr("El juicio")

# clave: (etiqueta, grupo, ayuda, mínimo, máximo)
_NUMEROS = {
    "ceder_negocio": {
        "dias_minimos": (tr("Días que tiene que haber sido tuyo para que haya recompensa"), _G_MARCA, tr("Con menos, al cederlo solo ganas el agradecimiento del barrio."), 0, 3650),
        "dias_marca": (tr("Días para que el tiempo cuente entero en la marca"), _G_MARCA, "", 1, 3650),
        "peso_dias": (tr("Peso del tiempo en la marca"), _G_MARCA, tr("La marca va de 0 a 100: tiempo, fama del negocio y lo que da, con estos pesos."), 0, 100),
        "peso_fama": (tr("Peso de la fama del negocio"), _G_MARCA, "", 0, 100),
        "peso_ingresos": (tr("Peso de lo que da al día"), _G_MARCA, "", 0, 100),
        "ingresos_ref": (tr("Euros al día con los que lo que da cuenta entero"), _G_MARCA, "", 1, 1000000),
        "dias_recompensa": (tr("Días de lo que da que vale una marca perfecta"), _G_PAGO, "", 0, 3650),
        "tope_pct": (tr("Tope de la recompensa, por ciento de lo que vale el local"), _G_PAGO, tr("Para que comprar y ceder no sea un negocio."), 0, 1000),
        "factor_comprado": (tr("Por ciento de la recompensa en un negocio comprado"), _G_PAGO, "", 0, 1000),
        "factor_tomado": (tr("Por ciento de la recompensa en un local tomado"), _G_PAGO, tr("Lo paga su dueño de antes."), 0, 1000),
        "factor_crimen": (tr("Por ciento de la recompensa en un negocio del crimen"), _G_PAGO, tr("Lo paga la banda, en efectivo."), 0, 1000),
        "existencias_pct": (tr("Por ciento que te pagan de lo que se queda dentro"), _G_PAGO, tr("Los coches de la exposición o de la nave, las cajas, las armas."), 0, 100),
        "valor_arma": (tr("Euros que vale cada arma del taller que se queda"), _G_PAGO, "", 0, 100000),
        "prestigio_base": (tr("Prestigio que da ceder cualquier negocio"), _G_NOMBRE, "", 0, 100),
        "prestigio_marca": (tr("Prestigio de más con una marca perfecta"), _G_NOMBRE, "", 0, 100),
        "prestigio_tomado": (tr("Prestigio de más por devolver un local tomado"), _G_NOMBRE, "", 0, 100),
        "prestigio_crimen": (tr("Prestigio al ceder un negocio del crimen"), _G_NOMBRE, tr("Los vecinos no saben qué era."), 0, 100),
        "fama_base": (tr("Fama en la calle que da ceder"), _G_NOMBRE, "", 0, 100),
        "fama_marca": (tr("Fama de más con una marca perfecta"), _G_NOMBRE, "", 0, 100),
        "animo": (tr("Ánimo que da"), _G_NOMBRE, "", 0, 100),
        "servidor_horas_min": (tr("Horas de verdad que tiene que haber sido tuyo"), _G_SERVIDOR, tr("Lo dice el servidor, que es quien sabe desde cuándo es tuyo y si lo pagaste allí."), 0, 100000),
        "servidor_horas_marca": (tr("Horas para que cuente entero"), _G_SERVIDOR, "", 1, 100000),
        "servidor_prestigio": (tr("Prestigio de más, como mucho"), _G_SERVIDOR, "", 0, 100),
        "servidor_fama": (tr("Fama de más, como mucho"), _G_SERVIDOR, "", 0, 100),
    },
    "robo_guardias": {
        "huida_metros": (tr("Metros a los que hay que alejarse de todos para darles esquinazo"), _G_ROBO, "", 5, 1000),
        "salud_pct": (tr("Aguante de los vigilantes, por ciento del de su tipo"), _G_ROBO, "", 10, 1000),
        "aviso_segundos": (tr("Cada cuántos segundos se dice cuántos te persiguen"), _G_ROBO, "", 1, 120),
        "radio_aparecer": (tr("Metros alrededor de su puesto donde aparecen"), _G_ROBO, "", 0, 100),
    },
    "separacion": {
        "afinidad_separacion": (tr("Relación con la que os quedáis al separaros, como mucho"), _G_SEP, "", 0, 100),
        "animo_separacion": (tr("Ánimo que se pierde al separaros"), _G_SEP, tr("Negativo: baja."), -100, 100),
        "reconciliar_dias": (tr("Días desde la separación antes de poder intentar la reconciliación"), _G_SEP, "", 0, 365),
        "reconciliar_afinidad": (tr("Relación con la que la reconciliación sale como dice la probabilidad"), _G_SEP, tr("Con más, sale más; con menos, menos."), 1, 100),
        "reconciliar_prob": (tr("Probabilidad de reconciliaros, por ciento"), _G_SEP, "", 0, 100),
        "infidelidad_pena": (tr("Por ciento menos si os separasteis por una infidelidad"), _G_SEP, "", 0, 100),
        "reconciliar_fallo": (tr("Relación que se pierde si sale mal"), _G_SEP, "", 0, 100),
        "reconciliar_queda": (tr("Relación con la que os quedáis al reconciliaros, como poco"), _G_SEP, "", 0, 100),
        "abogado_mutuo": (tr("Euros de un divorcio de mutuo acuerdo"), _G_TRAMITE, tr("Se multiplica por lo que diga cada abogado."), 0, 10000000),
        "abogado_contencioso": (tr("Euros de un divorcio contencioso"), _G_TRAMITE, "", 0, 10000000),
        "tramite_mutuo_dias": (tr("Días hasta poder firmar, de mutuo acuerdo"), _G_TRAMITE, "", 1, 365),
        "tramite_contencioso_dias": (tr("Días hasta poder firmar, contencioso"), _G_TRAMITE, "", 1, 365),
        "mutuo_afinidad": (tr("Relación desde la que tu pareja acepta el mutuo acuerdo"), _G_TRAMITE, "", 0, 100),
        "abogado_rebaja": (tr("Rebaja con tu abogado de confianza, por ciento"), _G_TRAMITE, "", 0, 100),
        "pareja_inicia_dias": (tr("Días de separación tras los que tu pareja pide el divorcio"), _G_TRAMITE, "", 1, 3650),
        "firma_plazo_dias": (tr("Días de plazo para ir a firmar"), _G_TRAMITE, tr("Después se firma sin ti."), 1, 365),
        "rebeldia_pct": (tr("Por ciento más que se lleva tu pareja si no vas a firmar"), _G_REPARTO, "", 0, 1000),
        "mutuo_reparto_pct": (tr("Por ciento del reparto que se aplica de mutuo acuerdo"), _G_REPARTO, "", 1, 1000),
        "sin_dato_pct": (tr("Por ciento de lo que tienes que cuenta como ganado en un matrimonio de antes de esta versión"), _G_REPARTO, "", 0, 100),
        "pension_semana": (tr("Euros de cada pensión"), _G_REPARTO, tr("Se multiplica por lo que diga el abogado. Con cero, no hay pensión."), 0, 1000000),
        "pension_semanas": (tr("Cuántas pensiones se pagan"), _G_REPARTO, "", 1, 1000),
        "pension_mutuo": (tr("También hay pensión de mutuo acuerdo: 1 sí, 0 no"), _G_REPARTO, "", 0, 1),
        "cuota_dias": (tr("Días entre una pensión y la siguiente"), _G_REPARTO, "", 1, 365),
        "capitulaciones_coste": (tr("Euros de cambiar el régimen ante notario"), _G_REPARTO, "", 0, 1000000),
        "animo_divorcio": (tr("Ánimo al firmar el divorcio"), _G_REPARTO, tr("Negativo: baja."), -100, 100),
        "prestigio_divorcio": (tr("Prestigio que se pierde si se firma sin ti"), _G_REPARTO, "", 0, 100),
    },
    "contrato_boda": {
        "prob_propone": (tr("Probabilidad de que tu pareja pida un contrato al prometeros, con la opción al azar"), _G_PIDE, tr("Por ciento."), 0, 100),
        "prob_familia": (tr("De esas, probabilidad de que sea su familia la que insiste"), _G_PIDE, tr("Por ciento. Solo cambia lo que se dice."), 0, 100),
        "prob_regimen_serie": (tr("Probabilidad de que pida el régimen de serie"), _G_PIDE, tr("Por ciento. Si no, otro de los regímenes, al azar."), 0, 100),
        "prob_suma": (tr("Probabilidad de que pida una cantidad fija por si os divorciáis"), _G_PIDE, tr("Por ciento; sube con lo dura que sea tu pareja."), 0, 100),
        "suma_pct_min": (tr("Esa cantidad, como poco, en por ciento de lo que tienes"), _G_PIDE, "", 0, 100),
        "suma_pct_max": (tr("Esa cantidad, como mucho, en por ciento de lo que tienes"), _G_PIDE, "", 1, 1000),
        "suma_min": (tr("Esa cantidad, como poco, en euros"), _G_PIDE, "", 0, 10000000),
        "prob_pension": (tr("Probabilidad de que pida pensión"), _G_PIDE, tr("Por ciento; sube con lo dura que sea tu pareja."), 0, 100),
        "prob_infiel": (tr("Probabilidad de que pida la cláusula de infidelidad"), _G_PIDE, tr("Por ciento."), 0, 100),
        "infiel_pct": (tr("Lo que pagas de más por una infidelidad tuya, en por ciento de lo que tienes"), _G_PIDE, "", 0, 100),
        "afinidad_firma": (tr("Relación que sube al firmar el contrato que pide"), _G_NEGOCIA, "", 0, 100),
        "negociar_prob": (tr("Probabilidad base de que ceda algo al negociar"), _G_NEGOCIA, tr("Por ciento; baja con lo dura que sea y sube con la relación."), 1, 100),
        "negociar_afinidad": (tr("Relación con la que esa probabilidad es la base"), _G_NEGOCIA, "", 1, 100),
        "negociar_intentos": (tr("Veces que puedes negociar un contrato"), _G_NEGOCIA, "", 1, 20),
        "negociar_enfado": (tr("Probabilidad de que se enfade si negociar sale mal"), _G_NEGOCIA, tr("Por ciento. Enfadada, no hay boda sin firmarlo tal cual."), 0, 100),
        "afinidad_fallo": (tr("Relación que baja si negociar sale mal"), _G_NEGOCIA, "", 0, 100),
        "abogado_revisar": (tr("Euros de que un abogado revise el contrato"), _G_NEGOCIA, "", 0, 1000000),
        "abogado_bonus": (tr("Lo que sube la probabilidad de negociar con el contrato revisado"), _G_NEGOCIA, tr("Puntos de por ciento."), 0, 100),
        "negarse_bloquea": (tr("Probabilidad de que, si te niegas, no haya boda sin contrato"), _G_NEGOCIA, tr("Por ciento; sube con lo dura que sea."), 0, 100),
        "negarse_rompe": (tr("Probabilidad de que, si te niegas, rompa el compromiso"), _G_NEGOCIA, tr("Por ciento; sube con lo dura que sea. Lo que queda, acepta casarse sin contrato."), 0, 100),
        "afinidad_rompe": (tr("Relación que baja si rompe el compromiso"), _G_NEGOCIA, "", 0, 100),
        "convencer_prob": (tr("Probabilidad de convencerle de casaros sin contrato"), _G_NEGOCIA, tr("Por ciento, una vez al día; sube con la relación."), 0, 100),
        "proponer_acepta": (tr("Probabilidad de que acepte el contrato que propones"), _G_NEGOCIA, tr("Por ciento; sube con la relación."), 1, 100),
        "proponer_ofende": (tr("Si no lo acepta, probabilidad de que se ofenda"), _G_NEGOCIA, tr("Por ciento. Si no, te propone el suyo."), 0, 100),
        "ofendido_dias": (tr("Días sin hablar de boda si se ofende"), _G_NEGOCIA, "", 1, 365),
        "afinidad_ofende": (tr("Relación que baja si se ofende"), _G_NEGOCIA, "", 0, 100),
        "impugnar_prob": (tr("Probabilidad de que impugne el contrato en un divorcio contencioso"), _G_JUICIO, tr("Por ciento. Impugnado, hay juicio."), 0, 100),
        "juicio_prob": (tr("Probabilidad base de que cada jugada del juicio salga bien"), _G_JUICIO, tr("Por ciento; cada opción la sube o la baja."), 1, 100),
        "juicio_paso_pct": (tr("Lo que sube o baja lo que se lleva tu pareja con cada jugada"), _G_JUICIO, tr("Por ciento; las jugadas arriesgadas, el doble."), 0, 100),
        "juicio_infiel_pena": (tr("Lo que baja esa probabilidad si os separasteis por una infidelidad tuya"), _G_JUICIO, tr("Puntos de por ciento."), 0, 100),
        "juicio_min_pct": (tr("Lo menos que puede llevarse tu pareja tras el juicio, en por ciento de lo que le tocaba"), _G_JUICIO, "", 1, 100),
        "juicio_max_pct": (tr("Lo más que puede llevarse tu pareja tras el juicio, en por ciento de lo que le tocaba"), _G_JUICIO, "", 100, 1000),
    },
}
_FRASES = {
    "ceder_negocio": {
        "bandas_crimen": (tr("La banda que se queda cada negocio del crimen"), tr("Una por línea: tipo=banda, como exportacion=Los Tiburones. Tipos: exportacion, contrabando y taller_armas.")),
        "gente_negocio": (tr("Quién lleva un negocio comprado cuando lo cedes"), ""),
        "frases_comprado": (tr("Cedes un negocio comprado"), "{local} y {gente}"),
        "frases_tomado": (tr("Devuelves un local tomado"), "{local} y {dueno}"),
        "frases_crimen": (tr("Pasas un negocio del crimen a una banda"), "{local} y {banda}"),
        "frases_recompensa": (tr("La asociación de comerciantes te paga"), "{euros} y {marca}"),
        "frases_recompensa_tomado": (tr("El dueño de antes te paga"), "{dueno}, {euros} y {marca}"),
        "frases_recompensa_crimen": (tr("La banda te paga"), "{banda}, {euros} y {marca}"),
        "frases_sin_recompensa": (tr("No ha sido tuyo el tiempo suficiente"), "{dias} y {minimo}"),
        "frases_barrio": (tr("El barrio te lo agradece"), ""),
        "frases_bandas": (tr("En la calle se comenta"), ""),
        "frases_recuerdo": (tr("Su gente te saluda al volver"), "{local} y {gente}"),
        "frases_servidor": (tr("En un servidor: vuelve a estar en venta"), "{local}"),
        "frases_servidor_sin": (tr("En un servidor: sin marca"), "{local}"),
        "frases_tareas": (tr("Antes de confirmar: lo que se cancela"), tr("{local} y {lista}: lo que tienes en marcha en ese negocio (un encargo, la extorsión, las restauraciones...)")),
        "frases_cancelado": (tr("Al ceder: lo que se ha cancelado"), "{local} y {lista}"),
        "marcas": (tr("Cómo se dice la marca, de peor a mejor"), tr("Una por línea; la marca de 0 a 100 se reparte entre ellas")),
    },
    "robo_guardias": {
        "clase": (tr("Tipo de enemigo de los vigilantes"), tr("El primero de la lista. Un paso de misión puede decir el suyo en guardias_clase")),
        "frases_alarma": (tr("Al coger el objeto: la alarma"), "{objeto} y {metros}"),
        "frases_cerca": (tr("Cuántos te persiguen"), "{n} y {metros}"),
        "frases_escapas": (tr("Les das esquinazo"), ""),
        "frases_ninguno": (tr("No queda ninguno en pie"), ""),
    },
    "separacion": {
        "regimen_serie": (tr("Régimen económico con el que os casáis"), tr("El identificador de uno de los regímenes")),
        "frases_separacion_infidelidad": (tr("Os separáis porque descubre que le engañas"), "{n}"),
        "frases_separacion_tu": (tr("Os separáis porque lo dejas tú"), "{n}"),
        "frases_separacion_desgaste": (tr("Os separáis porque la relación se apaga"), "{n}"),
        "frases_reconcilia_ok": (tr("Os reconciliáis"), "{n}"),
        "frases_reconcilia_mal": (tr("No quiere reconciliarse todavía"), "{n}"),
        "frases_tramite": (tr("El abogado empieza los trámites"), "{abogado} y {dias}"),
        "frases_pareja_inicia": (tr("Tu pareja pide el divorcio"), "{n}"),
        "frases_firma_lista": (tr("El divorcio está listo para firmar"), "{n}, {juzgado} y {dias}"),
        "frases_firma": (tr("La firma"), "{juzgado}, {abogado} y {n}"),
        "frases_rebeldia": (tr("Se firma sin ti"), "{n}"),
        "frases_pension": (tr("Pagas una pensión"), "{euros}, {n} y {quedan}"),
        "frases_pension_fin": (tr("La última pensión"), "{n}"),
        "frases_regimen": (tr("Cambiáis de régimen ante notario"), "{regimen}"),
    },
    "contrato_boda": {
        "frases_propone_pareja": (tr("Tu pareja pide un contrato prematrimonial"), "{n}"),
        "frases_propone_familia": (tr("Su familia insiste en un contrato prematrimonial"), "{n}"),
        "frases_firmado": (tr("Firmáis el contrato ante notario"), ""),
        "frases_negocia_ok": (tr("Negocias y cede algo"), "{n}"),
        "frases_negocia_nada": (tr("Negocias, pero ya no hay nada más que quitar"), "{n}"),
        "frases_negocia_mal": (tr("Negocias y no cede"), "{n}"),
        "frases_enfado": (tr("Se enfada por el regateo: sin firmarlo no hay boda"), "{n}"),
        "frases_revisado": (tr("Un abogado revisa el contrato"), "{abogado}"),
        "frases_negarse_acepta": (tr("Te niegas y acepta casarse sin contrato"), "{n}"),
        "frases_negarse_bloquea": (tr("Te niegas: sin contrato no hay boda"), "{n}"),
        "frases_negarse_rompe": (tr("Te niegas y rompe el compromiso"), "{n}"),
        "frases_convencer_ok": (tr("Le convences de casaros sin contrato"), "{n}"),
        "frases_convencer_mal": (tr("No le convences"), "{n}"),
        "frases_propones_acepta": (tr("Acepta el contrato que propones"), "{n}"),
        "frases_propones_contra": (tr("Te propone el suyo a cambio"), "{n}"),
        "frases_propones_ofende": (tr("Se ofende por el contrato que propones"), "{n}"),
        "frases_impugna": (tr("Impugna el contrato al divorciaros"), "{n} y {juzgado}"),
        "frases_juicio_listo": (tr("El divorcio va a juicio"), "{n}, {juzgado} y {dias}"),
        "frases_juicio_acusa": (tr("La acusación en el juicio"), "{n}"),
        "frases_juicio_acusa_infiel": (tr("La acusación, si os separasteis por una infidelidad tuya"), "{n}"),
        "frases_juicio_bien": (tr("Una jugada del juicio sale bien"), ""),
        "frases_juicio_mal": (tr("Una jugada del juicio sale mal"), ""),
        "frases_sentencia_buena": (tr("La sentencia te favorece"), "{n}"),
        "frases_sentencia_mala": (tr("La sentencia le favorece"), "{n}"),
        "frases_sentencia_igual": (tr("La sentencia queda en lo justo"), "{n}"),
    },
}
_MODULOS = {"ceder_negocio": ceder.AJ, "robo_guardias": robo_guardias.AJ, "separacion": divorcio.AJ, "contrato_boda": contrato_boda.AJ}
_TITULOS = {"ceder_negocio": tr("Ceder un negocio: números y frases"), "robo_guardias": tr("Los guardias que reaccionan al robo: números y frases"),
            "separacion": tr("La separación y el divorcio: números y frases"),
            "contrato_boda": tr("El contrato prematrimonial y el juicio del divorcio: números y frases")}


def _campos(seccion):
    aj = _MODULOS[seccion]
    campos = [c("id", tr("Identificador"), req=True, defecto="general", ayuda=tr("Déjalo en general: solo se usa el primero."))]
    for k, serie in aj._n.items():
        e, grupo, ayuda, minimo, maximo = _NUMEROS[seccion][k]
        entero = float(serie).is_integer() and float(minimo).is_integer() and float(maximo).is_integer()
        campos.append(c(k, e, "entero" if entero else "decimal", ayuda, minimo=minimo, maximo=maximo, grupo=grupo, defecto=int(serie) if entero else serie))
    for k in aj._l:
        e, huecos = _FRASES[seccion][k]
        ayuda = (tr("Una por línea; se dice una al azar. ") + (tr("Huecos: ") + huecos + "." if huecos.startswith("{") else huecos + "." if huecos else "")).strip()
        campos.append(c(k, e, "textos", ayuda, grupo=tr("Frases")))
    return campos


ESQUEMAS = {
    "ajuste_ceder": {"titulo": _TITULOS["ceder_negocio"], "resumen": lambda d: tr('{get} días para dejar marca').format(get=d.get("dias_minimos", 14)),
                     "campos": _campos("ceder_negocio")},
    "ajuste_robo": {"titulo": _TITULOS["robo_guardias"], "resumen": lambda d: tr('esquinazo a {get} metros').format(get=d.get("huida_metros", 45)),
                    "campos": _campos("robo_guardias")},
    "ajuste_separacion": {"titulo": _TITULOS["separacion"], "resumen": lambda d: tr('divorcio de {get} a {get2} euros').format(get=d.get("abogado_mutuo", 900), get2=d.get("abogado_contencioso", 3500)),
                          "campos": _campos("separacion")},
    "ajuste_contrato_boda": {"titulo": _TITULOS["contrato_boda"], "resumen": lambda d: tr('lo pide un {get} por ciento de las veces').format(get=d.get("prob_propone", 45)),
                             "campos": _campos("contrato_boda")},
    "regimen_matrimonio": {"titulo": tr("Régimen económico del matrimonio"), "resumen": lambda d: str(d.get("nombre", "?")), "campos": [
        c("id", tr("Identificador"), req=True), c("nombre", tr("Nombre"), req=True, ayuda=tr("En minúscula, como gananciales: va detrás de «régimen de».")),
        c("reparto_pct", tr("Por ciento de lo ganado desde la boda que se lleva tu pareja al divorciaros"), "decimal", minimo=0, maximo=100, defecto=50),
        c("casa_pct", tr("Por ciento del valor de la casa en la que vivíais que le compensas"), "decimal", minimo=0, maximo=100, defecto=0),
        c("pension", tr("Puede haber pensión"), "si_no"),
        c("desc", tr("Cómo es"), "largo", tr("Se oye al elegirlo."))]},
    "abogado_divorcio": {"titulo": tr("Abogado de divorcios"), "resumen": lambda d: str(d.get("nombre", "?")), "campos": [
        c("id", tr("Identificador"), req=True), c("nombre", tr("Nombre"), req=True, ayuda=tr("Con su artículo si lo lleva: un abogado de oficio, el Despacho Altamira.")),
        c("coste_pct", tr("Lo que cobra, por ciento del precio de serie"), "decimal", minimo=0, maximo=10000, defecto=100),
        c("dias_pct", tr("Lo que tarda, por ciento de lo de serie"), "decimal", minimo=10, maximo=1000, defecto=100),
        c("reparto_pct", tr("Por ciento de más (o de menos, en negativo) que se lleva tu pareja"), "decimal", tr("Un buen abogado lo baja: −25 deja el reparto en tres cuartos."), minimo=-90, maximo=200, defecto=0),
        c("pension_pct", tr("Pensión, por ciento de la de serie"), "decimal", minimo=0, maximo=1000, defecto=100),
        c("desc", tr("Cómo es"), "largo")]},
}
SECCIONES = [("ceder_negocio", _TITULOS["ceder_negocio"], "ajuste_ceder"), ("robo_guardias", _TITULOS["robo_guardias"], "ajuste_robo"),
             ("separacion", _TITULOS["separacion"], "ajuste_separacion"), ("regimenes_matrimonio", tr("Regímenes económicos del matrimonio"), "regimen_matrimonio"),
             ("abogados_divorcio", tr("Abogados de divorcios"), "abogado_divorcio"), ("contrato_boda", _TITULOS["contrato_boda"], "ajuste_contrato_boda")]


def aplicar(esquemas, secciones):
    esquemas.update(ESQUEMAS)
    pos = next((k for k, x in enumerate(secciones) if x[0] == "congregaciones"), len(secciones) - 1) + 1
    secciones[pos:pos] = SECCIONES
