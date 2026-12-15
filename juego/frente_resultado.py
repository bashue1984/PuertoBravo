"""Lee solo la última repetición local nueva de la sesión autorizada.

Formato público de Frente Sonoro 1.4.10, juego/comunidad/repeticion.py.
Nunca abre perfiles ni partidas guardadas. No escribe en Frente Sonoro.
"""
from datetime import datetime
import json
import os
import re
import stat
import time
import zlib

_NOMBRE = re.compile(r"[0-9]{8}_[0-9]{6}_local_[\w-]{0,40}\.fsrep")
_MAX_ARCHIVO = 32 * 1024 * 1024
_MAX_DATOS = 384 * 1024 * 1024
_MAX_LINEA = 2 * 1024 * 1024
_ERRORES = (OSError, ValueError, EOFError, RuntimeError, OverflowError, zlib.error)


def _nombres(carpeta):
    if carpeta.resolve() != carpeta:
        raise ValueError
    if not carpeta.exists():
        return set()
    nombres = set()
    with os.scandir(carpeta) as archivos:
        for i, entrada in enumerate(archivos):
            if i >= 512:
                raise ValueError
            if _NOMBRE.fullmatch(entrada.name):
                nombres.add(entrada.name)
    return nombres


def inicio(exe):
    """Anota nombres, sin abrir ningún archivo, justo antes de lanzar el programa."""
    if os.environ.get("FRENTE_DATA"):
        return None
    carpeta = exe.parent / "data" / "repeticiones"
    try:
        return carpeta, _nombres(carpeta), datetime.now().replace(microsecond=0)
    except _ERRORES:
        return None


def _bloques(archivo):
    # Una sola trama gzip completa con su CRC. Se limitan también las cabeceras,
    # la expansión por paso y las lecturas sin salida, no solo el tamaño en disco.
    lector = zlib.decompressobj(16 + zlib.MAX_WBITS)
    total = 0
    while not lector.eof:
        trozo = lector.unconsumed_tail or archivo.read(65536)
        if not trozo or archivo.tell() > _MAX_ARCHIVO:
            raise ValueError
        datos = lector.decompress(trozo, 262144)
        total += len(datos)
        if total > _MAX_DATOS:
            raise ValueError
        yield datos
    if lector.unused_data or archivo.read(1):
        raise ValueError


def _filas(archivo):
    resto = b""
    pausa = time.monotonic() + .006
    for datos in _bloques(archivo):
        *lineas, resto = (resto + datos).split(b"\n")
        if len(resto) > _MAX_LINEA:
            raise ValueError
        for linea in lineas:
            if len(linea) > _MAX_LINEA:
                raise ValueError
            fila = json.loads(linea.decode("utf-8"))
            if not isinstance(fila, dict):
                raise ValueError
            yield fila
        if time.monotonic() >= pausa:
            yield None
            pausa = time.monotonic() + .006
    if resto:
        raise ValueError


def _equipo(cuadro, jugador):
    soldados = cuadro.get("soldados")
    if not isinstance(soldados, list):
        raise ValueError
    propios = [s for s in soldados if isinstance(s, dict) and type(s.get("id")) is int and s["id"] == jugador]
    if len(propios) != 1 or propios[0].get("bot") is not False or propios[0].get("equipo") not in ("A", "B"):
        raise ValueError
    return propios[0]["equipo"]


def _ganador(anterior, fila):
    equipo = fila.get("ganador")
    if equipo not in ("A", "B", "") or (anterior is not None and equipo != anterior):
        raise ValueError
    return equipo


def _resultado(archivo, fecha):
    jugador = equipo = ganador = None
    cerrado = False
    for fila in _filas(archivo):
        if fila is None:
            yield
            continue
        tipo = fila.get("k")
        if cerrado:
            return None
        if jugador is None:
            jugador = fila.get("jugador")
            if (tipo != "cab" or type(fila.get("formato")) is not int or fila["formato"] != 1 or fila.get("origen") != "local"
                    or fila.get("fecha") != fecha.isoformat() or type(jugador) is not int):
                return None
        elif tipo == "c" and isinstance(fila.get("c"), dict):
            cuadro = fila["c"]
            equipo = _equipo(cuadro, jugador)
            if cuadro.get("terminada") is True:
                ganador = _ganador(ganador, cuadro)
        elif tipo == "e" and isinstance(fila.get("l"), list):
            for evento in fila["l"]:
                if not isinstance(evento, dict):
                    return None
                if evento.get("tipo") == "fin":
                    ganador = _ganador(ganador, evento)
        elif tipo == "fin":
            # Abandonar también cierra el fichero. Hace falta un fin de partida real.
            cerrado = True
        else:
            return None
    if cerrado and equipo and ganador is not None:
        return "empate" if not ganador else "victoria" if ganador == equipo else "derrota"
    return None


def leer(sesion):
    """Generador que cede tiempo al menú. Sin coincidencia inequívoca no hay premio."""
    if sesion is None:
        return None
    carpeta, vistos, desde = sesion
    try:
        nuevos = _nombres(carpeta) - vistos
        if not nuevos:
            return None
        nombre = max(nuevos)
        if sum(otro[:15] == nombre[:15] for otro in nuevos) != 1:
            return None
        fecha = datetime.strptime(nombre[:15], "%Y%m%d_%H%M%S")
        if fecha < desde or fecha > datetime.now():
            return None
        ruta = carpeta / nombre
        ficha = ruta.lstat()
        if (not stat.S_ISREG(ficha.st_mode) or ficha.st_nlink != 1 or ruta.resolve(strict=True) != ruta
                or not 0 < ficha.st_size <= _MAX_ARCHIVO):
            return None
        with ruta.open("rb") as archivo:
            if not os.path.samestat(ficha, os.fstat(archivo.fileno())):
                return None
            resultado = yield from _resultado(archivo, fecha)
            final = os.fstat(archivo.fileno())
            if final.st_size == ficha.st_size and final.st_mtime_ns == ficha.st_mtime_ns:
                return resultado
    except _ERRORES:
        return None
    return None
