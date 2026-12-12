<<<<<<< 60b3e22df410947b9c5292bc15debb6b3671310a
"""Servicios independientes junto a los comercios de carretera."""
from juego.i18n import tr


def aplicar(esquemas, c):
    esquemas["lugar"]["campos"].append(
        c("servicio_carretera", tr("Servicio independiente de carretera"), "opcion",
          tr("El surtidor y el alojamiento cobran por separado del negocio de comida. Solo se atiende a quien está presente en el servicio."),
          ops=[("", tr("Sin servicio independiente")), ("surtidor", tr("Surtidor de carretera")),
               ("descanso", tr("Alojamiento de carretera"))],
          si=lambda d: d.get("tipo") in ("tienda", "hotel")))
=======
"""Esquema del editor para las carreteras entre localidades, los tráileres y el parque de rampas (issue 156;
data/datos/carreteras.json; juego/carretera.py, juego/carretera_viaje.py y juego/parque_rampas.py): los números y las
frases, los tipos de tramo, las carreteras con sus tramos y paradas, los sucesos, las cargas y las rampas del parque.
Añade además a la ficha de los vehículos las marcas «tráiler» y «solo sin conexión», y deja ver la clase especial de un
monumento (la central de cargas y el parque de rampas)."""
from juego.i18n import tr
from juego import carretera, parque_rampas


def c(k, e, t="texto", ayuda="", **kw):
    d = {"k": k, "e": e, "t": t, "ayuda": ayuda}
    d.update(kw)
    return d


_G_VIAJE = tr("El viaje")
_G_FIS = tr("Cómo va el vehículo")
_G_TRA = tr("Tráfico y sucesos")
_G_PAR = tr("Paradas")
_G_TRL = tr("El tráiler")
_G_PAGA = tr("La paga")
_G_MUL = tr("Básculas y multas")
_G_CARGA = tr("La carga")
_G_PRQ = tr("El parque")
_PCT = tr("Por ciento, de 0 a 100.")

# clave: (etiqueta, grupo, ayuda, mínimo, máximo)
_NUM_CARRETERA = {
    "compresion": (tr("Segundos de carretera por cada segundo de juego"), _G_VIAJE, tr("Con 8, un kilómetro a cien por hora se hace en cuatro segundos y medio."), 1, 60),
    "acelerado": (tr("Cuánto acelera el viaje la N"), _G_VIAJE, tr("Multiplicador, con el piloto automático."), 1, 20),
    "largo_larga": (tr("Kilómetros por cada kilómetro del mapa, con carreteras largas"), _G_VIAJE, "", 1, 10),
    "largo_muy_larga": (tr("Kilómetros por cada kilómetro del mapa, con carreteras muy largas"), _G_VIAJE, "", 1, 10),
    "acel_base": (tr("Aceleración en carretera"), _G_FIS, tr("Por la del vehículo: 0,35 es la de serie."), 0.01, 5),
    "freno_base": (tr("Frenada en carretera"), _G_FIS, tr("Por la del vehículo."), 0.01, 5),
    "roce": (tr("Lo que frena sin pisar nada"), _G_FIS, tr("Kilómetros por hora por segundo."), 0.1, 20),
    "freno_motor": (tr("Lo que frena el freno motor"), _G_FIS, tr("Kilómetros por hora por segundo, sin calentar los frenos."), 0.1, 20),
    "pendiente_fuerza": (tr("Cuánto se nota la cuesta"), _G_FIS, tr("Por cada punto de pendiente; con carga, más."), 0, 2),
    "ton_ref": (tr("Toneladas que dejan la aceleración y la frenada a la mitad"), _G_FIS, "", 1, 100),
    "firme_factor": (tr("Velocidad máxima en la tierra"), _G_FIS, tr("Multiplicador, salvo los todoterrenos."), 0.1, 1),
    "bache_cada_km": (tr("Kilómetros entre bache y bache en la tierra"), _G_FIS, tr("Con cero, no hay baches."), 0, 20),
    "bache_dano": (tr("Daño de un bache"), _G_FIS, "", 0, 100),
    "calor_sube": (tr("Lo que se calientan los frenos bajando con carga"), _G_FIS, tr("Por segundo frenando; a 100 ya casi no frenan. Con cero, no se calientan."), 0, 100),
    "calor_baja": (tr("Lo que se enfrían por segundo sin frenar"), _G_FIS, "", 0.1, 100),
    "calor_aviso": (tr("Calor de los frenos con el que se avisa"), _G_FIS, tr("De 0 a 100."), 1, 100),
    "calor_fatiga": (tr("Lo que frenan con los frenos fatigados"), _G_FIS, tr("Multiplicador: 0,35 es un tercio."), 0.05, 1),
    "trafico_poco": (tr("Tráfico con poco"), _G_TRA, tr("Multiplicador de la opción."), 0, 5),
    "trafico_mucho": (tr("Tráfico con mucho"), _G_TRA, tr("Multiplicador de la opción."), 0.1, 10),
    "trafico_vista": (tr("Kilómetros a los que se oye un vehículo delante"), _G_TRA, "", 0.05, 2),
    "trafico_aviso": (tr("Kilómetros a los que avisa el pitido"), _G_TRA, "", 0.02, 1),
    "trafico_choque": (tr("Kilómetros a los que ya chocas"), _G_TRA, "", 0.005, 0.2),
    "carril_libre": (tr("Kilómetros libres para cambiar de carril"), _G_TRA, "", 0.005, 0.5),
    "dano_choque": (tr("Daño por cada kilómetro por hora de más al chocar"), _G_TRA, "", 0, 10),
    "dano_frontal": (tr("Daño de un choque de frente"), _G_TRA, "", 1, 500),
    "suceso_cada_km": (tr("Kilómetros entre suceso y suceso"), _G_TRA, tr("Más o menos. Con cero, no hay sucesos."), 0, 200),
    "suceso_aviso": (tr("Kilómetros de aviso de un suceso"), _G_TRA, "", 0.05, 3),
    "aviso_lejos": (tr("Kilómetros a los que se avisa de una parada"), _G_PAR, "", 0.2, 10),
    "aviso_cerca": (tr("Kilómetros del segundo aviso"), _G_PAR, "", 0.05, 3),
    "vel_parada": (tr("Velocidad para entrar en una parada"), _G_PAR, tr("Kilómetros por hora, por el carril derecho."), 5, 120),
    "ventana_parada": (tr("Kilómetros de entrada de una parada"), _G_PAR, "", 0.02, 2),
    "autonomia_km": (tr("Kilómetros que da un depósito lleno"), _G_PAR, tr("Con la opción de combustible; con carga, menos."), 10, 5000),
    "precio_gasoleo": (tr("Precio del litro de gasóleo profesional"), _G_PAR, "", 0, 20),
    "cafe_precio": (tr("Precio de un café"), _G_PAR, "", 0, 100),
    "comida_precio": (tr("Precio de una comida"), _G_PAR, "", 0, 500),
    "descanso_horas": (tr("Horas que pasan al descansar"), _G_PAR, "", 0.1, 12),
    "dormir_horas": (tr("Horas que pasan al dormir en la cabina"), _G_PAR, "", 0.5, 24),
    "animo_mirador": (tr("Ánimo que da un mirador"), _G_PAR, "", 0, 100),
    "animo_descanso": (tr("Ánimo que da un descanso"), _G_PAR, "", 0, 100),
}
_FRASES_CARRETERA = {
    "frases_empieza": (tr("Al empezar el viaje"), "{carretera}, {destino}, {km}, {tramo}"),
    "frases_tramo": (tr("Al empezar un tramo"), "{tramo}, {carriles}, {limite}"),
    "frases_subida": (tr("Empieza una subida"), "{pendiente}, {km}"), "frases_bajada": (tr("Empieza una bajada"), "{pendiente}, {km}"),
    "frases_tierra": (tr("Empieza la tierra"), ""), "frases_asfalto": (tr("Vuelve el asfalto"), ""),
    "frases_parada_lejos": (tr("Primer aviso de una parada"), "{parada}, {km}"), "frases_parada_cerca": (tr("Segundo aviso de una parada"), "{parada}, {vel}"),
    "frases_parada_entras": (tr("Entras en una parada"), "{parada}"), "frases_parada_pasada": (tr("Pasas de largo una parada"), "{parada}"),
    "frases_bascula_abierta": (tr("La báscula está abierta"), ""), "frases_bascula_cerrada": (tr("La báscula está cerrada"), ""),
    "frases_bascula_saltada": (tr("Te saltas una báscula abierta"), ""), "frases_pesaje": (tr("Al pesar"), "{peso}, {maximo}"),
    "frases_pesaje_bien": (tr("Peso en regla"), ""), "frases_pesaje_mal": (tr("Con sobrepeso"), ""), "frases_control": (tr("Te para un control"), ""),
    "frases_trafico_delante": (tr("Alguien más lento delante"), "{que}"), "frases_trafico_bloquea": (tr("No se puede cambiar de carril"), ""),
    "frases_choque_trafico": (tr("Chocas por detrás"), "{que}"), "frases_frontal": (tr("Choque de frente"), "{que}"),
    "frases_frente_aviso": (tr("Viene alguien de frente"), "{que}"), "frases_calor": (tr("Los frenos se calientan"), ""),
    "frases_fatiga": (tr("Los frenos ya casi no frenan"), ""), "frases_frenos_bien": (tr("Los frenos se enfrían"), ""), "frases_bache": (tr("Un bache"), ""),
    "frases_seco": (tr("Sin combustible en la carretera"), ""), "frases_llegas": (tr("Al llegar"), "{km}, {destino}, {hora}"),
    "frases_vuelta": (tr("Al dar la vuelta"), "{origen}"), "frases_mirador": (tr("En un mirador"), ""), "frases_descanso": (tr("Al descansar"), ""),
    "frases_cafe": (tr("Un café"), ""), "frases_comida": (tr("Una comida"), ""), "frases_dormir": (tr("Al dormir en la cabina"), ""),
    "frases_repostar": (tr("Al repostar"), "{litros}, {euros}"),
}
_LISTAS_CARRETERA = {
    "nombres_descanso": (tr("Nombres de áreas de descanso"), tr("Para las carreteras que no están en los datos. Uno por línea.")),
    "nombres_gasolinera": (tr("Nombres de gasolineras para tráileres"), tr("Uno por línea.")),
    "nombres_bascula": (tr("Nombres de básculas"), tr("Uno por línea.")),
    "nombres_mirador": (tr("Nombres de miradores"), tr("Uno por línea.")),
    "nombres_venta": (tr("Nombres de ventas de carretera"), tr("Uno por línea.")),
    "nombres_trafico_coche": (tr("Cómo se dice un coche de la carretera"), tr("Con su artículo: un coche. Uno por línea.")),
    "nombres_trafico_camion": (tr("Cómo se dice un camión de la carretera"), tr("Con su artículo: un camión. Uno por línea.")),
}
_NUM_TRAILER = {
    "trailer_precio": (tr("Precio del tráiler"), _G_TRL, "", 0, 10000000),
    "tara": (tr("Toneladas del tráiler vacío"), _G_TRL, "", 1, 100),
    "peso_max": (tr("Toneladas como mucho, con la carga"), _G_TRL, "", 1, 200),
    "empresa_pct": (tr("Lo que cobras con un tráiler de la empresa"), _G_TRL, _PCT, 0, 100),
    "marcha_atras_cada": (tr("Segundos entre pitido y pitido marcha atrás"), _G_TRL, "", 0.2, 5),
    "radio_entrega": (tr("Metros del destino para descargar"), _G_TRL, "", 3, 100),
    "carga_minutos": (tr("Minutos que se tarda en cargar"), _G_TRL, "", 0, 600),
    "ofertas": (tr("Encargos que ofrece cada central al día"), _G_TRL, "", 1, 20),
    "cancelar_multa": (tr("Lo que cuesta anular un encargo"), _G_TRL, "", 0, 100000),
    "paga_km": (tr("Euros por kilómetro"), _G_PAGA, "", 0.1, 1000),
    "paga_ton": (tr("Paga de más por tonelada"), _G_PAGA, tr("0,03 es un 3 por ciento más por cada tonelada."), 0, 1),
    "fragil_paga": (tr("Paga de la carga frágil"), _G_PAGA, tr("Multiplicador."), 0.1, 10),
    "refrigerada_paga": (tr("Paga de la refrigerada"), _G_PAGA, tr("Multiplicador."), 0.1, 10),
    "peligrosa_paga": (tr("Paga de la peligrosa"), _G_PAGA, tr("Multiplicador."), 0.1, 10),
    "sobrepeso_paga": (tr("Paga con sobrepeso"), _G_PAGA, tr("Multiplicador."), 0.1, 10),
    "sobrepeso_pct": (tr("Probabilidad de que una carga normal vaya con sobrepeso"), _G_PAGA, _PCT, 0, 100),
    "bascula_abierta_pct": (tr("Probabilidad de que una báscula esté abierta"), _G_MUL, tr("Cada día. Por ciento, de 0 a 100."), 0, 100),
    "multa_sobrepeso": (tr("Multa por sobrepeso"), _G_MUL, "", 0, 100000), "puntos_sobrepeso": (tr("Puntos del carné por sobrepeso"), _G_MUL, "", 0, 15),
    "multa_bascula": (tr("Multa por saltarse una báscula"), _G_MUL, "", 0, 100000), "puntos_bascula": (tr("Puntos del carné por saltársela"), _G_MUL, "", 0, 15),
    "control_pct": (tr("Probabilidad de un control tras saltarte una báscula"), _G_MUL, _PCT, 0, 100),
    "multa_vertido": (tr("Multa por derramar una carga peligrosa"), _G_MUL, "", 0, 1000000),
    "frio_horas_extra": (tr("Horas de margen de la carga refrigerada"), _G_CARGA, tr("Además de lo que se tarda a sesenta por hora."), 0, 100),
    "frio_pct_hora": (tr("Lo que se estropea por hora fuera de plazo"), _G_CARGA, _PCT, 0, 100),
    "fragil_golpe": (tr("Lo que se rompe la frágil por punto de daño"), _G_CARGA, "", 0, 10),
    "fragil_bache": (tr("Lo que se rompe la frágil en un bache"), _G_CARGA, "", 0, 100),
    "fragil_frenazo": (tr("Lo que se rompe la frágil por segundo de frenazo"), _G_CARGA, tr("Frenando a más de sesenta."), 0, 100),
    "peligrosa_umbral": (tr("Salud del tráiler con la que se derrama la peligrosa"), _G_CARGA, tr("Por ciento de su resistencia."), 0, 100),
}
_FRASES_TRAILER = {
    "frases_compra": (tr("Al comprar el tráiler"), "{nombre}"), "frases_empresa": (tr("Con un tráiler de la empresa"), ""),
    "frases_carga": (tr("Al cargar"), "{carga}, {ton}, {destino}"), "frases_entrega": (tr("Al descargar"), "{destino}, {euros}"),
    "frases_entrega_dano": (tr("Si la carga llega dañada"), "{estado}"), "frases_cerca_destino": (tr("Cerca del destino"), "{destino}"),
    "frases_fragil_rota": (tr("Se rompe algo frágil"), ""), "frases_fria_mal": (tr("Se pasa el plazo del frío"), ""),
    "frases_peligrosa": (tr("Se derrama la peligrosa"), ""), "frases_cancela": (tr("Al anular"), "{euros}"),
    "frases_sin_trailer": (tr("Sin tráiler"), ""), "frases_explica": (tr("Cómo funcionan los encargos"), ""),
}
_NUM_PARQUE = {
    "tanda_segundos": (tr("Segundos de una tanda"), _G_PRQ, "", 10, 3600),
    "premio_salto": (tr("Euros por salto limpio en la tanda"), _G_PRQ, "", 0, 100000),
    "premio_record": (tr("Premio por batir tu récord"), _G_PRQ, "", 0, 1000000),
    "entrada": (tr("Precio de la entrada"), _G_PRQ, "", 0, 100000),
}
_FRASES_PARQUE = {
    "frases_entrar": (tr("Al entrar"), ""), "frases_tanda": (tr("Empieza la tanda"), "{segundos}"), "frases_tanda_salto": (tr("Un salto en la tanda"), "{n}"),
    "frases_tanda_fin": (tr("Acaba la tanda"), "{n}, {euros}"), "frases_record": (tr("Récord nuevo"), "{antes}, {euros}"), "frases_salir": (tr("Al salir"), ""),
}
_ENTEROS = ("trailer_precio", "ofertas", "cancelar_multa", "multa_sobrepeso", "puntos_sobrepeso", "multa_bascula", "puntos_bascula", "multa_vertido",
            "sobrepeso_pct", "bascula_abierta_pct", "control_pct", "empresa_pct", "radio_entrega", "carga_minutos", "tanda_segundos", "premio_salto",
            "premio_record", "entrada", "vel_parada", "dano_frontal", "cafe_precio", "comida_precio", "autonomia_km")


def _campos(aj, numeros, frases=None, listas=None):
    campos = [c("id", tr("Identificador"), req=True, defecto="general", ayuda=tr("Déjalo en general: solo se usa el primero."))]
    for k, serie in aj._n.items():
        e, grupo, ayuda, minimo, maximo = numeros[k]
        campos.append(c(k, e, "entero" if k in _ENTEROS else "decimal", ayuda, minimo=minimo, maximo=maximo, grupo=grupo,
                        defecto=int(serie) if float(serie).is_integer() else serie))
    for k in aj._l:
        if listas and k in listas:
            e, ayuda = listas[k]
            campos.append(c(k, e, "textos", ayuda, grupo=tr("Listas")))
            continue
        e, huecos = frases[k]
        campos.append(c(k, e, "textos", (tr("Una por línea; se dice una al azar. ") + (tr("Huecos: ") + huecos + "." if huecos else "")).strip(), grupo=tr("Frases")))
    return campos


_FIRMES = [("asfalto", tr("Asfalto")), ("tierra", tr("Tierra: terracería, más despacio y con baches"))]
_PARADAS = [("descanso", tr("Área de descanso: descansar, dormir y café")), ("gasolinera", tr("Gasolinera para tráileres: gasóleo, café y comida")),
            ("bascula", tr("Báscula: pesar el tráiler cargado")), ("mirador", tr("Mirador: el paisaje, que anima")), ("venta", tr("Venta de carretera: comida y café"))]
_CARGAS = [("normal", tr("Normal")), ("fragil", tr("Frágil: sufre con golpes, baches y frenazos")), ("refrigerada", tr("Refrigerada: con plazo")),
           ("peligrosa", tr("Peligrosa: paga más; un golpe fuerte la derrama"))]
_SUCESOS = [("obras", tr("Obras: un carril cortado")), ("animal", tr("Algo en el camino: hay que frenar"))]
_HACIA = [("N", tr("Norte")), ("E", tr("Este")), ("S", tr("Sur")), ("O", tr("Oeste"))]

ESQUEMAS = {
    "ajuste_carretera": {"titulo": tr("Las carreteras: números y frases"), "resumen": lambda d: tr("Compresión {n}").format(n=d.get("compresion", 8)),
                         "campos": _campos(carretera.AJ, _NUM_CARRETERA, _FRASES_CARRETERA, _LISTAS_CARRETERA)},
    "ajuste_trailer": {"titulo": tr("Los tráileres y los encargos de carga: números y frases"),
                       "resumen": lambda d: tr("Tráiler a {n} euros").format(n=d.get("trailer_precio", 32000)), "campos": _campos(carretera.AJT, _NUM_TRAILER, _FRASES_TRAILER)},
    "ajuste_parque_rampas": {"titulo": tr("El parque de rampas: números y frases"), "resumen": lambda d: tr("Tandas de {n} segundos").format(n=d.get("tanda_segundos", 180)),
                             "campos": _campos(parque_rampas.AJ, _NUM_PARQUE, _FRASES_PARQUE)},
    "tramo_carretera": {"titulo": tr("Tipo de tramo de carretera"), "resumen": lambda d: f"{d.get('id', '?')}: {d.get('nombre', '?')}", "campos": [
        c("id", tr("Identificador"), req=True, ayuda=tr("Los que acaban en _sube y _baja son pareja: la subida de ida es la bajada de vuelta.")),
        c("nombre", tr("Cómo se dice"), req=True, ayuda=tr("Con su artículo: la autovía.")),
        c("carriles", tr("Carriles por sentido"), "entero", tr("Con uno, a la izquierda va el contrario."), minimo=1, maximo=6, defecto=1),
        c("limite", tr("Límite de velocidad"), "entero", tr("Kilómetros por hora."), minimo=10, maximo=200, defecto=90),
        c("pendiente", tr("Pendiente"), "decimal", tr("Por ciento: positiva sube, negativa baja."), minimo=-20, maximo=20, defecto=0),
        c("firme", tr("Firme"), "opcion", ops=_FIRMES, defecto="asfalto"),
        c("trafico", tr("Vehículos por kilómetro en tu sentido"), "decimal", minimo=0, maximo=30, defecto=2),
        c("camiones", tr("De ellos, camiones"), "decimal", _PCT, minimo=0, maximo=100, defecto=25),
        c("contrario", tr("Los que vienen de frente, en las de un carril"), "decimal", tr("Cuantos más, más arriesgado adelantar."), minimo=0, maximo=30, defecto=0)]},
    "tramo_de_carretera": {"titulo": tr("Tramo"), "resumen": lambda d: f"{d.get('tipo', '?')} ({d.get('parte', 1)})", "campos": [
        c("tipo", tr("Tipo de tramo"), "texto", tr("El identificador de un tipo de tramo."), req=True, defecto="nacional"),
        c("parte", tr("Parte de la carretera"), "decimal", tr("Lo que mide frente a los demás tramos: con 7 y 3, el primero es el 70 por ciento."), minimo=0.01, maximo=1000, defecto=1),
        c("nombre", tr("Nombre"), ayuda=tr("Con su artículo: la subida al Puerto del Cuervo. Vacío: el de su tipo.")),
        c("nombre_vuelta", tr("Nombre en el otro sentido"), ayuda=tr("Para las cuestas: la bajada del Puerto del Cuervo. Vacío: el mismo.")),
        c("carriles", tr("Carriles por sentido, si son otros"), "entero", minimo=1, maximo=6)]},
    "parada_de_carretera": {"titulo": tr("Parada"), "resumen": lambda d: f"{d.get('nombre', '?')} ({d.get('tipo', '?')})", "campos": [
        c("tipo", tr("Tipo de parada"), "opcion", ops=_PARADAS, req=True, defecto="descanso"),
        c("nombre", tr("Nombre"), req=True, ayuda=tr("Con su artículo: el Área de descanso El Pinar.")),
        c("en", tr("Dónde está"), "decimal", tr("De 0, la salida, a 1, la llegada: 0,5 es la mitad."), minimo=0, maximo=1, defecto=0.5),
        c("desc", tr("Descripción"), "largo")]},
    "carretera": {"titulo": tr("Carretera entre dos localidades"), "resumen": lambda d: f"{d.get('nombre', '?')}: {d.get('de', '?')} - {d.get('a', '?')}", "campos": [
        c("id", tr("Identificador"), req=True),
        c("nombre", tr("Nombre"), req=True, ayuda=tr("Con su artículo: la Autovía del Norte.")),
        c("de", tr("Desde la localidad"), "ref", ref="mapa", req=True, defecto="puerto_bravo"),
        c("a", tr("Hasta la localidad"), "ref", ref="mapa", req=True, defecto="villaseca", ayuda=tr("Vale para los dos sentidos: a la vuelta, los tramos van al revés.")),
        c("tramos", tr("Tramos"), "lista", tr("En orden, desde la salida."), sub="tramo_de_carretera", req=True),
        c("paradas", tr("Paradas"), "lista", sub="parada_de_carretera")]},
    "suceso_carretera": {"titulo": tr("Suceso en la carretera"), "resumen": lambda d: d.get("texto", "?")[:70], "campos": [
        c("id", tr("Identificador"), req=True),
        c("tipo", tr("Qué pasa"), "opcion", ops=_SUCESOS, req=True, defecto="animal"),
        c("texto", tr("Lo que se dice"), "largo", req=True, ayuda=tr("Huecos: {metros} y {vel}.")),
        c("carril", tr("Carril cortado, en las obras"), "opcion", ops=[("izquierdo", tr("El izquierdo")), ("derecho", tr("El derecho"))], defecto="izquierdo"),
        c("velocidad", tr("Velocidad para pasar sin golpe"), "entero", tr("Kilómetros por hora, en lo que se cruza."), minimo=0, maximo=200, defecto=20),
        c("firme", tr("Solo en este firme"), "opcion", ops=[("", tr("En cualquiera"))] + _FIRMES, defecto=""),
        c("peso", tr("Cuánto sale"), "decimal", minimo=0, maximo=100, defecto=1)]},
    "carga_trailer": {"titulo": tr("Carga del tráiler"), "resumen": lambda d: f"{d.get('nombre', '?')} ({d.get('tipo', '?')})", "campos": [
        c("id", tr("Identificador"), req=True),
        c("nombre", tr("Qué es"), req=True, ayuda=tr("Tras «toneladas de»: palés de ladrillo.")),
        c("tipo", tr("Clase de carga"), "opcion", ops=_CARGAS, req=True, defecto="normal"),
        c("ton_min", tr("Toneladas como poco"), "entero", minimo=1, maximo=60, defecto=5),
        c("ton_max", tr("Toneladas como mucho"), "entero", minimo=1, maximo=60, defecto=15),
        c("peso", tr("Cuánto sale"), "decimal", minimo=0, maximo=100, defecto=1),
        c("desc", tr("Descripción"), "largo", tr("Se dice con F1 en el encargo."))]},
    "rampa_parque": {"titulo": tr("Rampa del parque"), "resumen": lambda d: f"{d.get('nombre', '?')} ({d.get('velocidad', '?')})", "campos": [
        c("id", tr("Identificador"), req=True), c("nombre", tr("Nombre"), req=True),
        c("mapa", tr("Localidad"), "ref", ref="mapa", defecto="parque_rampas"),
        c("cruce", tr("Cruce"), "par", tr("Avenida y calle del cruce desde el que se cuenta."), etiquetas=(tr("Cruce: avenida"), tr("Cruce: calle")), req=True),
        c("hacia", tr("Hacia dónde se salta"), "opcion", ops=_HACIA, defecto="N"),
        c("metros", tr("Metros desde el cruce"), "entero", minimo=5, maximo=80, defecto=30),
        c("velocidad", tr("Velocidad que hace falta"), "entero", tr("Kilómetros por hora."), minimo=10, maximo=250, defecto=60),
        c("largo", tr("Metros que vuela"), "entero", minimo=5, maximo=200, defecto=25),
        c("pista", tr("Dónde está"), "largo")]},
}
SECCIONES = [("ajuste_carretera", tr("Las carreteras: números y frases"), "ajuste_carretera"),
             ("tramos_carretera", tr("Las carreteras: tipos de tramo"), "tramo_carretera"),
             ("carreteras", tr("Las carreteras entre localidades"), "carretera"),
             ("sucesos_carretera", tr("Las carreteras: sucesos"), "suceso_carretera"),
             ("ajuste_trailer", tr("Los tráileres y los encargos: números y frases"), "ajuste_trailer"),
             ("cargas_trailer", tr("Los tráileres: cargas"), "carga_trailer"),
             ("ajuste_parque_rampas", tr("El parque de rampas: números y frases"), "ajuste_parque_rampas"),
             ("rampas_parque", tr("El parque de rampas: rampas"), "rampa_parque")]

_CAMPOS_VEHICULO = [
    c("trailer", tr("Es un tráiler con caja"), "si_no", tr("Carga los encargos de las centrales de cargas: lo que lleva pesa, pita marcha atrás y suena su freno de aire.")),
    c("solo_sin_conexion", tr("Solo sin conexión"), "si_no", tr("No existe en los servidores en línea: no entra en la huella del mundo ni se manda al servidor."), defecto=False),
]
_ESPECIALES = ("central_cargas", "parque_rampas", "caseta_rampas")


def aplicar(esquemas, secciones):
    esquemas.update(ESQUEMAS)
    veh = esquemas.get("vehiculo")
    if veh is not None:
        pos = next((k for k, x in enumerate(veh["campos"]) if x["k"] == "desc"), len(veh["campos"]))
        for campo in _CAMPOS_VEHICULO:
            if not any(x["k"] == campo["k"] for x in veh["campos"]):
                veh["campos"].insert(pos, dict(campo))
                pos += 1
    lugar = esquemas.get("lugar")
    esp = next((x for x in lugar["campos"] if x["k"] == "especial"), None) if lugar is not None else None
    if esp is not None and callable(esp.get("si")):                # en un monumento: la central de cargas o el parque de rampas
        antes = esp["si"]
        esp["si"] = lambda d, antes=antes: antes(d) or (d.get("tipo") == "monumento" and d.get("especial") in _ESPECIALES)
        esp["ayuda"] = esp.get("ayuda", "") + " " + tr("En un monumento: central_cargas es una central de cargas, parque_rampas la puerta del parque de rampas y caseta_rampas su caseta.")
    mapa = esquemas.get("mapa")
    tipo = next((x for x in mapa["campos"] if x["k"] == "tipo"), None) if mapa is not None else None
    if tipo is not None and not any(o[0] == "recinto" for o in tipo.get("ops", [])):    # el pabellón, la galería de tiro y el parque de rampas
        tipo["ops"] = list(tipo["ops"]) + [("recinto", tr("Recinto cerrado, solo sin conexión: un pabellón, una galería o un parque"))]
    pos = next((k for k, x in enumerate(secciones) if x[0] == "sucesos_inquilino"), len(secciones) - 1) + 1
    secciones[pos:pos] = SECCIONES
>>>>>>> b1cda596969c685ee1b0a86905c169ebe12ce5fe
