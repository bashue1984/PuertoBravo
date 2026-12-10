"""Esquema del editor para lo que salió del foro (mensajes 1012 y 1013) en la 1.8.5: data/datos/evolucion.json, con las
joyas que llevas puestas (juego/joyas_puestas.py), el armero de tu banda (arsenal_banda.py), el taller de armas por
modelos (taller_modelos.py: números, modelos y mejoras), los que esperan un ascenso (ascensos.py) y los intereses del
banco (banco_intereses.py)."""
from juego.i18n import tr
from juego import (apagones, arsenal_banda, ascensos, avisos_juego, banco_intereses, banda_heridos, desgaste, habilidades_mas, joyas_puestas, mascotas_mas, mercado_vivo,
                   mundo_abierto, negocios_vida, ninera, novatos, ropa_hijos, sedes_banda, seguridad_privada, taller_modelos)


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
    "asalto_enemigos": (tr("Atacantes cuando la defiendes tú, como poco"), "", 1, 20), "libro": (tr("Movimientos de la caja que se recuerdan"), "", 1, 500),
    "plazas_local": (tr("Plazas de un negocio o un edificio tuyo hecho sede"), "", 0, 100), "registro_pct": (tr("Probabilidad de registro de la policía cada día"), _PCT, 0, 100),
    "registro_por_arma": (tr("Y de más por cada arma del armero"), "", 0, 10), "registro_max_armas": (tr("Y como mucho por las armas"), _PCT, 0, 100),
    "registro_droga": (tr("Y de más si la caja recibe lo de la venta"), _PCT, 0, 100), "registro_armas_pct": (tr("Armas que se lleva la policía"), _PCT, 0, 100),
    "registro_multa": (tr("Multa del registro"), "", 0, 1000000)}
_NUMEROS["seguridad_privada"] = {
    "ampliar_paso": (tr("Cajas de más en cada ampliación de un almacén"), "", 1, 1000), "ampliar_precio": (tr("Euros de la primera ampliación"), tr("La segunda, el doble; la tercera, el triple."), 0, 10000000),
    "ampliar_max": (tr("Ampliaciones como mucho"), "", 0, 20)}
_NUMEROS["habilidades_mas"] = {"lento": (tr("Experiencia con ritmo lento, en veces"), "", 0, 5), "normal": (tr("Con ritmo normal"), "", 0, 5), "rapido": (tr("Con ritmo rápido"), "", 0, 5),
                               "primer_talento": (tr("Nivel del primer talento"), "", 1, 10), "segundo_talento": (tr("Nivel del segundo talento"), "", 1, 10)}
_NUMEROS["mascotas_mas"] = {
    "enferma_pct": (tr("Probabilidad de que el perro enferme cada día"), _PCT, 0, 100), "enferma_vacunado_pct": (tr("Y si está vacunado"), _PCT, 0, 100),
    "vacuna_dias": (tr("Días que dura la vacuna"), "", 1, 365), "vacuna_precio": (tr("Precio de la vacuna"), "", 0, 100000), "veterinario_precio": (tr("Precio del veterinario si está enfermo"), "", 0, 100000),
    "vigila_metros": (tr("Metros a los que vigila tu coche"), "", 1, 100), "gato_precio": (tr("Donativo por el gato"), "", 0, 100000),
    "gato_hambre_dia": (tr("Hambre que coge el gato cada día"), "", 0, 100), "gato_animo": (tr("Ánimo al recibirte"), "", 0, 50),
    "gato_vinculo_caricia": (tr("Cariño por una caricia"), "", 0, 100), "gato_vinculo_comida": (tr("Cariño por darle de comer"), "", 0, 100)}
_NUMEROS["desgaste"] = {
    "por_disparo_suave": (tr("Suciedad por disparo, en suave"), "", 0, 100), "por_disparo_realista": (tr("En realista"), "", 0, 100), "aviso": (tr("Limpieza por debajo de la que se avisa"), "", 0, 100),
    "punteria_sucia": (tr("Puntería de menos con el arma sucia del todo"), tr("En tanto por uno."), 0, 1), "limpiar_precio": (tr("Precio de limpiar cada arma en una armería"), "", 0, 10000),
    "motor_km": (tr("Kilómetros entre dos revisiones del motor"), "", 1, 100000), "motor_pct": (tr("Probabilidad de ruido raro en cada tramo"), _PCT, 0, 100),
    "motor_vel": (tr("Velocidad con el motor roto, en tanto por uno"), "", 0, 1), "averia_local_pct": (tr("Probabilidad de avería en cada casa o negocio al día"), _PCT, 0, 100),
    "averia_local_ingreso": (tr("Lo que da un negocio con avería, por ciento"), _PCT, 0, 100), "averia_local_precio": (tr("Precio de arreglarla"), "", 0, 1000000),
    "averia_local_animo": (tr("Ánimo que se pierde cada día con avería en casa"), "", 0, 50)}
_NUMEROS["banda_heridos"] = {
    "blanco_pct": (tr("Probabilidad de que un enemigo apunte a uno de los tuyos"), _PCT, 0, 100),
    "mas_cerca_pct": (tr("Y de más si está más cerca del enemigo que tú"), _PCT, 0, 100),
    "dano_pct": (tr("Daño que reciben, por ciento del arma"), _PCT, 0, 100), "noqueado_seg": (tr("Segundos en el suelo, noqueado"), "", 1, 600),
    "levanta_pct": (tr("Salud con la que se levantan, por ciento"), _PCT, 1, 100), "herido_pct": (tr("Salud por debajo de la que se dice que está herido, por ciento"), _PCT, 0, 100)}
_NUMEROS["ninera"] = {
    "ninera_precio": (tr("Precio de la niñera por día"), "", 0, 100000), "guarderia_precio": (tr("Precio de la guardería por día"), "", 0, 100000),
    "desde": (tr("Hora desde la que hace falta alguien"), "", 0, 23), "hasta": (tr("Hora de la tarde en que se mira si alguien se ha ocupado"), "", 1, 23),
    "aviso_hora": (tr("Hora del aviso de la mañana"), "", 0, 23), "llevar_desde": (tr("Guardería: se le lleva desde las"), "", 0, 23),
    "llevar_hasta": (tr("Hasta las"), "", 0, 23), "recoger_desde": (tr("Guardería: se le recoge desde las"), "", 0, 23), "recoger_hasta": (tr("Hasta las"), "", 0, 23),
    "minutos_llevar": (tr("Minutos que se tarda en llevarle o recogerle"), "", 0, 600), "pareja_trabaja_pct": (tr("Días que trabaja tu pareja"), _PCT, 0, 100),
    "momentos_cubren": (tr("Momentos con tu hijo que cuentan como estar pendiente"), tr("Cero: nunca cuenta."), 0, 20),
    "llora_carino": (tr("Cariño que se pierde el primer día sin nadie"), "", 0, 100), "racha2_cuidado": (tr("Cuidado que se pierde el segundo día"), "", 0, 100),
    "racha2_carino": (tr("Cariño que se pierde el segundo día"), "", 0, 100), "racha2_afinidad": (tr("Afinidad de tu pareja que se pierde el segundo día"), "", 0, 100),
    "racha3_cuidado": (tr("Cuidado que se pierde desde el tercer día"), "", 0, 100), "racha3_carino": (tr("Cariño que se pierde desde el tercer día"), "", 0, 100),
    "racha3_alarma": (tr("Alarma de los servicios sociales desde el tercer día, con normal"), "", 0, 100),
    "olvido_carino": (tr("Cariño que se pierde si nadie le recoge de la guardería"), "", 0, 100), "suave_pct": (tr("Lo que pesa con suave, por ciento"), _PCT, 0, 100)}
_NUMEROS["ropa_hijos"] = {"carino_estrenar": (tr("Cariño al estrenar"), "", 0, 100), "animo_estrenar": (tr("Tu ánimo al estrenarle algo"), "", 0, 100),
                          "carino_conjunto": (tr("Cariño de más al ir conjuntado"), "", 0, 100),
                          "adolescente_no_gusta_pct": (tr("Probabilidad de que a un adolescente no le guste"), _PCT, 0, 100)}
_NUMEROS["mercado_vivo"] = {
    "paso_pct": (tr("Lo que baja el precio por cada unidad vendida estos días"), _PCT, 0, 100), "minimo_pct": (tr("Lo menos que se llega a pagar, por ciento"), _PCT, 1, 100),
    "olvido_pct": (tr("Lo que se olvida cada día"), _PCT, 0, 100), "accion_pct": (tr("Lo que mueve cada acción comprada o vendida, por ciento"), "", 0, 10),
    "accion_max_pct": (tr("Y como mucho de golpe"), _PCT, 0, 100), "tranquila": (tr("Bolsa tranquila, en veces"), "", 0, 10), "normal": (tr("Normal"), "", 0, 10), "loca": (tr("Loca"), "", 0, 10)}
_NUMEROS["negocios_vida"] = {
    "falta_pct": (tr("Probabilidad de que falte un empleado cada día"), _PCT, 0, 100), "falta_animo_bajo": (tr("Y de más con el ánimo bajo"), _PCT, 0, 100),
    "falta_resta": (tr("Lo que baja el negocio por cada uno que falta"), _PCT, 0, 100), "paga_precio": (tr("Paga extra por empleado"), "", 0, 100000),
    "paga_animo": (tr("Ánimo de la paga extra"), "", 0, 100), "animo_baja_dia": (tr("Ánimo que baja cada día"), "", 0, 100),
    "especialidad_nivel": (tr("Nivel del negocio para especializarlo"), "", 1, 10), "barrio_abandonado": (tr("Lo que dan los negocios en un barrio abandonado, por ciento"), "", 1, 200),
    "barrio_humilde": (tr("En uno humilde"), "", 1, 200), "barrio_prospero": (tr("En uno próspero"), "", 1, 300),
    "rival_pct": (tr("Probabilidad de que vuelva como rival quien echas"), _PCT, 0, 100), "rival_lealtad": (tr("Si su lealtad no pasa de"), "", 0, 100)}
_NUMEROS["mundo_abierto"] = {"fuera_dias_max": (tr("Días que cuentan mientras no estabas, como mucho"), "", 0, 30),
                             "fuera_pct": (tr("Lo que dan tus negocios esos días, por ciento"), _PCT, 0, 100), "fuera_horas_min": (tr("Horas sin jugar para que cuente"), "", 1, 1000)}
_NUMEROS["novatos"] = {"fragmentos": (tr("Trozos de la ayuda que se le pasan a la IA"), "", 1, 30), "respuestas_sin_ia": (tr("Líneas que se dicen sin IA"), "", 1, 10),
                       "minimo": (tr("Palabras de la pregunta que tienen que salir, como poco"), "", 1, 10)}
_LISTAS = {
    "ranuras": tr("Los sitios del cuerpo, uno por línea, como id=cómo se dice: mano_derecha=en la mano derecha."),
    "clases": tr("Dónde va cada clase de joya, una por línea, como clase=sitios: anillo=mano_derecha,mano_izquierda."),
    "tipos_elegantes": tr("Tipos de lugar donde se fijan en tu elegancia, uno por línea."),
    "tipos": tr("Tipos de arma que se pueden dar a los tuyos, uno por línea: fuego, cuerpo."),
    "grados": tr("Un grado por línea, como masculino|femenino: veterano|veterana."),
    "niveles": tr("Los nombres de los niveles, uno por línea, como nivel=nombre: 5=oficial."),
    "nombres_gato": tr("Nombres de gato, uno por línea."),
    "averias_local": tr("Las averías de una casa o un negocio, una por línea, con su artículo."),
    "vacias": tr("Las palabras que no cuentan al buscar en la ayuda, una por línea."),
    "temporales": tr("Los tiempos que traen apagones más a menudo, uno por línea: temporal, gota_fria."),
}
_MODULOS = {"joyas_puestas": joyas_puestas, "arsenal_banda": arsenal_banda, "taller_modelos": taller_modelos, "ascensos_banda": ascensos, "intereses_banco": banco_intereses,
            "avisos_juego": avisos_juego, "apagones": apagones, "sedes_mapa": sedes_banda, "seguridad_privada": seguridad_privada,
            "habilidades_mas": habilidades_mas, "mascotas_mas": mascotas_mas, "desgaste": desgaste, "mercado_vivo": mercado_vivo, "negocios_vida": negocios_vida, "mundo_abierto": mundo_abierto, "novatos": novatos, "banda_heridos": banda_heridos, "ninera": ninera, "ropa_hijos": ropa_hijos}
_TITULOS = {"joyas_puestas": tr("Las joyas que llevas puestas y tu elegancia"), "arsenal_banda": tr("El armero de tu banda"),
            "taller_modelos": tr("El taller de armas por modelos: números y frases"), "ascensos_banda": tr("Los que esperan un ascenso"),
            "intereses_banco": tr("Los intereses del banco"), "avisos_juego": tr("Los avisos, el parte de la noche y los retos: números y frases"),
            "apagones": tr("Los apagones y tus negocios con el mundo"), "sedes_mapa": tr("Las sedes de tu banda en el mapa"),
            "seguridad_privada": tr("La seguridad contratada y los almacenes: números y frases"),
            "habilidades_mas": tr("Los niveles con nombre y el ritmo de la experiencia"), "mascotas_mas": tr("Más con tu perro, y un gato en casa"),
            "desgaste": tr("Armas que se ensucian y averías"), "mercado_vivo": tr("El mercado que nota lo que vendes"),
            "negocios_vida": tr("Tus negocios: plantilla, barrio y rivales"), "mundo_abierto": tr("El mundo que se abre y mientras no estabas"),
            "novatos": tr("Ayudas para quien empieza: preguntar antes de robar y pregúntale al juego"),
            "banda_heridos": tr("Los tuyos reciben en los tiroteos: noqueados y bajas"),
            "ninera": tr("La niñera y la guardería"), "ropa_hijos": tr("La ropa de tus hijos: números y frases")}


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
ESQUEMAS["talento"] = {"titulo": tr("Talento"), "resumen": lambda d: d.get("nombre", d.get("id", "?")), "campos": [
    c("id", tr("Identificador"), req=True), c("nombre", tr("Nombre"), req=True), c("desc", tr("Qué hace"), "largo"),
    c("habilidad", tr("Habilidad"), "opcion", ops=[("conduccion", tr("conducción")), ("punteria", tr("puntería")), ("resistencia", tr("resistencia")), ("pesca", tr("pesca"))], req=True),
    c("efecto", tr("Efecto"), "opcion", ops=[("velocidad", tr("velocidad al volante")), ("choques", tr("menos daño al chocar")), ("acierto", tr("acierto")),
                                             ("golpes", tr("menos daño recibido")), ("carrera", tr("correr a pie")), ("picada", tr("pican antes")), ("valor_pez", tr("valor de lo pescado"))], req=True),
    c("valor", tr("Cuánto, en tanto por uno"), "decimal", minimo=0, maximo=1, defecto=0.05)]}
ESQUEMAS["especialidad_negocio"] = {"titulo": tr("Especialidad de un negocio"), "resumen": lambda d: d.get("nombre", d.get("id", "?")), "campos": [
    c("id", tr("Identificador"), req=True), c("nombre", tr("Nombre"), req=True), c("desc", tr("Qué hace"), "largo"),
    c("ingreso_pct", tr("Lo que da de más, por ciento"), "entero", minimo=-100, maximo=500, defecto=10), c("prestigio_min", tr("Prestigio que hace falta para eso"), "entero", minimo=0, maximo=100, defecto=0),
    c("sin_prestigio_pct", tr("Lo que da de más sin ese prestigio"), "entero", minimo=-100, maximo=500, defecto=0),
    c("lealtad_dia", tr("Lealtad que gana el barrio cada día"), "decimal", minimo=0, maximo=10, defecto=0),
    c("jaleo_pct", tr("Probabilidad de jaleo cada día"), "decimal", _PCT, minimo=0, maximo=100, defecto=0), c("multa", tr("Multa por el jaleo"), "entero", minimo=0, maximo=100000, defecto=0)]}
ESQUEMAS["prenda_hijo"] = {"titulo": tr("Prenda para los hijos"), "resumen": lambda d: d.get("nombre", d.get("id", "?")), "campos": [
    c("id", tr("Identificador"), req=True), c("nombre", tr("Nombre, con su artículo"), req=True, ayuda=tr("Como se dice: un anorak, unas botas de agua.")),
    c("etapas", tr("Edades a las que vale"), "textos", tr("Una por línea: bebe, nino, adolescente.")),
    c("tipo", tr("Qué es"), "opcion", ops=[("ropa", tr("ropa")), ("calzado", tr("calzado"))], req=True),
    c("estilo", tr("Estilo"), "texto", tr("Uno de los estilos de la ropa: calle, deporte, elegante, trabajo, fiesta, playa, abrigo o tactica. Ropa y calzado del mismo estilo van conjuntados.")),
    c("precio", tr("Precio"), "entero", minimo=0, maximo=100000, defecto=20)]}
ESQUEMAS["apertura"] = {"titulo": tr("Lo que abre una localidad"), "resumen": lambda d: d.get("mapa", "?"), "campos": [
    c("id", tr("Identificador"), req=True), c("mapa", tr("La localidad"), "ref", ref="mapa", req=True),
    c("requiere", tr("Lo que hace falta"), "opcion", ops=[("barco", tr("tener un barco")), ("misiones", tr("misiones completadas")), ("dinero", tr("dinero ahorrado"))], req=True),
    c("n", tr("Cuántas misiones o cuánto dinero"), "entero", minimo=0, maximo=100000000, defecto=1), c("texto", tr("Cómo se dice lo que falta"), ayuda=tr("Hueco: {n}."))]}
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
             ("niveles_seguridad", tr("La seguridad contratada: los escalones"), "nivel_seguridad"),
             ("habilidades_mas", _TITULOS["habilidades_mas"], "ajuste_habilidades_mas"), ("talentos", tr("Los talentos de las habilidades"), "talento"),
             ("mascotas_mas", _TITULOS["mascotas_mas"], "ajuste_mascotas_mas"), ("desgaste", _TITULOS["desgaste"], "ajuste_desgaste"),
             ("mercado_vivo", _TITULOS["mercado_vivo"], "ajuste_mercado_vivo"), ("negocios_vida", _TITULOS["negocios_vida"], "ajuste_negocios_vida"),
             ("especialidades_negocio", tr("Las especialidades de los negocios"), "especialidad_negocio"),
             ("mundo_abierto", _TITULOS["mundo_abierto"], "ajuste_mundo_abierto"), ("aperturas", tr("Lo que abre cada localidad"), "apertura"),
             ("novatos", _TITULOS["novatos"], "ajuste_novatos"), ("banda_heridos", _TITULOS["banda_heridos"], "ajuste_banda_heridos"),
             ("ninera", _TITULOS["ninera"], "ajuste_ninera"), ("ropa_hijos", _TITULOS["ropa_hijos"], "ajuste_ropa_hijos"),
             ("prendas_hijos", tr("La ropa de tus hijos: las prendas"), "prenda_hijo")]


def aplicar(esquemas, secciones):
    esquemas.update(ESQUEMAS)
    pos = next((k for k, x in enumerate(secciones) if x[0] == "escenas_esquiva"), len(secciones) - 1) + 1
    secciones[pos:pos] = SECCIONES
