"""Esquema del editor para el reparto de una misión y de sus escenas (issue 175; juego/reparto.py): los papeles, a quién
sigue la escena y, en cada frase, quién la dice entre los papeles declarados.

Dos tipos de campo nuevos, que dibuja editor/formulario.py:
- «papel»: un desplegable con jugador, narrador y los papeles del reparto de esa misión (o de su paso).
- «quien»: un cuadro combinado que se puede escribir, con los papeles declarados, el protagonista y el narrador; vale
  también cualquier nombre suelto, como siempre."""
from juego.i18n import tr


def c(k, e, t="texto", ayuda="", **kw):
    d = {"k": k, "e": e, "t": t, "ayuda": ayuda}
    d.update(kw)
    return d


AYUDA_ROL = tr("Una palabra que identifica el papel, en minúsculas, sin acentos ni espacios: jefa, hermano, inspector_ruiz. "
               "En las frases del diálogo, quien habla puede ser este rol, y en los textos {rol} se cambia por su nombre y [rol:o|a] por la forma de su género. "
               "No vale jugador, narrador, protagonista, nombre ni apellido, que ya significan otra cosa.")

PAPEL = {"titulo": tr("Papel del reparto"),
                     "resumen": lambda d: tr("{rol}: {nombre}").format(rol=d.get("rol", "?"), nombre=d.get("nombre") or d.get("personaje") or d.get("persona") or "?"),
                     "campos": [
    c("rol", tr("Rol, su identificador"), req=True, ayuda=AYUDA_ROL),
    c("nombre", tr("Nombre"), ayuda=tr("Cómo se le llama y cómo se anuncia cuando habla. Si lo dejas vacío, el del personaje o la persona de los que sale. "
                                       "El cambio de nombre del jugador nunca lo toca.")),
    c("apellido", tr("Apellido"), ayuda=tr("Opcional. Con el nombre, es lo que dice {protagonista} si este papel protagoniza la escena.")),
    c("personaje", tr("Sale de un personaje para elegir"), "ref", tr("Opcional: Dani, Álex, Sam, Cris o uno de tu mod. De él toma el nombre, el apellido, "
                                                                    "el género y la voz que no escribas aquí. Si es de los cuatro de la historia, sus frases grabadas le sirven."), ref="personaje"),
    c("persona", tr("Sale de una persona"), "ref", tr("Opcional: una persona del contenido para adultos. De ella toma el nombre y el género que no escribas aquí."), ref="persona"),
    c("genero", tr("Le hablan"), "opcion", tr("Para las marcas de género de este papel, [rol:o|a], y, si protagoniza la escena, para las de siempre, [o|a]. "
                                             "Sin valor, el del personaje o la persona de los que sale, o en masculino."), ops=[("h", tr("En masculino")), ("m", tr("En femenino"))]),
    c("voz", tr("Voz"), "ref", tr("Con qué voz se le generan las frases que nombran al jugador: la de un protagonista de la historia o la de un personaje de las historias. "
                                 "Las grabaciones de tu mod llevan una sola versión de cada frase de este papel."), ref="voz_papel"),
    c("retrato", tr("Retrato"), ayuda=tr("Opcional: el identificador de su retrato, para quien haga los gráficos de tu mod. El juego no muestra retratos: "
                                        "solo se guarda con el mod, como nota para tu equipo.")),
    c("actor", tr("Quién lo graba"), ayuda=tr("Opcional: quien pone la voz. Sale en el guion de voces, junto al papel.")),
]}

AYUDA_PROTA = tr("A quién sigue la escena. Jugador, lo de siempre: quien juega, con su nombre, su trato y su voz. Un papel del reparto: un protagonista fijo; "
                 "los textos escritos para Dani llevan su nombre y nada depende de cómo se haya hecho su personaje quien juega. "
                 "Narrador: la escena la cuenta un narrador y tampoco depende de quien juega. Sin valor, el jugador.")
AYUDA_REPARTO = tr("Los papeles de la misión: quién sale, cómo se llama, cómo le hablan y con qué voz. Así una historia tiene su propio protagonista y su propia gente. "
                   "Al cerrarlo, el campo Protagonista ofrece los papeles que hayas puesto.")


def _campos_reparto(si=None):
    extra = {"si": si} if si else {}
    return [c("protagonista", tr("Protagonista de la escena"), "papel", AYUDA_PROTA, **extra),
            c("reparto", tr("Reparto"), "lista", AYUDA_REPARTO, sub="papel", recarga=True, **extra)]


def aplicar(esquemas, secciones):
    """Pone el formulario del papel, el reparto y el protagonista en la misión y en el paso de diálogo, y el «quién habla»
    de cada frase con los papeles declarados."""
    esquemas["papel"] = PAPEL

    def insertar(esq, detras, campos):
        lista = esquemas[esq]["campos"]
        pos = next(k for k, cp in enumerate(lista) if cp["k"] == detras) + 1
        lista[pos:pos] = campos
    insertar("mision", "contacto", _campos_reparto())
    esquemas["mision"]["alias"] = {"elenco": "reparto", "punto_de_vista": "protagonista"}
    insertar("paso", "lineas", [dict(cp, e=cp["e"] if cp["k"] == "protagonista" else tr("Reparto propio de esta escena"),
                                     ayuda=cp["ayuda"] + tr(" En un paso de diálogo, manda sobre lo de la misión solo en esta escena."))
                                for cp in _campos_reparto(si=lambda d: d.get("tipo") == "dialogo")])
    esquemas["paso"]["alias"] = dict(esquemas["mision"]["alias"])
    for cp in esquemas["linea"]["campos"]:
        if cp["k"] == "quien":
            cp.update(t="quien", ayuda=tr("Escribe el nombre de quien habla, o elige un papel del reparto de la misión: se anuncia con su nombre y habla con su voz. "
                                         "Protagonista es quien protagoniza la escena; Narrador, la narración."))
