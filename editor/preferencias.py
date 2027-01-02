"""Lo que el editor de mods recuerda de una vez para otra: cómo se ven las secciones y qué grupos del árbol están abiertos.
Está en la carpeta de configuración del juego, en su propio archivo; si falta o no se puede leer, valen las de serie."""
from juego import cifrado, registro, rutas

DE_SERIE = {"vista_secciones": "lista", "grupos_abiertos": [], "seccion": ""}
VISTAS = ("lista", "arbol")


def _ruta():
    return rutas.archivo_config("editor")


def leer():
    v = dict(DE_SERIE, grupos_abiertos=[])
    try:
        datos = cifrado.leer_json(_ruta())
    except FileNotFoundError:
        return v
    except Exception:                                      # frontera: un archivo dañado no puede impedir que se abra el editor
        registro.excepcion("editor", "No se pudieron leer las preferencias del editor: valen las de serie")
        return v
    if isinstance(datos, dict):
        v.update({k: datos[k] for k in v if isinstance(datos.get(k), type(v[k]))})
    if v["vista_secciones"] not in VISTAS:
        v["vista_secciones"] = DE_SERIE["vista_secciones"]
    v["grupos_abiertos"] = [str(x) for x in v["grupos_abiertos"]]
    return v


def guardar(v):
    try:
        cifrado.escribir_json(_ruta(), {k: v[k] for k in DE_SERIE}, sangria=2)
        return True
    except OSError:
        registro.excepcion("editor", "No se pudieron guardar las preferencias del editor")
        return False
