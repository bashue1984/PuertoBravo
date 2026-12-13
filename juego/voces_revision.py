"""Reconoce bytes de doblajes sustituidos sin invalidar grabaciones personales."""
from functools import lru_cache
import hashlib
import os

from . import cifrado, rutas
from .rutas_audio import sistema as _ruta_fs


@lru_cache(maxsize=8)
def _leer(ruta, cambio, longitud):
    datos = cifrado.leer_json(_ruta_fs(ruta))
    return datos if isinstance(datos, dict) and datos.get("version") == 1 else {}


def catalogo():
    base = os.path.join(rutas.DATOS, "metadatos_voces", "revisadas")
    ruta = base + ".json"
    if not os.path.isfile(_ruta_fs(ruta)):
        ruta = base + rutas.EXT_DATOS
    try:
        ficha = os.stat(_ruta_fs(ruta))
        return _leer(ruta, ficha.st_mtime_ns, ficha.st_size)
    except (OSError, ValueError, TypeError):
        return {}


def revisada(mision, paso, frase):
    nombre = f"{mision}_{paso + 1}_{frase + 1}"
    return nombre in catalogo().get("lineas", ())


def obsoleta(ruta):
    """Solo rechaza el contenido publicado que consta en la lista, nunca un reemplazo."""
    if not ruta:
        return False
    raiz = os.path.abspath(os.path.join(rutas.DATA, "voces"))
    try:
        relativo = os.path.relpath(os.path.abspath(os.fspath(ruta)), raiz).replace("\\", "/")
        ficha = catalogo().get("archivos", {}).get(relativo)
        if not isinstance(ficha, dict):
            return False
        longitud = os.path.getsize(_ruta_fs(ruta))
        if longitud != ficha.get("bytes"):
            return False
        huella = hashlib.sha1(b"blob " + str(longitud).encode("ascii") + b"\0", usedforsecurity=False)
        with open(_ruta_fs(ruta), "rb") as archivo:
            for bloque in iter(lambda: archivo.read(1024 * 1024), b""):
                huella.update(bloque)
        return huella.hexdigest() == ficha.get("sha1_git")
    except (OSError, TypeError, ValueError):
        return False
