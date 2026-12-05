"""Esquema del editor para las épocas (versión 1.8.4; juego/epocas.py): la época de cada arma, vehículo, objeto de valor
y banda, lo que el diario cuenta al llegar a una localidad de otra época, y los números y las frases (sección epocas de
foro_183.json): lo que se queda en el baúl, lo que dice la gente y lo que paga un coleccionista."""
from juego.i18n import tr
from juego import epocas


def c(k, e, t="texto", ayuda="", **kw):
    d = {"k": k, "e": e, "t": t, "ayuda": ayuda}
    d.update(kw)
    return d


_G_GENTE = tr("La gente")
_G_COLECCION = tr("Coleccionistas")
_G_BAUL = tr("El baúl de la herencia")

# clave: (etiqueta, grupo, ayuda, mínimo, máximo)
_NUMEROS = {
    "reaccion_cada": (tr("Segundos entre un comentario de la gente y el siguiente, a veces"), _G_GENTE, tr("Con la opción en a veces. Cambia un poco cada vez."), 8, 3600),
    "reaccion_cada_mucho": (tr("Segundos entre un comentario y el siguiente, a menudo"), _G_GENTE, tr("Con la opción en a menudo."), 8, 3600),
    "reaccion_pct": (tr("Probabilidad de que alguien lo comente, a veces, por ciento"), _G_GENTE, tr("Cada vez que toca, si hay alguien cerca. Con cero, nadie dice nada."), 0, 100),
    "reaccion_pct_mucho": (tr("Probabilidad de que alguien lo comente, a menudo, por ciento"), _G_GENTE, "", 0, 100),
    "reaccion_metros": (tr("Metros a los que se fijan en tu arma"), _G_GENTE, tr("En un vehículo, el doble."), 2, 60),
    "coleccion_pct": (tr("Lo que paga un coleccionista, por ciento del precio normal"), _G_COLECCION, tr("En el presente, en la casa de empeños, por un arma o un objeto de otra época. 100 es lo normal."), 100, 2000),
    "robo_baul_pct": (tr("Probabilidad de que los ladrones abran el baúl de la herencia, por ciento"), _G_BAUL,
                      tr("Cuando entran a robar en la casa donde lo tienes. El diario y los recuerdos de la herencia no se los llevan nunca. Con cero, no lo tocan."), 0, 100),
    "robo_baul_cosas": (tr("Cuántas cosas guardadas se llevan del baúl"), _G_BAUL, tr("Como mucho. Con cero, ninguna."), 0, 50),
}
_FRASES = {
    "frases_ida_dejas": (tr("Al ir a otra época, lo que se queda en el baúl"), "{epoca} y {dejas}"),
    "frases_vuelta_dejas": (tr("Al volver al presente, lo de la otra época que se queda en el baúl"), "{antes} y {dejas}"),
    "frases_recuperas": (tr("Lo que recuperas del baúl"), "{recuperas}"),
    "frases_llevas": (tr("Lo que te llevas"), "{llevas}"),
    "frases_llevas_nada": (tr("No te llevas nada"), ""),
    "frases_aviso_anacronismo": (tr("Llevas cosas que allí no existen"), "{epoca} y {cosas}"),
    "frases_reaccion_pasado": (tr("En el pasado, alguien ve algo de hoy"), "{n} y {cosa}"),
    "frases_reaccion_presente": (tr("En el presente, alguien ve algo de otra época"), "{n} y {cosa}"),
    "frases_mecanico": (tr("Tu mecánico no lleva un vehículo a otra época"), "{vehiculo} y {epoca}"),
    "frases_coleccion": (tr("En el empeño, una pieza de otra época"), "{epoca}"),
    "frases_baul_llevar": (tr("Te llevas el baúl de la herencia a casa"), "{casa}"),
    "frases_baul_devolver": (tr("Devuelves el baúl a la notaría"), ""),
    "frases_baul_sin_casa": (tr("No tienes casa para el baúl"), ""),
    "frases_baul_en_casa": (tr("En la notaría: el baúl está en tu casa"), "{casa}"),
    "frases_vuelta_casa": (tr("Al cerrar el diario, vuelves a tu casa"), "{casa}"),
    "frases_robo_baul": (tr("Los ladrones se llevan algo del baúl"), "{cosas}"),
    "frases_baul_sacas": (tr("Sacas algo del baúl"), "{cosa}"),
    "frases_baul_no_sacar": (tr("Algo del baúl que aquí no se puede sacar"), "{cosa} y {epoca}"),
    "frases_presente_vuelta": (tr("Al volver al presente, con el presente en pausa"), ""),
}


def _campos_ajuste():
    campos = [c("id", tr("Identificador"), req=True, defecto="general", ayuda=tr("Déjalo en general: solo se usa el primero."))]
    for k, serie in epocas.AJ._n.items():
        e, grupo, ayuda, minimo, maximo = _NUMEROS[k]
        campos.append(c(k, e, "entero", ayuda, minimo=minimo, maximo=maximo, grupo=grupo, defecto=int(serie)))
    for k in epocas.AJ._l:
        e, huecos = _FRASES[k]
        campos.append(c(k, e, "textos", (tr("Una por línea; se dice una al azar. ") + (tr("Huecos: ") + huecos + "." if huecos else "")).strip(), grupo=tr("Frases")))
    return campos


_AYUDA_EPOCA = tr("Un año, como 1929, si es de esa época; siempre, si existe en cualquier época. Vacío: un arma cuerpo a cuerpo vale para cualquier época "
                  "y todo lo demás es de hoy. Con la opción «Lo que llevas encima al viajar en el tiempo», lo que no es de la época a la que vas se queda "
                  "en el baúl; las tiendas solo venden lo de su época, y en el presente un coleccionista paga más por lo de otra época.")

ESQUEMAS = {
    "ajuste_epocas": {"titulo": tr("Las épocas: números y frases"),
                      "resumen": lambda d: tr('un comentario cada {get} segundos; un coleccionista paga el {get2} por ciento').format(
                          get=d.get("reaccion_cada", 80), get2=d.get("coleccion_pct", 250)),
                      "campos": _campos_ajuste()},
}
SECCIONES = [("epocas", tr("Las épocas: números y frases"), "ajuste_epocas")]


def _campo_epoca():
    return c("epoca", tr("Época"), ayuda=_AYUDA_EPOCA)


def aplicar(esquemas, secciones):
    esquemas.update(ESQUEMAS)
    for nombre in ("arma", "vehiculo", "objeto_valor"):
        campos = esquemas[nombre]["campos"]
        if not any(cp["k"] == "epoca" for cp in campos):
            pos = next((k for k, cp in enumerate(campos) if cp["k"] == "desc"), len(campos))
            campos.insert(pos, _campo_epoca())
    banda = esquemas["banda"]["campos"]
    if not any(cp["k"] == "epoca" for cp in banda):
        banda.append(c("epoca", tr("Año de su época"), "entero", tr("Para una banda de otra época, como las familias de New Calder en 1929: solo pelea por los barrios de "
                       "las localidades de ese año. Vacío: la de su localidad, si solo manda en barrios de una época; si no, la de hoy."), minimo=1000, maximo=2100))
    mapa = esquemas["mapa"]["campos"]
    if not any(cp["k"] == "guia_llegada" for cp in mapa):
        pos = next((k for k, cp in enumerate(mapa) if cp["k"] == "epoca"), len(mapa) - 1) + 1
        mapa.insert(pos, c("guia_llegada", tr("Lo que el diario cuenta al llegar a esta época"), "largo",
                           tr("Solo para una localidad de otro tiempo: qué se puede hacer allí, dónde sigue la historia, dónde dormir y cómo volver. "
                              "Se dice al llegar, según la opción «Al llegar a otra época, el diario te dice qué puedes hacer»."),
                           si=lambda d: d.get("tipo") != "mar", grupo=tr("Transporte")))
    pos = next((k for k, x in enumerate(secciones) if x[0] == "funeraria"), len(secciones) - 1) + 1
    secciones[pos:pos] = SECCIONES
