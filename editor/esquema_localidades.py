"""Esquema del editor para las localidades que se descubren y para con cuáles conecta cada una (juego/localidades_mods.py y
juego/conexiones_localidades.py): una pestaña más en el formulario de una localidad, y las frases que se dicen."""
from juego.i18n import tr

MEDIOS = [("carretera", tr("Por carretera, en un vehículo")), ("a_pie", tr("A pie, por una salida que se cruza andando")), ("autobus", tr("En autobús")),
          ("tren", tr("En tren")), ("avion", tr("En avión y en avioneta")), ("helicoptero", tr("En helicóptero")), ("barco", tr("En barco y en ferry"))]


def c(k, e, t="texto", ayuda="", **kw):
    d = {"k": k, "e": e, "t": t, "ayuda": ayuda}
    d.update(kw)
    return d


def _tierra(d):
    return d.get("tipo") != "mar"


def _resumen(d):
    nombres = dict(MEDIOS)
    medios = ", ".join(nombres.get(m, m).lower() for m in d.get("medios") or [])
    return tr("{mapa}: {medios}").format(mapa=d.get("mapa") or "?", medios=medios or tr("por todos los medios"))


_G = tr("Descubrir y viajar")
CAMPOS = [
    c("oculta_hasta", tr("Oculta hasta acabar esta misión"), "ref", tr(
        "Opcional. Hasta que se acabe esa misión, la localidad no existe para quien juega: no sale en los autobuses, los trenes, los aeropuertos, los muelles, el GPS ni las listas, "
        "y las misiones que empiezan en ella no se ofrecen. Al acabarla, se dice que se ha descubierto y cómo se va. Vacío, está a la vista desde el principio. "
        "La misión tiene que poder hacerse sin pisar la localidad: F5 lo comprueba. Cada jugador puede verlas todas desde el principio en Opciones, Partidas guardadas."),
      ref="mision", si=_tierra, grupo=_G),
    c("frase_descubrir", tr("Lo que se oye al descubrirla"), "largo", tr(
        "Opcional. Sin nada, «Has descubierto» y el nombre. Detrás se dice siempre cómo se va."), si=lambda d: _tierra(d) and bool(d.get("oculta_hasta")), grupo=_G),
    c("conexiones_modo", tr("Con qué localidades conecta"), "opcion", tr(
        "Sin valor, con todas, como siempre: con cada una por lo que tengan las dos, estación, aeropuerto, carretera o muelle. Con «solo las de este mod», a las demás no se viaja, salvo a las "
        "que pongas en la lista de abajo. Con «solo las de la lista», a ninguna más. Una conexión hace falta que la dejen las dos localidades. "
        "Si no hubiera forma de volver a donde empezó la partida, el juego abre todos los viajes mientras se esté aquí: nadie se queda encerrado."),
      ops=[("todas", tr("Con todas, como siempre")), ("mod", tr("Solo con las de este mod, y las de la lista")), ("solo", tr("Solo con las de la lista"))], si=_tierra, grupo=_G),
    c("conexiones", tr("Lista de conexiones, con sus medios"), "lista", tr(
        "Las localidades con las que conecta y cómo se viaja. Por ejemplo, Puerto Bravo, solo en barco. Con «con todas», la lista dice los medios de esas y las demás siguen igual."),
      sub="conexion_localidad", si=_tierra, grupo=_G),
]
ESQUEMAS = {
    "conexion_localidad": {"titulo": tr("Conexión con otra localidad"), "resumen": _resumen, "campos": [
        c("mapa", tr("Localidad"), "ref", tr("La otra localidad, del juego o de tu mod. Un mar no: para ir en barco, elige la costa a la que se llega."), ref="mapa", req=True),
        c("medios", tr("Cómo se viaja"), "refs", tr("Marca los que valen. Sin marcar ninguno, todos. Además tiene que haber por dónde: un viaje en autobús necesita una estación en las dos, uno en "
                                                    "barco, un embarcadero y un muelle en el mar."), ref="medio_viaje"),
    ]},
    "ajuste_localidades_mods": {"titulo": tr("Las localidades que se descubren: frases"), "campos": [
        c("id", tr("Identificador"), req=True, defecto="general", ayuda=tr("Déjalo en general: solo se usa el primero.")),
        c("frases_descubierta", tr("Se descubre una localidad"), "textos", tr("Una por línea; se dice una al azar. Huecos: {mapa} y {como}, que es cómo se va.")),
        c("frases_libre", tr("No hay forma de volver, y se abren todos los viajes"), "textos", tr("Una por línea; se dice una al azar. Huecos: {mapa}, donde estás, y {base}, donde empezaste.")),
    ]},
}
SECCIONES = [("localidades_mods", ESQUEMAS["ajuste_localidades_mods"]["titulo"], "ajuste_localidades_mods")]


def aplicar(esquemas, secciones):
    esquemas.update(ESQUEMAS)
    campos = esquemas["mapa"]["campos"]
    pos = next(k for k, x in enumerate(campos) if x["k"] == "lugares")
    campos[pos:pos] = CAMPOS
    pos = next((k for k, x in enumerate(secciones) if x[0] == "aperturas"), len(secciones) - 1) + 1
    secciones[pos:pos] = SECCIONES
