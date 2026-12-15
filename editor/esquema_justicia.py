"""Esquema del editor para el juicio y la cárcel (versión 1.8.1; data/datos/justicia.json, juego/justicia.py): los números y
las frases, los cargos de una causa, los abogados, los jueces, los juzgados, los presos de Monteferro, sus bandas, los
planes de fuga y las familias que van de visita."""
from juego.i18n import tr
from juego import justicia


def c(k, e, t="texto", ayuda="", **kw):
    d = {"k": k, "e": e, "t": t, "ayuda": ayuda}
    d.update(kw)
    return d


_G_CAUSA = tr("La causa y la fianza")
_G_JUICIO = tr("El juicio")
_G_TESTIGOS = tr("Los testigos")
_G_HORARIO = tr("El horario de la cárcel")
_G_DENTRO = tr("La vida dentro")
_G_FUGA = tr("La fuga")
_G_DESPUES = tr("Después de salir")
_G_ESCENAS = tr("Las escenas")

# clave: (etiqueta, grupo, ayuda, mínimo, máximo)
_NUMEROS = {
    "nivel_juicio": (tr("Nivel de búsqueda desde el que una detención va al juez"), _G_CAUSA, tr("Por debajo, la detención es la de siempre: el calabozo y la multa."), 1, 5),
    "fianza_base": (tr("Fianza de base, en euros"), _G_CAUSA, "", 0, 1000000),
    "fianza_nivel": (tr("Euros más de fianza por cada nivel de búsqueda por encima de dos"), _G_CAUSA, "", 0, 1000000),
    "fianza_pct": (tr("Tanto por ciento de tu dinero que se suma a la fianza"), _G_CAUSA, "", 0, 100),
    "testigos_max": (tr("Testigos, como mucho, en una causa"), _G_CAUSA, "", 0, 10),
    "sumario_dias": (tr("Días hacia atrás de los delitos que entran en la causa"), _G_CAUSA, "", 0, 30),
    "juicio_dias": (tr("Días entre la detención y el juicio"), _G_JUICIO, "", 1, 60),
    "juicio_hora": (tr("Hora del juicio"), _G_JUICIO, "", 0, 23),
    "juicio_margen": (tr("Horas de margen para presentarse"), _G_JUICIO, tr("Pasadas, orden de busca."), 0.25, 12),
    "juicio_abre": (tr("Hora a la que abren los juzgados"), _G_JUICIO, "", 0, 23),
    "rebeldia_estrellas": (tr("Nivel de búsqueda si no vas a tu juicio"), _G_JUICIO, "", 1, 5),
    "rebelde_juicio_dias": (tr("Días hasta el juicio si te cogen o te entregas tras no ir"), _G_JUICIO, "", 1, 30),
    "pena_minima": (tr("Días por debajo de los cuales la pena es una multa"), _G_JUICIO, "", 0.1, 30),
    "pena_max": (tr("Días de prisión, como mucho"), _G_JUICIO, "", 1, 3650),
    "multa_dia": (tr("Euros de multa por cada día de pena, si es una multa"), _G_JUICIO, "", 1, 100000),
    "conformidad_pct": (tr("Lo que queda de la pena si te declaras culpable, por ciento"), _G_JUICIO, "", 1, 100),
    "inocente_pct": (tr("Lo que sube la pena si te declaras inocente y te condenan, por ciento"), _G_JUICIO, "", 100, 300),
    "perdon_pct": (tr("Lo que queda de la pena si pides perdón, por ciento"), _G_JUICIO, "", 1, 100),
    "absolucion_base": (tr("Probabilidad de absolución de base, por ciento"), _G_JUICIO, "", 0, 100),
    "absolucion_testigo": (tr("La que suma cada testigo comprado o asustado"), _G_JUICIO, "", 0, 100),
    "absolucion_prueba": (tr("La que resta cada prueba y cada testigo firme"), _G_JUICIO, "", 0, 100),
    "absolucion_max": (tr("Probabilidad de absolución, como mucho"), _G_JUICIO, "", 0, 100),
    "grave_dias": (tr("Días de condena desde los que el antecedente es grave"), _G_JUICIO, "", 1, 3650),
    "caduca_carcel": (tr("Días más que tarda en caducar un antecedente de cárcel"), _G_JUICIO, "", 0, 3650),
    "confianza_rebaja": (tr("Rebaja de la pena con tu abogado de confianza, por ciento"), _G_JUICIO, tr("El que se contrata por semanas en la vida honrada."), 0, 90),
    "confianza_absolucion": (tr("Lo que suma tu abogado de confianza a la absolución"), _G_JUICIO, "", 0, 90),
    "soborno_testigo": (tr("Euros para comprar a un testigo, por cada nivel de búsqueda"), _G_TESTIGOS, "", 0, 1000000),
    "soborno_pillado": (tr("Probabilidad de que el testigo comprado vaya a la policía, por ciento"), _G_TESTIGOS, "", 0, 100),
    "intimidar_fama": (tr("Fama en la calle que hace falta para asustar a un testigo"), _G_TESTIGOS, "", 0, 100),
    "intimidar_valiente": (tr("Probabilidad de asustar a un testigo valiente, por ciento"), _G_TESTIGOS, "", 0, 100),
    "intimidar_normal": (tr("A uno normal"), _G_TESTIGOS, "", 0, 100),
    "intimidar_miedoso": (tr("A uno miedoso"), _G_TESTIGOS, "", 0, 100),
    "obstruccion_estrellas": (tr("Nivel de búsqueda si el testigo te denuncia"), _G_TESTIGOS, "", 1, 5),
    "juez_nota_pct": (tr("Probabilidad de que en el juicio noten al testigo asustado, por ciento"), _G_TESTIGOS, "", 0, 100),
    "despertar": (tr("Hora del recuento de la mañana"), _G_HORARIO, "", 0, 23),
    "taller_desde": (tr("Hora a la que abre el taller"), _G_HORARIO, "", 0, 23),
    "taller_hasta": (tr("Última hora a la que se entra al taller"), _G_HORARIO, "", 0, 23),
    "patio_desde": (tr("Hora a la que abre el patio"), _G_HORARIO, "", 0, 23),
    "patio_hasta": (tr("Hora a la que cierra el patio"), _G_HORARIO, "", 1, 24),
    "comedor_mediodia": (tr("Hora de la comida"), _G_HORARIO, "", 0, 23),
    "comedor_noche": (tr("Hora de la cena"), _G_HORARIO, "", 0, 23),
    "visita_desde": (tr("Hora a la que empiezan las visitas"), _G_HORARIO, "", 0, 23),
    "visita_hasta": (tr("Hora a la que acaban"), _G_HORARIO, "", 1, 24),
    "visita_dia_a": (tr("Día de visitas, del 1, lunes, al 7, domingo"), _G_HORARIO, tr("Ese día no hay taller."), 1, 7),
    "visita_dia_b": (tr("El otro día de visitas"), _G_HORARIO, "", 1, 7),
    "salida_hora": (tr("Hora a la que sale quien cumple"), _G_HORARIO, "", 0, 23),
    "conducta_inicial": (tr("Conducta al entrar, de 0 a 100"), _G_DENTRO, "", 0, 100),
    "conducta_dia": (tr("Conducta que sube cada día sin problemas"), _G_DENTRO, "", 0, 100),
    "conducta_redencion": (tr("Conducta desde la que se redimen días"), _G_DENTRO, "", 0, 100),
    "redencion_dia": (tr("Días de condena que redime cada día de taller con buena conducta"), _G_DENTRO, "", 0, 5),
    "taller_horas": (tr("Horas de taller"), _G_DENTRO, "", 0.5, 12),
    "taller_paga": (tr("Euros al peculio por cada día de taller"), _G_DENTRO, "", 0, 10000),
    "taller_conducta": (tr("Conducta que sube con el taller"), _G_DENTRO, "", 0, 100),
    "taller_certificado": (tr("Días de taller para el certificado"), _G_DENTRO, tr("Ayuda en las entrevistas de trabajo al salir."), 1, 365),
    "patio_horas": (tr("Horas que se pasan en el patio"), _G_DENTRO, "", 0.25, 12),
    "comedor_horas": (tr("Horas que se pasan en el comedor"), _G_DENTRO, "", 0.25, 6),
    "comedor_animo": (tr("Ánimo que da comer, una vez por comida"), _G_DENTRO, "", 0, 100),
    "charla_confianza": (tr("Confianza que gana una charla con un preso"), _G_DENTRO, "", 0, 100),
    "favor_confianza": (tr("Confianza que gana un favor"), _G_DENTRO, "", 0, 100),
    "favor_riesgo": (tr("Probabilidad de que un funcionario te pille en un favor, por ciento"), _G_DENTRO, "", 0, 100),
    "favor_conducta": (tr("Conducta que pierdes si te pillan"), _G_DENTRO, "", 0, 100),
    "rechazo_confianza": (tr("Confianza que se pierde al negarte a un favor"), _G_DENTRO, "", 0, 100),
    "favor_bueno_dias": (tr("Días redimidos por una ayuda positiva reconocida"), _G_DENTRO, "", 0, 3650),
    "favor_bueno_conducta": (tr("Conducta ganada por una ayuda positiva reconocida"), _G_DENTRO, "", 0, 100),
    "donacion_base_euros": (tr("Euros de referencia de una donación familiar"), _G_DENTRO, "", 1, 10000000),
    "donacion_dias": (tr("Días redimidos por la donación de referencia"), _G_DENTRO, "", 0, 3650),
    "banda_confianza": (tr("Confianza que hace falta para entrar en su banda"), _G_DENTRO, "", 0, 100),
    "fuga_confianza": (tr("Confianza para que te cuente su plan de fuga"), _G_FUGA, "", 0, 100),
    "contacto_confianza": (tr("Confianza para que te deje su contacto para cuando salgas"), _G_DESPUES, "", 0, 100),
    "presos_patio": (tr("Presos en el patio cada día, además de tu compañero de celda"), _G_DENTRO, "", 1, 20),
    "pelea_pct": (tr("Probabilidad de una pelea al salir al patio, por ciento"), _G_DENTRO, "", 0, 100),
    "pelea_banda_extra": (tr("La que se suma si eres de una banda"), _G_DENTRO, "", 0, 100),
    "pelea_ayuda_banda": (tr("Ventaja en el empate si eres de una banda, por ciento"), _G_DENTRO, "", 0, 100),
    "pelea_pillado": (tr("Probabilidad de acabar en aislamiento tras una pelea, por ciento"), _G_DENTRO, "", 0, 100),
    "pelea_conducta": (tr("Conducta que baja una pelea"), _G_DENTRO, "", 0, 100),
    "pelea_dano": (tr("Salud que pierdes si te ganan"), _G_DENTRO, "", 0, 100),
    "pelea_animo": (tr("Ánimo que sube o baja una pelea"), _G_DENTRO, "", 0, 100),
    "aislamiento_dias": (tr("Días de aislamiento"), _G_DENTRO, "", 1, 60),
    "aviso_conducta": (tr("Conducta que sube al llamar al funcionario"), _G_DENTRO, "", 0, 100),
    "aviso_confianza": (tr("Confianza que pierdes con los del patio al llamarle"), _G_DENTRO, "", 0, 100),
    "visita_pct": (tr("Probabilidad de que venga cada visita, por ciento"), _G_DENTRO, "", 0, 100),
    "visita_afinidad_min": (tr("Relación que hace falta para que una amistad venga"), _G_DENTRO, "", 0, 100),
    "visita_animo": (tr("Ánimo que da una visita"), _G_DENTRO, "", 0, 100),
    "visita_afinidad": (tr("Relación que sube una visita"), _G_DENTRO, "", 0, 100),
    "visita_dinero": (tr("Euros que deja la familia en el peculio"), _G_DENTRO, "", 0, 10000),
    "fuga_estrellas": (tr("Nivel de búsqueda tras fugarte"), _G_FUGA, "", 1, 5),
    "fuga_dias_extra": (tr("Días más de condena por la fuga"), _G_FUGA, tr("Si sale mal, o si te cogen después."), 0, 3650),
    "fugado_control_pct": (tr("Probabilidad cada día de que una patrulla te reconozca, por ciento"), _G_FUGA, "", 0, 100),
    "fugado_estrellas": (tr("Nivel de búsqueda si te reconoce"), _G_FUGA, "", 1, 5),
    "contacto_llamada_pct": (tr("Probabilidad cada día de que te llame un contacto, por ciento"), _G_DESPUES, "", 0, 100),
    "encargo_dias": (tr("Días entre un encargo y el siguiente de un contacto"), _G_DESPUES, "", 0, 60),
    "contacto_lealtad": (tr("Lealtad con la que entra en tu banda"), _G_DESPUES, "", 0, 100),
    "estigma_dias": (tr("Días tras salir en que la cárcel pesa en las entrevistas de trabajo"), _G_DESPUES, "", 0, 3650),
    "estigma_prestigio": (tr("Prestigio de más que te piden mientras tanto"), _G_DESPUES, "", 0, 100),
    "seg_corto": (tr("Segundos reales de un momento corto de una escena"), _G_ESCENAS, tr("Con Intro se pasa antes."), 0.5, 60),
    "seg_medio": (tr("Segundos de un momento normal"), _G_ESCENAS, "", 0.5, 60),
    "seg_largo": (tr("Segundos de un momento largo"), _G_ESCENAS, "", 0.5, 120),
}
_DECIMALES = ("juicio_margen", "pena_minima", "redencion_dia", "taller_horas", "patio_horas", "comedor_horas", "seg_corto", "seg_medio", "seg_largo")
_FRASES = {
    "frases_calabozo": (tr("La noche en el calabozo"), "{comisaria}"), "frases_guardia_entrada": (tr("Juez de guardia: la espera"), ""),
    "frases_guardia_juez": (tr("Juez de guardia: lee el atestado"), "{juez}"), "frases_guardia_cargos": (tr("Juez de guardia: los cargos"), "{cargos}"),
    "frases_guardia_fianza": (tr("Juez de guardia: la fianza"), "{fianza}, {dia}, {hora} y {juzgado}"), "frases_fianza_pagada": (tr("Pagas la fianza"), ""),
    "frases_preventiva": (tr("Prisión provisional"), ""), "frases_abogado": (tr("Un abogado se hace cargo"), "{abogado}"),
    "frases_recordatorio": (tr("El aviso de la víspera del juicio"), "{hora} y {juzgado}"), "frases_recordatorio_hoy": (tr("El aviso del día del juicio"), "{hora}, {juzgado} y {tope}"),
    "frases_rebeldia": (tr("No fuiste a tu juicio"), ""), "frases_rebelde_detenido": (tr("Te detienen con orden de busca"), ""),
    "frases_revocada": (tr("Te detienen esperando juicio: fianza revocada"), ""), "frases_testigo_vio": (tr("Lo que dice un testigo en comisaría"), "{n} y {que}"),
    "frases_soborno_ok": (tr("Compras a un testigo"), "{n}"), "frases_soborno_pillado": (tr("El testigo comprado va a la policía"), "{n}"),
    "frases_intimidar_ok": (tr("Asustas a un testigo"), "{n}"), "frases_intimidar_no": (tr("El testigo no se asusta y te denuncia"), "{n}"),
    "frases_juicio_entrada": (tr("Juicio: la sala"), ""), "frases_juicio_juez": (tr("Juicio: se abre la sesión"), "{juez}"),
    "frases_juicio_fiscal": (tr("Juicio: la acusación"), "{fiscal}, {cargos} y {pide}"), "frases_juicio_pruebas": (tr("Juicio: las pruebas"), ""),
    "frases_testigo_firme": (tr("Juicio: un testigo declara"), "{n} y {que}"), "frases_testigo_sobornado": (tr("Juicio: el testigo comprado"), "{n}"),
    "frases_testigo_asustado": (tr("Juicio: el testigo asustado"), "{n}"), "frases_juez_nota": (tr("Juicio: lo notan"), "{juez}"),
    "frases_juicio_declarar": (tr("Juicio: ¿cómo se declara?"), "{juez}"), "frases_culpable": (tr("Juicio: culpable"), ""),
    "frases_inocente": (tr("Juicio: inocente"), ""), "frases_silencio": (tr("Juicio: no dices nada"), ""), "frases_ultima": (tr("Juicio: la última palabra"), ""),
    "frases_perdon": (tr("Juicio: pides perdón"), ""), "frases_sentencia_absuelto": (tr("Sentencia: absuelto"), "{juez}"),
    "frases_sentencia_condena": (tr("Sentencia: prisión"), "{juez} y {dias}"), "frases_sentencia_multa": (tr("Sentencia: multa"), "{juez} y {euros}"),
    "frases_sentencia_cumplida": (tr("La condena ya está cumplida con la provisional"), ""), "frases_fianza_devuelta": (tr("Te devuelven la fianza"), "{euros}"),
    "frases_ingreso": (tr("El ingreso en la cárcel, momento a momento"), ""), "frases_ingreso_dani": (tr("Dani vuelve a Monteferro"), ""),
    "frases_ingreso_otra": (tr("Vuelves a la cárcel"), ""), "frases_celda": (tr("Tu compañero de celda"), "{n}, {apodo} y {desc}"),
    "frases_despertar": (tr("El recuento de la mañana"), ""), "frases_dormir": (tr("La noche en la celda"), ""), "frases_esperar": (tr("Esperar en la celda"), "{hora}"),
    "frases_patio": (tr("Sales al patio"), ""), "frases_comedor": (tr("El comedor"), ""), "frases_comedor_postre": (tr("Te piden el postre"), "{n}"),
    "frases_taller": (tr("El taller"), ""), "frases_taller_paga": (tr("Lo que cobras en el taller"), "{euros}"), "frases_certificado": (tr("El certificado del taller"), ""),
    "frases_favor_pillado": (tr("Te pillan en un favor"), ""), "frases_pelea_provoca": (tr("Te provocan en el patio"), "{n}"),
    "frases_pelea_gana": (tr("Ganas la pelea"), "{n}"), "frases_pelea_pierde": (tr("Pierdes la pelea"), "{n}"),
    "frases_pelea_funcionarios": (tr("Llegan los funcionarios"), ""), "frases_aislamiento": (tr("Aislamiento"), "{dias}"),
    "frases_aviso_funcionario": (tr("Llamas al funcionario"), "{n}"), "frases_apartarte": (tr("Te apartas"), "{n}"), "frases_banda": (tr("Entras en una banda"), "{n} y {banda}"),
    "frases_visita_nadie": (tr("No viene nadie"), ""), "frases_visita_entrada": (tr("El locutorio"), ""), "frases_visita_pareja": (tr("Viene tu pareja"), "{n}"),
    "frases_visita_amigo": (tr("Viene una amistad"), "{n}"), "frases_visita_familia": (tr("Viene tu familia, si no tiene frases propias"), "{n}"),
    "frases_visita_dinero": (tr("La familia te deja dinero"), "{euros}"), "frases_redencion": (tr("Días redimidos"), "{dias}"),
    "frases_salida": (tr("La salida"), ""), "frases_salida_dani": (tr("La salida de Dani"), ""), "frases_fuga_alarma": (tr("La alarma de la fuga"), ""),
    "frases_fuga_exito": (tr("La fuga sale bien"), ""), "frases_fuga_fracaso": (tr("La fuga sale mal"), "{dias}"), "frases_fugado_control": (tr("Una patrulla te reconoce"), ""),
    "frases_entrega": (tr("Te entregas"), ""), "frases_contacto_llama": (tr("Te llama un contacto de la cárcel"), "{n}"),
    "frases_contacto_banda": (tr("Un contacto entra en tu banda"), "{n} y {banda}"), "frases_contacto_encargo": (tr("Un contacto te pasa un encargo"), "{n}"),
    "frases_estigma": (tr("En la entrevista de trabajo, al saber que vienes de la cárcel"), ""),
}


def _campos_ajuste():
    campos = [c("id", tr("Identificador"), req=True, defecto="general", ayuda=tr("Déjalo en general: solo se usa el primero."))]
    for k, serie in justicia.AJ._n.items():
        e, grupo, ayuda, minimo, maximo = _NUMEROS[k]
        campos.append(c(k, e, "decimal" if k in _DECIMALES else "entero", ayuda, minimo=minimo, maximo=maximo, grupo=grupo,
                        defecto=int(serie) if float(serie).is_integer() else serie))
    for k in justicia.AJ._l:
        e, huecos = _FRASES[k]
        campos.append(c(k, e, "textos", (tr("Una por línea; se dice una al azar. ") + (tr("Huecos: ") + huecos + "." if huecos else "")).strip(), grupo=tr("Frases")))
    return campos


TIPOS_CARGO = [("resistencia", tr("Resistencia: por cada nivel de búsqueda")), ("delitos", tr("Los delitos que te vieron: por cada punto de búsqueda")),
               ("armas", tr("Armas requisadas: por cada una")), ("mercancia", tr("Mercancía: por cada unidad")), ("robados", tr("Objetos robados: por cada uno")),
               ("helicoptero", tr("Helicópteros derribados: por cada uno")), ("obstruccion", tr("Comprar a un testigo")), ("amenazas", tr("Amenazar a un testigo")),
               ("rebeldia", tr("No ir al juicio")), ("fuga", tr("La fuga"))]
OFICIOS = [("", tr("Ninguno")), ("fuga", tr("Tiene un plan de fuga")), ("encargos", tr("Fuera, pasa encargos")), ("banda", tr("Fuera, entraría en tu banda"))]
GENEROS = [("h", tr("Hombre: módulo de hombres")), ("m", tr("Mujer: módulo de mujeres"))]

ESQUEMAS = {
    "ajuste_justicia": {"titulo": tr("El juicio y la cárcel: números y frases"),
                        "resumen": lambda d: tr('juicio desde el nivel {n}, fianza de {f} euros').format(n=d.get("nivel_juicio", 3), f=d.get("fianza_base", 400)),
                        "campos": _campos_ajuste()},
    "cargo_justicia": {"titulo": tr("Cargo de una causa"), "resumen": lambda d: tr('{get}: {get2} días').format(get=d.get("id", "?"), get2=d.get("dias", 1)), "campos": [
        c("id", tr("De qué es"), "opcion", tr("Cada cargo sale de algo que el juego sabe: no se pueden inventar otros, pero sí cambiar cómo se llaman y cuánto pesan."), ops=TIPOS_CARGO, req=True),
        c("nombre", tr("Cómo lo dice la fiscal"), req=True, ayuda=tr("Hueco: {n}, el nivel, la cuenta o lo que sea.")),
        c("dias", tr("Días de pena, por cada uno"), "decimal", minimo=0, maximo=3650, defecto=1),
        c("prueba", tr("La prueba que lo sostiene"), "largo", tr("Se lee en el juicio. Hueco: {n}. Sin valor, no hay prueba."))]},
    "abogado": {"titulo": tr("Abogado"), "resumen": lambda d: tr('{get}: {get2} euros').format(get=d.get("nombre", "?"), get2=d.get("precio", 0)), "campos": [
        c("id", tr("Identificador"), req=True, ayuda=tr("El de oficio debe llamarse oficio y costar cero: es el de Escape.")),
        c("nombre", tr("Nombre, con su artículo"), req=True),
        c("precio", tr("Lo que cobra por la causa, en euros"), "entero", minimo=0, maximo=10000000),
        c("rebaja", tr("Lo que rebaja la pena, por ciento"), "decimal", minimo=0, maximo=90),
        c("absolucion", tr("Lo que suma a la absolución, por ciento"), "decimal", minimo=0, maximo=90),
        c("desc", tr("Cómo es"), "largo", tr("Se oye con F1 al elegirle.")),
        c("defensa", tr("Lo que dice en el juicio"), "textos", tr("Una por línea; se dice una al azar. Hueco: {juez}."))]},
    "juez": {"titulo": tr("Juez"), "resumen": lambda d: tr('{get}: {get2} por ciento').format(get=d.get("nombre", "?"), get2=d.get("factor", 100)), "campos": [
        c("id", tr("Identificador"), req=True), c("nombre", tr("Nombre, con su tratamiento"), req=True, ayuda=tr("Como doña Elena Castro.")),
        c("genero", tr("Género"), "opcion", ops=[("h", tr("Hombre")), ("m", tr("Mujer"))]),
        c("factor", tr("Dureza: la pena, por ciento"), "decimal", tr("Con 100, lo que dicen los cargos; con más, más dura."), minimo=10, maximo=300, defecto=100),
        c("desc", tr("Cómo es"), "largo")]},
    "juzgado": {"titulo": tr("Juzgados"), "resumen": lambda d: str(d.get("nombre", "?")), "campos": [
        c("id", tr("Identificador"), req=True),
        c("lugar", tr("Lugar del mapa"), "ref", tr("Un lugar que ya está en el mapa. Al entrar, abre los juzgados."), ref="lugar", req=True),
        c("nombre", tr("Cómo se dice"), req=True, ayuda=tr("Con su artículo: los Juzgados de Puerto Bravo."))]},
    "preso": {"titulo": tr("Preso de Monteferro"), "resumen": lambda d: tr('{get}, {get2}').format(get=d.get("nombre", "?"), get2=d.get("apodo", "")), "campos": [
        c("id", tr("Identificador"), req=True), c("nombre", tr("Nombre y apellido"), req=True), c("apodo", tr("Apodo, con su artículo"), ayuda=tr("Como el Abuelo.")),
        c("genero", tr("Módulo"), "opcion", ops=GENEROS, defecto="h"),
        c("caracter", tr("Carácter, en una palabra")), c("banda", tr("Banda de la cárcel"), ayuda=tr("El identificador de una de Bandas de la cárcel, o nada.")),
        c("oficio", tr("Lo que puede hacer por ti"), "opcion", ops=OFICIOS),
        c("desc", tr("Cómo es"), "largo"),
        c("charla", tr("Lo que cuenta"), "textos", tr("Una por línea. Huecos: {apodo} y {n}, su nombre.")),
        c("favores", tr("Los favores que pide"), "textos", tr("Una por línea. Hueco: {apodo}.")),
        c("favores_positivos", tr("Ayudas positivas autorizadas"), "lista", sub="favor_positivo"),
        c("conoce", tr("Personaje al que ya conoce"), ayuda=tr("Como dani: le toca de compañero de celda y le saluda con lo de abajo.")),
        c("reencuentro", tr("Lo que dice al volver a verle"), "textos")]},
    "favor_positivo": {"titulo": tr("Ayuda positiva en prisión"), "resumen": lambda d: d.get("texto", d.get("id", "")), "campos": [
        c("id", tr("Identificador"), req=True),
        c("tipo", tr("Tipo de ayuda"), "opcion", req=True, ops=[("trabajo", tr("Trabajo útil")), ("donacion", tr("Donación para una familia"))]),
        c("texto", tr("Petición del preso"), "largo", req=True),
        c("destinatario", tr("Destinatario de la donación"), ayuda=tr("Una persona de la familia fuera de la prisión; no es un préstamo ni un soborno."))]},
    "banda_carcel": {"titulo": tr("Banda de la cárcel"), "resumen": lambda d: str(d.get("nombre", "?")), "campos": [
        c("id", tr("Identificador"), req=True), c("nombre", tr("Nombre"), req=True), c("desc", tr("Qué controla"), "largo"),
        c("rival", tr("Banda rival"), ayuda=tr("El identificador de otra banda de la cárcel."))]},
    "plan_fuga": {"titulo": tr("Plan de fuga"), "resumen": lambda d: str(d.get("nombre", "?")), "campos": [
        c("id", tr("Identificador"), req=True), c("nombre", tr("Cómo se llama, con su artículo"), req=True),
        c("preso", tr("Preso que lo propone"), ayuda=tr("El identificador de un preso con el oficio de fuga.")),
        c("desc", tr("En qué consiste"), "largo"),
        c("pasos", tr("Pasos"), "lista", tr("Se viven en orden; en cada uno se elige una de sus opciones."), sub="paso_fuga", req=True)]},
    "paso_fuga": {"titulo": tr("Paso de la fuga"), "resumen": lambda d: str(d.get("texto", ""))[:70], "campos": [
        c("texto", tr("Lo que pasa"), "largo", tr("Hueco: {apodo}."), req=True),
        c("opciones", tr("Opciones"), "lista", tr("Dos o tres. Echarse atrás se añade sola."), sub="opcion_fuga", req=True)]},
    "opcion_fuga": {"titulo": tr("Opción del paso"), "resumen": lambda d: str(d.get("texto", ""))[:70], "campos": [
        c("texto", tr("Lo que eliges"), req=True), c("riesgo", tr("Probabilidad de que salga mal, por ciento"), "decimal", minimo=0, maximo=100, defecto=20),
        c("bien", tr("Lo que se cuenta si sale bien"), "largo"), c("mal", tr("Lo que se cuenta si sale mal"), "largo")]},
    "familia_carcel": {"titulo": tr("Familia que va de visita"), "resumen": lambda d: str(d.get("nombre", "?")), "campos": [
        c("id", tr("Identificador"), req=True),
        c("personaje", tr("Personaje"), ayuda=tr("Como dani: solo para ese personaje. Sin valor, para quien no tenga la suya.")),
        c("nombre", tr("Quién es, con su artículo"), req=True, ayuda=tr("Como tu tía Encarna.")),
        c("frases", tr("Lo que pasa en la visita"), "textos")]},
}
SECCIONES = [("justicia", tr("El juicio y la cárcel: números y frases"), "ajuste_justicia"), ("cargos_justicia", tr("Cargos de una causa"), "cargo_justicia"),
             ("abogados", tr("Abogados"), "abogado"), ("jueces", tr("Jueces"), "juez"), ("juzgados", tr("Juzgados"), "juzgado"),
             ("presos", tr("Presos de Monteferro"), "preso"), ("bandas_carcel", tr("Bandas de la cárcel"), "banda_carcel"),
             ("planes_fuga", tr("Planes de fuga"), "plan_fuga"), ("familias_carcel", tr("Familias que van de visita a la cárcel"), "familia_carcel")]


def aplicar(esquemas, secciones):
    esquemas.update(ESQUEMAS)
    pos = next((k for k, x in enumerate(secciones) if x[0] == "congregaciones"), len(secciones) - 1) + 1
    secciones[pos:pos] = SECCIONES
