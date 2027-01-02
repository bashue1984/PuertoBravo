"""Esquema del editor para el tiempo con los tuyos y contigo (data/datos/cursos_vacaciones.json): las vacaciones del trabajo
(juego/vacaciones.py), el colegio y el instituto por cursos, con sus preguntas (juego/cursos.py), y los viajes en familia
(juego/viaje_familia.py)."""
from juego.i18n import tr
from juego import cursos, vacaciones, viaje_familia


def c(k, e, t="texto", ayuda="", **kw):
    d = {"k": k, "e": e, "t": t, "ayuda": ayuda}
    d.update(kw)
    return d


_UNA = tr("Una por línea; se dice una al azar.")
_PCT = tr("Por ciento.")
_NOTA = tr("Puntos sobre diez.")
_DIAS = tr("En días del juego.")
_EUR = tr("En euros.")
_HN = tr("Huecos: {n}, su nombre; {o} cambia si es chico o chica, y {h:uno|una} también.")
_HV = tr("Huecos: {destino}, {pareja}; {n} es uno de tus hijos, y {o} o {h:uno|una} cambian si es chico o chica; {p:uno|una}, lo mismo con tu pareja. Las frases que nombran a quien no va no salen.")
_ETAPAS = tr("Una por línea: bebe, nino o adolescente. Vacío, cualquiera.")

_G_DIAS, _G_JEFE, _G_CANSA = tr("Los días que ganas"), tr("La respuesta del jefe"), tr("Descansar y cansarse")
_G_NOTAS, _G_REPASO, _G_HIJO, _G_TUYO, _G_SIRVE = tr("Las notas de tus hijos"), tr("Repasar y examinarse"), tr("Lo que pasa después"), tr("Tu instituto"), tr("Para qué sirve el título")
_G_PRECIO, _G_EFECTO, _G_ALLI = tr("Lo que cuesta"), tr("Lo que deja el viaje"), tr("El viaje")

# clave: (etiqueta, grupo, ayuda, mínimo, máximo)
_NUM_VAC = {
    "dias_periodo": (tr("Días que da cada periodo cumplido"), _G_DIAS, "", 0, 10), "antiguedad_cada": (tr("Periodos para ganar más días"), _G_DIAS, tr("Cada cuántos periodos sube lo que ganas."), 1, 100),
    "antiguedad_suma": (tr("Días que suma cada subida"), _G_DIAS, "", 0, 10), "dias_periodo_tope": (tr("Máximo de días por periodo"), _G_DIAS, "", 0, 10),
    "saldo_tope": (tr("Máximo de días que se acumulan"), _G_DIAS, "", 1, 200), "generosas_pct": (tr("Con vacaciones generosas, días que ganas"), _G_DIAS, _PCT, 0, 1000),
    "estrictas_pct": (tr("Con vacaciones estrictas, días que ganas"), _G_DIAS, _PCT, 0, 1000),
    "negar_alta_pct": (tr("Que se niegue en temporada alta"), _G_JEFE, _PCT, 0, 100), "negar_avisos_pct": (tr("Lo que suma cada aviso que llevas"), _G_JEFE, _PCT, 0, 100),
    "negar_exigente": (tr("Lo que suma un jefe exigente"), _G_JEFE, _PCT, 0, 100), "negar_paciente": (tr("Lo que resta un jefe paciente"), _G_JEFE, _PCT, 0, 100),
    "negar_merito": (tr("Lo que resta cada mérito"), _G_JEFE, _PCT, 0, 100), "negar_sindicato": (tr("Lo que resta estar en el sindicato"), _G_JEFE, _PCT, 0, 100),
    "negar_cortas_pct": (tr("Con uno o dos días, parte de esa probabilidad"), _G_JEFE, _PCT, 0, 100), "insistir_pct": (tr("Que ceda si insistes"), _G_JEFE, _PCT, 0, 100),
    "insistir_merito": (tr("Lo que suma cada mérito al insistir"), _G_JEFE, _PCT, 0, 100), "insistir_animo": (tr("Ánimo que pierdes si no cede"), _G_JEFE, "", 0, 100),
    "buscar_dias": (tr("Días en los que busca otra fecha"), _G_JEFE, _DIAS, 1, 200),
    "animo_dia": (tr("Ánimo por día de vacaciones"), _G_CANSA, "", 0, 100), "nota_periodo_fuera": (tr("Calidad de un periodo entero de vacaciones"), _G_CANSA, tr("De 0 a 100, como la de los turnos."), 0, 100),
    "cansancio_periodos": (tr("Periodos seguidos hasta cansarse"), _G_CANSA, "", 1, 100), "cansancio_calidad": (tr("Calidad que pierdes por cada periodo de más"), _G_CANSA, tr("Con cero, no hay cansancio."), 0, 100),
    "cansancio_tope": (tr("Máximo de calidad que pierdes"), _G_CANSA, "", 0, 100), "cansancio_animo": (tr("Ánimo que pierdes al cansarte"), _G_CANSA, "", 0, 100),
    "finiquito_pct": (tr("Lo que te pagan por los días que quedan al irte"), _G_DIAS, _PCT, 0, 1000),
}
_FR_VAC = {
    "temporada_alta": (tr("Temporada alta de cada empleo"), tr("El empleo y su estación, separados por una barra: hosteleria|verano. Uno por línea.")),
    "frases_si": (tr("El jefe dice que sí"), "{jefe}"), "frases_no_alta": (tr("Que no, por temporada alta"), "{jefe}"), "frases_no_avisos": (tr("Que no, por tus avisos"), "{jefe}"),
    "frases_otra": (tr("Te ofrece otra fecha"), "{cuando}"), "frases_insistir_si": (tr("Insistes y cede"), "{jefe}"), "frases_insistir_no": (tr("Insistes y no cede"), "{jefe}"),
    "frases_empiezan": (tr("Empiezan"), "{vuelta}, {ultimo}"), "frases_acaban": tr("El último día"), "frases_devuelto": tr("Has trabajado estando de vacaciones"),
    "frases_gana": (tr("Ganas días"), "{dias}"), "frases_cansancio": (tr("Estás cansado"), "{n}"), "frases_finiquito": (tr("Te pagan los que quedaban"), "{dias}, {euros}"),
}
_NUM_CUR = {
    "edad_primero": (tr("Edad a la que empiezan primero"), _G_NOTAS, tr("En años."), 3, 17), "nota_aprobado": (tr("Nota para aprobar"), _G_NOTAS, _NOTA, 0, 10),
    "base": (tr("Nota de partida"), _G_NOTAS, _NOTA, 0, 10), "base_estudios": (tr("Lo que suman sus estudios al máximo"), _G_NOTAS, _NOTA, 0, 10),
    "aptitud": (tr("Lo que se les da mejor o peor"), _G_NOTAS, tr("Puntos arriba o abajo en cada asignatura, fijos para cada hijo."), 0, 10), "azar": (tr("Suerte del día"), _G_NOTAS, _NOTA, 0, 10),
    "falta": (tr("Lo que resta cada falta"), _G_NOTAS, _NOTA, 0, 10), "suave": (tr("Lo que suma la opción suave"), _G_NOTAS, _NOTA, 0, 10), "exigente": (tr("Lo que resta la opción exigente"), _G_NOTAS, _NOTA, 0, 10),
    "nota_buena": (tr("Nota media para la enhorabuena"), _G_NOTAS, _NOTA, 0, 10), "recuperacion_mas": (tr("Lo que suma ir a la recuperación"), _G_NOTAS, _NOTA, 0, 10),
    "pendientes_max": (tr("Asignaturas suspendidas con las que se pasa"), _G_NOTAS, "", 0, 10),
    "repaso_punto": (tr("Lo que suma cada acierto repasando"), _G_REPASO, _NOTA, 0, 10), "repaso_tope": (tr("Máximo que suma repasar una asignatura"), _G_REPASO, _NOTA, 0, 10),
    "repaso_telefono_pct": (tr("Lo que vale repasar por teléfono"), _G_REPASO, _PCT, 0, 100), "repaso_preguntas": (tr("Preguntas de cada repaso"), _G_REPASO, "", 1, 10),
    "repaso_minutos": (tr("Minutos que dura un repaso"), _G_REPASO, "", 1, 600), "repaso_carino": (tr("Cariño que gana repasando"), _G_REPASO, "", 0, 100), "repaso_estudios": (tr("Estudios que gana repasando"), _G_REPASO, "", 0, 100),
    "examen_preguntas": (tr("Preguntas de cada asignatura en un examen"), _G_REPASO, "", 1, 10), "examen_peso_pct": (tr("Lo que pesa el examen que hacéis juntos"), _G_REPASO, _PCT, 0, 100),
    "buena_estudios": (tr("Estudios que suma un buen curso"), _G_HIJO, "", 0, 100), "suspenso_estudios": (tr("Estudios que resta suspender"), _G_HIJO, "", 0, 100),
    "repetir_animo": (tr("Ánimo que pierdes si se repite"), _G_HIJO, "", 0, 100), "repetir_carino": (tr("Cariño que pierde si repite"), _G_HIJO, "", 0, 100),
    "titulo_animo": (tr("Ánimo que te da su título"), _G_HIJO, "", 0, 100), "titulo_carino": (tr("Cariño que gana con su título"), _G_HIJO, "", 0, 100),
    "adulto_precio": (tr("Pagarle el instituto para adultos"), _G_HIJO, _EUR, 0, 1000000), "adulto_dias": (tr("Días que tarda en sacárselo"), _G_HIJO, _DIAS, 1, 500),
    "adulto_estudios": (tr("Estudios con los que se da por titulado a un hijo ya mayor"), _G_HIJO, tr("De 0 a 100. Solo en partidas de antes."), 0, 100),
    "propio_precio": (tr("Matrícula de cada curso"), _G_TUYO, _EUR, 0, 1000000), "propio_clases": (tr("Clases de cada curso"), _G_TUYO, "", 1, 50), "clase_horas": (tr("Horas de una clase"), _G_TUYO, "", 0.5, 12),
    "examen_horas": (tr("Horas de un examen"), _G_TUYO, "", 0.5, 12), "prep_apuntes": (tr("Lo que prepara tomar apuntes"), _G_TUYO, _NOTA, 0, 10), "prep_preguntar": (tr("Lo que prepara preguntar"), _G_TUYO, _NOTA, 0, 10),
    "prep_charlar": (tr("Lo que prepara charlar"), _G_TUYO, _NOTA, 0, 10), "prep_dormir": (tr("Lo que prepara dormirse"), _G_TUYO, _NOTA, 0, 10), "prep_pizarra": (tr("Lo que prepara acertar en la pizarra"), _G_TUYO, _NOTA, 0, 10),
    "pizarra_pct": (tr("Que te saquen a la pizarra"), _G_TUYO, _PCT, 0, 100), "prep_repaso": (tr("Lo que prepara un repaso"), _G_TUYO, _NOTA, 0, 10), "prep_repite_pct": (tr("Preparación que conservas al repetir"), _G_TUYO, _PCT, 0, 100),
    "examen_propio_pct": (tr("Lo que pesa el examen en tu nota"), _G_TUYO, _PCT, 0, 100), "recuperar_dias": (tr("Días hasta la recuperación"), _G_TUYO, _DIAS, 0, 100), "propio_sueno": (tr("Sueño que da una clase"), _G_TUYO, "", 0, 100),
    "propio_animo": (tr("Ánimo que te da tu título"), _G_TUYO, "", 0, 100), "propio_prestigio": (tr("Prestigio que te da tu título"), _G_TUYO, "", 0, 100),
    "uni_descuento": (tr("Rebaja en la universidad"), _G_SIRVE, _PCT, 0, 100), "sesiones_menos": (tr("Sesiones menos en los títulos de academia"), _G_SIRVE, "", 0, 20),
    "merito_inicial": (tr("Méritos al firmar un contrato fijo"), _G_SIRVE, "", 0, 10), "plus_nomina": (tr("Lo que sube la nómina"), _G_SIRVE, _PCT, 0, 100),
}
_FR_CUR = {
    "ocupaciones_titulo": (tr("De mayores, lo que pide el título"), tr("Identificadores de en qué anda un hijo adulto, uno por línea: universidad.")), "nombres_profesores": (tr("Quién da clase en tu instituto"), tr("Nombres, uno por línea.")),
    "frases_empieza": (tr("Empieza el colegio"), "{curso}"), "frases_pasa": (tr("Pasa de curso"), "{curso}, {media}"), "frases_pasa_bien": (tr("Pasa con buenas notas"), "{curso}, {media}"),
    "frases_suspende": (tr("Suspende algo"), "{asigs}"), "frases_recupera": (tr("Aprueba la recuperación"), "{curso}"), "frases_pendiente": (tr("Pasa con algo pendiente"), "{curso}, {asigs}"),
    "frases_repite": (tr("Repite"), "{curso}"), "frases_titulo": (tr("Se saca el título"), "{media}"), "frases_sin_titulo": (tr("Cumple los dieciocho sin el título"), "{curso}"), "frases_examen_hoy": tr("Hoy se examina"),
    "frases_repaso_entra": tr("Empezáis a repasar"), "frases_repaso_telefono": tr("Repasáis por teléfono"), "frases_repaso_bien": tr("Aciertas repasando"), "frases_repaso_mal": (tr("Fallas repasando"), "{buena}"),
    "frases_repaso_fin": tr("Acabáis de repasar"), "frases_examen_entra": tr("Empieza su examen"), "frases_examen_fin": tr("Entrega su examen"),
    "frases_adulto_paga": (tr("Le pagas el instituto para adultos"), "{dias}"), "frases_adulto_titulo": tr("Se lo saca de mayor"),
    "frases_clase_entra": (tr("Empieza tu clase"), "{profesor}, {asignatura}"), "frases_apuntes": (tr("Tomas apuntes"), "{profesor}"), "frases_preguntar": (tr("Preguntas"), "{profesor}"), "frases_charlar": tr("Charlas"),
    "frases_dormir": tr("Te duermes"), "frases_pizarra": (tr("A la pizarra"), "{profesor}"), "frases_pizarra_bien": (tr("Aciertas en la pizarra"), "{profesor}"), "frases_pizarra_mal": (tr("Fallas en la pizarra"), "{profesor}, {buena}"),
    "frases_clase_fin": tr("Acaba la clase"), "frases_propio_examen": (tr("Empieza tu examen"), "{profesor}"), "frases_propio_pasa": (tr("Apruebas el curso"), "{curso}, {media}"),
    "frases_propio_suspende": (tr("Suspendes algo"), "{asigs}, {dias}"), "frases_propio_pendiente": (tr("Pasas con algo pendiente"), "{asigs}, {media}"), "frases_propio_repite": (tr("Te toca repetir"), "{curso}"),
    "frases_propio_titulo": (tr("Te sacas el título"), "{profesor}"),
}
_NUM_VIA = {
    "precio_nino_pct": (tr("Lo que paga un niño o adolescente"), _G_PRECIO, _PCT, 0, 100), "precio_bebe_pct": (tr("Lo que paga un bebé"), _G_PRECIO, _PCT, 0, 100), "gasolina": (tr("Gasolina, si vais en tu coche"), _G_PRECIO, _EUR, 0, 100000),
    "caravana_pct": (tr("Lo que cuesta el alojamiento durmiendo en tu caravana"), _G_PRECIO, _PCT, 0, 100), "ninera_dia": (tr("La niñera, por día"), _G_PRECIO, _EUR, 0, 100000),
    "animales_dia": (tr("Quien cuida a tus animales, por día"), _G_PRECIO, _EUR, 0, 100000),
    "dias_max": (tr("Máximo de días"), _G_ALLI, _DIAS, 1, 28), "planes_max": (tr("Máximo de días en los que se elige plan"), _G_ALLI, tr("En los viajes más largos, los demás días pasan solos."), 1, 28),
    "suceso_pct": (tr("Que surja un imprevisto"), _G_ALLI, tr("Por ciento, con la opción en normales."), 0, 100), "afinidad_para_venir": (tr("Relación que hace falta para que tu pareja venga"), _G_ALLI, tr("De 0 a 100."), 0, 100),
    "agenda_dice": (tr("Cosas de la agenda que se avisan"), _G_ALLI, "", 0, 20),
    "carino": (tr("Cariño que ganan tus hijos"), _G_EFECTO, tr("Además de lo de cada plan."), 0, 100), "carino_tope": (tr("Máximo de cariño de un viaje"), _G_EFECTO, "", 0, 100), "carino_enfado": (tr("Máximo de cariño que puede costar"), _G_EFECTO, "", 0, 100),
    "cuidado": (tr("Cuidado que tienen a la vuelta, como poco"), _G_EFECTO, tr("De 0 a 100."), 0, 100), "afinidad": (tr("Relación que gana tu pareja"), _G_EFECTO, tr("Además de lo de cada plan."), 0, 100),
    "afinidad_tope": (tr("Máximo de relación de un viaje"), _G_EFECTO, "", 0, 100), "animo": (tr("Ánimo que ganas"), _G_EFECTO, "", 0, 100), "clase_estudios": (tr("Estudios que pierden por día de clase"), _G_EFECTO, "", 0, 100),
    "se_queda_carino": (tr("Cariño que pierde quien se queda"), _G_EFECTO, "", 0, 100), "pronto_dias": (tr("Días para que otro viaje haga la misma ilusión"), _G_EFECTO, _DIAS, 0, 200), "pronto_pct": (tr("Lo que deja un viaje antes de esos días"), _G_EFECTO, _PCT, 0, 100),
}
_FR_VIA = {
    "coches": (tr("Plazas de cada vehículo"), tr("El modelo y sus plazas, contándote a ti: sedan|5. Uno por línea. Los que no están no sirven para viajar en familia.")),
    "coches_con_cama": (tr("Vehículos en los que se duerme"), tr("Modelos, uno por línea.")),
    "frases_salida": tr("Salís"), "frases_salida_nino": tr("El camino, con un niño o una niña"), "frases_salida_bebe": tr("El camino, con un bebé"), "frases_salida_adolescente": tr("El camino, con un adolescente"),
    "frases_pareja": tr("El camino, con tu pareja"), "frases_dia": (tr("Empieza un día"), "{k}"), "frases_nada": tr("No hacéis nada"), "frases_cumple": (tr("Alguien cumple años allí"), "{quienes}"), "frases_vuelta": tr("Volvéis"),
    "frases_recuerdo": (tr("Lo que recordaréis"), "{plan}"), "frases_pronto": tr("Un viaje demasiado seguido"), "frases_antes": tr("Os volvéis antes"), "frases_se_queda": tr("Quien se quedó en casa"), "frases_no_viene": tr("Tu pareja no quiere ir"),
}


def _campos(aj, numeros, frases, huecos):
    """Los campos de un ajuste. Una lista que no son frases lleva su propia ayuda en lugar de los huecos."""
    campos = [c("id", tr("Identificador"), req=True, defecto="general", ayuda=tr("Déjalo en general: solo se usa el primero."))]
    for k, serie in aj._n.items():
        e, grupo, ayuda, minimo, maximo = numeros[k]
        entero = float(serie).is_integer() and maximo > 12
        campos.append(c(k, e, "entero" if entero else "decimal", ayuda, minimo=minimo, maximo=maximo, grupo=grupo, defecto=int(serie) if entero else serie))
    for k in aj._l:
        e, propio = frases[k] if isinstance(frases[k], tuple) else (frases[k], "")
        if k.startswith("frases_"):
            ayuda = _UNA + ((tr(" Los de esta frase: ") + propio + ".") if propio else "") + ((" " + huecos) if huecos else "")
        else:
            ayuda = propio
        campos.append(c(k, e, "textos", ayuda, grupo=tr("Frases y listas")))
    return campos


def _nombre(d):
    return str(d.get("nombre", d.get("id", "?")))


_ID = c("id", tr("Identificador"), req=True, ayuda=tr("Con el de una que ya existe, la de tu mod la sustituye."))
_EFECTOS = [c("carino", tr("Cariño de tus hijos"), "decimal", minimo=-100, maximo=100), c("afinidad", tr("Relación con tu pareja"), "decimal", minimo=-100, maximo=100),
            c("animo", tr("Tu ánimo"), "decimal", minimo=-100, maximo=100), c("salud", tr("Tu salud, y la de tus hijos"), "decimal", minimo=-100, maximo=100),
            c("estudios", tr("Estudios de tus hijos"), "decimal", minimo=-100, maximo=100), c("valores", tr("Valores de tus hijos"), "decimal", minimo=-100, maximo=100),
            c("confianza", tr("Confianza de tus hijos"), "decimal", minimo=-100, maximo=100)]

ESQUEMAS = {
    "ajuste_vacaciones": {"titulo": tr("Las vacaciones del trabajo: números y frases"), "resumen": lambda d: tr("Hasta {n} días acumulados").format(n=d.get("saldo_tope", 14)), "campos": _campos(vacaciones.AJ, _NUM_VAC, _FR_VAC, "")},
    "ajuste_cursos": {"titulo": tr("El colegio y el instituto por cursos: números y frases"), "resumen": lambda d: tr("Se aprueba con {n}").format(n=d.get("nota_aprobado", 5)), "campos": _campos(cursos.AJ, _NUM_CUR, _FR_CUR, _HN)},
    "curso_escuela": {"titulo": tr("Curso"), "resumen": _nombre, "campos": [
        _ID, c("nombre", tr("Nombre"), req=True, ayuda=tr("En minúscula, como se dice dentro de una frase: segundo de colegio.")),
        c("etapa", tr("Etapa"), "opcion", ops=[("colegio", tr("colegio")), ("instituto", tr("instituto")), ("adultos", tr("instituto para adultos"))], defecto="colegio"),
        c("n", tr("Orden"), "entero", tr("El colegio y el instituto van seguidos: el primero de instituto es el siete. Los de adultos se cuentan aparte."), minimo=1, maximo=30, defecto=1, req=True),
        c("nivel", tr("Nivel de sus preguntas"), "entero", tr("El orden del curso al que se parecen sus preguntas. Vacío, el suyo. Sirve para los de adultos."), minimo=1, maximo=30),
        c("asignaturas", tr("Asignaturas"), "textos", tr("Una por línea, con el mismo nombre que en las preguntas."), req=True)]},
    "pregunta_curso": {"titulo": tr("Pregunta de examen del colegio o del instituto"), "resumen": lambda d: str(d.get("pregunta", "?")), "campos": [
        _ID, c("asignatura", tr("Asignatura"), req=True, ayuda=tr("El mismo nombre que en los cursos.")),
        c("desde", tr("Desde el curso"), "entero", tr("El orden del primer curso en el que se pregunta."), minimo=1, maximo=30, defecto=1), c("hasta", tr("Hasta el curso"), "entero", minimo=1, maximo=99, defecto=11),
        c("pregunta", tr("Pregunta"), req=True), c("respuestas", tr("Respuestas"), "textos", tr("Una por línea. La primera es la buena: en el juego salen en otro orden."), req=True)]},
    "ajuste_viaje_familia": {"titulo": tr("Los viajes en familia: números y frases"), "resumen": lambda d: tr("Hasta {n} días").format(n=d.get("dias_max", 7)), "campos": _campos(viaje_familia.AJ, _NUM_VIA, _FR_VIA, _HV)},
    "destino_familia": {"titulo": tr("Destino de un viaje en familia"), "resumen": _nombre, "campos": [
        _ID, c("nombre", tr("Nombre"), req=True, ayuda=tr("Con su artículo: las Islas Coral. Solo sitios inventados.")), c("desc", tr("Cómo es"), ayuda=tr("La ayuda que se lee al elegirlo.")),
        c("dias", tr("Días que se proponen"), "entero", minimo=1, maximo=28, defecto=3), c("precio_dia", tr("Alojamiento y comidas, por adulto y día"), "entero", _EUR, minimo=0, maximo=100000, defecto=60),
        c("transportes", tr("Cómo se llega"), "textos", tr("Identificadores de transporte, uno por línea. Vacío, con cualquiera.")), c("ambiente", tr("Sonido de fondo"), "ref", ref="sonido"),
        c("llegada", tr("La llegada"), "textos", _UNA + " " + _HV, req=True)]},
    "transporte_viaje": {"titulo": tr("Transporte de un viaje en familia"), "resumen": _nombre, "campos": [
        _ID, c("nombre", tr("Nombre"), req=True, ayuda=tr("Como se dice tras «vais»: en tren.")), c("precio", tr("Billete de ida y vuelta, por adulto"), "entero", _EUR, minimo=0, maximo=100000, defecto=40),
        c("propio", tr("Es vuestro coche"), "si_no", tr("No hay billetes: se paga la gasolina y hace falta un coche en el que quepáis. A estos no les afectan las huelgas.")), c("sonido", tr("Cómo suena"), "ref", ref="sonido")]},
    "plan_viaje": {"titulo": tr("Plan de un viaje en familia"), "resumen": _nombre, "campos": [
        _ID, c("nombre", tr("Nombre"), req=True, ayuda=tr("En minúscula: un paseo en barca.")), c("recuerdo", tr("Cómo se recuerda"), ayuda=tr("Con su artículo: las calas desde la barca.")),
        c("destinos", tr("Destinos donde se ofrece"), "textos", tr("Identificadores, uno por línea. Vacío, en todos.")), c("precio", tr("Precio por persona"), "entero", tr("En euros. Los bebés no pagan."), minimo=0, maximo=100000, defecto=0),
        c("ayuda", tr("Ayuda")), c("etapas", tr("Edades de los hijos que pueden"), "textos", _ETAPAS + " " + tr("Si va alguno de otra edad, no se ofrece.")), c("con_hijos", tr("Solo si va algún hijo"), "si_no"),
        c("sonido", tr("Cómo suena"), "ref", ref="sonido")] + _EFECTOS + [c("frases", tr("Lo que se cuenta"), "textos", _UNA + " " + _HV, req=True)]},
    "suceso_viaje": {"titulo": tr("Imprevisto de un viaje en familia"), "resumen": lambda d: str(d.get("texto", d.get("id", "?"))), "campos": [
        _ID, c("texto", tr("Lo que pasa"), "largo", _HV, req=True), c("destinos", tr("Destinos donde puede pasar"), "textos", tr("Identificadores, uno por línea. Vacío, en todos.")),
        c("transportes", tr("Solo si vais en"), "textos", tr("Identificadores de transporte, uno por línea. Vacío, con cualquiera.")), c("etapas", tr("Edades del hijo al que le pasa"), "textos", tr("Una por línea: bebe, nino o adolescente. Vacío, no le pasa a ninguno en concreto.")),
        c("con_pareja", tr("Solo si va tu pareja"), "si_no"), c("sonido", tr("Cómo suena"), "ref", ref="sonido"),
        c("opciones", tr("Lo que puedes hacer"), "lista", tr("La última es lo que pasa con Escape. Sin ninguna, solo se cuenta."), sub="opcion_suceso_viaje")]},
    "opcion_suceso_viaje": {"titulo": tr("Lo que puedes hacer en un imprevisto"), "resumen": lambda d: str(d.get("texto", "?")), "campos": [
        c("texto", tr("Texto"), req=True), c("ayuda", tr("Ayuda")), c("coste", tr("Lo que cuesta"), "entero", _EUR, minimo=0, maximo=100000, defecto=0)] + _EFECTOS + [c("dice", tr("Cómo acaba"), "largo", _HV, req=True)]},
}

SECCIONES = [("vacaciones_trabajo", tr("Las vacaciones del trabajo: números y frases"), "ajuste_vacaciones"),
             ("cursos_escolares", tr("El colegio y el instituto por cursos: números y frases"), "ajuste_cursos"),
             ("cursos_escuela", tr("El colegio y el instituto: los cursos"), "curso_escuela"),
             ("preguntas_curso", tr("El colegio y el instituto: las preguntas de examen"), "pregunta_curso"),
             ("viaje_familia", tr("Los viajes en familia: números y frases"), "ajuste_viaje_familia"),
             ("destinos_familia", tr("Los viajes en familia: destinos"), "destino_familia"),
             ("transportes_viaje", tr("Los viajes en familia: transportes"), "transporte_viaje"),
             ("planes_viaje", tr("Los viajes en familia: planes"), "plan_viaje"),
             ("sucesos_viaje", tr("Los viajes en familia: imprevistos"), "suceso_viaje")]


def aplicar(esquemas, secciones):
    esquemas.update(ESQUEMAS)
    pos = next((k for k, x in enumerate(secciones) if x[0] == "cuidados_embarazo"), len(secciones) - 1) + 1
    secciones[pos:pos] = SECCIONES
