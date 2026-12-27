"""Esquema del editor para la ficha del mod y lo que evita que un mod pise a otro (issues 180 a 184):

- en los datos del mod, su identificador fijo («id»), los mods que necesita y con los que choca («requiere» e
  «incompatible», que valen con ese identificador o con el nombre del archivo) y si cambia a propósito cosas del juego
  («sustituye_a_proposito»: así no se avisa de ello al cargarlo; juego/choques_mods.py), y su licencia y sus créditos;
- en las misiones, dónde se ofrecen («mapas», «epocas» y «perfil», en su pestaña Dónde vale: juego/epocas.vale_aqui);
- la ayuda del identificador de cada sección dice que el editor propone uno con el prefijo del mod (modelo.proponer_id).
"""
from juego.i18n import tr

from .esquema_ambito import DONDE, c

AYUDA_ID = tr("Al crear una entrada nueva, el editor propone un identificador que empieza por el de tu mod (por ejemplo, mimod_mision_1), "
              "para que no choque con el juego ni con otros mods; puedes cambiarlo. Los identificadores que ya tienes no se tocan.")


def campos_info():
    return [
        c("id", tr("Identificador del mod"), "texto", tr(
            "Un nombre fijo para tu mod, en minúsculas, sin espacios ni acentos (puede llevar puntos y guiones), como autor.mipueblo. "
            "Los otros mods lo usan en Mods que necesita y Mods con los que choca, y vale aunque cambies el nombre del archivo; "
            "el editor lo usa también para proponer los identificadores de lo nuevo. Vacío: tu mod se conoce por el nombre de su archivo.")),
        c("requiere", tr("Mods que necesita"), "textos", tr(
            "Uno por línea: el identificador de cada mod que hace falta, o el nombre de su archivo sin la extensión. Si falta alguno, "
            "tu mod no se carga y el juego dice cuál. Lo que tu mod cambie de estos no se avisa como un choque: es un parche suyo.")),
        c("incompatible", tr("Mods con los que choca"), "textos", tr(
            "Uno por línea, igual que los que necesita. Si alguno está activo, tu mod no se carga y el juego lo dice.")),
        c("sustituye_a_proposito", tr("Cambia a propósito cosas del juego"), "si_no", tr(
            "Al cargar los mods, el juego avisa cuando uno sustituye una misión, un arma, un vehículo, un lugar, un personaje o un "
            "capítulo del juego con su mismo identificador, por si fue sin querer. Con sí, tu mod dice que lo hace a propósito y no "
            "se avisa. Los choques con otros mods se avisan siempre.")),
        c("licencia", tr("Licencia"), "texto", tr(
            "En qué condiciones se puede usar y copiar tu mod, por ejemplo: se puede copiar citando al autor, sin vender. Se lee en su ficha y "
            "en el editor, cuando alguien quiere copiar algo de él.")),
        c("creditos", tr("Créditos"), "largo", tr(
            "De quién es lo que no has hecho tú, una línea por cada cosa. Al copiar de otro mod, el editor lo apunta aquí: consérvalo. Se lee en la ficha del mod.")),
    ]


def campos_mision():
    return [
        c("mapas", tr("Solo se ofrece en estas localidades"), "refs", tr(
            "La misión solo se ofrece, en el móvil, en su lugar y en las charlas, cuando juegas en una de estas localidades. Sirve para que "
            "la historia de tu mundo no salga en los de otros mods. Sin marcar ninguna, en todas, como siempre."), ref="mapa", grupo=DONDE),
        c("epocas", tr("Solo se ofrece en estas épocas"), "textos", tr(
            "Un año por línea, como 1929; la palabra presente es la época de hoy. La época es la de la localidad donde estás. Vacío: en todas."), grupo=DONDE),
        c("perfil", tr("Solo se ofrece con este perfil"), "texto", tr(
            "El perfil que ponen en su campo Perfil las localidades de tu conversión. Vacío: en todas."), grupo=DONDE),
    ]


def aplicar(ESQUEMAS, SECCIONES):
    info = ESQUEMAS["info"]["campos"]
    ya = {cp["k"] for cp in info}
    pos = next((n + 1 for n, cp in enumerate(info) if cp["k"] == "nombre"), len(info))
    info[pos:pos] = [cp for cp in campos_info() if cp["k"] not in ya]
    mision = ESQUEMAS["mision"]
    ya = {cp["k"] for cp in mision["campos"]} | {cp["k"] for cp in mision.get("ambito") or []}
    mision["ambito"] = list(mision.get("ambito") or []) + [cp for cp in campos_mision() if cp["k"] not in ya]
    for _, _, esq in SECCIONES:
        for cp in (ESQUEMAS.get(esq) or {}).get("campos", []):
            if cp["k"] == "id" and AYUDA_ID not in cp.get("ayuda", ""):
                cp["ayuda"] = (cp.get("ayuda", "") + " " + AYUDA_ID).strip()
