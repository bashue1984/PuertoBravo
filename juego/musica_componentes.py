"""Music belongs to this edition; each installed folder has its own update policy."""
import os

from . import rutas
from .i18n import tr

TIPOS = ("musica", "radio")
MODOS = ("conservar", "actualizar", "reemplazar")
CLAVES = {tipo: "comp_" + tipo + "_politica" for tipo in TIPOS}


def leer(cfg=None, raiz=None):
    """Read real settings without Config migration or writes; malformed means preserve."""
    if cfg is None:
        from . import cifrado
        carpeta = os.path.join(raiz or rutas.base(), "data", "config")
        exts = (rutas.EXT_CONFIG, ".json") if cifrado.COMPILADO else (".json", rutas.EXT_CONFIG)
        cfg = {}
        for ext in exts:
            path = os.path.join(carpeta, "config" + ext)
            if os.path.exists(path):
                try:
                    cfg = cifrado.leer_json(path)
                except (OSError, ValueError):
                    cfg = {}
                break
    result = {}
    for tipo, key in CLAVES.items():
        try:
            value = cfg[key]
        except (KeyError, TypeError):
            value = "conservar"
        result[tipo] = value if value in MODOS else "conservar"
    return result


def validar_origen(tipo, origen):
    if tipo in TIPOS and origen != "comunidad":
        from .actualizador import ErrorFirma
        raise ErrorFirma(tr("La música y la radio solo se actualizan desde el canal de PuertoBravo cheats."))


def politica(c, elegidas=None, raiz=None):
    """A prepared choice cannot override settings changed before installation."""
    if c.tipo not in TIPOS:
        return None
    actual = leer(raiz=raiz)[c.tipo]
    if elegidas is not None and (not isinstance(elegidas, dict) or elegidas.get(c.tipo) != actual):
        return "conservar"
    return actual


def permitidos(cuales, elegidas=None, raiz=None):
    return [c for c in cuales if politica(c, elegidas, raiz) != "conservar"]


def aviso(c):
    return tr("{nombre}: se conserva la carpeta local; el componente no se ha instalado.").format(nombre=c.nombre)


def opciones(app):
    from .menus import Opcion
    nombres = {"musica": tr("Música de ambiente"), "radio": tr("Radio")}
    modos = {"conservar": tr("conservar todo"), "actualizar": tr("actualizar conservando cambios locales"),
             "reemplazar": tr("reemplazar archivos gestionados, con copia anterior")}
    ayuda = tr("Solo se acepta música de nuestro canal. Conservar no descarga ni instala música. Actualizar mantiene tus archivos editados y añadidos. Reemplazar sustituye los archivos gestionados del paquete y guarda sus copias anteriores en data/actualizacion/musica_respaldo; conserva los archivos privados y radio/mi_musica. Se aplica también a los componentes automáticos y al reiniciar. La música nueva se nota al volver a abrir el juego.")
    ayuda += " " + tr("Las carpetas player de música y radio siempre se conservan, incluso al reemplazar: un archivo con el mismo nombre y extensión sustituye solo su pista original al reproducirla.")
    filas = []
    for tipo in TIPOS:
        def ajustar(d, tipo=tipo):
            modo = leer(app.cfg)[tipo]
            app.cfg[CLAVES[tipo]] = MODOS[(MODOS.index(modo) + d) % len(MODOS)]
            app.cfg.guardar()
        filas.append(Opcion(lambda tipo=tipo: tr("Actualizaciones de {carpeta}: {modo}").format(
            carpeta=nombres[tipo], modo=modos[leer(app.cfg)[tipo]]), ajuste=ajustar, ayuda=ayuda))
    return filas
