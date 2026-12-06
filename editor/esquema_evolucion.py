"""Esquema del editor para lo que salió del foro (mensajes 1012 y 1013) en la 1.8.5: data/datos/evolucion.json, con las
joyas que llevas puestas (juego/joyas_puestas.py), el armero de tu banda (arsenal_banda.py), el taller de armas por
modelos (taller_modelos.py: números, modelos y mejoras), los que esperan un ascenso (ascensos.py) y los intereses del
banco (banco_intereses.py)."""
from juego.i18n import tr
from juego import apagones, arsenal_banda, ascensos, avisos_juego, banco_intereses, joyas_puestas, sedes_banda, seguridad_privada, taller_modelos


def c(k, e, t="texto", ayuda="", **kw):
    d = {"k": k, "e": e, "t": t, "ayuda": ayuda}
    d.update(kw)
    return d


_PCT = tr("Por ciento, de 0 a 100.")
_FRASES = tr("Una por línea; se dice una al azar.")

# (etiqueta, ayuda, mínimo, máximo) de cada número; lo que no esté aquí se ofrece con su clave
_NUMEROS = {
    "joyas_puestas": {
        "estilo_elegante": (tr("Elegancia por ir de estilo elegante"), "", 0, 100), "estilo_fiesta": (tr("Por ir de fiesta"), "", 0, 100),
        "estilo_calle": (tr("Por ir de calle"), "", 0, 100), "estilo_deporte": (tr("Por ir de deporte"), "", 0, 100), "estilo_otro": (tr("Por otra ropa"), "", 0, 100),
        "conjunto": (tr("Por ir conjuntado"), "", 0, 100), "joyas_max": (tr("Lo más que dan las joyas"), "", 0, 100),
        "valor_tope": (tr("Euros en joyas con los que se llega a ese máximo"), "", 1, 10000000), "cert": (tr("Por cada joya con certificado"), "", 0, 50),
        "cert_max": (tr("Y como mucho por los certificados"), "", 0, 100), "max_piezas": (tr("Joyas a la vez sin recargar"), "", 1, 20),
        "sobrecarga": (tr("Lo que resta cada una de más"), "", 0, 100), "sucio": (tr("Lo que resta ir sin duchar"), "", 0, 100),
        "cita_div": (tr("Cada cuántos puntos de elegancia, uno más de afinidad en una cita"), "", 1, 100),
        "cita_frase": (tr("Elegancia para que se fije en una cita"), "", 0, 100), "vendedor_pct": (tr("Lo que sube vender coches con elegancia 100"), _PCT, 0, 100),
        "prestigio_umbral": (tr("Elegancia para ganar prestigio en sitios elegantes"), "", 0, 100), "prestigio": (tr("Prestigio que se gana, una vez al día"), "", 0, 10),
        "riesgo_pct": (tr("Probabilidad de tirón cada hora, con joyas del valor de abajo"), _PCT, 0, 100),
        "riesgo_valor": (tr("Euros en joyas a partir de los que hay riesgo"), "", 0, 10000000), "riesgo_desde": (tr("Hora desde la que hay riesgo"), "", 0, 23),
        "riesgo_hasta": (tr("Hora hasta la que hay riesgo"), "", 0, 23), "recupera_pct": (tr("Probabilidad de que la policía recupere una joya con certificado"), _PCT, 0, 100),
        "recupera_dias": (tr("Días que tarda en saberse"), "", 0, 60), "recuerda_pct": (tr("Probabilidad de que te recuerde lo que le regalaste en una cita"), _PCT, 0, 100),
        "recuerda_afinidad": (tr("Afinidad que suma al recordarlo"), "", 0, 20)},
    "arsenal_banda": {
        "balas_por_arma": (tr("Balas que te llevas al coger un arma del armero"), "", 0, 1000), "espera_min": (tr("Segundos como poco entre dos ataques"), "", 0, 10),
        "espera_mult": (tr("Cuántas veces el ritmo del arma tarda uno de los tuyos"), "", 1, 10), "dano_pct": (tr("Daño de los tuyos con un arma, por ciento del tuyo"), "", 1, 300),
        "cuerpo_cerca": (tr("Metros a los que va a por alguien con un arma de cuerpo a cuerpo"), "", 0, 50), "aviso_cada": (tr("Minutos entre dos avisos de sin balas"), "", 0, 600),
        "historial": (tr("Movimientos del armero que se recuerdan"), "", 1, 200)},
    "taller_modelos": {
        "horas_noche": (tr("Horas de banco cada noche, sin mejoras"), "", 1, 100), "calidad_pct": (tr("Lo que sube el precio cada punto de calidad"), _PCT, 0, 100),
        "fiel_pct": (tr("Lo que sube el precio cada pedido cumplido a la misma banda"), _PCT, 0, 100), "fiel_max": (tr("Y como mucho"), _PCT, 0, 100),
        "fuerza_por_arma": (tr("Fuerza que gana una banda por cada arma que le vendes"), tr("En la reconquista, de 0 a 100."), 0, 10),
        "historial": (tr("Ventas que se recuerdan"), "", 1, 200), "calor_turno": (tr("Lo que se habla más del taller cada noche con el turno de noche"), "", 0, 10)},
    "ascensos_banda": {
        "grados_max": (tr("Grados dentro de cada rango"), "", 0, 10), "grado_sueldo_pct": (tr("Lo que sube la paga cada grado"), _PCT, 0, 200),
        "grado_lealtad": (tr("Lealtad al darle un grado"), "", 0, 100), "paga_extra": (tr("Euros de la paga extra"), "", 0, 100000), "paga_lealtad": (tr("Lealtad de la paga extra"), "", 0, 100),
        "encargo_lealtad": (tr("Lealtad de un encargo de confianza"), "", 0, 100), "encargo_meritos": (tr("Méritos de un encargo de confianza"), "", 0, 100),
        "encargo_dias": (tr("Días entre dos encargos de confianza"), "", 0, 365), "promesa_lealtad": (tr("Lealtad al cumplir la promesa"), "", 0, 100),
        "promesa_rota": (tr("Lealtad que pierde si la rompes"), "", 0, 100), "promesa_dias": (tr("Días que tienes para cumplirla con hueco"), "", 0, 60),
        "queja_dias": (tr("Cada cuántos días se queja"), "", 1, 60), "queja_resta": (tr("Lealtad que pierde al quejarse"), "", 0, 100),
        "irse_dias": (tr("Días de espera tras los que se puede ir"), "", 1, 365), "irse_lealtad": (tr("Lealtad por debajo de la que se puede ir"), "", 0, 100),
        "irse_pct": (tr("Probabilidad de irse cada día"), _PCT, 0, 100), "aviso_dias": (tr("Días entre dos avisos de quién espera"), "", 1, 60)},
    "intereses_banco": {
        "tramo_1": (tr("Euros del primer tramo"), "", 0, 100000000), "tasa_1": (tr("Interés del primer tramo, por ciento al día"), "", 0, 10),
        "tramo_2": (tr("Euros hasta donde llega el segundo tramo"), "", 0, 1000000000), "tasa_2": (tr("Interés del segundo tramo"), "", 0, 10),
        "tasa_3": (tr("Interés de lo que pasa del segundo tramo"), "", 0, 10), "tope_dia": (tr("Tope de intereses al día, en euros"), "", 0, 1000000),
        "prestigio": (tr("Prestigio para el interés de más"), "", 0, 100), "prestigio_pct": (tr("Lo que sube el interés con ese prestigio"), _PCT, 0, 500),
        "antes": (tr("Interés de «generosos», por ciento al día"), "", 0, 10), "antes_prestigio": (tr("Y con mucho prestigio"), "", 0, 10)},
}
_NUMEROS["avisos_juego"] = {
    "pausa_voz": (tr("Segundos que espera la voz tras el sonido de un aviso importante"), "", 0, 5), "parte_min": (tr("Avisos de medianoche a partir de los que se agrupan"), "", 1, 50),
    "parte_guardar": (tr("Avisos que se guardan del parte"), "", 1, 200), "ideas": (tr("Ideas en Qué puedo hacer ahora"), "", 1, 10),
    "retos": (tr("Retos cada semana"), tr("Cero, ninguno."), 0, 10), "reto_dias": (tr("Días que dura una semana de retos"), "", 1, 60)}
_NUMEROS["apagones"] = {
    "temporal_pct": (tr("Probabilidad de apagón un día de temporal o gota fría"), _PCT, 0, 100), "azar_pct": (tr("Y un día cualquiera"), _PCT, 0, 100),
    "horas_min": (tr("Horas que dura, como poco"), "", 1, 24), "horas_max": (tr("Y como mucho"), "", 1, 24),
    "negocio_pct": (tr("Lo que dan tus negocios del barrio ese día, por ciento"), _PCT, 0, 100), "menos_busqueda": (tr("Estrellas de búsqueda de menos en un atraco allí"), "", 0, 5),
    "sensibilidad": (tr("Cuánto notan tus negocios la gente de la calle, por ciento"), _PCT, 0, 200),
    "factor_min": (tr("Lo menos que dan por la gente, por ciento"), "", 1, 100), "factor_max": (tr("Lo más"), "", 100, 500)}
_NUMEROS["ascensos_banda"]["mando_lealtad"] = (tr("Lealtad al darle el mando de una sede"), "", 0, 100)
_NUMEROS["sedes_mapa"] = {
    "resistencia": (tr("Aguante de la puerta de una sede nueva"), "", 0, 1000), "resistencia_max": (tr("Aguante máximo"), "", 1, 1000),
    "refuerzo": (tr("Aguante que suma cada refuerzo"), "", 1, 500), "refuerzo_precio": (tr("Euros de cada refuerzo"), "", 0, 1000000),
    "vigilante": (tr("Defensa de cada vigilante"), "", 0, 100), "fiesta_precio": (tr("Euros de la fiesta por cada miembro"), "", 0, 100000),
    "fiesta_lealtad": (tr("Lealtad que da una fiesta"), "", 0, 100), "fiesta_dias": (tr("Días entre dos fiestas"), "", 0, 365),
    "fiesta_policia_pct": (tr("Probabilidad de que la fiesta traiga a la policía"), _PCT, 0, 100), "fiesta_multa": (tr("Multa por la fiesta"), "", 0, 1000000),
    "cumple_precio": (tr("Euros de celebrar un cumpleaños"), "", 0, 100000), "cumple_lealtad": (tr("Lealtad por celebrarlo"), "", 0, 100),
    "cumple_olvido": (tr("Lealtad que se pierde si se te pasa"), "", 0, 100), "anio_dias": (tr("Días de un año, para los cumpleaños"), "", 1, 3650),
    "asalto_raros": (tr("Probabilidad de asalto cada día, con raros"), _PCT, 0, 100), "asalto_normales": (tr("Con normales"), _PCT, 0, 100),
    "asalto_frecuentes": (tr("Con frecuentes"), _PCT, 0, 100), "asalto_fuerza": (tr("Fuerza de un asalto"), tr("Contra el aguante de la puerta y los vigilantes, más algo de azar."), 0, 1000),
    "asalto_caja_pct": (tr("Lo que se llevan de la caja si cae"), _PCT, 0, 100), "asalto_armas_pct": (tr("Lo que se llevan del armero si cae"), _PCT, 0, 100),
    "asalto_resistencia": (tr("Aguante que pierde la puerta si cae"), "", 0, 1000), "asalto_cerca": (tr("Metros a los que, si estás, la defiendes tú"), "", 0, 2000),
    "asalto_enemigos": (tr("Atacantes cuando la defiendes tú, como poco"), "", 1, 20), "libro": (tr("Movimientos de la caja que se recuerdan"), "", 1, 500)}
_NUMEROS["seguridad_privada"] = {
    "ampliar_paso": (tr("Cajas de más en cada ampliación de un almacén"), "", 1, 1000), "ampliar_precio": (tr("Euros de la primera ampliación"), tr("La segunda, el doble; la tercera, el triple."), 0, 10000000),
    "ampliar_max": (tr("Ampliaciones como mucho"), "", 0, 20)}
_LISTAS = {
    "ranuras": tr("Los sitios del cuerpo, uno por línea, como id=cómo se dice: mano_derecha=en la mano derecha."),
    "clases": tr("Dónde va cada clase de joya, una por línea, como clase=sitios: anillo=mano_derecha,mano_izquierda."),
    "tipos_elegantes": tr("Tipos de lugar donde se fijan en tu elegancia, uno por línea."),
    "tipos": tr("Tipos de arma que se pueden dar a los tuyos, uno por línea: fuego, cuerpo."),
    "grados": tr("Un grado por línea, como masculino|femenino: veterano|veterana."),
    "temporales": tr("Los tiempos que traen apagones más a menudo, uno por línea: temporal, gota_fria."),
}
_MODULOS = {"joyas_puestas": joyas_puestas, "arsenal_banda": arsenal_banda, "taller_modelos": taller_modelos, "ascensos_banda": ascensos, "intereses_banco": banco_intereses,
            "avisos_juego": avisos_juego, "apagones": apagones, "sedes_mapa": sedes_banda, "seguridad_privada": seguridad_privada}
_TITULOS = {"joyas_puestas": tr("Las joyas que llevas puestas y tu elegancia"), "arsenal_banda": tr("El armero de tu banda"),
            "taller_modelos": tr("El taller de armas por modelos: números y frases"), "ascensos_banda": tr("Los que esperan un ascenso"),
            "intereses_banco": tr("Los intereses del banco"), "avisos_juego": tr("Los avisos, el parte de la noche y los retos: números y frases"),
            "apagones": tr("Los apagones y tus negocios con el mundo"), "sedes_mapa": tr("Las sedes de tu banda en el mapa"),
            "seguridad_privada": tr("La seguridad contratada y los almacenes: números y frases")}


def _campos(seccion):
    aj = _MODULOS[seccion].AJ
    campos = [c("id", tr("Identificador"), req=True, defecto="general", ayuda=tr("Déjalo en general: solo se usa el primero."))]
    for k, serie in aj._n.items():
        e, ayuda, minimo, maximo = _NUMEROS[seccion].get(k, (k, "", 0, 1000000))
        tipo = "entero" if float(serie).is_integer() else "decimal"
        campos.append(c(k, e, tipo, ayuda, minimo=minimo, maximo=maximo, defecto=int(serie) if tipo == "entero" else serie, grupo=tr("Números")))
    for k in aj._l:
        campos.append(c(k, k.replace("frases_", tr("Frases: ")).replace("_", " "), "textos", _LISTAS.get(k, _FRASES), grupo=tr("Listas y frases")))
    return campos


ESQUEMAS = {"ajuste_" + s: {"titulo": t, "resumen": (lambda d, t=t: t), "campos": _campos(s)} for s, t in _TITULOS.items()}
ESQUEMAS["modelo_taller"] = {"titulo": tr("Modelo del taller de armas"), "resumen": lambda d: tr("{id}: {h} horas").format(id=d.get("id", "?"), h=d.get("horas", "?")), "campos": [
    c("id", tr("El arma"), "ref", tr("Un arma de la lista de armas."), ref="arma", req=True),
    c("categoria", tr("Categoría"), "texto", tr("Pistolas, revólveres, escopetas, subfusiles, rifles...")),
    c("material", tr("Lotes de material por arma"), "entero", minimo=1, maximo=100, defecto=2),
    c("horas", tr("Horas de banco por arma"), "entero", minimo=1, maximo=100, defecto=2)]}
ESQUEMAS["mejora_taller"] = {"titulo": tr("Mejora del taller de armas"), "resumen": lambda d: d.get("nombre", d.get("id", "?")), "campos": [
    c("id", tr("Identificador"), req=True), c("nombre", tr("Nombre"), req=True), c("desc", tr("Descripción"), "largo"),
    c("precio", tr("Precio"), "entero", minimo=0, maximo=10000000, defecto=5000),
    c("horas", tr("Horas de banco de más cada noche"), "entero", minimo=0, maximo=100, defecto=2),
    c("calidad", tr("Calidad de más"), "entero", tr("Cada punto sube el precio de los pedidos lo que diga el taller."), minimo=0, maximo=20, defecto=0),
    c("calor", tr("Cuánto se habla más del taller"), "entero", tr("Cero, nada."), minimo=0, maximo=10, defecto=0)]}
ESQUEMAS["reto_semana"] = {"titulo": tr("Reto de la semana"), "resumen": lambda d: d.get("texto", d.get("id", "?")), "campos": [
    c("id", tr("Identificador"), req=True), c("texto", tr("Lo que pide"), req=True, ayuda=tr("Hueco: {n}, la cantidad. Por ejemplo: completa {n} misiones.")),
    c("stat", tr("La cifra que cuenta"), req=True, ayuda=tr("Una de las estadísticas de la partida: misiones, coches_vendidos, armas_vendidas, peces, vehiculos_robados, joyas_regaladas, atracos_locales, carreras_taxi...")),
    c("n", tr("Cuánto en la semana"), "entero", minimo=1, maximo=10000, defecto=3), c("euros", tr("Premio en euros"), "entero", minimo=0, maximo=10000000, defecto=1000)]}
ESQUEMAS["nivel_seguridad"] = {"titulo": tr("Escalón de la seguridad contratada"), "resumen": lambda d: d.get("nombre", d.get("id", "?")), "campos": [
    c("id", tr("Identificador"), req=True), c("nombre", tr("Nombre, con su artículo"), req=True, ayuda=tr("Como se dice: una alarma, un guardia de noche.")),
    c("precio", tr("Precio de instalarla"), "entero", minimo=0, maximo=10000000, defecto=1000), c("cuota", tr("Cuota cada medianoche"), "entero", minimo=0, maximo=100000, defecto=10),
    c("robo_pct", tr("Robos de menos en casa"), "entero", _PCT, minimo=0, maximo=100, defecto=40),
    c("extorsion_pct", tr("Extorsiones de menos en tus negocios"), "entero", _PCT, minimo=0, maximo=100, defecto=15)]}
SECCIONES = [("joyas_puestas", _TITULOS["joyas_puestas"], "ajuste_joyas_puestas"),
             ("arsenal_banda", _TITULOS["arsenal_banda"], "ajuste_arsenal_banda"),
             ("taller_modelos", _TITULOS["taller_modelos"], "ajuste_taller_modelos"),
             ("modelos_taller", tr("El taller de armas: los modelos"), "modelo_taller"),
             ("mejoras_taller", tr("El taller de armas: las mejoras"), "mejora_taller"),
             ("ascensos_banda", _TITULOS["ascensos_banda"], "ajuste_ascensos_banda"),
             ("intereses_banco", _TITULOS["intereses_banco"], "ajuste_intereses_banco"),
             ("avisos_juego", _TITULOS["avisos_juego"], "ajuste_avisos_juego"),
             ("retos_semana", tr("Los retos de la semana"), "reto_semana"),
             ("apagones", _TITULOS["apagones"], "ajuste_apagones"),
             ("sedes_mapa", _TITULOS["sedes_mapa"], "ajuste_sedes_mapa"),
             ("seguridad_privada", _TITULOS["seguridad_privada"], "ajuste_seguridad_privada"),
             ("niveles_seguridad", tr("La seguridad contratada: los escalones"), "nivel_seguridad")]


def aplicar(esquemas, secciones):
    esquemas.update(ESQUEMAS)
    pos = next((k for k, x in enumerate(secciones) if x[0] == "escenas_esquiva"), len(secciones) - 1) + 1
    secciones[pos:pos] = SECCIONES
