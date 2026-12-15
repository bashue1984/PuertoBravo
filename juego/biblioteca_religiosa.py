"""Biblioteca opcional. Solo los archivos de esta edición, nunca una carpeta personal."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import tempfile
import zipfile

from . import actualizador as A, edicion_comunidad as E, rutas
from .i18n import tr

ARCHIVO = "PuertoBravo-The-Testament-of-Truth-2.zip"
TAMANO = 1723945767
SHA256 = "7e4acc0be824c796700cdec8a5f31caa8ae9bf840115b3ec6f40eaec89e81110"
SELLO = "4365eb795bef80e3d6a0217e5728c76e6ff93e7635fa82da4f29df3ea8d07a6b"
TOTAL = 1780593509
CANTIDAD = 1674
CARPETA = "testamento_comunidad"
RECIBO = "coleccion.json"
PREFIJO = "data/" + CARPETA + "/"
BLOQUE = 1024 * 1024


class Conservada(Exception):
    """Una instalación diferente debe quedar intacta."""


def _reservado(nombre):
    if hasattr(os.path, "isreserved"):
        return os.path.isreserved(nombre)
    return Path(nombre).is_reserved()


def _regular(p, directorio=False):
    st = p.lstat()
    if getattr(st, "st_file_attributes", 0) & 0x400:
        return False
    return stat.S_ISDIR(st.st_mode) if directorio else stat.S_ISREG(st.st_mode) and st.st_nlink == 1


def _base():
    base = Path(rutas.base()).absolute()
    datos = base / "data"
    if any(p.is_symlink() or p.is_junction() for p in (datos, base, *base.parents)):
        raise Conservada
    if not _regular(base, True) or not _regular(datos, True):
        raise Conservada
    return datos


def _comprobar(condicion):
    if not condicion:
        raise Conservada


def _indice(raw):
    _comprobar(hashlib.sha256(raw).hexdigest() == SELLO)
    doc = json.loads(raw)
    _comprobar(doc["version"] == 1 and len(doc["files"]) == CANTIDAD)
    archivos = {}
    usados = set()
    for nombre, n, sha in doc["files"]:
        partes = nombre.split("/")
        _comprobar(0 < len(partes) <= 20 and partes[0].casefold() != "adult feeling easy seminar"
                    and all(t not in ("", ".", "..") and t.isprintable() and not t.endswith((" ", "."))
                            and not any(c in t for c in '\\:*?"<>|') and not _reservado(t) for t in partes)
                    and nombre.casefold() not in usados and type(n) is int and n >= 0
                    and re.fullmatch("[a-f0-9]{64}", sha))
        usados.add(nombre.casefold())
        archivos["truestar/" + nombre] = (n, sha)
    _comprobar(sum(n for n, _ in archivos.values()) == TOTAL)
    return archivos


def _leer_recibo(raiz):
    recibo = raiz / RECIBO
    _comprobar(_regular(raiz, True) and _regular(recibo) and recibo.stat().st_size <= 1024 * 1024)
    return _indice(recibo.read_bytes())


def estado():
    """Evita leer la colección al navegar por un menú."""
    try:
        raiz = _base() / CARPETA
        if not os.path.lexists(raiz):
            return "ausente"
        _leer_recibo(raiz)
        return "instalada"
    except (Conservada, ValueError, KeyError, OSError, TypeError):
        return "protegida"


def _vigilar(tarea):
    if tarea.cancelada:
        raise A.Cancelado(tr("Cancelado."))


def _progreso(tarea, hecho, total):
    porcentaje = int(100 * hecho / max(1, total))
    if porcentaje != getattr(tarea, "_porcentaje_libro", None):
        tarea._porcentaje_libro = porcentaje
        tarea.estado = tr("Verificando la colección. {n} por ciento.").format(n=porcentaje)


def _copiar(entrada, salida, tamano, sha, tarea, antes=0, total=None):
    h, n = hashlib.sha256(), 0
    while True:
        _vigilar(tarea)
        datos = entrada.read(BLOQUE)
        if not datos:
            break
        n += len(datos)
        _comprobar(n <= tamano)
        h.update(datos)
        if salida is not None:
            salida.write(datos)
        _progreso(tarea, antes + n, total or TAMANO)
    _comprobar(n == tamano and h.hexdigest() == sha)


def _extraer(paquete, temporal, tarea):
    with zipfile.ZipFile(paquete) as z:
        info = z.getinfo(PREFIJO + RECIBO)
        _comprobar(info.file_size <= 1024 * 1024)
        raw = z.read(info)
        archivos = _indice(raw)
        _comprobar(len(z.infolist()) == len(archivos) + 1 and
                    set(z.namelist()) == {PREFIJO + k for k in archivos} | {PREFIJO + RECIBO})
        hechos = 0
        temporal.mkdir()
        for nombre, (n, sha) in archivos.items():
            registro = z.getinfo(PREFIJO + nombre)
            _comprobar(registro.file_size == n and not stat.S_ISLNK(registro.external_attr >> 16))
            salida = temporal / nombre
            salida.parent.mkdir(parents=True, exist_ok=True)
            with z.open(registro) as entrada, salida.open("xb") as destino:
                _copiar(entrada, destino, n, sha, tarea, hechos, TOTAL)
            hechos += n
        (temporal / RECIBO).write_bytes(raw)


def instalar(tarea, abrir=None):
    base = _base()
    destino = base / CARPETA
    _comprobar(not os.path.lexists(destino))
    local = base.parent / ARCHIVO
    en_disco = os.path.lexists(local)
    if shutil.disk_usage(base).free < TOTAL + (0 if en_disco else TAMANO) + 64 * 1024 ** 2:
        raise A.ErrorDisco(tr("Falta espacio para la colección y sus archivos temporales."))
    with tempfile.TemporaryDirectory(prefix=".testamento-", dir=base) as trabajo:
        temporal = Path(trabajo) / CARPETA
        if en_disco:
            _comprobar(_regular(local) and local.stat().st_size == TAMANO)
            with local.open("rb") as entrada:
                _copiar(entrada, None, TAMANO, SHA256, tarea)
                entrada.seek(0)
                _extraer(entrada, temporal, tarea)
        else:
            def progreso(n, total):
                porcentaje = int(100 * n / max(1, total))
                if porcentaje != getattr(tarea, "_porcentaje_red", None):
                    tarea._porcentaje_red = porcentaje
                    tarea.estado = tr("Descargando la colección. {n} por ciento.").format(n=porcentaje)
            info = A.Info("1", ARCHIVO, SHA256, TAMANO, [E.BASE_URL + ARCHIVO], "", "github")
            paquete = A._descargar_paquete(info, carpeta=trabajo, progreso=progreso,
                                           cancelado=lambda: tarea.cancelada, abrir=abrir)
            _extraer(paquete, temporal, tarea)
        _vigilar(tarea)
        _comprobar(base == _base() and not os.path.lexists(destino))
        temporal.rename(destino)
    return "instalada"


def _verificar(raiz, tarea):
    archivos = _leer_recibo(raiz)
    directorios = {p.as_posix() for k in archivos for p in Path(k).parents if p != Path(".")}
    vistos = set()
    hechos = 0

    def fallo(error):
        raise error

    for padre, carpetas, ficheros in os.walk(raiz, onerror=fallo, followlinks=False):
        for carpeta in carpetas:
            p = Path(padre) / carpeta
            _comprobar(p.relative_to(raiz).as_posix() in directorios and _regular(p, True))
        for fichero in ficheros:
            p = Path(padre) / fichero
            clave = p.relative_to(raiz).as_posix()
            if clave == RECIBO:
                continue
            _comprobar(clave in archivos and _regular(p))
            n, sha = archivos[clave]
            with p.open("rb") as entrada:
                _copiar(entrada, None, n, sha, tarea, hechos, TOTAL)
            vistos.add(clave)
            hechos += n
    _comprobar(vistos == archivos.keys())
    return archivos, directorios


def quitar(tarea):
    base = _base()
    raiz = base / CARPETA
    _comprobar(_regular(raiz, True))
    # Separar antes de verificar. Una cancelación o un cambio devuelve el árbol entero a su sitio.
    zona = Path(tempfile.mkdtemp(prefix=".retirar-testamento-", dir=base))
    aislada = zona / CARPETA
    try:
        raiz.rename(aislada)
        aprobada = False
        try:
            archivos, carpetas = _verificar(aislada, tarea)
            _vigilar(tarea)
            aprobada = True
        finally:
            if not aprobada and not os.path.lexists(raiz):
                aislada.rename(raiz)
        # No borrar recursivamente una carpeta de usuario. Solo se eliminan las rutas comprobadas.
        for nombre in archivos:
            (aislada / nombre).unlink()
        for nombre in sorted(carpetas, key=lambda k: k.count("/"), reverse=True):
            (aislada / nombre).rmdir()
        (aislada / RECIBO).unlink()
        aislada.rmdir()
    finally:
        if not os.path.lexists(aislada):
            zona.rmdir()
    return "ausente"
