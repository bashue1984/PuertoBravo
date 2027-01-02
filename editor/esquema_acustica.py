"""Esquema del editor para cómo suena el mundo (data/datos/acustica.json, juego/acustica.py): los ajustes, los grupos
de la mezcla con su volumen propio, el eco de los disparos en cada sitio y el sonido de cada suela."""
from juego.i18n import tr


def c(k, e, t="texto", ayuda="", **kw):
    d = {"k": k, "e": e, "t": t, "ayuda": ayuda}
    d.update(kw)
    return d


GRUPOS = [("combate", tr("Combate: disparos y explosiones")), ("vehiculos", tr("Vehículos")), ("dialogo", tr("Diálogo grabado"))]
SITIOS_ECO = [("callejon", tr("Callejón: fachadas a los dos lados")), ("calle", tr("Calle")), ("industrial", tr("Zona industrial y muelles")),
              ("nave", tr("Nave o taller por dentro")), ("interior", tr("Dentro de un local")), ("montana", tr("Montaña")),
              ("parque", tr("Parque")), ("abierto", tr("Campo abierto, playa o mar")), ("iglesia", tr("Iglesia o templo"))]
SUELAS = [("blanda", tr("Blanda, de goma")), ("dura", tr("Dura, de tacón o de cuero")), ("bota", tr("De bota, grave y pesada"))]

_UNO = tr("Una por línea.")
_TIPOS = tr("Uno por línea: el identificador del tipo de lugar, como club, bar, comida, casino o pizzeria.")

ESQUEMAS = {
    "ajuste_acustica": {"titulo": tr("Cómo suena el mundo: lluvia, locales y gente"),
                        "resumen": lambda d: tr('Los locales se oyen a {get} metros').format(get=(d.get('locales_distancia', 24))),
                        "campos": [
        c("id", tr("Identificador"), req=True, defecto="general", ayuda=tr("Déjalo en general: solo se usa el primero.")),
        c("protegidos", tr("Señales que suenan siempre igual"), "refs",
          tr("Además de las señales de orientación del juego, que ya lo están: nada las tapa, las apaga ni las baja en la mezcla. Pon aquí las tuyas si sirven para orientarse."),
          ref="sonido", grupo=tr("Señales")),
        c("callar_dentro", tr("Bucles de la calle que callan dentro de un local"), "textos",
          tr("Uno por línea: el principio del nombre del sonido, como sirena. Desde dentro la calle se oye por la puerta, pero con un menú abierto "
             "nada se mueve: estos bucles callan hasta que sales, para que una sirena que pasaba no se quede sonando fija en la puerta."),
          grupo=tr("Señales")),
        c("lluvia_cabina", tr("Lluvia dentro de un vehículo cerrado"), "ref", ref="sonido", defecto="lluvia_cabina", grupo=tr("Lluvia")),
        c("lluvia_suelo_duro", tr("Lluvia sobre suelo duro"), "ref", ref="sonido", defecto="lluvia_suelo", grupo=tr("Lluvia")),
        c("lluvia_suelo_blando", tr("Lluvia sobre suelo blando"), "ref", ref="sonido", defecto="lluvia_charco", grupo=tr("Lluvia")),
        c("lluvia_bajo_techo", tr("Lluvia sobre el tejado, dentro de un local"), "ref", ref="sonido", defecto="lluvia_chapa", grupo=tr("Lluvia")),
        c("suelos_duros", tr("Suelos duros"), "textos", tr("Uno por línea: calzada, acera, plaza... Sobre los demás, la lluvia suena a charcos."), grupo=tr("Lluvia")),
        c("locales_distancia", tr("Metros a los que se oye un local desde la calle"), "entero", minimo=1, maximo=100, defecto=24, grupo=tr("Locales")),
        c("locales_musica_sonido", tr("Música que sale por la puerta"), "ref", ref="sonido", defecto="musica_local", grupo=tr("Locales")),
        c("locales_charla_sonido", tr("Charla que sale por la puerta"), "ref", ref="sonido", defecto="charla", grupo=tr("Locales")),
        c("locales_con_musica", tr("Tipos de local que suenan a música"), "textos", _TIPOS, grupo=tr("Locales")),
        c("lugares_con_musica", tr("Lugares sueltos que suenan a música"), "refs", tr("Aunque su tipo no la tenga, como una discoteca que es de tipo club."), ref="lugar", grupo=tr("Locales")),
        c("locales_con_charla", tr("Tipos de local que suenan a charla"), "textos", _TIPOS, grupo=tr("Locales")),
        c("gente_murmullo", tr("Murmullo de la gente"), "ref", ref="sonido", defecto="murmullo", grupo=tr("Gente")),
        c("gente_huida", tr("Gente que huye"), "ref", ref="sonido", defecto="grito", grupo=tr("Gente")),
        c("gente_risa", tr("Risa de la gente"), "ref", ref="sonido", defecto="risa", grupo=tr("Gente")),
        c("gente_risa_pct", tr("Probabilidad de una risa, por ciento"), "entero", minimo=0, maximo=100, defecto=20, grupo=tr("Gente"))]},
    "grupo_sonido": {"titulo": tr("Grupo de la mezcla"), "resumen": lambda d: tr('{get}: {get2} prefijos').format(get=(d.get('id', '?')), get2=(len(d.get('prefijos') or []))),
                     "campos": [
        c("id", tr("Grupo"), "opcion", tr("Cada uno tiene su volumen en Opciones, Sonido y música."), ops=GRUPOS, req=True),
        c("prefijos", tr("Sonidos que entran en él"), "textos", tr("Uno por línea: el principio del nombre de los sonidos, como disparo_ o motor_. Las señales de orientación nunca entran en un grupo."), req=True)]},
    "eco_lugar": {"titulo": tr("Eco de los disparos en un sitio"), "resumen": lambda d: tr('{get}: {get2} segundos').format(get=(d.get('id', '?')), get2=(d.get('demora', '?'))),
                  "campos": [
        c("id", tr("Sitio"), "opcion", tr("El tipo de sitio donde estás, según el ambiente del barrio, o dentro de un local."), ops=SITIOS_ECO, req=True),
        c("demora", tr("Segundos que tarda el eco"), "decimal", tr("Por ejemplo 0,08. En una calle con fachadas cerca, el juego lo calcula por la distancia a la fachada."), req=True, defecto=0.08),
        c("nivel", tr("Fuerza del eco, de 0 a 1"), "decimal", tr("Por ejemplo 0,3: el eco suena a un 30 por ciento del disparo."), req=True, defecto=0.2)]},
    "suela_sonido": {"titulo": tr("Sonido de una suela"), "resumen": lambda d: f"{d.get('id', '?')}: {d.get('sonido', '?')}",
                     "campos": [
        c("id", tr("Suela"), "opcion", tr("La que dice cada calzado en su campo Suela."), ops=SUELAS, req=True),
        c("sonido", tr("Sonido"), "ref", tr("Una capa suave que acompaña a cada paso, no otro paso."), ref="sonido", req=True)]},
}

ENTORNOS = [("", tr("Un local corriente")), ("nave", tr("Nave o sala grande"))]

ESQUEMAS.update({
    "ajuste_interiores": {"titulo": tr("Ambiente dentro de los sitios: volúmenes"),
                          "resumen": lambda d: tr('Suave, {s} por ciento; fuerte, {f}').format(s=d.get("suave", 50), f=d.get("fuerte", 170)),
                          "campos": [
        c("id", tr("Identificador"), req=True, defecto="general", ayuda=tr("Déjalo en general: solo se usa el primero.")),
        c("suave", tr("Volumen con suave, por ciento"), "entero", tr("Sobre el volumen que dice cada ambiente."), minimo=1, maximo=300, defecto=50),
        c("normal", tr("Volumen con normal, por ciento"), "entero", minimo=1, maximo=300, defecto=100),
        c("fuerte", tr("Volumen con fuerte, por ciento"), "entero", minimo=1, maximo=300, defecto=170),
        c("vestibulos", tr("Tipos de sitio sin puerta con vestíbulo"), "textos",
          tr("Uno por línea, como tren, estacion o aeropuerto: su ambiente suena mientras tienes su menú abierto. Los sitios al aire libre, como una parada, no van aquí."))]},
    "ambiente_interior": {"titulo": tr("Ambiente de dentro de una clase de sitio"),
                          "resumen": lambda d: tr('{id}: {sonido}, en {tipos}').format(id=d.get("id", "?"), sonido=d.get("sonido", "?"), tipos=", ".join(d.get("tipos") or d.get("senales") or d.get("lugares") or ["?"])),
                          "campos": [
        c("id", tr("Identificador"), req=True),
        c("sonido", tr("Sonido"), "ref", tr("Un fondo en bucle. Los del juego empiezan por amb_dentro_."), ref="sonido", req=True),
        c("volumen", tr("Volumen, por ciento"), "entero", tr("45 es lo corriente: acompaña sin tapar al lector."), minimo=0, maximo=200, defecto=45),
        c("tipos", tr("Tipos de sitio que lo llevan"), "textos", _TIPOS),
        c("senales", tr("Señales de la calle que lo llevan"), "textos",
          tr("Uno por línea: el sonido que el sitio emite en la calle, como lugar_bar. Sirve para los negocios, que son todos del mismo tipo y por dentro no se parecen. Solo cuenta si su tipo no tiene ambiente.")),
        c("lugares", tr("Lugares sueltos que lo llevan"), "refs", tr("Manda sobre el tipo y la señal."), ref="lugar"),
        c("entorno", tr("Cómo retumba"), "opcion", tr("El eco de lo que suena dentro."), ops=ENTORNOS),
        c("desde", tr("Desde qué año"), "entero", tr("Para las localidades de otra época: 1950, por ejemplo, y en una de 1929 no suena. Cero, en todas."), minimo=0, maximo=3000, defecto=0),
        c("hasta", tr("Hasta qué año"), "entero", tr("Solo en las localidades de otra época, hasta ese año. Cero, sin tope."), minimo=0, maximo=3000, defecto=0)]},
    "tren_calle": {"titulo": tr("El tren que pasa por la localidad"), "resumen": lambda d: tr('Se oye a {n} metros').format(n=d.get("alcance", 300)),
                   "campos": [
        c("id", tr("Identificador"), req=True, defecto="general", ayuda=tr("Déjalo en general: solo se usa el primero.")),
        c("alcance", tr("Metros a los que se oye"), "entero", minimo=50, maximo=600, defecto=300),
        c("cerca", tr("Metros a los que suena del todo"), "entero", tr("Más allá empieza a bajar con la distancia."), minimo=2, maximo=200, defecto=32),
        c("volumen_marcha", tr("Volumen en marcha, por ciento"), "entero", minimo=0, maximo=200, defecto=100),
        c("volumen_parado", tr("Volumen parado en la estación, por ciento"), "entero", minimo=0, maximo=200, defecto=80),
        c("volumen_freno", tr("Volumen del freno al llegar, por ciento"), "entero", minimo=0, maximo=200, defecto=60),
        c("frena", tr("Cuánto frena al llegar"), "decimal", tr("En metros por segundo cada segundo. Con menos, empieza a frenar desde más lejos."), minimo=0.2, maximo=10, defecto=1.8),
        c("acelera", tr("Cuánto acelera al salir"), "decimal", tr("En metros por segundo cada segundo."), minimo=0.2, maximo=10, defecto=1.3)]},
})

SECCIONES = [
    ("ajustes_acustica", tr("Cómo suena el mundo: lluvia, locales y gente"), "ajuste_acustica"),
    ("grupos_sonido", tr("Grupos de la mezcla"), "grupo_sonido"),
    ("ecos_lugares", tr("Eco de los disparos en cada sitio"), "eco_lugar"),
    ("suelas_sonido", tr("Sonido de cada suela"), "suela_sonido"),
    ("ambientes_interior", tr("Ambiente de dentro de cada clase de sitio"), "ambiente_interior"),
    ("ajuste_ambientes_interior", tr("Ambiente dentro de los sitios: volúmenes"), "ajuste_interiores"),
    ("tren_calle", tr("El tren que pasa por la localidad"), "tren_calle"),
]


def aplicar(esquemas, secciones):
    esquemas.update(ESQUEMAS)
    pos = next((k for k, x in enumerate(secciones) if x[0] == "calzado"), len(secciones) - 1) + 1
    secciones[pos:pos] = SECCIONES
