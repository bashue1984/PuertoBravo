"""Esquema del editor para la calle entre jugadores en un servidor (1.8.3; data/datos/servidor_social.json;
juego/social_red.py, que lo pasa al servidor, y servidor/social.py, que lo arbitra): las notas y los ecos, la lonja de
encargos, el boletín económico del mercado negro y los sucesos de temporada."""
from juego.i18n import tr
from juego import social_red as S


def c(k, e, t="texto", ayuda="", **kw):
    d = {"k": k, "e": e, "t": t, "ayuda": ayuda}
    d.update(kw)
    return d


_G_NOT = tr("Las notas")
_G_ECO = tr("Los ecos")
_G_LON = tr("La lonja")
_G_MER = tr("El mercado")
_G_TEM = tr("La temporada")

# clave: (etiqueta, grupo, ayuda, mínimo, máximo); todos enteros
_NUM_NOTAS = {
    "frases_max": (tr("Frases como mucho en una nota"), _G_NOT, tr("De 1 a 4."), 1, 4),
    "caduca_horas": (tr("Horas que dura una nota"), _G_NOT, tr("Horas de verdad, no del juego."), 1, 720),
    "por_jugador": (tr("Notas como mucho por jugador"), _G_NOT, tr("Si deja una más, se quita su nota más antigua."), 1, 50),
    "metros_oir": (tr("Metros a los que se oye una nota al pasar"), _G_NOT, "", 2, 100),
    "votos_borrar": (tr("Votos en contra para que desaparezca"), _G_NOT, tr("Hace falta esto y además el saldo de abajo."), 1, 50),
    "saldo_borrar": (tr("Votos en contra de más que a favor para que desaparezca"), _G_NOT, "", 1, 50),
    "total_max": (tr("Notas como mucho en todo el servidor"), _G_NOT, tr("Con más, se quita la más antigua."), 10, 5000),
    "segundos_entre": (tr("Segundos de espera entre dos notas de un jugador"), _G_NOT, tr("Con cero, sin espera."), 0, 3600),
    "cerca_metros": (tr("Metros de la lista de notas y ecos de aquí cerca"), _G_NOT, "", 5, 300),
    "cerca_max": (tr("Notas y ecos como mucho en esa lista"), _G_NOT, "", 1, 40),
    "eco_minutos": (tr("Minutos que dura un eco"), _G_ECO, "", 1, 240),
    "eco_metros": (tr("Metros a los que se oye un eco al pasar"), _G_ECO, "", 2, 100),
    "caida_segundos": (tr("Segundos entre dos ecos del mismo jugador"), _G_ECO, tr("Para que nadie llene la calle de ecos. Con cero, sin espera."), 0, 600),
}
_FRASES_NOTAS = {"frases_nota_oida": (tr("Al oír una nota"), "{nombre}, {texto}"), "frases_eco": (tr("Al oír un eco"), "{nombre}, {causa}, {hace}"),
                 "frases_nota_dejada": (tr("Al dejar tu nota"), "{texto}"), "frases_valorada_util": (tr("Al valorarla como útil"), "{nombre}"),
                 "frases_valorada_no": (tr("Al valorarla como inútil"), "{nombre}"), "frases_borrada": (tr("Cuando tu voto la quita"), "{nombre}")}
_NUM_LONJA = {
    "por_jugador": (tr("Encargos como mucho por jugador"), _G_LON, "", 1, 20),
    "caduca_horas": (tr("Horas que dura un encargo"), _G_LON, tr("Pasadas, lo que quede en depósito vuelve a quien lo pidió."), 1, 720),
    "total_max": (tr("Euros como mucho de un encargo"), _G_LON, tr("Cantidad por precio."), 10, 10000000),
    "segundos_entre": (tr("Segundos de espera entre dos encargos"), _G_LON, tr("Con cero, sin espera."), 0, 600),
    "lista_max": (tr("Encargos de otros como mucho en la lista"), _G_LON, tr("Los que caducan antes van primero."), 5, 200),
}
_FRASES_LONJA = {"frases_hecho": (tr("Al dejar un encargo"), "{n}, {articulo}, {precio}, {total}"), "frases_vendido": (tr("Al cumplir un encargo"), "{n}, {articulo}, {a}, {euros}"),
                 "frases_recibe": (tr("Al recibir lo que pediste"), "{n}, {articulo}, {de}"), "frases_devuelve": (tr("Si la entrega no vale"), "{n}, {articulo}"),
                 "frases_cobro": (tr("Al cobrar"), "{euros}, {motivo}"), "frases_espera": (tr("Si se pasa del tope por hora"), "")}
_NUM_MERCADO = {
    "dia_boletin": (tr("Día de la semana del boletín"), _G_MER, tr("0 es el lunes; 6, el domingo."), 0, 6),
    "hora_boletin": (tr("Hora del juego del boletín"), _G_MER, "", 0, 23),
    "paso_pct": (tr("Cuánto se mueve un precio, por ciento"), _G_MER, tr("Si en la semana se vende el doble de la referencia del producto, baja esto; si nada, sube esto."), 0, 100),
    "cambio_max_pct": (tr("Lo más que cambia un precio de una vez, por ciento"), _G_MER, "", 1, 100),
    "jugador_hora": (tr("Ventas por jugador y hora que cuentan"), _G_MER, tr("Para que nadie mueva el mercado solo."), 1, 1000),
}
_FRASES_MERCADO = {"frases_entrada": (tr("Entrada del boletín"), ""), "frases_sube": (tr("Un precio que sube"), "{producto}, {pct}"),
                   "frases_baja": (tr("Un precio que baja"), "{producto}, {pct}"), "frases_igual": (tr("Un precio que sigue igual"), "{producto}"),
                   "frases_cierre": (tr("Despedida del boletín"), "")}
_NUM_TEMPORADA = {
    "minutos": (tr("Minutos que dura un suceso si no dice otra cosa"), _G_TEM, "", 5, 10080),
    "metros_botin": (tr("Metros del cargamento a los que se puede interceptar"), _G_TEM, "", 5, 300),
    "segundos_aporte": (tr("Segundos entre dos primas de un jugador"), _G_TEM, tr("Lo ganado entre medias se junta. Con cero, sin espera."), 0, 3600),
    "historial": (tr("Sucesos acabados que recuerda el servidor"), _G_TEM, "", 1, 200),
}
_FRASES_TEMPORADA = {"frases_entrada": (tr("Antes del anuncio, con la radio completa"), ""), "frases_fin": (tr("Antes de cómo acaba, con la radio completa"), "")}


def _campos(aj, numeros, frases):
    campos = [c("id", tr("Identificador"), req=True, defecto="general", ayuda=tr("Déjalo en general: solo se usa el primero."))]
    for k, serie in aj._n.items():
        e, grupo, ayuda, minimo, maximo = numeros[k]
        campos.append(c(k, e, "entero", ayuda, minimo=minimo, maximo=maximo, grupo=grupo, defecto=int(serie)))
    for k in aj._l:
        e, huecos = frases[k]
        campos.append(c(k, e, "textos", (tr("Una por línea; se dice una al azar. ") + (tr("Huecos: ") + huecos + "." if huecos else "")).strip(), grupo=tr("Frases")))
    return campos


ESQUEMAS = {
    "ajuste_notas_servidor": {"titulo": tr("Notas y ecos de los jugadores: números y frases"),
                              "resumen": lambda d: tr("{a} frases por nota, duran {b} horas").format(a=d.get("frases_max", 2), b=d.get("caduca_horas", 48)),
                              "campos": _campos(S.AJ_NOTAS, _NUM_NOTAS, _FRASES_NOTAS)},
    "nota_frase": {"titulo": tr("Frase para las notas"), "resumen": lambda d: str(d.get("texto", "?")), "campos": [
        c("id", tr("Identificador"), req=True), c("texto", tr("Lo que dice"), req=True, ayuda=tr("Corto, sin punto al final: «Cuidado: policía». Una nota junta una o varias."))]},
    "nota_causa": {"titulo": tr("Cómo ha caído alguien, para su eco"), "resumen": lambda d: tr("{i}: {t}").format(i=d.get("id", "?"), t=d.get("texto", "")), "campos": [
        c("id", tr("Identificador"), "opcion", tr("Lo que sabe distinguir el juego."), req=True,
          ops=[("jugador", tr("Le tumbó otro jugador")), ("policia", tr("La policía")), ("agua", tr("El agua")), ("accidente", tr("Un accidente con su vehículo")),
               ("calle", tr("Cualquier otra cosa"))]),
        c("texto", tr("Cómo se dice"), req=True, ayuda=tr("En minúscula, sin el nombre: «le abatió la policía».")), ]},
    "ajuste_lonja_servidor": {"titulo": tr("Lonja de encargos: números y frases"),
                              "resumen": lambda d: tr("{a} encargos por jugador, duran {b} horas").format(a=d.get("por_jugador", 3), b=d.get("caduca_horas", 72)),
                              "campos": _campos(S.AJ_LONJA, _NUM_LONJA, _FRASES_LONJA)},
    "lonja_articulo": {"titulo": tr("Lo que se puede pedir en la lonja"), "resumen": lambda d: tr("{n}, de {a} a {b} euros").format(
        n=d.get("nombre", "?"), a=d.get("precio_min", "?"), b=d.get("precio_max", "?")), "campos": [
        c("id", tr("Identificador"), req=True),
        c("clase", tr("Qué es"), "opcion", tr("Un objeto de los que se llevan encima, o una mercancía de las de la táctica."), req=True, defecto="objeto",
          ops=[("objeto", tr("Un objeto")), ("mercancia", tr("Una mercancía"))]),
        c("objeto", tr("Identificador del objeto o de la mercancía"), req=True, ayuda=tr("Por ejemplo botiquin o tabaco.")),
        c("nombre", tr("Cómo se dice, en plural"), req=True, ayuda=tr("«botiquines», «juegos de ganzúas».")),
        c("precio_min", tr("Precio mínimo de cada uno"), "entero", minimo=1, maximo=1000000, defecto=10),
        c("precio_max", tr("Precio máximo de cada uno"), "entero", minimo=1, maximo=1000000, defecto=100),
        c("cantidad_max", tr("Cuántos como mucho en un encargo"), "entero", minimo=1, maximo=999, defecto=10)]},
    "ajuste_mercado_servidor": {"titulo": tr("Boletín económico: números y frases"),
                                "resumen": lambda d: tr("Cada semana, a las {h}; los precios se mueven un {p} por ciento").format(h=d.get("hora_boletin", 9), p=d.get("paso_pct", 8)),
                                "campos": _campos(S.AJ_MERCADO, _NUM_MERCADO, _FRASES_MERCADO)},
    "mercado_producto": {"titulo": tr("Producto del mercado negro"), "resumen": lambda d: tr("{n}, del {a} al {b} por ciento").format(
        n=d.get("nombre", "?"), a=d.get("min_pct", "?"), b=d.get("max_pct", "?")), "campos": [
        c("id", tr("Identificador"), req=True),
        c("nombre", tr("Cómo se dice"), req=True, ayuda=tr("Con su artículo: «los coches robados».")),
        c("gancho", tr("Dónde cuenta"), "opcion", tr("Qué ventas lo mueven y qué precio cambia."), req=True,
          ops=[("desguace_robado", tr("Los coches robados que se venden en el desguace")), ("empenos_robado", tr("Los objetos robados que se venden en las casas de empeños"))]),
        c("min_pct", tr("Precio mínimo, por ciento de lo normal"), "entero", minimo=5, maximo=1000, defecto=60),
        c("max_pct", tr("Precio máximo, por ciento de lo normal"), "entero", minimo=5, maximo=1000, defecto=130),
        c("referencia", tr("Ventas de una semana normal entre todos"), "entero", tr("Con menos, el precio sube; con más, baja."), minimo=1, maximo=100000, defecto=10)]},
    "ajuste_temporada_servidor": {"titulo": tr("Sucesos de temporada: números y frases"),
                                  "resumen": lambda d: tr("{m} minutos de serie").format(m=d.get("minutos", 60)),
                                  "campos": _campos(S.AJ_TEMPORADA, _NUM_TEMPORADA, _FRASES_TEMPORADA)},
    "suceso_temporada": {"titulo": tr("Suceso de temporada"), "resumen": lambda d: tr("{n}, {m} minutos").format(n=d.get("nombre", "?"), m=d.get("minutos", "?")), "campos": [
        c("id", tr("Identificador"), req=True), c("nombre", tr("Nombre"), req=True),
        c("efecto", tr("Qué hace"), "opcion", tr("Lo arbitra el servidor."), req=True, defecto="prima",
          ops=[("busqueda", tr("La búsqueda de la policía sube más deprisa")), ("botin", tr("Un cargamento que el primero que llega se queda")),
               ("prima", tr("Una prima en el dinero de unos trabajos"))]),
        c("valor", tr("Cuánto"), "entero", tr("Búsqueda: por ciento de lo normal, 160 es un 60 por ciento más. Cargamento: euros. Prima: por ciento de lo ganado, 100 es el doble."),
          minimo=0, maximo=100000, defecto=100),
        c("minutos", tr("Minutos que dura"), "entero", minimo=5, maximo=10080, defecto=60),
        c("objetivo", tr("Lo que hace falta entre todos para que salga bien"), "entero", tr("Golpes durante un cerco, trabajos durante una fiesta. Un cargamento sale bien si alguien lo intercepta."),
          minimo=1, maximo=100000, defecto=10),
        c("mapa", tr("Solo en esta localidad"), "ref", tr("Sin valor, en todas."), ref="mapa"),
        c("lugares_tipo", tr("Tipos de lugar donde puede llegar el cargamento"), "textos", tr("Uno por línea: muelle, embarcadero, contrabando..."), grupo=tr("Según lo que hace")),
        c("trabajos", tr("Trabajos con prima"), "textos", tr("Uno por línea: pizza, taxi, camion, paqueteria, mensajeria, helados..."), grupo=tr("Según lo que hace")),
        c("aporte_max", tr("Lo más que cuenta de una vez para la prima, en euros"), "entero", minimo=1, maximo=100000, defecto=400, grupo=tr("Según lo que hace")),
        c("jugador_max", tr("Lo más que cobra un jugador de prima en todo el suceso"), "entero", minimo=1, maximo=10000000, defecto=4000, grupo=tr("Según lo que hace")),
        c("anuncio", tr("Lo que dice la radio pirata al empezar"), "largo", tr("Huecos: {lugar}, donde llega el cargamento."), req=True, grupo=tr("La radio")),
        c("fin_bien", tr("Lo que dice si sale bien"), "largo", tr("Huecos: {n}, lo que se ha hecho; {objetivo}; {jugador}, quien interceptó el cargamento."), grupo=tr("La radio")),
        c("fin_mal", tr("Lo que dice si sale mal"), "largo", tr("Los mismos huecos."), grupo=tr("La radio"))]},
}
SECCIONES = [("notas_servidor", tr("Notas y ecos de los jugadores: números y frases"), "ajuste_notas_servidor"),
             ("notas_frases", tr("Frases para las notas de los jugadores"), "nota_frase"),
             ("notas_causas", tr("Cómo ha caído alguien, para su eco"), "nota_causa"),
             ("lonja_servidor", tr("Lonja de encargos: números y frases"), "ajuste_lonja_servidor"),
             ("lonja_articulos", tr("Lo que se puede pedir en la lonja"), "lonja_articulo"),
             ("mercado_servidor", tr("Boletín económico: números y frases"), "ajuste_mercado_servidor"),
             ("mercado_productos", tr("Productos del mercado negro"), "mercado_producto"),
             ("temporada_servidor", tr("Sucesos de temporada: números y frases"), "ajuste_temporada_servidor"),
             ("temporada_sucesos", tr("Sucesos de temporada que lanza quien lleva el servidor"), "suceso_temporada")]


def aplicar(esquemas, secciones):
    esquemas.update(ESQUEMAS)
    secciones.extend(SECCIONES)
