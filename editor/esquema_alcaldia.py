"""Esquema del editor para ser alcalde o alcaldesa (1.8.4, issue 87; data/datos/alcaldia.json y juego/alcaldia.py): los
números y las frases, las localidades con alcaldía, los grupos de vecinos que votan, las promesas del programa, las
partidas del presupuesto, las ordenanzas que llevas al pleno, las obras, las crisis, los asuntos del despacho, la
corrupción, los delitos de un cargo público, las preguntas de la prensa y los sitios de los mítines."""
import re

from juego.i18n import tr
from juego import alcaldia


def c(k, e, t="texto", ayuda="", **kw):
    d = {"k": k, "e": e, "t": t, "ayuda": ayuda}
    d.update(kw)
    return d


_P = tr("Por ciento.")
_E = tr("En euros.")
_D = tr("Días de juego.")
_F = tr("Multiplicador: 1 es lo de serie.")

_G_PRES = tr("Presentarse")
_G_CAMP = tr("La campaña")
_G_SUCIA = tr("La campaña sucia")
_G_GOB = tr("Gobernar")
_G_PLENO = tr("El pleno")
_G_OBRAS = tr("Las obras")
_G_ASUN = tr("Asuntos y crisis")
_G_CORR = tr("La corrupción")
_G_TIT = tr("La moción y el títere")

# clave: (etiqueta, grupo, ayuda, mínimo, máximo)
_NUMEROS = {
    "antecedentes_peso_max": (tr("Peso de los antecedentes que deja presentarse"), _G_PRES, tr("Con más, no te dejan registrar la candidatura."), 0, 100),
    "experiencia_prestigio": (tr("Prestigio que te rebajan por cada mandato cumplido"), _G_PRES, "", 0, 100),
    "experiencia_apoyo": (tr("Apoyo de más por cada mandato cumplido"), _G_PRES, "", 0, 100),
    "fianza_devuelve_pct": (tr("Votos que hacen falta para que te devuelvan la fianza"), _G_PRES, _P, 0, 100),
    "firmas_paradas": (tr("Paradas de la misión de recoger firmas"), _G_PRES, "", 1, 20),
    "firmas_euros": (tr("Lo que cuesta cada firma pagada a una gestoría"), _G_PRES, _E, 0, 10000),
    "firmas_falsas_pct": (tr("Firmas pagadas que salen falsas"), _G_PRES, _P, 0, 100),
    "firmas_banda": (tr("Firmas que trae cada miembro de tu banda"), _G_PRES, "", 0, 1000),
    "apoyo_base": (tr("Opinión de partida de cada grupo de vecinos"), _G_CAMP, tr("De 0 a 100."), 0, 100),
    "apoyo_prestigio": (tr("Lo que pesa tu prestigio en esa opinión"), _G_CAMP, "", 0, 10),
    "apoyo_factor": (tr("Lo que pesa la opinión de los grupos en los votos"), _G_CAMP, "", 0, 10),
    "grupo_ciudad_factor": (tr("Lo que pesa cómo te llevas con los grupos de la ciudad"), _G_CAMP, "", 0, 10),
    "programa_max": (tr("Promesas que caben en tu programa"), _G_CAMP, "", 1, 10),
    "programa_factor": (tr("Lo que pesan las promesas en los grupos"), _G_CAMP, _F, 0, 10),
    "mitin_puntos": (tr("Opinión que mueve un mitin"), _G_CAMP, "", 0, 100),
    "mitin_horas": (tr("Horas que dura un mitin"), _G_CAMP, "", 0, 24),
    "puerta_puntos": (tr("Opinión que mueve una tarde de puerta en puerta"), _G_CAMP, "", 0, 100),
    "puerta_horas": (tr("Horas de puerta en puerta"), _G_CAMP, "", 0, 24),
    "radio_factor": (tr("Lo que pesa la entrevista en la radio"), _G_CAMP, _F, 0, 10),
    "debate_factor": (tr("Lo que pesa el debate"), _G_CAMP, _F, 0, 10),
    "debate_rival": (tr("Apoyo que pierde o gana cada rival en el debate"), _G_CAMP, "", 0, 100),
    "periodista_prob": (tr("Probabilidad de una pregunta de la prensa cada día de campaña"), _G_CAMP, _P, 0, 100),
    "periodista_silencio": (tr("Apoyo que pierdes si no contestas a la prensa"), _G_CAMP, "", 0, 100),
    "facil": (tr("Multiplicador de la campaña fácil"), _G_CAMP, tr("Sobre la opinión de los rivales: por debajo de 1, lo tienes más fácil."), 0.1, 10),
    "dificil": (tr("Multiplicador de la campaña difícil"), _G_CAMP, "", 0.1, 10),
    "promesa_cumplida": (tr("Apoyo por cada promesa cumplida al repetir"), _G_CAMP, "", 0, 100),
    "promesa_rota": (tr("Apoyo que quita cada promesa sin cumplir"), _G_CAMP, "", 0, 100),
    "rivales": (tr("Rivales en las elecciones de una localidad"), _G_CAMP, tr("En Puerto Bravo, los de la política municipal."), 1, 6),
    "comprar_euros": (tr("Lo que cuesta comprar votos"), _G_SUCIA, _E, 0, 1000000),
    "comprar_puntos": (tr("Apoyo que dan los votos comprados"), _G_SUCIA, "", 0, 100),
    "comprar_pillado": (tr("Probabilidad de que te pillen comprando votos"), _G_SUCIA, _P, 0, 100),
    "trapos_euros": (tr("Lo que cobra el informante de los trapos sucios"), _G_SUCIA, _E, 0, 1000000),
    "trapos_ok": (tr("Probabilidad de que traiga algo que sirva"), _G_SUCIA, _P, 0, 100),
    "trapos_puntos": (tr("Apoyo que pierde el rival"), _G_SUCIA, "", 0, 100),
    "trapos_pillado": (tr("Probabilidad de que se sepa que fuiste tú"), _G_SUCIA, _P, 0, 100),
    "banda_min": (tr("Miembros de banda que hacen falta para presionar un barrio"), _G_SUCIA, "", 1, 50),
    "banda_puntos": (tr("Apoyo que da la presión de tu banda"), _G_SUCIA, "", 0, 100),
    "banda_pillado": (tr("Probabilidad de que te pillen presionando"), _G_SUCIA, _P, 0, 100),
    "pillado_estrellas": (tr("Estrellas de búsqueda si te pillan"), _G_SUCIA, "", 0, 5),
    "arcas_dias": (tr("Días de presupuesto que hay en las arcas al empezar"), _G_GOB, "", 0, 365),
    "gasto_fijo_pct": (tr("Gasto fijo de cada día"), _G_GOB, tr("Por ciento del presupuesto: sueldos, luz y lo de siempre."), 0, 200),
    "deuda_dias": (tr("Días de presupuesto en números rojos que aguantan los bancos"), _G_GOB, "", 0, 365),
    "olvido_pct": (tr("Lo que vuelve cada día la opinión de los grupos hacia su punto de reposo"), _G_GOB, _P, 0, 100),
    "reposo": (tr("Punto de reposo de la opinión"), _G_GOB, tr("De 0 a 100."), 0, 100),
    "prestigio_dia": (tr("Prestigio de cada día de buen gobierno"), _G_GOB, "", 0, 10),
    "aprobacion_alta": (tr("Aprobación desde la que se te alaba"), _G_GOB, _P, 0, 100),
    "aprobacion_baja": (tr("Aprobación por debajo de la cual se te critica"), _G_GOB, _P, 0, 100),
    "encuesta_dias": (tr("Días entre encuestas"), _G_GOB, _D, 1, 365),
    "pleno_aviso": (tr("Días entre llevar algo al pleno y votarlo"), _G_PLENO, _D, 0, 60),
    "pleno_afinidad": (tr("Aprobación que hace falta para que la oposición vote a favor"), _G_PLENO, _P, 0, 100),
    "pleno_ruido": (tr("Votos que cambian al azar en un pleno"), _G_PLENO, "", 0, 25),
    "negociar_euros": (tr("Lo que cuesta un pacto con la oposición"), _G_PLENO, _E, 0, 1000000),
    "negociar_votos": (tr("Votos que da un pacto"), _G_PLENO, "", 0, 25),
    "negociar_grupo": (tr("Opinión que gana el grupo del pacto"), _G_PLENO, "", 0, 100),
    "sobornar_euros": (tr("Lo que cobra cada concejal sobornado"), _G_PLENO, _E, 0, 1000000),
    "sobornar_pillado": (tr("Probabilidad de que un soborno salga a la luz"), _G_PLENO, _P, 0, 100),
    "sobornar_max": (tr("Concejales que se pueden sobornar por pleno"), _G_PLENO, "", 0, 25),
    "convencer_prob": (tr("Probabilidad de convencer a los indecisos"), _G_PLENO, _P, 0, 100),
    "convencer_votos": (tr("Votos que dan los indecisos convencidos"), _G_PLENO, "", 0, 25),
    "obra_barata_coste": (tr("Lo que cuesta la empresa barata"), _G_OBRAS, tr("Por ciento de lo que cuesta la honrada."), 1, 100),
    "obra_barata_defecto": (tr("Probabilidad de que la obra barata salga mal"), _G_OBRAS, _P, 0, 100),
    "mordida_pct": (tr("Mordida que te da la empresa"), _G_OBRAS, tr("Por ciento del coste de la obra."), 0, 100),
    "obra_ver_dias": (tr("Días que adelanta una obra si vas a verla"), _G_OBRAS, _D, 0, 30),
    "obra_ver_pillar": (tr("Probabilidad de ver los fallos de la obra barata al visitarla"), _G_OBRAS, _P, 0, 100),
    "obra_reparar_pct": (tr("Lo que cuesta reparar una obra mal hecha"), _G_OBRAS, tr("Por ciento del coste de la obra."), 0, 200),
    "obras_max": (tr("Obras a la vez"), _G_OBRAS, "", 1, 10),
    "asuntos_normal": (tr("Asuntos al día, de serie"), _G_ASUN, "", 0, 10),
    "asuntos_muchos": (tr("Asuntos al día, con muchos"), _G_ASUN, "", 0, 10),
    "asuntos_pocos": (tr("Asuntos al día, con pocos"), _G_ASUN, "", 0, 10),
    "asuntos_max": (tr("Asuntos pendientes, como mucho"), _G_ASUN, "", 1, 20),
    "asunto_plazo": (tr("Días que tienes para decidir un asunto"), _G_ASUN, _D, 0, 30),
    "crisis_normal": (tr("Probabilidad de una crisis cada día, de serie"), _G_ASUN, _P, 0, 100),
    "crisis_a_menudo": (tr("Y con crisis a menudo"), _G_ASUN, _P, 0, 100),
    "crisis_pocas": (tr("Y con pocas crisis"), _G_ASUN, _P, 0, 100),
    "crisis_plazo": (tr("Días que tienes para decidir en una crisis"), _G_ASUN, _D, 0, 30),
    "servicio_ahorro": (tr("Lo que ahorra en una crisis tener ese servicio reforzado"), _G_ASUN, _P, 0, 100),
    "inv_baja": (tr("Lo que se enfría la investigación cada día sin corrupción"), _G_CORR, "", 0, 100),
    "inv_rumor": (tr("Investigación desde la que hay rumores"), _G_CORR, tr("De 0 a 100."), 0, 100),
    "inv_periodista": (tr("Investigación desde la que te llama un periodista"), _G_CORR, tr("De 0 a 100."), 0, 100),
    "inv_juez": (tr("Investigación desde la que se abre una causa"), _G_CORR, tr("De 0 a 100."), 0, 100),
    "riesgo_alto": (tr("Multiplicador con el riesgo de corrupción alto"), _G_CORR, "", 0.1, 10),
    "riesgo_bajo": (tr("Multiplicador con el riesgo bajo"), _G_CORR, "", 0.1, 10),
    "periodista_soborno": (tr("Lo que pide el periodista por callar"), _G_CORR, _E, 0, 1000000),
    "periodista_pillado": (tr("Probabilidad de que el periodista te grabe"), _G_CORR, _P, 0, 100),
    "periodista_baja": (tr("Investigación que baja si el periodista calla"), _G_CORR, "", 0, 100),
    "causa_dias": (tr("Días hasta el juicio"), _G_CORR, _D, 0, 60),
    "causa_aprobacion": (tr("Aprobación que pierdes al abrirse la causa"), _G_CORR, "", 0, 100),
    "inhabilitacion_dias": (tr("Días de inhabilitación si no hay juicio"), _G_CORR, _D, 0, 3650),
    "multa_corrupcion": (tr("Multa si no hay juicio"), _G_CORR, _E, 0, 10000000),
    "corrupcion_estrellas": (tr("Estrellas de búsqueda al condenarte"), _G_CORR, "", 0, 5),
    "mocion_aprobacion": (tr("Aprobación por debajo de la cual la oposición presenta una moción"), _G_TIT, _P, 0, 100),
    "mocion_prob": (tr("Probabilidad de la moción cada día, con la aprobación baja"), _G_TIT, _P, 0, 100),
    "mocion_soborno": (tr("Lo que cobra cada concejal por firmar tu moción"), _G_TIT, _E, 0, 1000000),
    "mocion_pillado": (tr("Probabilidad de que se sepa"), _G_TIT, _P, 0, 100),
    "titere_hilo": (tr("Lo que sube cada día el hilo que lleva hasta ti"), _G_TIT, "", 0, 100),
    "titere_aviso": (tr("Hilo desde el que alguien empieza a atar cabos"), _G_TIT, tr("De 0 a 100."), 0, 100),
    "titere_caer": (tr("Hilo con el que cae el títere"), _G_TIT, tr("De 0 a 100."), 1, 1000),
    "titere_informante": (tr("Lo que cobra el informante de un alcalde"), _G_TIT, _E, 0, 1000000),
    "titere_informante_ok": (tr("Probabilidad de que sepa algo"), _G_TIT, _P, 0, 100),
    "titere_corte": (tr("Hilo que baja al cortar con el títere"), _G_TIT, "", 0, 100),
    "dv_dia": (tr("Doble vida que sube cada día en el cargo"), _G_GOB, tr("Con fama de crimen."), 0, 100),
    "dv_fama_min": (tr("Fama de crimen desde la que hay doble vida"), _G_GOB, "", 0, 1000),
    "dv_corrupcion": (tr("Doble vida que suma cada corrupción"), _G_CORR, "", 0, 100),
    "dv_aprobacion": (tr("Lo que pesa la aprobación en la doble vida"), _G_GOB, "", 0, 10),
}
_DECIMALES = {"apoyo_prestigio", "apoyo_factor", "grupo_ciudad_factor", "programa_factor", "radio_factor", "debate_factor", "facil", "dificil", "prestigio_dia",
              "asuntos_normal", "asuntos_muchos", "asuntos_pocos", "crisis_pocas", "inv_baja", "riesgo_alto", "riesgo_bajo", "titere_hilo", "dv_dia", "dv_aprobacion"}
_LISTAS = {
    "tipos_localidad": (tr("Tipos de mapa que tienen alcaldía"), tr("Uno por línea: ciudad, pueblo. Las épocas pasadas no tienen.")),
    "niveles_txt": (tr("Cómo se dicen los niveles del presupuesto"), tr("Cinco, de menos a más.")),
    "secretos_alcalde": (tr("Secretos que puede tener un alcalde para chantajearle"), tr("Uno por línea; va detrás del nombre.")),
}
_FRASES = {
    "frases_registro": tr("Al registrar la candidatura"), "frases_firmas_mision": tr("Al empezar a recoger firmas"), "frases_firmas_ok": tr("En cada parada de firmas"),
    "frases_firmas_pagadas": tr("Al pagar firmas"), "frases_firmas_falsas": tr("Si salen firmas falsas"), "frases_firmas_banda": tr("Cuando tu banda trae firmas"),
    "frases_campana_tuya": tr("Al empezar tu campaña"), "frases_mitin_ir": tr("Al convocar un mitin"), "frases_mitin": tr("En el mitin"),
    "frases_mitin_bien": tr("Si el mitin sale bien"), "frases_mitin_mal": tr("Si sale mal"), "frases_mitin_tibio": tr("Si ni bien ni mal"),
    "frases_puerta": tr("Puerta a puerta"), "frases_radio": tr("Al empezar la entrevista en la radio"), "frases_debate": tr("Al empezar el debate"),
    "frases_debate_fin": tr("Al acabar el debate"), "frases_debate_bien": tr("Si ganas el debate"), "frases_debate_mal": tr("Si lo pierdes"),
    "frases_periodista": tr("Pregunta de la prensa por el móvil"), "frases_periodista_silencio": tr("Si no contestas a la prensa"),
    "frases_comprar": tr("Al comprar votos"), "frases_pillado": tr("Si te pillan en la campaña sucia"), "frases_trapos_ok": tr("Si los trapos sucios sirven"),
    "frases_trapos_no": tr("Si no sirven"), "frases_banda": tr("Cuando tu banda presiona un barrio"), "frases_ganas": tr("Al ganar con mayoría"),
    "frases_ganas_minoria": tr("Al ganar en minoría"), "frases_reelegid": tr("Al repetir en el cargo"), "frases_pierdes": tr("Al perder"),
    "frases_concejal": tr("Si entras de concejal en la oposición"), "frases_fianza_vuelve": tr("Al devolverte la fianza"), "frases_fianza_pierde": tr("Al perder la fianza"),
    "frases_npc_elecciones": tr("Elecciones de otra localidad, en las noticias"), "frases_despacho": tr("Al entrar en el despacho"),
    "frases_asunto_movil": tr("Asunto que llega al móvil"), "frases_crisis": tr("Al empezar una crisis"), "frases_crisis_sola": tr("Si nadie decide en una crisis"),
    "frases_obra_empieza": tr("Al contratar una obra"), "frases_obra_fin": tr("Al inaugurar una obra"), "frases_obra_defecto": tr("Si la obra barata sale mal"),
    "frases_obra_ver": tr("Al visitar las obras"), "frases_obra_pillas": tr("Si ves los fallos en la visita"), "frases_mordida": tr("Al cobrar la mordida"),
    "frases_pleno_propuesta": tr("Al llevar algo al pleno"), "frases_pleno_tuyo": tr("En la votación de tu propuesta"), "frases_negociar": tr("Al pactar con la oposición"),
    "frases_convencer_ok": tr("Si convences a los indecisos"), "frases_convencer_no": tr("Si no"), "frases_soborno_ok": tr("Al sobornar concejales"),
    "frases_soborno_pillado": tr("Si un soborno sale a la luz"), "frases_encuesta": tr("Encuesta"), "frases_muro_bien": tr("En El Muelle, si gobiernas bien"),
    "frases_muro_mal": tr("En El Muelle, si gobiernas mal"), "frases_deuda": tr("Con las arcas en números rojos"), "frases_rumor": tr("Rumor de corrupción"),
    "frases_periodista_inv": tr("Un periodista investiga tus sobres"), "frases_periodista_pagado": tr("El periodista calla por dinero"),
    "frases_periodista_pagado_mal": tr("El periodista te graba"), "frases_periodista_niegas": tr("Lo niegas todo"), "frases_limpiarte": tr("Al dejar la corrupción"),
    "frases_causa": tr("Al abrirse una causa contra ti"), "frases_causa_sin_juicio": tr("Condena sin juicio (con la justicia apagada)"),
    "frases_absuelto": tr("Absolución"), "frases_condenado": tr("Condena"), "frases_cese_dimision": tr("Al dimitir"), "frases_cese_mocion": tr("Al perder una moción de censura"),
    "frases_cese_elecciones": tr("Al dejar el cargo por las elecciones"), "frases_cese_condena": tr("Al dejar el cargo por la condena"),
    "frases_titere_ok": tr("El alcalde se vuelve tu títere"), "frases_titere_denuncia": tr("El alcalde te denuncia"),
    "frases_titere_secreto_ok": tr("El informante sabe algo del alcalde"), "frases_titere_secreto_no": tr("No sabe nada"),
    "frases_mocion_compra": tr("Al comprar una firma para tu moción"), "frases_mocion_ok": tr("Al prosperar tu moción"),
    "frases_titere_aviso": tr("Alguien ata cabos con tu títere"), "frases_titere_cae": tr("Cae tu títere"), "frases_titere_corte": tr("Al cortar con tu títere"),
    "frases_inauguracion_sin_ti": tr("Se termina una obra de otro gobierno"),
}


def _huecos(k):
    hs = sorted(set(re.findall(r"\{[a-z]+\}", " ".join(alcaldia.AJ._l.get(k, [])))))
    return tr("Una por línea; se dice una al azar.") + (" " + tr("Huecos: ") + ", ".join(hs) + "." if hs else "")


def _campos_ajuste():
    campos = [c("id", tr("Identificador"), req=True, defecto="general", ayuda=tr("Déjalo en general: solo se usa el primero."))]
    for k, serie in alcaldia.AJ._n.items():
        e, grupo, ayuda, minimo, maximo = _NUMEROS[k]
        campos.append(c(k, e, "decimal" if k in _DECIMALES else "entero", ayuda, minimo=minimo, maximo=maximo, grupo=grupo,
                        defecto=int(serie) if float(serie).is_integer() else serie))
    for k in alcaldia.AJ._l:
        if k in _LISTAS:
            e, ayuda = _LISTAS[k]
            campos.append(c(k, e, "textos", ayuda, grupo=tr("Listas")))
        else:
            campos.append(c(k, _FRASES[k], "textos", _huecos(k), grupo=tr("Frases")))
    return campos


_GRUPOS_AYUDA = tr("Identificador del grupo de vecinos (los de la sección de grupos de la alcaldía) y lo que cambia su opinión de ti.")
TARIFA = tr("Identificador de la tarifa (vida.json): autobus, tranvia, cura_punto, multa_estrella...")


def _efectos(con_grupos=True):
    """Los campos de lo que cambia en la ciudad, comunes a promesas, ordenanzas, obras, corrupción y las decisiones."""
    out = [
        c("patrullas", tr("Patrullas de policía de más"), "decimal", tr("Negativo: menos."), minimo=-10, maximo=10, grupo=tr("Efectos")),
        c("cierre_bares", tr("Horas que cambia el cierre de los bares"), "decimal", tr("Negativo: cierran antes."), minimo=-6, maximo=6, grupo=tr("Efectos")),
        c("trafico", tr("Tráfico de más en la localidad"), "decimal", tr("Negativo: menos coches."), minimo=-10, maximo=10, grupo=tr("Efectos")),
        c("peatones", tr("Peatones de más"), "decimal", tr("Negativo: menos gente por la calle."), minimo=-10, maximo=10, grupo=tr("Efectos")),
        c("impuestos", tr("Impuestos"), "decimal", _F, minimo=0, maximo=10, grupo=tr("Efectos")),
        c("licencias", tr("Precio de las licencias"), "decimal", _F, minimo=0, maximo=10, grupo=tr("Efectos")),
        c("precios", tr("Precios de las tiendas"), "decimal", _F, minimo=0, maximo=10, grupo=tr("Efectos")),
        c("ingresos", tr("Ingresos de las arcas"), "decimal", _F, minimo=0, maximo=10, grupo=tr("Efectos")),
        c("camaras_puerto", tr("Cámaras en el puerto"), "si_no", grupo=tr("Efectos")),
        c("camaras", tr("Tipos de lugar que tienen cámara"), "textos", tr("Uno por línea: banco, joyeria, tienda..."), grupo=tr("Efectos")),
        c("tarifas", tr("Tarifas que cambian"), "lista", tr("Factor de cada tarifa: 0,8 es un 20 por ciento más barata."), sub="factor_alcaldia",
          como_dicc=("clave", "valor"), grupo=tr("Efectos")),
        c("limpieza", tr("Limpieza del agua"), "decimal", tr("Puntos que suben o bajan en la zona de mar de la localidad."), minimo=-100, maximo=100, grupo=tr("Efectos")),
    ]
    if con_grupos:
        out.append(c("grupos", tr("Opinión de los grupos"), "lista", _GRUPOS_AYUDA, sub="peso_alcaldia", como_dicc=("clave", "valor"), grupo=tr("Efectos")))
    return out


def _decision():
    return [c("texto", tr("Texto de la opción"), req=True),
            c("resultado", tr("Lo que se dice al elegirla"), "largo", tr("Sin nada: «Hecho» y el texto.")),
            c("arcas", tr("Euros que entran o salen de las arcas"), "entero", tr("Negativo: gasto."), minimo=-10000000, maximo=10000000),
            c("aprobacion", tr("Opinión de todos los vecinos"), "decimal", tr("Suma o resta a todos los grupos."), minimo=-100, maximo=100),
            c("euros", tr("Euros para ti"), "entero", tr("Lo que te llevas en el bolsillo."), minimo=-10000000, maximo=10000000),
            c("prestigio", tr("Prestigio entre los vecinos"), "decimal", minimo=-100, maximo=100),
            c("investigacion", tr("Investigación que sube"), "decimal", tr("La corrupción que deja rastro."), minimo=0, maximo=100),
            c("delito", tr("Delito, si sube la investigación"), "ref", ref="delito_alcaldia"),
            c("servicio", tr("Servicio que abarata la decisión"), "ref", tr("Si esa partida del presupuesto está reforzada, cuesta menos."), ref="partida_alcaldia"),
            c("dias", tr("Días que duran los efectos"), "entero", tr("Sin días, los efectos de la ciudad no se aplican."), minimo=0, maximo=365),
            c("sonido", tr("Sonido al elegirla"))] + _efectos()


ESQUEMAS = {
    "ajuste_alcaldia": {"titulo": tr("La alcaldía: números y frases"), "resumen": lambda d: tr("Programa de {n} promesas").format(n=d.get("programa_max", 3)),
                        "campos": _campos_ajuste()},
    "factor_alcaldia": {"titulo": tr("Factor de una tarifa"), "resumen": lambda d: f"{d.get('clave', '?')}: {d.get('valor', '?')}", "campos": [
        c("clave", tr("Tarifa"), req=True, ayuda=TARIFA), c("valor", tr("Factor"), "decimal", req=True, defecto=1.0, minimo=0, maximo=100)]},
    # En el presupuesto se suma la variación por nivel a 1, a diferencia del factor directo de una ordenanza.
    "tarifa_nivel_alcaldia": {"titulo": tr("Tarifas de cada nivel"), "resumen": lambda d: f"{d.get('clave', '?')}: {d.get('valor', '?')}", "campos": [
        c("clave", tr("Tarifa"), req=True, ayuda=TARIFA),
        c("valor", tr("Cantidad por nivel"), "decimal", req=True, defecto=0, minimo=-1, maximo=100)]},
    "peso_alcaldia": {"titulo": tr("Grupo de vecinos"), "resumen": lambda d: f"{d.get('clave', '?')}: {d.get('valor', '?')}", "campos": [
        c("clave", tr("Grupo"), "ref", ref="grupo_alcaldia", req=True), c("valor", tr("Cantidad"), "decimal", req=True, defecto=1, minimo=-1000, maximo=1000)]},
    "persona_alcaldia": {"titulo": tr("Persona"), "resumen": lambda d: d.get("nombre", "?"), "campos": [
        c("nombre", tr("Nombre"), req=True), c("genero", tr("Género"), "opcion", ops=[("h", tr("Hombre")), ("m", tr("Mujer"))], defecto="h"),
        c("programa", tr("Programa (el de la política municipal)"), ayuda=tr("continuidad, mano_dura, turismo, puerto..."))]},
    "cumple_alcaldia": {"titulo": tr("Cómo se cumple"), "resumen": lambda d: d.get("obra") or d.get("ordenanza") or "", "campos": [
        c("obra", tr("Con la obra"), "ref", ref="obra_alcaldia"), c("ordenanza", tr("O con la ordenanza"), "ref", ref="ordenanza_alcaldia")]},
    "localidad_alcaldia": {"titulo": tr("Localidad con alcaldía"), "resumen": lambda d: tr("{id}: {n} concejales").format(id=d.get("id", "?"), n=d.get("concejales", "?")), "campos": [
        c("id", tr("Mapa"), req=True, ayuda=tr("El identificador del mapa. «_ciudad» y «_pueblo» son las plantillas de las localidades sin entrada.")),
        c("politica", tr("Su política la lleva la política municipal"), "si_no", tr("Solo Puerto Bravo: sus elecciones y su pleno son los de la política municipal.")),
        c("despacho", tr("Lugar del ayuntamiento"), "ref", tr("Donde se registra la candidatura y está el despacho."), ref="lugar"),
        c("concejales", tr("Concejales del pleno"), "entero", minimo=1, maximo=99, defecto=9),
        c("prestigio", tr("Prestigio que piden para presentarse"), "entero", minimo=0, maximo=100, defecto=30),
        c("firmas", tr("Firmas que piden"), "entero", minimo=0, maximo=100000, defecto=40),
        c("fianza", tr("Fianza"), "entero", _E, minimo=0, maximo=10000000, defecto=400),
        c("presupuesto", tr("Presupuesto de cada día"), "entero", _E, minimo=0, maximo=10000000, defecto=1200),
        c("sueldo", tr("Tu sueldo de cada día en el cargo"), "entero", _E, minimo=0, maximo=1000000, defecto=50),
        c("alcalde", tr("Quien manda al empezar"), "objeto", tr("Sin nada, alguien al azar."), sub="persona_alcaldia"),
        c("secretaria", tr("Tu secretaria o secretario"), "objeto", tr("Sin nada, se elige al azar."), sub="persona_alcaldia"),
        c("grupos", tr("Peso de cada grupo de vecinos"), "lista", tr("Cuánto vota cada grupo aquí."), sub="peso_alcaldia", como_dicc=("clave", "valor"))]},
    "grupo_alcaldia": {"titulo": tr("Grupo de vecinos"), "resumen": lambda d: d.get("nombre", "?"), "campos": [
        c("id", tr("Identificador"), req=True), c("nombre", tr("Nombre"), req=True, ayuda=tr("Con su artículo: los pescadores.")),
        c("grupo_ciudad", tr("Grupo de la ciudad con el que se lleva"), ayuda=tr("El de los grupos de la ciudad: así lo que haces en la calle cuenta en sus votos."))]},
    "promesa_alcaldia": {"titulo": tr("Promesa del programa"), "resumen": lambda d: d.get("nombre", "?"), "campos": [
        c("id", tr("Identificador"), req=True), c("nombre", tr("Nombre"), req=True, ayuda=tr("En minúscula: bajar los impuestos.")),
        c("lema", tr("Lema")), c("cumple", tr("Cómo se cumple"), "objeto", tr("Al repetir, suma si la cumpliste y resta si no."), sub="cumple_alcaldia")] + _efectos()},
    "partida_alcaldia": {"titulo": tr("Partida del presupuesto"), "resumen": lambda d: d.get("nombre", "?"), "campos": [
        c("id", tr("Identificador"), req=True), c("nombre", tr("Nombre"), req=True),
        c("tipo", tr("Tipo"), "opcion", ops=[("ingreso", tr("De ingreso")), ("servicio", tr("De servicio"))], defecto="ingreso"),
        c("ingresos_nivel", tr("Ingresos de cada nivel"), "decimal", tr("Por ciento del presupuesto."), minimo=-100, maximo=100),
        c("coste_nivel", tr("Coste de cada nivel"), "decimal", tr("Por ciento del presupuesto."), minimo=-100, maximo=100),
        c("limpieza_nivel", tr("Limpieza del agua de cada nivel, al día"), "decimal", minimo=-100, maximo=100),
        c("efectos_nivel", tr("Efectos de cada nivel"), "lista", tr("patrullas, peatones, trafico... o impuestos y licencias (0,1 es un 10 por ciento más)."),
          sub="efecto_alcaldia", como_dicc=("clave", "valor")),
        c("tarifas_nivel", tr("Tarifas de cada nivel"), "lista", tr("0,15 es un 15 por ciento más cara por nivel."), sub="tarifa_nivel_alcaldia", como_dicc=("clave", "valor")),
        c("grupos_nivel", tr("Opinión de los grupos por nivel, cada día"), "lista", "", sub="peso_alcaldia", como_dicc=("clave", "valor"))]},
    "efecto_alcaldia": {"titulo": tr("Efecto"), "resumen": lambda d: f"{d.get('clave', '?')}: {d.get('valor', '?')}", "campos": [
        c("clave", tr("Efecto"), "opcion", ops=[(k, k) for k in alcaldia.SUMAN + alcaldia.MULTIPLICAN], req=True, defecto="patrullas"),
        c("valor", tr("Cantidad por nivel"), "decimal", req=True, defecto=1, minimo=-100, maximo=100)]},
    "ordenanza_alcaldia": {"titulo": tr("Ordenanza de la alcaldía"), "resumen": lambda d: d.get("nombre", "?"), "campos": [
        c("id", tr("Identificador"), req=True), c("nombre", tr("Nombre"), req=True, ayuda=tr("Con su artículo: la calle peatonal del centro.")),
        c("lema", tr("Lema")), c("dias", tr("Días que está en vigor"), "entero", minimo=1, maximo=3650, defecto=20)] + _efectos()},
    "obra_alcaldia": {"titulo": tr("Obra"), "resumen": lambda d: tr("{n}: {e} euros, {d} días").format(n=d.get("nombre", "?"), e=d.get("coste", "?"), d=d.get("dias", "?")), "campos": [
        c("id", tr("Identificador"), req=True), c("nombre", tr("Nombre"), req=True, ayuda=tr("Con su artículo: un parque nuevo.")),
        c("desc", tr("Descripción"), "largo"), c("coste", tr("Coste"), "entero", _E, minimo=0, maximo=100000000, defecto=10000),
        c("dias", tr("Días que tarda"), "entero", minimo=1, maximo=365, defecto=3),
        c("requiere", tr("Tipos de lugar que tiene que haber"), "textos", tr("Uno por línea; con uno basta. Sin nada, vale en cualquier sitio.")),
        c("concejales_min", tr("Solo en localidades con estos concejales, como poco"), "entero", tr("Para separar las obras de ciudad de las de pueblo."), minimo=0, maximo=99),
        c("concejales_max", tr("Y como mucho"), "entero", minimo=0, maximo=99)] + _efectos()},
    "decision_alcaldia": {"titulo": tr("Opción"), "resumen": lambda d: d.get("texto", "")[:70], "campos": _decision()},
    "crisis_alcaldia": {"titulo": tr("Crisis"), "resumen": lambda d: d.get("nombre", "?"), "campos": [
        c("id", tr("Identificador"), req=True), c("nombre", tr("Nombre"), req=True, ayuda=tr("Con su artículo: el temporal.")),
        c("texto", tr("Lo que pasa"), "largo", req=True), c("sonido", tr("Sonido")),
        c("grupo", tr("Solo donde pesa este grupo"), "ref", ref="grupo_alcaldia"),
        c("requiere", tr("Solo donde hay estos tipos de lugar"), "textos"),
        c("opciones", tr("Opciones"), "lista", sub="decision_alcaldia", req=True),
        c("ignorar", tr("La que pasa si nadie decide"), "entero", tr("Contando desde 0."), minimo=0, maximo=10)]},
    "asunto_alcaldia": {"titulo": tr("Asunto del despacho"), "resumen": lambda d: d.get("texto", "?")[:70], "campos": [
        c("id", tr("Identificador"), req=True), c("texto", tr("El asunto"), "largo", req=True),
        c("movil", tr("Llega también al móvil"), "si_no"),
        c("grupo", tr("Solo donde pesa este grupo"), "ref", ref="grupo_alcaldia"),
        c("requiere", tr("Solo donde hay estos tipos de lugar"), "textos"),
        c("opciones", tr("Opciones"), "lista", sub="decision_alcaldia", req=True),
        c("ignorar", tr("La que pasa si no decides a tiempo"), "entero", tr("Contando desde 0."), minimo=0, maximo=10)]},
    "corrupcion_alcaldia": {"titulo": tr("Corrupción"), "resumen": lambda d: d.get("nombre", "?"), "campos": [
        c("id", tr("Identificador"), req=True), c("nombre", tr("Lo que haces"), req=True), c("desc", tr("Descripción"), "largo"),
        c("requiere", tr("Hace falta"), "opcion", ops=[("", tr("Nada")), ("banda", tr("Tener banda"))], defecto=""),
        c("euros", tr("Euros de una vez"), "entero", minimo=0, maximo=100000000), c("euros_dia", tr("Euros cada día"), "entero", minimo=0, maximo=10000000),
        c("arcas_dia", tr("Lo que cuesta a las arcas cada día"), "entero", minimo=0, maximo=10000000),
        c("investigacion", tr("Investigación de una vez"), "decimal", minimo=0, maximo=100),
        c("investigacion_dia", tr("Investigación cada día"), "decimal", minimo=0, maximo=100),
        c("delito", tr("Delito"), "ref", ref="delito_alcaldia", req=True)] + _efectos(False)},
    "delito_alcaldia": {"titulo": tr("Delito de un cargo público"), "resumen": lambda d: tr("{n}: {d} días").format(n=d.get("nombre", "?"), d=d.get("dias", "?")), "campos": [
        c("id", tr("Identificador"), req=True), c("nombre", tr("Nombre"), req=True, ayuda=tr("En minúscula; nombres propios del juego, no los de ninguna ley.")),
        c("dias", tr("Días de cárcel"), "decimal", minimo=0, maximo=3650, defecto=5),
        c("inhabilitacion", tr("Días de inhabilitación"), "entero", minimo=0, maximo=36500, defecto=60)]},
    "respuesta_alcaldia": {"titulo": tr("Respuesta"), "resumen": lambda d: d.get("texto", "")[:70], "campos": [
        c("texto", tr("Respuesta"), req=True), c("fuerza", tr("Cómo de buena es"), "decimal", tr("En el debate, cuánto suma para ganarlo; negativo, resta."), minimo=-10, maximo=10),
        c("apoyo", tr("Apoyo de más"), "decimal", minimo=-100, maximo=100),
        c("grupos", tr("Opinión de los grupos"), "lista", "", sub="peso_alcaldia", como_dicc=("clave", "valor"))]},
    "pregunta_alcaldia": {"titulo": tr("Pregunta de la prensa"), "resumen": lambda d: d.get("texto", "?")[:70], "campos": [
        c("id", tr("Identificador"), req=True),
        c("tipo", tr("Dónde se hace"), "opcion", ops=[("radio", tr("Entrevista en la radio")), ("debate", tr("Debate")), ("periodista", tr("Periodista por el móvil"))], defecto="radio"),
        c("texto", tr("Pregunta"), req=True), c("respuestas", tr("Respuestas"), "lista", sub="respuesta_alcaldia", req=True)]},
    "escenario_alcaldia": {"titulo": tr("Sitio para un mitin"), "resumen": lambda d: d.get("nombre", "?"), "campos": [
        c("id", tr("Identificador"), req=True), c("nombre", tr("Nombre"), req=True, ayuda=tr("Con su artículo: la plaza.")),
        c("tipos", tr("Tipos de lugar"), "textos", tr("Uno por línea: el primer lugar de la localidad de uno de estos tipos."), req=True),
        c("grupos", tr("Lo que cuenta ahí cada grupo"), "lista", tr("Multiplicador: 1,5 es que ese grupo escucha más ahí."), sub="peso_alcaldia", como_dicc=("clave", "valor"))]},
}
# Lo que apunta a otra sección de la alcaldía (un grupo, un delito, una obra...) se escribe con su identificador: el
# catálogo del editor no tiene listas de estas secciones, y así un mod puede apuntar también a lo que añade él.
ESQUEMAS["peso_alcaldia"]["campos"][0] = c("clave", tr("Grupo"), req=True, ayuda=tr("El identificador de un grupo de vecinos: comerciantes, pescadores..."))
for _esq in ESQUEMAS.values():
    for _cp in _esq["campos"]:
        if _cp["t"] == "ref" and str(_cp.get("ref", "")).endswith("_alcaldia"):
            _cp["ayuda"] = (_cp["ayuda"] + " " if _cp["ayuda"] else "") + tr("Su identificador, el de su sección de la alcaldía.")
            _cp["t"] = "texto"
            _cp.pop("ref")

SECCIONES = [("alcaldia", tr("La alcaldía: números y frases"), "ajuste_alcaldia"),
             ("localidades_alcaldia", tr("La alcaldía: localidades"), "localidad_alcaldia"),
             ("grupos_alcaldia", tr("La alcaldía: grupos de vecinos"), "grupo_alcaldia"),
             ("promesas_alcaldia", tr("La alcaldía: promesas del programa"), "promesa_alcaldia"),
             ("partidas_alcaldia", tr("La alcaldía: partidas del presupuesto"), "partida_alcaldia"),
             ("ordenanzas_alcaldia", tr("La alcaldía: ordenanzas"), "ordenanza_alcaldia"),
             ("obras_alcaldia", tr("La alcaldía: obras"), "obra_alcaldia"),
             ("crisis_alcaldia", tr("La alcaldía: crisis"), "crisis_alcaldia"),
             ("asuntos_alcaldia", tr("La alcaldía: asuntos del despacho"), "asunto_alcaldia"),
             ("corrupcion_alcaldia", tr("La alcaldía: corrupción"), "corrupcion_alcaldia"),
             ("delitos_alcaldia", tr("La alcaldía: delitos de un cargo público"), "delito_alcaldia"),
             ("preguntas_alcaldia", tr("La alcaldía: preguntas de la prensa"), "pregunta_alcaldia"),
             ("escenarios_alcaldia", tr("La alcaldía: sitios de los mítines"), "escenario_alcaldia")]


def aplicar(esquemas, secciones):
    esquemas.update(ESQUEMAS)
    pos = next((k for k, x in enumerate(secciones) if x[0] == "ordenanzas_poder"), len(secciones) - 1) + 1
    secciones[pos:pos] = SECCIONES
