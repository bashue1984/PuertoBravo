"""Solo nombres e identificadores de catálogos aportados por el jugador. Sin ejecutar el otro juego."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import unicodedata


LIMITE = 2 * 1024 * 1024
CATEGORIAS = ("tierra", "agua", "aire", "fijo")


def carpetas(base):
    yield base / "data" / "catalogos_locales" / "FrenteSonoro"
    for nombre in ("FrenteSonoro", "FrenteSonoroEnlace"):
        for raiz in (base, base.parent):
            for sub in (raiz / nombre, raiz / nombre / "FrenteSonoro"):
                yield sub / "data" / "datos"


def _unicos(pares):
    d = dict(pares)
    if len(d) != len(pares):
        raise ValueError("duplicado")
    return d


def filas(ruta, vehiculos=False):
    """Se ignoran las reglas, los recursos, las rutas y cualquier texto que no sea el nombre."""
    try:
        if (not ruta.is_file() or ruta.resolve(strict=True) != ruta or ruta.stat().st_nlink != 1
                or ruta.stat().st_size > LIMITE):
            return []
        with ruta.open("rb") as f:
            contenido = f.read(LIMITE + 1)
        if len(contenido) > LIMITE:
            return []
        datos = json.loads(contenido.decode("utf-8-sig"), object_pairs_hook=_unicos)
        if not isinstance(datos, dict) or len(datos) > 1024:
            return []
    except (OSError, ValueError, RecursionError, RuntimeError):
        return []
    lista = []
    for clave, valor in datos.items():
        if not re.fullmatch(r"[a-zA-Z0-9_][a-zA-Z0-9_.-]{0,63}", clave) or not isinstance(valor, dict):
            continue
        nombre = valor.get("nombre")
        tipo = valor.get("categoria") if vehiculos else "personal"
        if (vehiculos and tipo not in CATEGORIAS) or not isinstance(nombre, str):
            continue
        if len(nombre) > 96 or any(unicodedata.category(c)[0] == "C" or c in "<>{}[]" for c in nombre):
            continue
        nombre = " ".join(nombre.split())
        if not nombre:
            continue
        # No guardar en la partida nombres de otros catálogos ni rutas del jugador.
        token = hashlib.sha256((tipo + "/" + clave).encode("ascii")).hexdigest()[:24]
        lista.append((token, nombre, tipo))
    repeticiones = Counter(nombre.casefold() for _, nombre, _ in lista)
    lista.sort(key=lambda x: (x[1].casefold(), x[0]))
    vistos = Counter()
    resultado = []
    for token, nombre, tipo in lista:
        clave = nombre.casefold()
        vistos[clave] += 1
        if repeticiones[clave] > 1:
            nombre += f" ({vistos[clave]})"
        resultado.append((token, nombre, tipo))
    return resultado


def consultar(base=None):
    try:
        if base is None:
            from . import rutas
            base = rutas.base()
        base = Path(base).resolve(strict=True)
        for d in carpetas(base):
            if (d / "vehiculos.json").is_file() or (d / "armas.json").is_file():
                return filas(d / "armas.json"), filas(d / "vehiculos.json", True)
    except (OSError, RuntimeError):
        pass
    return [], []


def instalar(d, registrar=None, base=None):
    personal, flota = consultar(base)
    if not personal and not flota:
        return
    d["coleccion_frente"] = {k: (nombre, tipo) for k, nombre, tipo in personal + flota
                            if tipo in ("personal", "fijo")}
    if registrar is not None:
        registrar(d, [f for f in flota if f[2] != "fijo"])
