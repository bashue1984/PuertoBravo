"""Esquema del editor para los trucos (versión 1.8.2; data/datos/trucos.json, juego/trucos.py): los números y las frases,
las categorías del móvil, la lista de trucos y las armas que se venden con ellos. Un mod puede quitar un truco (Disponible:
no), cambiar su nombre, su ayuda, su categoría o su cantidad, o hacer que valga en menos sitios; no puede añadir trucos
nuevos, porque cada uno necesita su código en el juego: el identificador se elige de la lista de los que hay."""
from juego.i18n import tr
from juego import trucos


def c(k, e, t="texto", ayuda="", **kw):
    d = {"k": k, "e": e, "t": t, "ayuda": ayuda}
    d.update(kw)
    return d


_G_GENERAL = tr("General")
_G_CUERPO = tr("Espíritu y crecer")
_G_COMBATE = tr("Combate, minas y fuego")
_G_CIUDAD = tr("Helicópteros y noticias")
_G_NEGOCIOS = tr("Negocios, mercado y conocidos")

# clave: (etiqueta, grupo, ayuda, mínimo, máximo)
_NUMEROS = {
    "obstaculos_max": (tr("Tus obstáculos simultáneos por mapa"), _G_COMBATE, "", 1, 100),
    "obstaculos_radio": (tr("Radio de tus pinchos y barreras, en metros"), _G_COMBATE, "", 0.5, 30),
    "obstaculos_delante": (tr("Metros delante al colocar tus obstáculos"), _G_COMBATE, "", 1, 30),
    "obstaculos_explosion": (tr("Radio de la explosión de un control policial"), _G_COMBATE, "", 1, 30),
    "obstaculos_dano": (tr("Daño al hacer explotar un control policial"), _G_COMBATE, "", 0, 1000),
    "lanzamiento_metros": (tr("Alcance normal de las armas cuerpo a cuerpo lanzadas, en metros"), _G_COMBATE, "", 1, 500),
    "lanzamiento_velocidad": (tr("Velocidad de las armas lanzadas, en metros por segundo"), _G_COMBATE, "", 1, 500),
    "conflictos_radio": (tr("Metros a los que los enemigos priorizan policías y bandas rivales"), _G_COMBATE, "", 1, 500),
    "conflictos_escuadra": (tr("Miembros de cada bando en una guerra autónoma"), _G_COMBATE, "", 1, 12),
    "conflictos_inicio": (tr("Segundos hasta la primera guerra autónoma"), _G_COMBATE, "", 1, 3600),
    "conflictos_descanso": (tr("Segundos entre guerras autónomas"), _G_COMBATE, "", 1, 3600),
    "conflictos_noticias_max": (tr("Sucesos de bandas que se recuerdan"), _G_CIUDAD, "", 1, 100),
    "helicoptero_ataque_cada": (tr("Segundos entre disparos del helicóptero armado"), _G_CIUDAD, "", 0.1, 60),
    "helicoptero_ataque_dano": (tr("Daño de cada disparo del helicóptero armado"), _G_CIUDAD, "", 0, 500),
    "helicoptero_ataque_alcance": (tr("Alcance del helicóptero armado en metros"), _G_CIUDAD, "", 1, 500),
    "helicoptero_ataque_precision": (tr("Aciertos del helicóptero armado, por ciento"), _G_CIUDAD, "", 0, 100),
    "policia_rebelde_bajas": (tr("Bajas policiales antes de la primera rebelión"), _G_CIUDAD, "", 1, 100),
    "policia_rebelde_escalada": (tr("Bajas adicionales para la siguiente rebelión"), _G_CIUDAD, "", 1, 100),
    "policia_rebelde_max": (tr("Policías rebeldes simultáneos por mapa"), _G_CIUDAD, "", 1, 30),
    "policia_rebelde_radio": (tr("Metros a los que reaccionan los policías rebeldes"), _G_CIUDAD, "", 1, 500),
    "policia_rebelde_cada": (tr("Segundos entre ataques de policías rebeldes"), _G_CIUDAD, "", 0.1, 60),
    "policia_rebelde_dano_pct": (tr("Daño del arma de un policía rebelde, por ciento"), _G_CIUDAD, "", 0, 200),
    "robo_dinero_min": (tr("Dinero mínimo de un bolsillo sin importe conocido"), _G_COMBATE, "", 0, 1000000),
    "robo_dinero_max": (tr("Dinero máximo de un bolsillo sin importe conocido"), _G_COMBATE, "", 0, 1000000),
    "velocidad_inicial": (tr("Velocidad del mundo al poner su truco, por ciento"), _G_GENERAL, "", 0, 500),
    "velocidad_min": (tr("Velocidad del mundo más baja, por ciento"), _G_GENERAL, "", 0, 100),
    "velocidad_max": (tr("Velocidad del mundo más alta, por ciento"), _G_GENERAL, "", 100, 1000),
    "recoger_cada": (tr("Segundos entre una pasada y otra de recoger lo suelto"), _G_GENERAL, "", 0.1, 10),
    "tienda_horas": (tr("Horas que se duerme en la tienda de campaña"), _G_GENERAL, "", 1, 24),
    "espiritu_max": (tr("Espíritu más alto"), _G_CUERPO, tr("Al llegar a él, con el truco del Espíritu letal, se derriba de un golpe."), 1, 1000),
    "crecer_dano": (tr("Daño de más por cada enemigo abatido"), _G_CUERPO, "", 0, 100),
    "crecer_salud": (tr("Salud máxima de más por cada enemigo abatido"), _G_CUERPO, "", 0, 100),
    "crecer_practica": (tr("Práctica de más en cada habilidad por cada enemigo abatido"), _G_CUERPO, "", 0, 6000),
    "comer_dano": (tr("Daño de más por cada comida sin hambre"), _G_CUERPO, "", 0, 100),
    "comer_salud": (tr("Salud máxima de más por cada comida sin hambre"), _G_CUERPO, "", 0, 100),
    "comer_practica": (tr("Práctica de más en cada habilidad por cada comida sin hambre"), _G_CUERPO, "", 0, 6000),
    "contacto_metros": (tr("Metros a los que caen los enemigos al tocarlos"), _G_COMBATE, "", 0.5, 20),
    "aliados_metros": (tr("Metros a los que los vehículos vacíos buscan enemigos"), _G_COMBATE, "", 10, 500),
    "aliados_velocidad": (tr("Velocidad de los vehículos que embisten, metros por segundo"), _G_COMBATE, "", 1, 60),
    "mina_armado": (tr("Segundos que tarda en armarse una mina"), _G_COMBATE, "", 0.1, 30),
    "mina_radio": (tr("Metros a los que se pisa una mina"), _G_COMBATE, "", 0.5, 10),
    "mina_dano": (tr("Daño de la explosión de una mina"), _G_COMBATE, "", 1, 2000),
    "mina_explosion": (tr("Metros que alcanza la explosión de una mina"), _G_COMBATE, "", 1, 50),
    "mina_metros_vehiculo": (tr("Metros a los que se pega una mina a un vehículo"), _G_COMBATE, "", 1, 50),
    "mina_testigos": (tr("Metros a los que alguien te ve poner una mina"), _G_COMBATE, tr("Para quien edita: el delito lo decide el juego como cualquier otro."), 1, 200),
    "llama_metros": (tr("Metros que alcanza el lanzallamas"), _G_COMBATE, "", 1, 50),
    "llama_dano": (tr("Daño de cada llamarada"), _G_COMBATE, "", 0, 500),
    "llama_fuego_pct": (tr("Probabilidad de que una llamarada prenda fuego, por ciento"), _G_COMBATE, "", 0, 100),
    "extintor_metros": (tr("Metros que alcanza el extintor"), _G_COMBATE, "", 1, 50),
    "extintor_fuerza": (tr("Fuerza que quita al fuego cada descarga del extintor, por ciento"), _G_COMBATE, "", 1, 100),
    "propaga_segundos": (tr("Segundos entre una y otra vez que se extiende un fuego"), _G_COMBATE, "", 1, 600),
    "propaga_metros": (tr("Metros a los que salta el fuego"), _G_COMBATE, "", 1, 50),
    "fuegos_max": (tr("Fuegos a la vez, como mucho"), _G_COMBATE, "", 1, 100),
    "fuego_vida_max": (tr("Segundos que puede arder un fuego que nadie apaga"), _G_COMBATE, "", 10, 36000),
    "prensa_estrellas": (tr("Estrellas desde las que llega el helicóptero de la prensa"), _G_CIUDAD, "", 1, 5),
    "prensa_metros": (tr("Metros a los que vuela el helicóptero de la prensa"), _G_CIUDAD, "", 5, 400),
    "medico_espera": (tr("Segundos que tarda en llegar el helicóptero médico"), _G_CIUDAD, "", 1, 600),
    "medico_dura": (tr("Segundos que se queda el helicóptero médico"), _G_CIUDAD, "", 1, 600),
    "periodico_precio": (tr("Precio del periódico"), _G_CIUDAD, "", 0, 1000),
    "periodicos_max": (tr("Periódicos que se guardan en el móvil"), _G_CIUDAD, "", 1, 100),
    "noticias_max": (tr("Noticias que se recuerdan"), _G_CIUDAD, "", 1, 500),
    "plazos_recargo": (tr("Recargo de los negocios a plazos, por ciento"), _G_NEGOCIOS, "", 0, 500),
    "mercado_compra_pct": (tr("Lo que cuesta un vehículo de segunda mano, por ciento de su precio"), _G_NEGOCIOS, "", 1, 200),
    "mercado_venta_pct": (tr("Lo que pagan por tu vehículo entero, por ciento de su precio"), _G_NEGOCIOS, "", 1, 200),
    "mercado_lotes": (tr("Vehículos de segunda mano a la venta"), _G_NEGOCIOS, "", 1, 40),
    "mercado_estado_min": (tr("Estado más bajo de un vehículo de segunda mano, por ciento"), _G_NEGOCIOS, "", 1, 100),
    "vender_pct": (tr("Lo que te pagan al convertir en dinero tu vehículo, por ciento de su precio"), _G_NEGOCIOS, "", 1, 500),
    "conversion_persona_euros": (tr("Conversión ficticia de una persona, en euros"), _G_NEGOCIOS, "", 1, 100000000),
    "npc_sueldo_min": (tr("Lo que gana al día un conocido, como poco"), _G_NEGOCIOS, "", 0, 100000),
    "npc_sueldo_max": (tr("Lo que gana al día un conocido, como mucho"), _G_NEGOCIOS, "", 0, 100000),
    "npc_comida": (tr("Lo que gasta al día en comer"), _G_NEGOCIOS, "", 0, 10000),
    "npc_estudio": (tr("Lo que le cuesta un día de estudio"), _G_NEGOCIOS, "", 0, 10000),
    "npc_gimnasio": (tr("Lo que le cuesta un día de gimnasio"), _G_NEGOCIOS, "", 0, 10000),
    "npc_negocio_pct": (tr("Entrada que paga un conocido por un negocio, por ciento de su precio"), _G_NEGOCIOS, "", 1, 100),
    "muerte_banda_metros": (tr("Metros a los que se considera que te ha abatido una banda"), _G_NEGOCIOS, "", 1, 500),
}
_FRASES = {
    "noticias_policia_rebelde": (tr("Noticia de un ataque de policía rebelde"), tr("Usa {agente} y {victima}.")),
    "policia_rebelde_armas": (tr("Armas no reglamentarias de los policías rebeldes"), tr("Identificadores de armas que ya existen en los datos.")),
    "frases_marcada": (tr("La partida queda marcada con trucos"), ""),
    "frases_prensa_llega": (tr("Llega el helicóptero de la prensa"), ""),
    "frases_prensa_directo": (tr("El helicóptero de la prensa cuenta la persecución"), "{barrio} y {rumbo}"),
    "frases_prensa_se_va": (tr("Se va el helicóptero de la prensa"), ""),
    "noticias_persecucion": (tr("Noticia: una persecución en directo"), "{barrio}"),
    "frases_medico_llega": (tr("Llega el helicóptero médico"), "{nombre}"),
    "frases_medico_se_va": (tr("Se va el helicóptero médico"), ""),
    "noticias_medico": (tr("Noticia: el helicóptero médico"), "{barrio}"),
    "noticias_fuego": (tr("Noticia: un incendio que se extiende"), "{barrio}"),
    "noticias_mina": (tr("Noticia: estalla una mina"), "{barrio}"),
    "noticias_negocio": (tr("Noticia: un conocido compra un negocio"), "{nombre} y {negocio}"),
    "noticias_estudio": (tr("Noticia: un conocido termina sus estudios"), "{nombre}"),
    "noticias_mercado": (tr("Noticia: se vende un vehículo de segunda mano"), "{modelo} y {sitio}"),
    "noticias_guerra": (tr("Noticia: una guerra de barrio que sigue abierta"), "{barrio}"),
}
_ENTEROS = ("obstaculos_max", "conflictos_escuadra", "conflictos_noticias_max", "policia_rebelde_bajas", "policia_rebelde_escalada", "policia_rebelde_max",
            "velocidad_inicial", "velocidad_min", "velocidad_max", "espiritu_max", "prensa_estrellas", "periodico_precio", "periodicos_max", "noticias_max",
            "mercado_lotes", "npc_sueldo_min", "npc_sueldo_max", "npc_comida", "npc_estudio", "npc_gimnasio", "fuegos_max", "conversion_persona_euros")


def _campos_ajuste():
    campos = [c("id", tr("Identificador"), req=True, defecto="general", ayuda=tr("Déjalo en general: solo se usa el primero."))]
    for k, serie in trucos.AJ._n.items():
        e, grupo, ayuda, minimo, maximo = _NUMEROS[k]
        campos.append(c(k, e, "entero" if k in _ENTEROS else "decimal", ayuda, minimo=minimo, maximo=maximo, grupo=grupo,
                        defecto=int(serie) if float(serie).is_integer() else serie))
    for k in trucos.AJ._l:
        e, huecos = _FRASES[k]
        campos.append(c(k, e, "textos", (tr("Una por línea; se dice una al azar. ") + (tr("Huecos: ") + huecos + "." if huecos else "")).strip(), grupo=tr("Frases")))
    return campos


DONDE = [("solo", tr("Solo sin conexión")), ("amigos", tr("También con amigos, si quien abre la partida lo permite")),
         ("personaje", tr("También en un servidor que deje los que solo afectan a tu personaje")),
         ("servidor", tr("También en cualquier servidor que permita trucos: no da ninguna ventaja"))]
IDS = [(k, k) for k in sorted(trucos.TIPOS)]
CLASES_ARMA = [("mina", tr("Mina incendiaria")), ("lanzallamas", tr("Lanzallamas")), ("extintor", tr("Extintor"))]

ESQUEMAS = {
    "ajuste_trucos": {"titulo": tr("Los trucos: números y frases"),
                      "resumen": lambda d: tr('mina de {get} de daño, periódico a {get2} euros').format(get=d.get("mina_dano", 220), get2=d.get("periodico_precio", 2)),
                      "campos": _campos_ajuste()},
    "categoria_truco": {"titulo": tr("Categoría de trucos"), "resumen": lambda d: str(d.get("nombre", "?")), "campos": [
        c("id", tr("Identificador"), req=True),
        c("nombre", tr("Nombre"), req=True, ayuda=tr("Como sale en el móvil, en Trucos.")),
        c("ayuda", tr("Lo que dice F1"), "largo")]},
    "truco": {"titulo": tr("Truco"), "resumen": lambda d: tr('{get}: {get2}').format(get=d.get("id", "?"), get2=d.get("nombre", "?")), "campos": [
        c("id", tr("Identificador"), "opcion", tr("Uno de los trucos que trae el juego: cada uno necesita su código, así que un mod no puede inventar otros."),
          ops=IDS, req=True),
        c("tipo", tr("Clase de truco"), "opcion", tr("Solo para saber cómo se usa: la decide el juego, aunque aquí ponga otra."),
          ops=[("interruptor", tr("Interruptor que se queda puesto")), ("accion", tr("Acción al momento")), ("menu", tr("Un menú para elegir"))]),
        c("categoria", tr("Categoría"), "ref", tr("En qué sección del móvil sale."), ref="categoria_truco", req=True),
        c("nombre", tr("Nombre"), req=True, ayuda=tr("Como sale en la lista.")),
        c("ayuda", tr("Lo que dice F1"), "largo", req=True),
        c("cantidad", tr("Cantidad"), "entero", tr("Para los que dan algo: euros, balas, botiquines, gente. Sin valor, lo de serie."), minimo=0, maximo=100000000),
        c("donde", tr("Dónde vale"), "opcion", tr("Solo se puede bajar: lo que el juego deja solo sin conexión no pasa a valer en un servidor."), ops=DONDE, defecto="solo"),
        c("disponible", tr("Disponible"), "si_no", tr("Con no, este truco no sale en el juego."), defecto=True)]},
    "arma_truco": {"titulo": tr("Arma de los trucos"), "resumen": lambda d: tr('{get}: {get2} euros').format(get=d.get("nombre", "?"), get2=d.get("precio", 0)), "campos": [
        c("id", tr("Identificador"), "opcion", ops=[("mina_incendiaria", "mina_incendiaria"), ("lanzallamas", "lanzallamas"), ("extintor", "extintor")], req=True),
        c("truco", tr("Qué es"), "opcion", tr("Lo decide su código."), ops=CLASES_ARMA, req=True),
        c("nombre", tr("Nombre"), req=True), c("desc", tr("Descripción"), "largo"),
        c("unidad", tr("Unidad, en singular y plural separados por una barra"), ayuda=tr("Como mina|minas.")),
        c("tipo", tr("Clase de arma"), "opcion", tr("La mina es un explosivo, el lanzallamas un arma de fuego y el extintor de defensa."),
          ops=[("explosivo", tr("Explosivo")), ("fuego", tr("Arma de fuego")), ("defensa", tr("De defensa"))], req=True),
        c("precio", tr("Precio en la armería"), "entero", minimo=0, maximo=10000000),
        c("balas", tr("Unidades que trae cada compra de munición"), "entero", minimo=0, maximo=100000),
        c("precio_balas", tr("Precio de la munición"), "entero", minimo=0, maximo=10000000),
        c("cargador", tr("Cargas del cargador"), "entero", minimo=1, maximo=1000),
        c("dano", tr("Daño"), "decimal", minimo=0, maximo=5000), c("alcance", tr("Alcance en metros"), "decimal", minimo=0, maximo=500),
        c("radio", tr("Metros de la explosión"), "decimal", minimo=0, maximo=100), c("cadencia", tr("Segundos entre un uso y otro"), "decimal", minimo=0.05, maximo=10),
        c("precision", tr("Precisión, de cero a uno"), "decimal", minimo=0, maximo=1), c("ruido", tr("Ruido, de cero a tres"), "entero", minimo=0, maximo=3),
        c("sonido", tr("Sonido"), ayuda=tr("El nombre de un sonido del juego.")),
        c("sin_silenciador", tr("No admite silenciador"), "si_no")]},
}
SECCIONES = [("ajustes_trucos", tr("Los trucos: números y frases"), "ajuste_trucos"), ("categorias_trucos", tr("Categorías de trucos"), "categoria_truco"),
             ("trucos", tr("Trucos"), "truco"), ("armas_trucos", tr("Armas de los trucos"), "arma_truco")]


def aplicar(esquemas, secciones):
    esquemas.update(ESQUEMAS)
    secciones.extend(SECCIONES)
