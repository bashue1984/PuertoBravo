"""Esquema del editor para las clasificaciones y el Salón de la Fama (issue 165; data/datos/clasificaciones.json;
juego/clasificaciones.py): cada tabla con lo que mide, su desempate y dónde sale; los salones de las plazas; y los
números y frases."""
from juego.i18n import tr


def c(k, e, t="texto", ayuda="", **kw):
    d = {"k": k, "e": e, "t": t, "ayuda": ayuda}
    d.update(kw)
    return d


ESQUEMAS = {
    "tabla_clasificacion": {"titulo": tr("Tabla de las clasificaciones"), "resumen": lambda d: f"{d.get('nombre', '?')} ({d.get('id', '?')})", "campos": [
        c("id", tr("Identificador"), req=True, ayuda=tr("El de una medida que el juego sabe contar: historia, exploracion, coleccion, fortuna, propiedades, "
                                                       "carreras, trabajos, policia, combate, grupo o duelos. Uno nuevo no cuenta nada.")),
        c("nombre", tr("Nombre"), req=True),
        c("mide", tr("Qué mide, en pocas palabras"), req=True),
        c("descripcion", tr("Qué cuenta y qué no"), "largo", tr("Se dice en la ayuda de la tabla y en el Salón de la Fama."), req=True),
        c("desempate", tr("Desempate"), "largo", tr("Cómo se ordena a quien tiene la misma cifra."), req=True),
        c("una", tr("Cómo se dice una"), ayuda=tr("Por ejemplo: una misión.")),
        c("varias", tr("Cómo se dicen varias"), ayuda=tr("Con el hueco {n}: {n} misiones.")),
        c("titulo", tr("Título de quien va primero"), ayuda=tr("Un título de honor: no da dinero ni ventajas.")),
        c("local", tr("Sale en la clasificación de esta instalación"), "si_no", defecto=True),
        c("servidor", tr("La puede llevar un servidor"), "si_no", tr("Solo vale en las que mide el servidor."), defecto=False),
        c("principal", tr("Sale en el Salón de la Fama"), "si_no", tr("Con sí, el Salón dice sus tres primeros."), defecto=False),
        c("por_ciudad", tr("Se puede ver por ciudad"), "si_no", defecto=False)]},
    "salon_fama": {"titulo": tr("Salón de la Fama de una ciudad"), "resumen": lambda d: d.get("nombre", "?"), "campos": [
        c("id", tr("Identificador"), req=True, ayuda=tr("El mismo que la localidad.")),
        c("mapa", tr("Localidad"), req=True),
        c("lugar", tr("Sitio de la plaza donde está"), req=True, ayuda=tr("Un sitio que ya existe: el Salón es una acción más de su menú.")),
        c("nombre", tr("Nombre"), req=True),
        c("intro", tr("Lo que se dice al acercarse"), "largo")]},
    "ajuste_clasificaciones": {"titulo": tr("Las clasificaciones: números y frases"), "resumen": lambda d: tr("{n} filas por tabla").format(n=d.get("filas", 25)), "campos": [
        c("id", tr("Identificador"), req=True, defecto="general", ayuda=tr("Déjalo en general: solo se usa el primero.")),
        c("filas", tr("Filas que se enseñan de cada tabla"), "entero", minimo=3, maximo=100, defecto=25),
        c("alrededor", tr("Puestos encima y debajo del tuyo en «A mi alrededor»"), "entero", minimo=1, maximo=10, defecto=3),
        c("podio", tr("Puestos que dice el Salón de la Fama"), "entero", minimo=1, maximo=10, defecto=3),
        c("reglas_aparte", tr("Opciones de juego que apartan una partida"), "textos",
          tr("Una por línea. Una partida guardada con alguna de estas opciones encendida sale aparte, sin puntuar.")),
        c("frases_salon", tr("Frases al acercarse a un Salón"), "textos", tr("Una por línea; se dice una al azar.")),
        c("frases_semana", tr("Frases del récord de la semana"), "textos", tr("Una por línea. Huecos: {tabla}, {nombre} y {valor}."))]},
}
SECCIONES = [("tablas_clasificacion", tr("Las clasificaciones: las tablas"), "tabla_clasificacion"),
             ("salones_fama", tr("Las clasificaciones: los Salones de la Fama"), "salon_fama"),
             ("ajuste_clasificaciones", tr("Las clasificaciones: números y frases"), "ajuste_clasificaciones")]


def aplicar(esquemas, secciones):
    esquemas.update(ESQUEMAS)
    secciones.extend(SECCIONES)
