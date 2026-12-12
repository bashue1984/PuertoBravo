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

SECCIONES = [
    ("ajustes_acustica", tr("Cómo suena el mundo: lluvia, locales y gente"), "ajuste_acustica"),
    ("grupos_sonido", tr("Grupos de la mezcla"), "grupo_sonido"),
    ("ecos_lugares", tr("Eco de los disparos en cada sitio"), "eco_lugar"),
    ("suelas_sonido", tr("Sonido de cada suela"), "suela_sonido"),
]


def aplicar(esquemas, secciones):
    esquemas.update(ESQUEMAS)
    pos = next((k for k, x in enumerate(secciones) if x[0] == "calzado"), len(secciones) - 1) + 1
    secciones[pos:pos] = SECCIONES
