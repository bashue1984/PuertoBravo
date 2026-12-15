"""Esquema del editor para los sueños al dormir, las sustancias que quitan la voluntad y el tiempo real
(data/datos/suenos_noche.json; juego/suenos_noche.py, juego/voluntad.py y juego/tiempo_real.py): los números y las
frases, cada sueño con sus pasos, sus elecciones y su mundo, los ruidos que despiertan y los giros sin lógica. Añade a la
ficha de las sustancias su sonido al tomarla y lo que hace con la voluntad."""
from juego.i18n import tr
from juego import suenos_noche, tiempo_real, voluntad


def c(k, e, t="texto", ayuda="", **kw):
    d = {"k": k, "e": e, "t": t, "ayuda": ayuda}
    d.update(kw)
    return d


_G_CUANDO = tr("Cuándo se sueña")
_G_TONO = tr("De qué tono")
_G_FIN = tr("Cómo acaba")
_G_DUR = tr("Lo que dura")
_G_HUELLA = tr("Lo que queda")
_PCT = tr("Por ciento, de 0 a 100.")

# clave: (etiqueta, grupo, ayuda, mínimo, máximo)
_NUM_SUENOS = {
    "prob_base": (tr("Probabilidad de soñar una noche"), _G_CUANDO, _PCT, 0, 100),
    "prob_siesta": (tr("Probabilidad de soñar en una siesta"), _G_CUANDO, tr("Durmiendo menos de las horas de abajo."), 0, 100),
    "horas_min": (tr("Horas de sueño para que cuente como noche"), _G_CUANDO, "", 0.5, 24),
    "pocas": (tr("Con pocas veces, por cuánto se multiplica"), _G_CUANDO, "", 0.01, 10),
    "muchas": (tr("Con a menudo, por cuánto se multiplica"), _G_CUANDO, "", 0.01, 10),
    "espera_inicio": (tr("Segundos tras acostarte antes de empezar a soñar"), _G_CUANDO, tr("Para que se oiga lo que dice el juego al dormir."), 0, 60),
    "espera_max": (tr("Segundos que espera a que vuelvas al juego"), _G_CUANDO, tr("Si en ese rato no vuelves, esa noche no se sueña."), 1, 600),
    "no_repetir_dias": (tr("Días antes de repetir un sueño"), _G_CUANDO, tr("Con cero, se puede repetir cuando sea."), 0, 365),
    "peso_agradable": (tr("Peso de los sueños bonitos"), _G_TONO, "", 0, 1000),
    "peso_pesadilla": (tr("Peso de las pesadillas"), _G_TONO, "", 0, 1000),
    "peso_raro": (tr("Peso de los sueños sin lógica"), _G_TONO, "", 0, 1000),
    "peso_erotico": (tr("Peso de los eróticos"), _G_TONO, tr("Solo con el contenido para adultos."), 0, 1000),
    "erotico_a_menudo": (tr("Con eróticos a menudo, por cuánto se multiplica"), _G_TONO, "", 0.01, 10),
    "pesadilla_animo_bajo": (tr("Con el ánimo bajo, las pesadillas por"), _G_TONO, "", 0.01, 10),
    "pesadilla_calle": (tr("Durmiendo en la calle o en la cárcel, las pesadillas por"), _G_TONO, "", 0.01, 10),
    "humedo_pct": (tr("Probabilidad de que un erótico acabe en sueño húmedo"), _G_FIN, _PCT, 0, 100),
    "corte_normal": (tr("Probabilidad de corte con cortes a veces"), _G_FIN, tr("En cada paso que se puede cortar."), 0, 100),
    "corte_pocos": (tr("Probabilidad de corte con pocos cortes"), _G_FIN, "", 0, 100),
    "corte_muchos": (tr("Probabilidad de corte con muchos cortes"), _G_FIN, "", 0, 100),
    "corte_min_pct": (tr("En el mundo, a qué parte del sueño se mira si se corta"), _G_FIN, _PCT, 0, 100),
    "ruido_pct": (tr("Probabilidad de que te despierte un ruido"), _G_FIN, _PCT, 0, 100),
    "giro_pct": (tr("Probabilidad de un giro sin lógica"), _G_FIN, tr("En cada paso que lo admite y, en el mundo, cada rato."), 0, 100),
    "giros_max": (tr("Giros sin lógica como mucho en un sueño"), _G_FIN, "", 0, 20),
    "giro_cada": (tr("En el mundo, segundos entre giro y giro"), _G_FIN, "", 1, 600),
    "max_segundos_mundo": (tr("Segundos que dura como mucho un sueño en el mundo"), _G_DUR, "", 10, 3600),
    "max_segundos_escena": (tr("Segundos que dura como mucho un sueño que se sueña solo"), _G_DUR, "", 10, 3600),
    "pausa_eleccion": (tr("Segundos antes de que el juego elija por ti"), _G_DUR, tr("Con el sueño soñándose solo."), 0, 60),
    "animo_agradable": (tr("Ánimo que da un sueño bonito"), _G_HUELLA, tr("Con la opción «Al despertar, el sueño se nota»."), 0, 100),
    "animo_pesadilla": (tr("Ánimo que quita una pesadilla"), _G_HUELLA, "", 0, 100),
    "suciedad_humedo": (tr("Suciedad tras un sueño húmedo"), _G_HUELLA, "", 0, 100),
    "pareja_real_pct": (tr("Probabilidad de que salga tu pareja de verdad"), _G_HUELLA, tr("Si no, alguien inventado que te atrae."), 0, 100),
    "diario_max": (tr("Sueños que guarda el diario"), _G_HUELLA, "", 1, 500),
}
_FRASES_SUENOS = {
    "frases_empieza": (tr("Al empezar a soñar"), ""), "frases_preguntar": (tr("Al preguntar qué haces"), ""),
    "frases_despertar_suave": (tr("Despiertas con calma"), ""), "frases_despertar_corte": (tr("Despiertas de golpe"), ""),
    "frases_despertar_muerte": (tr("Despiertas de una pesadilla"), ""), "frases_despertar_ruido": (tr("Te despierta un ruido"), "{ruido}"),
    "frases_despertar_humedo": (tr("Despiertas de un sueño húmedo"), ""), "frases_al_despertar": (tr("Antes de lo que se dijo al dormir"), ""),
    "frases_no_guardar": (tr("Al guardar soñando"), ""),
}
_LISTAS_SUENOS = {
    "destinos_sueno": (tr("Destinos soñados"), tr("Uno por línea: adónde vas en un sueño de viaje ({destino}).")),
    "nombres_hijos_h": (tr("Nombres de hijos inventados"), tr("Uno por línea, si no tienes hijos.")),
    "nombres_hijos_m": (tr("Nombres de hijas inventadas"), tr("Uno por línea, si no tienes hijos.")),
    "nombres_sueno_h": (tr("Nombres de hombres soñados"), tr("Uno por línea: la otra persona de un sueño, si no es tu pareja.")),
    "nombres_sueno_m": (tr("Nombres de mujeres soñadas"), tr("Uno por línea: la otra persona de un sueño, si no es tu pareja.")),
}
_ENTEROS = ("espera_inicio", "espera_max", "no_repetir_dias", "giros_max", "giro_cada", "max_segundos_mundo", "max_segundos_escena", "diario_max",
            "max_segundos", "salud_corta", "aviso_cada", "desorienta_pct", "minimos_juego")
_NUM_VOLUNTAD = {
    "max_segundos": (tr("Segundos que dura como mucho"), tr("La voluntad"), tr("Aunque la sustancia diga más."), 1, 600),
    "salud_corta": (tr("Salud por debajo de la que se corta"), tr("La voluntad"), "", 0, 100),
    "accion_min": (tr("Segundos como poco de cada acción"), tr("La voluntad"), "", 0.5, 60),
    "accion_max": (tr("Segundos como mucho de cada acción"), tr("La voluntad"), "", 0.5, 60),
    "aviso_cada": (tr("Segundos entre aviso y aviso de que no obedece"), tr("La voluntad"), "", 0, 60),
    "radio_golpe": (tr("Metros a los que golpea, con la opción completa"), tr("La voluntad"), "", 0.5, 20),
    "desorienta_pct": (tr("Probabilidad de que la C diga que no sabes hacia dónde miras"), tr("La voluntad"), _PCT, 0, 100),
}
_FRASES_VOLUNTAD = {
    "frases_pierde": (tr("Al perder la voluntad"), ""), "frases_vuelve": (tr("Al volver en ti"), ""), "frases_no_obedece": (tr("Una tecla que no obedece"), ""),
    "frases_desorienta": (tr("La C, sin saber hacia dónde miras"), ""), "frases_vagar": (tr("Echas a andar"), ""), "frases_correr": (tr("Echas a correr"), ""),
    "frases_quieto": (tr("Te quedas quiet[o|a]"), ""), "frases_reir": (tr("Te ríes"), ""), "frases_tumbarse": (tr("Te tumbas"), ""),
    "frases_gritar": (tr("Gritas"), ""), "frases_atacar": (tr("Golpeas"), ""),
}
_NUM_TIEMPO = {
    "viaje_factor": (tr("Con los viajes reales, por cuánto se alargan los trayectos"), tr("El tiempo real"), tr("En taxi, autobús, tren o avión."), 1, 120),
    "minimos_juego": (tr("Segundos jugados en los que una partida cuenta como nueva"), tr("El tiempo real"), tr("Una partida nueva toma la hora del ordenador de golpe."), 0, 600),
    "aviso_minutos": (tr("Minutos de avance desde los que se dice al abrir la partida"), tr("El tiempo real"),
                      tr("Al abrir una partida, si el reloj avanza o va por delante del ordenador al menos estos minutos, se dice."), 1, 600),
    "horas_cuerpo_max": (tr("Horas que pasa el cuerpo, como mucho, al abrir la partida"), tr("El tiempo real"),
                         tr("El hambre, la sed, el sueño, el perro y las sustancias cuentan como mucho estas horas; los demás días pasan solo en el reloj y el calendario."), 1, 240),
}
_FRASES_TIEMPO = {
    "frases_al_abrir": (tr("Al abrir la partida, el reloj se pone en hora"), "{tiempo}, {hora}, {dia}"),
    "frases_adelantado": (tr("Al abrir la partida, el reloj va por delante del ordenador"), "{tiempo}, {hora}, {dia}"),
}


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


_TONOS = [("agradable", tr("Agradable")), ("pesadilla", tr("Pesadilla")), ("raro", tr("Sin lógica")), ("erotico", tr("Erótico, solo con adultos, nunca explícito"))]
_CLASES = [("escena", tr("Se cuenta paso a paso")), ("mundo", tr("Se juega en el mundo; los pasos son su versión contada")),
           ("recuerdo", tr("Un recuerdo de una misión hecha; los pasos van detrás"))]
_FINALES = [("suave", tr("Con calma")), ("corte", tr("De golpe")), ("muerte", tr("De un salto, como al morir en el sueño")),
            ("ruido", tr("Te despierta un ruido")), ("humedo", tr("Sueño húmedo, solo con adultos"))]
_REQUIERE = [("pareja", tr("Tener pareja")), ("sin_pareja", tr("No tener pareja")), ("hijos", tr("Tener hijos")), ("sin_hijos", tr("No tener hijos")),
             ("perro", tr("Tener perro")), ("banda", tr("Tener banda")), ("ex", tr("Tener una expareja")), ("carcel", tr("Estar en la cárcel"))]
_PERSONAS = [("pareja", tr("Tu pareja, a veces, o alguien que te atrae")), ("ex", tr("Tu expareja, o alguien que te atrae")), ("desconocida", tr("Alguien que te atrae"))]
_DONDE = tr("Una por línea, de entre: casa, hotel, calle, coche, carcel y carretera. Vacío, en cualquier sitio.")
_HUECOS = tr("Huecos: {pareja}, {hijo1}, {hijo2}, {destino}, {lugar}, {localidad}, {nombre}, {perro}; {p:él|ella} cambia con la otra persona y {h:él|ella} con el primer hijo; "
             "[o|a], con tu protagonista.")
_ACCIONES = [("teletransporte", tr("Te lleva a otro sitio")), ("noche", tr("Se hace de noche")), ("lluvia", tr("Llueve")), ("vehiculo", tr("Aparece un coche")),
             ("dinero", tr("Te da dinero")), ("policia", tr("Te busca la policía")), ("piernas", tr("Piernas de plomo"))]

ESQUEMAS = {
    "ajuste_suenos_noche": {"titulo": tr("Los sueños al dormir: números y frases"), "resumen": lambda d: tr("Se sueña un {n} por ciento de las noches").format(n=d.get("prob_base", 35)),
                            "campos": _campos(suenos_noche.AJ, _NUM_SUENOS, _FRASES_SUENOS, _LISTAS_SUENOS)},
    "sueno_noche": {"titulo": tr("Sueño"), "resumen": lambda d: f"{d.get('nombre', '?')} ({d.get('tono', '?')}, {d.get('clase', 'escena')})", "campos": [
        c("id", tr("Identificador"), req=True),
        c("nombre", tr("Nombre"), req=True, ayuda=_HUECOS),
        c("tono", tr("Tono"), "opcion", ops=_TONOS, req=True, defecto="agradable"),
        c("clase", tr("Clase"), "opcion", ops=_CLASES, req=True, defecto="escena", recarga=True),
        c("peso", tr("Cuánto sale"), "decimal", tr("Frente a los demás de su tono."), minimo=0, maximo=100, defecto=1),
        c("adultos", tr("Solo con el contenido para adultos"), "si_no", tr("Los eróticos, siempre."), defecto=False),
        c("donde", tr("Dónde se sueña"), "textos", _DONDE),
        c("requiere", tr("Solo si"), "opcion", ops=_REQUIERE),
        c("persona", tr("Quién es la otra persona"), "opcion", ops=_PERSONAS, defecto="pareja"),
        c("resumen", tr("Lo que queda en el diario de sueños"), "largo", _HUECOS),
        c("final", tr("Cómo acaba si los pasos no lo dicen"), "opcion", ops=_FINALES, defecto="suave"),
        c("pasos", tr("Pasos"), "lista", tr("En orden. Los de un sueño en el mundo son su versión contada."), sub="paso_sueno"),
        c("mundo", tr("El sueño en el mundo"), "objeto", sub="mundo_sueno", si=lambda d: d.get("clase") == "mundo")]},
    "paso_sueno": {"titulo": tr("Paso de un sueño"), "resumen": lambda d: (d.get("texto") or "?")[:70], "campos": [
        c("texto", tr("Lo que se cuenta"), "largo", _HUECOS, req=True),
        c("sonido", tr("Sonido al empezar el paso"), "ref", ref="sonido"),
        c("bucle", tr("Fondo que se queda sonando"), "ref", tr("Cambia el que hubiera."), ref="sonido"),
        c("parar", tr("Callar el fondo"), "si_no", defecto=False),
        c("vol", tr("Volumen"), "decimal", tr("De 0 a 1."), minimo=0, maximo=1),
        c("pausa", tr("Segundos más antes de seguir solo"), "decimal", minimo=0, maximo=60),
        c("elegir", tr("Lo que puedes hacer"), "lista", tr("Si hay algo, se elige con las flechas e Intro."), sub="eleccion_sueno"),
        c("etiqueta", tr("Etiqueta de este paso"), ayuda=tr("Para ir a él desde una elección o desde otro paso.")),
        c("ir", tr("Después, ir al paso con la etiqueta"), ayuda=tr("Vacío, al siguiente.")),
        c("corte", tr("Aquí el sueño se puede cortar"), "si_no", defecto=False),
        c("giro", tr("Aquí puede pasar algo sin lógica"), "si_no", defecto=False),
        c("final", tr("El sueño acaba aquí"), "opcion", ops=_FINALES),
        c("solo_adultos", tr("Solo con el contenido para adultos"), "si_no", defecto=False)]},
    "eleccion_sueno": {"titulo": tr("Elección en un sueño"), "resumen": lambda d: d.get("texto", "?"), "campos": [
        c("texto", tr("Lo que haces"), req=True),
        c("ir", tr("Ir al paso con la etiqueta"), ayuda=tr("Vacío, al siguiente.")),
        c("peso_solo", tr("Cuánto lo elige el juego, con el sueño soñándose solo"), "decimal", minimo=0, maximo=100, defecto=1)]},
    "mundo_sueno": {"titulo": tr("El sueño en el mundo"), "campos": [
        c("texto", tr("Lo que se dice al empezar"), "largo", _HUECOS),
        c("objetivo", tr("El objetivo, con la O"), "largo"),
        c("mapa", tr("Localidad"), "ref", tr("Vacío, una al azar."), ref="mapa"),
        c("lugar_tipo", tr("Tipo de sitio donde empiezas"), ayuda=tr("Por ejemplo bar o casa. Vacío, cualquiera.")),
        c("hora", tr("Hora"), "entero", tr("De 0 a 23. Vacío, la de ahora."), minimo=0, maximo=23),
        c("lluvia", tr("Lluvia"), "opcion", ops=[(True, tr("Llueve")), (False, tr("No llueve"))]),
        c("segundos", tr("Segundos que dura"), "entero", minimo=10, maximo=3600, defecto=180),
        c("final_tiempo", tr("Cómo acaba al pasar ese tiempo"), "opcion", ops=_FINALES, defecto="suave"),
        c("vehiculo", tr("Vehículo"), "ref", ref="modelo"),
        c("en_vehiculo", tr("Empiezas al volante"), "si_no", defecto=False),
        c("busqueda", tr("Nivel de búsqueda de la policía"), "entero", minimo=0, maximo=5),
        c("arma", tr("Arma que llevas"), "ref", ref="arma"),
        c("balas", tr("Balas del cargador"), "entero", minimo=0, maximo=1000),
        c("enemigos", tr("Gente que viene a por ti"), "entero", minimo=0, maximo=20),
        c("enemigo_nombre", tr("Cómo se llaman"), ayuda=_HUECOS),
        c("enemigo_arma", tr("Su arma"), "ref", ref="arma"),
        c("enemigo_salud", tr("Su salud"), "entero", minimo=1, maximo=1000),
        c("paracaidas_altura", tr("Empiezas cayendo desde estos metros"), "entero", minimo=0, maximo=5000),
        c("paracaidas_falla", tr("El paracaídas no se abre"), "si_no", defecto=False),
        c("efecto", tr("Efecto"), "opcion", ops=[("lento", tr("Piernas de plomo"))]),
        c("dinero", tr("Dinero que cae del cielo"), "entero", minimo=0, maximo=10000000),
        c("teletransporte", tr("Segundos entre cambio y cambio de sitio"), "entero", tr("Vacío, no te cambia de sitio."), minimo=0, maximo=600)]},
    "ruido_despertar": {"titulo": tr("Ruido que despierta"), "resumen": lambda d: d.get("texto", "?"), "campos": [
        c("id", tr("Identificador"), req=True),
        c("texto", tr("Lo que se dice"), req=True),
        c("sonido", tr("Sonido"), "ref", ref="sonido"),
        c("donde", tr("Dónde duermes"), "textos", _DONDE),
        c("lluvia", tr("Con el tiempo"), "opcion", ops=[(True, tr("Solo si llueve")), (False, tr("Solo si no llueve"))]),
        c("peso", tr("Cuánto sale"), "decimal", minimo=0, maximo=100, defecto=1)]},
    "giro_sueno": {"titulo": tr("Giro sin lógica"), "resumen": lambda d: d.get("texto", "?"), "campos": [
        c("id", tr("Identificador"), req=True),
        c("texto", tr("Lo que pasa"), "largo", _HUECOS, req=True),
        c("texto_adultos", tr("Lo que pasa, con el contenido para adultos"), "largo", tr("Vacío, lo mismo.")),
        c("sonido", tr("Sonido"), "ref", tr("Vacío, el remolino de notas al revés."), ref="sonido"),
        c("accion", tr("En el mundo, además"), "opcion", ops=_ACCIONES)]},
    "ajuste_voluntad": {"titulo": tr("Las sustancias que quitan la voluntad: números y frases"), "resumen": lambda d: tr("Como mucho {n} segundos").format(n=d.get("max_segundos", 45)),
                        "campos": _campos(voluntad.AJ, _NUM_VOLUNTAD, _FRASES_VOLUNTAD)},
    "ajuste_tiempo_real": {"titulo": tr("El tiempo real: números"), "resumen": lambda d: tr("Viajes {n} veces más largos").format(n=d.get("viaje_factor", 6)),
                           "campos": _campos(tiempo_real.AJ, _NUM_TIEMPO, _FRASES_TIEMPO)},
    "voluntad_sustancia": {"titulo": tr("La sustancia y la voluntad"), "campos": [
        c("fase", tr("En qué fase te la quita"), "opcion", ops=[("subida", tr("La subida")), ("pico", tr("El pico")), ("bajada", tr("La bajada"))], defecto="pico"),
        c("segundos", tr("Segundos sin voluntad"), "entero", tr("Como mucho, los de los ajustes."), minimo=1, maximo=600, defecto=40),
        c("acciones", tr("Lo que puede hacer tu cuerpo"), "textos", tr("Una por línea, de entre: vagar, correr, quieto, reir, tumbarse; y con la opción completa, gritar y atacar."))]},
}
SECCIONES = [("ajuste_suenos_noche", tr("Los sueños al dormir: números y frases"), "ajuste_suenos_noche"),
             ("suenos_noche", tr("Los sueños al dormir"), "sueno_noche"),
             ("ruidos_despertar", tr("Los sueños: ruidos que despiertan"), "ruido_despertar"),
             ("giros_sueno", tr("Los sueños: giros sin lógica"), "giro_sueno"),
             ("ajuste_voluntad", tr("Las sustancias que quitan la voluntad"), "ajuste_voluntad"),
             ("ajuste_tiempo_real", tr("El tiempo real"), "ajuste_tiempo_real")]

_CAMPOS_SUSTANCIA = [
    c("sonido", tr("Sonido al tomarla"), "ref", tr("Vacío, el que se llame tomar_ y su identificador, o comer."), ref="sonido"),
    c("voluntad", tr("Te quita la voluntad"), "objeto", tr("Con la opción, en esa fase tu cuerpo va solo unos segundos."), sub="voluntad_sustancia"),
]


def aplicar(esquemas, secciones):
    esquemas.update(ESQUEMAS)
    sus = esquemas.get("sustancia")
    if sus is not None:
        pos = next((k for k, x in enumerate(sus["campos"]) if x["k"] == "desc"), len(sus["campos"]))
        for campo in _CAMPOS_SUSTANCIA:
            if not any(x["k"] == campo["k"] for x in sus["campos"]):
                sus["campos"].insert(pos, dict(campo))
                pos += 1
    veh = esquemas.get("vehiculo")
    vel = next((x for x in veh["campos"] if x["k"] == "vel_max"), None) if veh is not None else None
    if vel is not None and vel["t"] == "decimal":                     # en kilómetros por hora, como se dice en el juego; se guarda en metros por segundo
        vel.update(t="kmh", e=tr("Velocidad máxima, kilómetros por hora"),
                   ayuda=(vel.get("ayuda") or "") + " " + tr("Se escribe en kilómetros por hora; en los datos se guarda en metros por segundo."))
    pos = next((k for k, x in enumerate(secciones) if x[0] == "rampas_parque"), len(secciones) - 1) + 1
    secciones[pos:pos] = SECCIONES
