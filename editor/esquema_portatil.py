"""Esquema del editor para el ordenador portátil (1.8.4; data/datos/portatil.json y juego/portatil.py): los números, las
frases y el reparto de las aplicaciones entre el móvil y el portátil, los modelos que se venden y las tiendas que los
venden."""
from juego.i18n import tr
from juego import portatil


def c(k, e, t="texto", ayuda="", **kw):
    d = {"k": k, "e": e, "t": t, "ayuda": ayuda}
    d.update(kw)
    return d


_G_TIENDA = tr("La tienda")
_G_BAT = tr("La batería")
_G_USO = tr("Dónde se usa")
_G_ROBO = tr("Perderlo")
_G_APPS = tr("Las aplicaciones")

# clave: (etiqueta, grupo, ayuda, mínimo, máximo)
_NUMEROS = {
    "precio_variacion_pct": (tr("Cuánto varía el precio de cada modelo de una partida a otra, por ciento"), _G_TIENDA, tr("Arriba o abajo, al azar con la semilla de la partida."), 0, 90),
    "recompra_pct": (tr("Lo que descuentan por tu portátil viejo al comprar otro, por ciento de su precio"), _G_TIENDA, "", 0, 100),
    "externa_precio": (tr("Precio de la batería externa"), _G_TIENDA, "", 0, 100000),
    "externa_cargas": (tr("Cargas que trae la batería externa"), _G_TIENDA, "", 1, 50),
    "externa_carga_pct": (tr("Batería que sube cada carga de la batería externa, por ciento"), _G_BAT, "", 1, 100),
    "uso_minutos": (tr("Minutos de uso que vale cada minuto de verdad con el portátil abierto"), _G_BAT, tr("Con la autonomía del modelo dice cuánto gasta."), 0.1, 600),
    "arranque_pct": (tr("Batería que gasta al encenderse, por ciento"), _G_BAT, "", 0, 50),
    "suspension_minutos": (tr("Minutos del juego cerrado a partir de los que vuelve a arrancar"), _G_BAT, tr("Antes, al abrirlo sale de la suspensión, sin el sonido de arranque."), 1, 100000),
    "aviso_bajo": (tr("Primer aviso de batería baja, por ciento"), _G_BAT, tr("Cero: sin aviso."), 0, 100),
    "aviso_critico": (tr("Segundo aviso, por ciento"), _G_BAT, tr("Cero: sin aviso."), 0, 100),
    "bateria_larga": (tr("Multiplicador del gasto con la batería que dura el doble"), _G_BAT, "", 0.05, 10),
    "bateria_corta": (tr("Multiplicador del gasto con la batería que dura la mitad"), _G_BAT, "", 0.05, 10),
    "radio_enchufe": (tr("Metros a los que tiene que estar un sitio con enchufe"), _G_USO, "", 0, 500),
    "velocidad_parado": (tr("Velocidad por debajo de la que el vehículo cuenta como parado"), _G_USO, tr("Por encima, al volante no se abre."), 0, 50),
    "robo_calle_pct": (tr("Probabilidad de que se lleven el portátil si te roban durmiendo en la calle, por ciento"), _G_ROBO, "", 0, 100),
    "robo_casa_pct": (tr("Probabilidad de que se lo lleven si entran a robar en la casa donde lo dejaste, por ciento"), _G_ROBO, "", 0, 100),
    "perdida_a_menudo": (tr("Multiplicador de esas probabilidades con la opción más a menudo"), _G_ROBO, "", 0.1, 10),
}
_ENTEROS = ("precio_variacion_pct", "recompra_pct", "externa_precio", "externa_cargas", "externa_carga_pct", "arranque_pct", "suspension_minutos",
            "aviso_bajo", "aviso_critico", "radio_enchufe", "robo_calle_pct", "robo_casa_pct")
_LISTAS = {
    "reparto_portatil": (tr("Reparto recomendado: aplicaciones que van al portátil"), _G_APPS,
                         tr("Una por línea, con su identificador: el principio de su texto en español, hasta los dos puntos o el punto, en minúscula, sin tildes "
                            "y con guiones bajos. Por ejemplo, «Política municipal: manda...» es politica_municipal.")),
    "reparto_movil": (tr("Reparto recomendado: aplicaciones que van al móvil"), _G_APPS, tr("Una por línea, igual que las del portátil. Las que no están en ninguna lista van en los dos.")),
    "solo_movil": (tr("Aplicaciones que solo están en el móvil"), _G_APPS, tr("Las llamadas: no se pueden mover al portátil. Una por línea.")),
    "tipos_enchufe": (tr("Tipos de lugar con enchufe"), _G_USO, tr("Junto a ellos el portátil se enchufa y carga: hotel, comida, taberna, estacion... Uno por línea.")),
}
_FRASES = {
    "frases_abrir": (tr("Al abrirlo en un servidor"), ""),
    "frases_parar": (tr("Al abrirlo a pie, parándote"), ""),
    "frases_sentarte": (tr("Al abrirlo junto a un sitio con enchufe"), "{lugar}"),
    "frases_casa": (tr("Al abrirlo en casa"), ""),
    "frases_vehiculo": (tr("Al abrirlo en el vehículo parado"), ""),
    "frases_sin_bateria": (tr("Al quedarse sin batería"), ""),
    "frases_bateria_baja": (tr("Aviso de batería baja"), "{pct}"),
    "frases_robo_calle": (tr("Si se lo llevan al robarte en la calle"), "{modelo}"),
    "frases_robo_casa": (tr("Si se lo llevan al robar en casa"), "{modelo}"),
    "frases_compra": (tr("Al comprarlo"), "{modelo}"),
    "frases_recompra": (tr("Al dejar el viejo en la tienda"), "{euros}"),
}


def _campos_ajuste():
    campos = [c("id", tr("Identificador"), req=True, defecto="general", ayuda=tr("Déjalo en general: solo se usa el primero."))]
    for k, serie in portatil.AJ._n.items():
        e, grupo, ayuda, minimo, maximo = _NUMEROS[k]
        campos.append(c(k, e, "entero" if k in _ENTEROS else "decimal", ayuda, minimo=minimo, maximo=maximo, grupo=grupo,
                        defecto=int(serie) if float(serie).is_integer() else serie))
    for k in portatil.AJ._l:
        if k in _LISTAS:
            e, grupo, ayuda = _LISTAS[k]
            campos.append(c(k, e, "textos", ayuda, grupo=grupo))
        else:
            e, huecos = _FRASES[k]
            campos.append(c(k, e, "textos", (tr("Una por línea; se dice una al azar. ") + (tr("Huecos: ") + huecos + "." if huecos else "")).strip(), grupo=tr("Frases")))
    return campos


ESQUEMAS = {
    "ajuste_portatil": {"titulo": tr("El portátil: números, frases y reparto"), "resumen": lambda d: tr("Batería externa: {v} euros").format(v=d.get("externa_precio", 45)),
                        "campos": _campos_ajuste()},
    "modelo_portatil": {"titulo": tr("Modelo de portátil"), "resumen": lambda d: tr("{n}: {p} euros, {h} horas").format(n=d.get("nombre", "?"), p=d.get("precio", "?"), h=d.get("autonomia_horas", "?")), "campos": [
        c("id", tr("Identificador"), req=True),
        c("nombre", tr("Nombre"), req=True, ayuda=tr("Con su artículo, como va en una frase: un Teclea 14. Inventado: sin marcas reales.")),
        c("desc", tr("Descripción"), "largo", tr("Se dice como ayuda en la tienda y en el portátil.")),
        c("precio", tr("Precio"), "entero", minimo=1, maximo=1000000, defecto=400, req=True),
        c("autonomia_horas", tr("Horas de batería con un uso normal"), "decimal", minimo=0.5, maximo=72, defecto=7, req=True),
        c("carga_minutos", tr("Minutos que tarda en cargarse entero"), "entero", minimo=10, maximo=1440, defecto=150, req=True)]},
    "tienda_portatil": {"titulo": tr("Tienda que vende portátiles"), "resumen": lambda d: tr("{n}: {m} modelos").format(n=d.get("id", "?"), m=len(d.get("modelos") or [])), "campos": [
        c("id", tr("Identificador del lugar"), req=True, ayuda=tr("El de una tienda que ya exista, de la ciudad o de un mod: bazar, tienda_centro...")),
        c("modelos", tr("Modelos que vende"), "textos", tr("El identificador de cada modelo, uno por línea.")),
        c("externa", tr("Vende baterías externas"), "si_no")]},
}
SECCIONES = [("portatil", tr("El portátil: números, frases y reparto de las aplicaciones"), "ajuste_portatil"),
             ("modelos_portatil", tr("Modelos de portátil"), "modelo_portatil"), ("tiendas_portatil", tr("Tiendas que venden portátiles"), "tienda_portatil")]


def aplicar(esquemas, secciones):
    esquemas.update(ESQUEMAS)
    pos = next((k for k, x in enumerate(secciones) if x[0] == "piezas_joyeria"), len(secciones) - 1) + 1
    secciones[pos:pos] = SECCIONES
