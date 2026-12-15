"""Esquema del editor para el ámbito de las entradas (issue 173: juego/ambito.py), los tipos de lugar que declara un mod
(issue 174: juego/tipos_lugar.py) y los campos que el juego lee de las misiones y los sucesos (issue 176): el karma de una
recompensa, el objeto de verdad de un suceso y su época.

- A cada sección de los datos que el juego elige por localidad, época y perfil se le ponen los campos «mapas», «epocas»,
  «perfil» y «sustituir», en su pestaña «Dónde vale» (en la clave «ambito» del esquema: todos_los_campos los junta).
- La sección «tipos_lugar» (Tipos de lugar de los mods), con su formulario.
- El tipo de un lugar admite, además de los del juego, los que declara el mod (o los datos) en esa sección.
"""
from juego.i18n import tr
from juego import ambito, gente, mundo, tipos_lugar


def c(k, e, t="texto", ayuda="", **kw):
    d = {"k": k, "e": e, "t": t, "ayuda": ayuda}
    d.update(kw)
    return d


DONDE = tr("Dónde vale")
SERVICIOS = [("biblioteca", tr("Biblioteca: préstamos, audiolibros y estudiar")), ("universidad", tr("Universidad: carreras, clases y exámenes")),
             ("estadio", tr("Estadio: el equipo, los partidos y las entradas"))]


def todos_los_campos(esq):
    """Los campos de un formulario y, si su sección se elige por localidad y época, los de «Dónde vale». Van aparte de
    «campos» (en «ambito»): son los mismos para todas las secciones y no son números ni frases de su parte del juego."""
    return list(esq["campos"]) + list(esq.get("ambito") or [])


def campos_ambito():
    return [
        c("mapas", tr("Solo en estas localidades"), "refs", tr(
            "Esta entrada vale solo cuando juegas en una de estas localidades. Sin marcar ninguna, vale en todas. Sirve para que "
            "varios mods de conversión total convivan: cada uno pone sus sueldos, precios, frases y listas para su localidad, con "
            "el mismo identificador (por ejemplo, general), y donde no dice nada vale lo del juego."), ref="mapa", grupo=DONDE),
        c("epocas", tr("Solo en estas épocas"), "textos", tr(
            "Un año por línea, como 1929; la palabra presente es la época de hoy. La época es la de la localidad donde estás. "
            "Vacío: en todas. Con localidad y época a la vez, hacen falta las dos."), grupo=DONDE),
        c("perfil", tr("Solo con este perfil"), "texto", tr(
            "Un nombre que alguna localidad pone en su campo Perfil, para agrupar varias localidades que comparten lo mismo "
            "(por ejemplo, las de una misma conversión). Vacío: en todas."), grupo=DONDE),
        c("sustituir", tr("Mis listas sustituyen a las de la entrada general"), "si_no", tr(
            "Con no, lo normal, las listas de esta entrada (frases, lugares, modelos...) se suman a las de la entrada sin "
            "localidad ni época. Con sí, ocupan su sitio. Los números y los textos de la entrada más concreta mandan siempre: "
            "localidad y época, luego localidad, luego perfil, luego época, y por último la general."), grupo=DONDE),
    ]


def secciones_con_ambito():
    """Las secciones que el juego elige por localidad, época y perfil (ambito.py): las de los datos, menos las fijas y las
    que ya miran «mapas» a su manera."""
    todas = set(gente.SECCIONES) | set(mundo.SECCIONES_PRIVADAS)
    for n in dir(mundo):
        if n.startswith("SECCIONES_") and isinstance(getattr(mundo, n), tuple):
            todas |= set(getattr(mundo, n))
    return todas - ambito.FIJAS - ambito.PROPIAS


def tipos_declarados(cat, mod):
    """Los tipos de lugar que declaran los datos y el mod, para el campo Tipo de un lugar: (tipo, texto)."""
    out = {}
    for e in list((cat.base if cat else {}).get("tipos_lugar") or []) + list((mod.secciones if mod else {}).get("tipos_lugar") or []):
        t = str((e or {}).get("tipo") or "").strip()
        if t:
            out[t] = tr("{nombre}, tipo de un mod que abre el menú {menu}").format(nombre=e.get("nombre") or t, menu=tipos_lugar.menu_de(e) or "?")
    return sorted(out.items())


def aplicar(ESQUEMAS, SECCIONES, TIPOS_LUGAR):
    TIPOS_LUGAR.extend(s for s in SERVICIOS if s[0] not in dict(TIPOS_LUGAR))
    tipo = next(cp for cp in ESQUEMAS["lugar"]["campos"] if cp["k"] == "tipo")
    # Los marcadores de los recintos nativos no son servicios para una calle.
    tipo["en_recinto"] = (("ring", tr("Ring del pabellón")), ("galeria", tr("Puesto de tiro")))
    tipo["mas"] = tipos_declarados                           # los tipos que declara el mod (o los datos) en Tipos de lugar
    tipo["ayuda"] += " " + tr("Al final de la lista salen los tipos que declara tu mod en la sección Tipos de lugar de los mods.")
    menus = [(k, v) for k, v in TIPOS_LUGAR]
    ESQUEMAS["tipo_lugar_mod"] = {"titulo": tr("Tipo de lugar de un mod"),
                                  "resumen": lambda d: tr("{tipo}: menú {menu}").format(tipo=d.get("tipo", "?"), menu=d.get("menu") or d.get("servicio") or "?"), "campos": [
        c("tipo", tr("Tipo"), "texto", tr("El nombre del tipo, como lo escribes en el campo Tipo de tus lugares: minúsculas, números y guiones bajos, "
                                          "por ejemplo biblioteca_1937. Puede ser también un tipo del juego, para que en tu localidad abra otro menú."), req=True),
        c("nombre", tr("Nombre"), "texto", tr("Cómo se llama, para reconocerlo en el editor. El juego no lo dice.")),
        c("menu", tr("Menú que abre"), "opcion", tr("El menú del juego que abren los lugares de este tipo. Un lugar de este tipo se comporta en todo como "
                                                    "uno de ese tipo del juego: lo que vende, su sonido, si se puede atracar. Si eliges biblioteca, universidad o estadio, "
                                                    "abre el de ese servicio."), ops=menus, req=True, defecto="monumento"),
        c("servicio", tr("Servicio que es"), "opcion", tr("Para el estadio, la universidad y la biblioteca: los lugares de este tipo son ese servicio "
                                                         "(sus partidos, sus clases, sus préstamos) sin tener que apuntarlos en la lista de lugares de su sección. "
                                                         "Sin valor, el del menú si es uno de estos tres."), ops=SERVICIOS),
        c("prioridad", tr("Prioridad"), "entero", tr("Si otro mod declara el mismo tipo y los dos valen en la localidad, manda el de más prioridad. "
                                                    "A igualdad, el de localidad y época más concretas, y luego el último que se carga."), defecto=0),
        c("mapas", tr("Solo en estas localidades"), "refs", tr("Vale para los lugares de estas localidades. Sin marcar ninguna, en todas."), ref="mapa", grupo=DONDE),
        c("epocas", tr("Solo en estas épocas"), "textos", tr("Un año por línea, o presente: la época de la localidad del lugar. Vacío: en todas."), grupo=DONDE),
        c("perfil", tr("Solo con este perfil"), "texto", tr("El perfil de la localidad del lugar. Vacío: en todas."), grupo=DONDE),
        c("surtido", tr("Clase de tienda de comida de sus lugares"), "ref", tr("Para un tipo que abre el menú de tienda: sus pasillos y lo cara que es, "
                                                                              "si el lugar no dice la suya."), ref="tipo_tienda", grupo=tr("Sus lugares")),
        c("carta", tr("Carta de sus lugares"), "ref", tr("Para un tipo que abre un menú de comida o de bar: lo que se sirve, si el lugar no dice la suya."),
          ref="carta", grupo=tr("Sus lugares")),
        c("campos_requeridos", tr("Campos que tiene que tener cada lugar de este tipo"), "textos", tr(
            "Uno por línea, con su nombre en el archivo (por ejemplo, precio_noche). Al cargar el mod, el juego avisa de cada lugar de este tipo al que le falte alguno."),
          grupo=tr("Sus lugares")),
    ]}
    SECCIONES.append(("tipos_lugar", tr("Tipos de lugar de los mods"), "tipo_lugar_mod"))
    ESQUEMAS["mapa"]["campos"].append(c("perfil", tr("Perfil de los datos"), "texto", tr(
        "Un nombre para las entradas con perfil: en esta localidad valen las que lo llevan, y las de su localidad y su época. "
        "Sirve para que varias localidades de una misma conversión compartan sueldos, precios y frases sin repetirlos. Vacío: ninguno.")))
    ESQUEMAS["recompensa"]["campos"].append(c("karma", tr("Karma: cambia tu prestigio entre los vecinos"), "entero", tr(
        "De -100 a 100. Con más de cero, los vecinos te aprecian más al acabarla; con menos, te evitan más. El prestigio va de 0 a 100 "
        "y no pasa de ahí. Vacío o cero: no cambia."), minimo=-100, maximo=100))
    suceso = ESQUEMAS["suceso"]["campos"]
    pos = next(n for n, cp in enumerate(suceso) if cp["k"] == "objeto") + 1
    es_objeto = next(cp for cp in suceso if cp["k"] == "objeto")["si"]
    suceso[pos:pos] = [
        c("objeto_id", tr("Lo que se encuentra, de verdad"), "ref", tr("Un objeto de tienda (un botiquín, una ganzúa...) o un objeto de valor que va a la mochila. "
                                                                    "Quien lo recoge se lo queda. Sin valor, o si no existe, se encuentra dinero, el premio."),
          ref="objeto_suceso", si=es_objeto),
        c("cantidad", tr("Cuántos"), "entero", tr("Del objeto de tienda: cuántos se encuentran. De 1 a 99."), minimo=1, maximo=99, defecto=1, si=es_objeto),
    ]
    suceso.insert(next(n for n, cp in enumerate(suceso) if cp["k"] == "mapas") + 1,
                  c("epocas", tr("Solo en estas épocas"), "textos", tr("Un año por línea, o presente. La época de la localidad donde estás. Vacío: en todas.")))
    suceso.append(c("perfil", tr("Solo con este perfil"), "texto", tr("El perfil de la localidad donde estás (su campo Perfil). Vacío: en todas.")))
    con_ambito = secciones_con_ambito()
    for clave, _, esq in SECCIONES:
        if clave not in con_ambito or esq not in ESQUEMAS:
            continue
        ya = {cp["k"] for cp in ESQUEMAS[esq]["campos"]}
        ESQUEMAS[esq]["ambito"] = [cp for cp in campos_ambito() if cp["k"] not in ya]
