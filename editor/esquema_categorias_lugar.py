"""Esquema del editor para los grupos de la lista de lugares (issues 188 y 189: juego/categorias_lugar.py).

- La sección «categorias_lugar» (Grupos de la lista de lugares), con su formulario y su pestaña «Dónde vale».
- En un lugar y en un tipo de lugar de un mod, el campo «categoria»: el grupo donde sale, en vez del de su tipo.
"""
from juego.i18n import tr
from juego import categorias_lugar
from . import esquema_ambito


def c(k, e, t="texto", ayuda="", **kw):
    d = {"k": k, "e": e, "t": t, "ayuda": ayuda}
    d.update(kw)
    return d


FILTROS = [("", tr("Ninguno: los lugares de sus tipos")), ("todos", tr("Todos los lugares de la localidad")),
           ("propio", tr("Los tuyos: tus casas y negocios, y la casa de tu pareja")), ("nuevo", tr("Los que aún no has visitado")),
           ("venta", tr("Casas y negocios en venta, que no son tuyos")),
           ("otros", tr("Los que no salen en ningún grupo de tipos"))]


def campo_grupo(ayuda):
    return c("categoria", tr("Grupo en la lista de lugares"), "ref", ayuda, ref="categoria_lugar")


def aplicar(ESQUEMAS, SECCIONES):
    ESQUEMAS["categoria_lugar"] = {"titulo": tr("Grupo de la lista de lugares"),
                                   "resumen": lambda d: tr("{nombre}: {n} tipos").format(nombre=d.get("nombre") or d.get("id", "?"), n=len(d.get("tipos") or []))
                                   if not d.get("filtro") else tr("{nombre}: filtro {filtro}").format(nombre=d.get("nombre") or d.get("id", "?"), filtro=d["filtro"]),
                                   "campos": [
        c("id", tr("Identificador"), "texto", tr("Un nombre corto, en minúsculas y sin espacios, que no cambia aunque cambie el nombre: viajes, salud... "
                                                  "Con uno nuevo, añades un grupo. Con el de un grupo del juego y sin Dónde vale, tu entrada ocupa su sitio (copia el del juego y cámbialo); "
                                                  "con Dónde vale, solo en esa localidad o esa época, y sus tipos se suman a los del grupo del juego."), req=True),
        c("nombre", tr("Nombre"), "texto", tr("Lo que se oye en la lista de lugares. Empieza por la palabra que lo distingue, para saltar a él con su letra."), req=True),
        c("orden", tr("Orden"), "entero", tr("Dónde va en la lista: los de menos, antes. Los del juego van de 10 en 10, de Todos los lugares (10) a Trabajo, estudios y ayuda (180); "
                                             "Otros lugares, en 900. Para ponerlo entre dos, usa un número intermedio."), defecto=500),
        c("tipos", tr("Tipos de lugar que lleva"), "textos", tr(
            "Uno por línea, como en el campo Tipo de los lugares: tienda, hospital, tren... También los tipos de tu mod (los de Tipos de lugar de los mods) "
            "y los servicios biblioteca, universidad y estadio. Un tipo puede ir en varios grupos. Los lugares de un tipo que no esté en ningún grupo salen en Otros lugares.")),
        c("filtro", tr("Filtro"), "opcion", tr(
            "Para los grupos que no son de tipos, como Sin visitar o Mis casas y negocios. Con filtro y tipos a la vez, el lugar tiene que cumplir los dos: "
            "por ejemplo, el filtro de los tuyos con el tipo negocio da tus negocios."), ops=FILTROS),
        c("ayuda", tr("Explicación con F1"), "largo", tr("Lo que dice F1 sobre el grupo en la lista. Sin ella, la explicación general de los grupos.")),
        c("ocultar_vacia", tr("No sale si no tiene lugares"), "si_no", tr("Con sí, el grupo solo sale en la lista cuando tiene algún lugar en esa localidad. "
                                                                         "Con no, sale siempre, como los del juego, y vacío dice que no hay ninguno.")),
        c("oculta", tr("Quitar este grupo"), "si_no", tr("Con sí, el grupo no sale. Sirve, junto con Dónde vale, para quitar un grupo del juego en tu localidad o tu época, "
                                                         "como los aviones en 1929: pon su identificador, marca esto y elige la localidad o la época.")),
    ]}
    ESQUEMAS["categoria_lugar"]["ambito"] = [cp for cp in esquema_ambito.campos_ambito() if cp["k"] in ("mapas", "epocas", "perfil", "sustituir")]
    for cp in ESQUEMAS["categoria_lugar"]["ambito"]:
        if cp["k"] == "mapas":
            cp["ayuda"] = tr("Este grupo, o este cambio de un grupo, vale en la lista de lugares de estas localidades: la tuya, o la que eliges en Otras localidades. "
                             "Sin marcar ninguna, en todas.")
    SECCIONES.append((categorias_lugar.SECCION, tr("Grupos de la lista de lugares"), "categoria_lugar"))
    ESQUEMAS["lugar"]["campos"].append(campo_grupo(tr(
        "El grupo de la lista de lugares, la L, donde sale este lugar, en vez del de su tipo. Vacío, lo normal: el de su tipo. "
        "Los grupos que no son de tipos, como Sin visitar, siguen valiendo.")))
    ESQUEMAS["tipo_lugar_mod"]["campos"].append(campo_grupo(tr(
        "El grupo de la lista de lugares, la L, donde salen los lugares de este tipo. Vacío: el del tipo de su menú (una biblioteca de un mod, "
        "en Monumentos y en Trabajo, estudios y ayuda, como las del juego).")))
