"""Esquema del editor para lo que se juega en línea de lo que hay sin conexión (issues 154 y 155;
data/datos/contenido_en_linea.json; juego/contenido.py): cada sistema con su clase, su oleada, su capacidad y su contrato
con el servidor, y lo que nunca se juega en línea con su motivo. Añade además a los datos del mod el campo «capacidades»:
lo que necesita un mod para jugarse en un servidor."""
from juego.i18n import tr
from juego.contenido import CAPACIDADES, nombre_cap


def c(k, e, t="texto", ayuda="", **kw):
    d = {"k": k, "e": e, "t": t, "ayuda": ayuda}
    d.update(kw)
    return d


_CLASES = [("A", tr("A: estado propio, sin dinero")), ("B", tr("B: estado propio con dinero, que se liquida")), ("C", tr("C: algo del mundo de todos")),
           ("D", tr("D: una escena privada")), ("E", tr("E: combate o movimiento")), ("F", tr("F: nunca en línea, con su motivo"))]
_CONTRATOS = [("estado", tr("estado guardado en el personaje")), ("gasto", tr("gasto, que el servidor ve")), ("liquidacion", tr("liquidación del dinero")),
              ("instancia", tr("escena privada")), ("anfitrion", tr("lo aloja el servidor")), ("agregado", tr("agregado de todos")),
              ("golpe", tr("golpe ya arbitrado")), ("ninguno", tr("ninguno"))]
_CAPS = [(x, nombre_cap(x)) for x in CAPACIDADES]
_ESTADOS = [("online", tr("se juega en línea, entero")), ("private", tr("en línea, en una escena privada")), ("partial", tr("en línea, en parte")),
            ("offline_by_design", tr("solo sin conexión, a propósito")), ("not_applicable", tr("no aplica en línea"))]
_PERFILES = [("basico", tr("básico")), ("rol_completo", tr("rol completo")), ("pve_realista", tr("realismo sin combate entre jugadores")),
             ("amigos", tr("entre amigos")), ("ninguno", tr("ninguno: no se juega en línea"))]


def _contrato(ayuda_estado):
    """Lo que se le dice al jugador de cada sistema (issue 171): su estado, cuándo cambió, dónde se entra y la prueba que lo cubre."""
    return [c("estado", tr("Estado en línea"), "opcion", ayuda_estado, ops=_ESTADOS, req=True, defecto="online"),
            c("version_cambio", tr("Versión en que cambió"), ayuda=tr("Vacío si no ha cambiado desde que llegó.")),
            c("entrada", tr("Dónde se entra"), ayuda=tr("Cómo lo encuentra el jugador: en el móvil, en un sitio, en un menú. Se dice en la lista del móvil.")),
            c("prueba", tr("Prueba que lo cubre"), ayuda=tr("El archivo de pruebas/ que lo comprueba. Hace falta en todo lo que se juega en línea."))]

ESQUEMAS = {
    "sistema_en_linea": {"titulo": tr("Sistema y si se juega en línea"), "resumen": lambda d: f"{d.get('nombre', '?')} ({d.get('clase', '?')}, {d.get('capacidad', '?')})", "campos": [
        c("id", tr("Identificador"), req=True),
        c("n", tr("Número en la lista"), "entero", minimo=0, maximo=1000, defecto=0),
        c("nombre", tr("Nombre"), req=True),
        c("version", tr("Versión en que llegó"), defecto="1.8.6"),
        c("clase", tr("Clase"), "opcion", tr("Cómo se lleva a un servidor."), ops=_CLASES, req=True, defecto="A"),
        c("oleada", tr("Oleada"), "entero", tr("De 1 a 5; 0 para los de clase F."), minimo=0, maximo=5, defecto=1),
        c("capacidad", tr("Capacidad"), "opcion", tr("La opción del servidor que lo enciende."), ops=_CAPS, req=True, defecto="vida"),
        c("contrato", tr("Contrato con el servidor"), "opcion", ops=_CONTRATOS, defecto="estado"),
        c("sistemas", tr("Puertas del juego"), "textos", tr("Las mecánicas que abre, una por línea: las de juego/contenido.py, SISTEMAS.")),
        c("ya", tr("Ya se jugaba en línea"), "si_no", tr("Con sí, no tenía puerta: se juega en cualquier servidor."), defecto=False),
        c("modulo", tr("Módulo del servidor"), "texto", tr("Si un servidor puede encenderlo aparte (alcaldia), su módulo; vacío si no hay.")),
        c("motivo", tr("Motivo"), "largo", tr("Por qué no se juega en línea, o qué le falta si se juega en parte. Se dice en el móvil y donde se entra.")),
        *_contrato(tr("Lo que ve el jugador: entero, en escena privada, en parte (con su motivo), solo sin conexión o que no aplica.")),
        c("perfil_min", tr("Perfil mínimo"), "opcion", tr("El perfil de servidor más sencillo en que se juega. Lo comprueban las pruebas con los perfiles del servidor."),
          ops=_PERFILES, defecto="rol_completo")]},
    "nunca_en_linea": {"titulo": tr("Lo que nunca se juega en línea"), "resumen": lambda d: d.get("nombre", "?"), "campos": [
        c("id", tr("Identificador"), req=True), c("nombre", tr("Nombre"), req=True),
        c("modulo", tr("Módulo del servidor"), "texto", tr("Si un servidor puede encenderlo aparte (alcaldia): entonces se dice si lo tiene.")),
        c("motivo", tr("Motivo"), "largo", tr("Por qué. Se dice en el móvil, en En línea, y donde se entra."), req=True),
        c("version", tr("Versión en que llegó"), defecto="1.8.6"),
        *_contrato(tr("Solo sin conexión, a propósito, o que no aplica en línea porque va con otra cosa que no se juega."))]},
}
SECCIONES = [("contenido_en_linea", tr("Lo que se juega en línea: los sistemas"), "sistema_en_linea"),
             ("nunca_en_linea", tr("Lo que nunca se juega en línea"), "nunca_en_linea")]

_CAMPO_INFO = c("capacidades", tr("Capacidades que necesita en línea"), "textos",
                tr("Con «solo se juega sin conexión», lo del mod no va a los servidores; si pones aquí sus capacidades, una por línea (vida, negocios, "
                   "delitos, historias, epocas...), se juega en un servidor que las tenga encendidas. Vacío: nunca en línea."))


def aplicar(esquemas, secciones):
    esquemas.update(ESQUEMAS)
    secciones.extend(SECCIONES)
    info = esquemas.get("info")
    if info is not None and not any(x["k"] == "capacidades" for x in info["campos"]):
        pos = next((k + 1 for k, x in enumerate(info["campos"]) if x["k"] == "sin_conexion"), len(info["campos"]))
        info["campos"].insert(pos, dict(_CAMPO_INFO))
