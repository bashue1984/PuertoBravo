"""Colección local de solo lectura. El catálogo no sigue vínculos ni descarga archivos."""
import codecs
from contextlib import contextmanager
from html.parser import HTMLParser
import os
from pathlib import Path
import re
import stat
import textwrap
from urllib.parse import unquote

import soundfile as sf

from . import rutas, rutas_audio, sintesis

_RAICES = (("data", "truestar"), ("truestar",), ("data", "testamento_comunidad", "truestar"))
_EXCLUIDA = "adult feeling easy seminar"
_TEXTO = {".txt", ".html", ".htm"}
_LIMITE = 2048
_BYTES = 640 * 1024
_TRAMO = 12
# Archivos sin conexión, puntos de reanálisis (incluidas uniones) y recuperación a petición.
_NO_LOCAL = 0x1000 | 0x400 | 0x40000 | 0x400000
ERRORES = (OSError, ValueError, RuntimeError, OverflowError)


def _nombre(nombre):
    return (nombre not in ("", ".", "..") and not nombre.endswith((" ", "."))
            and not any(c in nombre for c in "/\\:") and nombre.isprintable()
            and not (os.name == "nt" and (os.path.isreserved(nombre) if hasattr(os.path, "isreserved") else Path(nombre).is_reserved())))


def _tipo(ficha):
    if getattr(ficha, "st_file_attributes", 0) & _NO_LOCAL:
        return ""
    if stat.S_ISDIR(ficha.st_mode):
        return "carpeta"
    if stat.S_ISREG(ficha.st_mode) and ficha.st_nlink == 1:
        return "archivo"
    return ""


def _ruta(raiz, partes, archivo=False):
    if raiz not in _RAICES or len(partes) > 20 or (partes and partes[0].casefold() == _EXCLUIDA):
        raise ValueError
    ruta = Path(rutas.base()).absolute()
    if str(ruta).startswith(("\\\\", "//")) or _tipo(os.lstat(ruta)) != "carpeta":
        raise ValueError
    # Windows puede entregar la base con nombres cortos (8.3). Resolver solo
    # la base, nunca aceptar una unión en la ruta ni en la colección.
    real = Path(rutas_audio.real(ruta))
    if real != ruta:
        if (str(real).startswith(("\\\\", "//")) or not real.samefile(ruta)
                or any(p.is_symlink() or p.is_junction() for p in (ruta, *ruta.parents))):
            raise ValueError
        ruta = real
    camino = raiz + partes
    for i, nombre in enumerate(camino, 1):
        if not _nombre(nombre):
            raise ValueError
        ruta = ruta / nombre
        ficha = os.lstat(rutas_audio.sistema(ruta))
        if _tipo(ficha) != ("archivo" if archivo and i == len(camino) else "carpeta"):
            raise ValueError
    if Path(rutas_audio.real(ruta)) != ruta:
        raise ValueError
    return ruta, ficha


def instalada():
    for raiz in _RAICES:
        try:
            _ruta(raiz, ())
            return raiz
        except ERRORES:
            continue
    return None


def _firma(ficha):
    return ficha.st_dev, ficha.st_ino, ficha.st_size, ficha.st_mtime_ns


def listar(raiz, partes):
    """Un solo nivel. No consulta siquiera los atributos de la carpeta excluida."""
    ruta, _ = _ruta(raiz, partes)
    entradas = []
    omitidos = 0
    recortado = False
    with os.scandir(rutas_audio.sistema(ruta)) as contenido:
        for i, elemento in enumerate(contenido):
            if i >= _LIMITE:
                recortado = True
                break
            nombre = elemento.name
            if not partes and nombre.casefold() == _EXCLUIDA:
                continue
            if len(partes) >= 20 or not _nombre(nombre):
                omitidos += 1
                continue
            try:
                # En Windows DirEntry.stat puede dar cero en st_ino, st_dev y st_nlink.
                ficha = os.lstat(rutas_audio.sistema(ruta / nombre))
                tipo = _tipo(ficha)
            except OSError:
                tipo = ""
            if tipo == "carpeta":
                entradas.append((nombre, tipo, None))
            elif tipo == "archivo" and Path(nombre).suffix.lower() in _TEXTO | {".mp3"}:
                medio = "audio" if nombre.lower().endswith(".mp3") else "texto"
                entradas.append((nombre, medio, _firma(ficha)))
            else:
                omitidos += 1
    entradas.sort(key=lambda e: (e[1] != "carpeta", e[0].casefold()))
    return entradas, omitidos, recortado


@contextmanager
def _abrir(ficha, extensiones):
    raiz, partes, firma = ficha
    if not partes or Path(partes[-1]).suffix.lower() not in extensiones:
        raise ValueError
    ruta, datos = _ruta(raiz, partes, archivo=True)
    if _firma(datos) != firma:
        raise ValueError
    with rutas_audio.abrir(ruta, "rb") as entrada:
        real = os.fstat(entrada.fileno())
        if _tipo(real) != "archivo" or _firma(real) != firma:
            raise ValueError
        yield entrada


class _TextoHTML(HTMLParser):
    """Solo texto visible y un aviso si hay una referencia al material excluido."""
    ocultos = {"head", "script", "style", "noscript", "iframe", "object", "template", "svg", "applet"}

    def __init__(self, carpeta):
        super().__init__()
        self.carpeta = carpeta
        self.oculto = None
        self.partes = []
        self.excluida = False

    def handle_starttag(self, tag, attrs):
        if self.oculto:
            return
        if tag in self.ocultos:
            self.oculto = tag
        for clave, valor in attrs:
            if clave in ("href", "src", "data") and valor:
                referencia = unquote(valor).replace("\\", "/").split("#", 1)[0].split("?", 1)[0]
                if referencia.startswith("//") or ":" in referencia:
                    continue
                partes = [] if referencia.startswith("/") else list(self.carpeta)
                for parte in referencia.split("/"):
                    if parte == "..":
                        if partes:
                            partes.pop()
                    elif parte not in ("", "."):
                        partes.append(parte)
                if partes and partes[0].casefold() == _EXCLUIDA:
                    self.excluida = True

    def handle_endtag(self, tag):
        if tag == self.oculto:
            self.oculto = None

    def handle_data(self, data):
        if not self.oculto:
            self.partes.append(data)


def _decodificar(datos, recortado):
    if datos.startswith((codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE)):
        return codecs.getincrementaldecoder("utf-16")().decode(datos, final=not recortado)
    if b"\0" in datos:
        raise ValueError
    try:
        return codecs.getincrementaldecoder("utf-8-sig")().decode(datos, final=not recortado)
    except UnicodeDecodeError:
        # Las páginas antiguas tienen códigos regionales distintos. No aceptar
        # nombres de códec arbitrarios de los documentos personales.
        declarada = re.search(rb"""(?i)<meta\b[^>]{0,500}?\bcharset\s*=\s*["']?([\w-]+)""", datos[:4096])
        legados = {b"windows-1250": "cp1250", b"x-sjis": "cp932", b"shift_jis": "cp932",
                   b"euc-kr": "euc_kr", b"gb_2312-80": "gbk", b"gb2312": "gbk"}
        pagina = legados.get(declarada[1].lower(), "cp1252") if declarada else "cp1252"
        return codecs.getincrementaldecoder(pagina)().decode(datos, final=not recortado)


def fragmentos(ficha):
    with _abrir(ficha, _TEXTO) as entrada:
        datos = entrada.read(_BYTES + 1)
    recortado = len(datos) > _BYTES
    texto = _decodificar(datos[:_BYTES], recortado)
    excluida = False
    if not ficha[1][-1].lower().endswith(".txt"):
        lector = _TextoHTML(ficha[1][:-1])
        try:
            lector.feed(texto)
            if not recortado:
                lector.close()
        except AssertionError as error:
            raise ValueError from error
        texto = " ".join(lector.partes)
        excluida = lector.excluida
    limpio = "".join(c if c.isprintable() else " " for c in texto)
    return textwrap.wrap(" ".join(limpio.split()), 440, break_on_hyphens=False), recortado, excluida


def tramo(ficha, desde):
    """Solo al pulsar Reproducir. Una lectura corta del original para el mezclador normal."""
    with _abrir(ficha, {".mp3"}) as entrada:
        if ficha[2][2] > 256 * 1024 * 1024:
            raise ValueError
        inicio = entrada.read(3)
        if not (inicio == b"ID3" or (len(inicio) >= 2 and inicio[0] == 255 and inicio[1] & 224 == 224)):
            raise ValueError
        entrada.seek(0)
        info = sf.info(entrada)
        if (info.format != "MP3" or info.subtype != "MPEG_LAYER_III" or info.channels not in (1, 2)
                or not 8000 <= info.samplerate <= 48000 or not 0 < info.frames <= 14400 * info.samplerate):
            raise ValueError
        total = info.frames / info.samplerate
        if not 0 <= desde < total:
            raise ValueError
        entrada.seek(0)
        datos = sintesis.leer_audio(entrada, mono=False, desde=desde, maximo=_TRAMO)
        if len(datos) < 3:
            raise ValueError
        return datos, total, min(total, desde + len(datos) / sintesis.SR)
