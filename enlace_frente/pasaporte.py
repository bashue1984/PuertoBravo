"""Pequeño intercambio local de personajes. No lee partidas ni acepta rutas del perfil."""
from __future__ import annotations

import json
import math
import os
from pathlib import Path
import re
import tempfile
import unicodedata
import uuid

MAX_BYTES = 256 * 1024
LIMITE = 1_000_000_000
NOMBRE = "enlace_personaje.json"
CAMPOS = {"version", "id", "revision", "origen", "nombre", "apellido", "genero", "dinero",
          "salud", "objetos", "armas", "habilidades", "fs"}


def ruta_frente(base):
    return Path(base) / "data" / NOMBRE


def nuevo(nombre, apellido="", genero="h"):
    return validar(dict(version=1, id=uuid.uuid4().hex, revision=0, origen="fs", nombre=nombre,
                        apellido=apellido, genero=genero, dinero=0, salud=100, objetos={},
                        armas={}, habilidades={}, fs={}))


def _entero(n, tope=LIMITE, desde=0):
    if type(n) is not int or not desde <= n <= tope:
        raise ValueError("entero")
    return n


def _nombre(n, vacio=False):
    if not isinstance(n, str) or len(n) > 80 or (not vacio and not n.strip()):
        raise ValueError("nombre")
    if any(unicodedata.category(c)[0] == "C" or c in '<>:/\\|?*"{}[]' for c in n):
        raise ValueError("texto")
    return n.strip()


def _tabla(tabla, maximo, convertir):
    if not isinstance(tabla, dict) or len(tabla) > maximo:
        raise ValueError("tabla")
    limpio = {}
    for clave, v in tabla.items():
        if not isinstance(clave, str) or not re.fullmatch(r"[\w][\w.-]{0,63}", clave):
            raise ValueError("clave")
        limpio[clave] = convertir(v)
    return limpio


def _equipo(x):
    if not isinstance(x, dict) or set(x) != {"cargador", "reserva"}:
        raise ValueError("equipo")
    return {k: _entero(n) for k, n in x.items()}


def _cantidad(x):
    if type(x) not in (float, int) or not 0 <= x <= LIMITE or not math.isfinite(x):
        raise ValueError("valor")
    return x


def validar(d):
    if (not isinstance(d, dict) or set(d) != CAMPOS or type(d.get("version")) is not int
            or d["version"] != 1 or d["origen"] not in ("pb", "fs") or d["genero"] not in ("h", "m")
            or not isinstance(d["id"], str) or not re.fullmatch("[0-9a-f]{32}", d["id"])):
        raise ValueError("formato")
    return dict(version=1, id=d["id"], revision=_entero(d["revision"]), origen=d["origen"],
                nombre=_nombre(d["nombre"]), apellido=_nombre(d["apellido"], True), genero=d["genero"],
                dinero=_entero(d["dinero"], 9_000_000_000_000_000), salud=_entero(d["salud"], 100, 1),
                objetos=_tabla(d["objetos"], 512, _entero), armas=_tabla(d["armas"], 256, _equipo),
                habilidades=_tabla(d["habilidades"], 256, _cantidad), fs=_tabla(d["fs"], 128, _cantidad))


def _unicos(pares):
    d = dict(pares)
    if len(d) != len(pares):
        raise ValueError("duplicado")
    return d


def _ruta(ruta):
    r = Path(ruta).absolute()
    if r.name != NOMBRE or r.parent.name != "data":
        raise ValueError("ruta")
    for parte in (r.parent.parent, r.parent, r):
        if parte.is_symlink() or getattr(parte, "is_junction", lambda: False)():
            raise ValueError("enlace")
    if r.exists() and (not r.is_file() or r.stat().st_nlink != 1):
        raise ValueError("archivo")
    return r


def leer(ruta):
    r = _ruta(ruta)
    try:
        with r.open("rb") as archivo:
            datos = archivo.read(MAX_BYTES + 1)
    except FileNotFoundError:
        return None
    if len(datos) > MAX_BYTES:
        raise ValueError("tamano")
    try:
        return validar(json.loads(datos.decode("utf-8"), object_pairs_hook=_unicos))
    except RecursionError as exc:
        raise ValueError("estructura") from exc


def guardar(ruta, perfil, origen, revision, *, reemplazar=False):
    """El segundo juego no puede sobrescribir un intercambio que no haya leído."""
    r = _ruta(ruta)
    _entero(revision)
    d = validar(dict(perfil, revision=revision + 1, origen=origen))
    datos = json.dumps(d, ensure_ascii=False, allow_nan=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    if len(datos) > MAX_BYTES:
        raise ValueError("tamano")
    r.parent.mkdir(exist_ok=True)
    _ruta(r)
    # El sistema libera el bloqueo al cerrar el proceso incluso si este se interrumpe.
    candado = r.with_suffix(".lock")
    if candado.is_symlink() or (candado.exists() and (not candado.is_file() or candado.stat().st_nlink != 1)):
        raise ValueError("candado")
    with candado.open("a+b") as f:
        f.seek(0)
        if os.name == "nt":
            import msvcrt
            msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(f.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        anterior = leer(r)
        if (anterior or {}).get("revision", 0) != revision:
            raise ValueError("revision")
        if anterior and anterior["id"] != d["id"] and not reemplazar:
            raise ValueError("identidad")
        if anterior and anterior["id"] == d["id"] and perfil.get("revision") != revision:
            raise ValueError("perfil antiguo")
        fd, temp = tempfile.mkstemp(dir=r.parent, prefix=".enlace-", suffix=".tmp")
        try:
            with os.fdopen(fd, "wb") as archivo:
                archivo.write(datos)
                archivo.flush()
                os.fsync(archivo.fileno())
            if leer(r) != anterior:
                raise ValueError("actualizado")
            os.replace(temp, r)
        finally:
            Path(temp).unlink(missing_ok=True)
    return d
