"""Estimaciones conservadoras por unidad de asignación del volumen de destino."""
import ctypes
from ctypes import wintypes
import errno
import os
import shutil
import stat
import zipfile

from .i18n import tr


def _existente(ruta):
    actual = os.path.realpath(os.path.abspath(os.fspath(ruta)))
    while not os.path.exists(actual):
        padre = os.path.dirname(actual)
        if padre == actual:
            raise FileNotFoundError(errno.ENOENT, tr("No se encuentra el volumen de destino."), actual)
        actual = padre
    return actual if os.path.isdir(actual) else os.path.dirname(actual)


def _unidad_windows(ruta):
    api = ctypes.WinDLL("kernel32", use_last_error=True)
    volumen = ctypes.create_unicode_buffer(32768)
    obtener_volumen = api.GetVolumePathNameW
    obtener_volumen.argtypes = [wintypes.LPCWSTR, wintypes.LPWSTR, wintypes.DWORD]
    obtener_volumen.restype = wintypes.BOOL
    if not obtener_volumen(ruta, volumen, len(volumen)):
        raise ctypes.WinError(ctypes.get_last_error())
    sectores, bytes_sector = wintypes.DWORD(), wintypes.DWORD()
    libres, total = wintypes.DWORD(), wintypes.DWORD()
    espacio = api.GetDiskFreeSpaceW
    espacio.argtypes = [wintypes.LPCWSTR] + [ctypes.POINTER(wintypes.DWORD)] * 4
    espacio.restype = wintypes.BOOL
    if not espacio(volumen.value, ctypes.byref(sectores), ctypes.byref(bytes_sector),
                   ctypes.byref(libres), ctypes.byref(total)):
        raise ctypes.WinError(ctypes.get_last_error())
    return sectores.value * bytes_sector.value


def unidad(ruta):
    """Consulta el volumen real, también para una carpeta que aún no existe."""
    destino = _existente(ruta)
    if os.name == "nt":
        valor = _unidad_windows(destino)
    else:
        datos = os.statvfs(destino)
        valor = datos.f_frsize or datos.f_bsize
    if not isinstance(valor, int) or valor <= 0:
        raise OSError(errno.EIO, tr("No se puede conocer la unidad de asignación del disco de destino."), destino)
    return valor


def asignado(longitud, unidad):
    if (isinstance(longitud, bool) or not isinstance(longitud, int) or longitud < 0
            or isinstance(unidad, bool) or not isinstance(unidad, int) or unidad <= 0):
        raise ValueError("longitud >= 0 y unidad > 0 deben ser enteros")
    return ((longitud + unidad - 1) // unidad) * unidad


def _fallo(error):
    raise error


def tamano(ruta, unidad, excluir=()):
    """Redondea cada archivo y reserva una unidad por cada directorio incluido."""
    asignado(0, unidad)
    try:
        if not stat.S_ISDIR(os.stat(ruta).st_mode):
            return 0
    except FileNotFoundError:
        return 0
    total = 0
    for base, dirs, nombres in os.walk(ruta, onerror=_fallo):
        dirs[:] = [d for d in dirs if d not in excluir]
        total += unidad
        for nombre in nombres:
            total += asignado(os.path.getsize(os.path.join(base, nombre)), unidad)
    return total


def archivos(carpeta, nombres, unidad):
    """Archivos sueltos opcionales; los errores de lectura no ocultan su tamaño."""
    asignado(0, unidad)
    if nombres is None:
        try:
            nombres = os.listdir(carpeta)
        except FileNotFoundError:
            return 0
    total = 0
    for nombre in nombres:
        ruta = os.path.join(carpeta, nombre)
        try:
            ficha = os.stat(ruta)
        except FileNotFoundError:
            continue
        if stat.S_ISREG(ficha.st_mode):
            total += asignado(ficha.st_size, unidad)
    return total


def inventario_zip(miembros, unidad):
    """Cuenta archivos y directorios implícitos sin extraer ni abrir sus datos."""
    asignado(0, unidad)
    directorios = {""}
    total, archivos = 0, 0
    for miembro in miembros:
        partes = [p for p in miembro.filename.replace("\\", "/").split("/") if p]
        ultimo = len(partes) if miembro.is_dir() else len(partes) - 1
        for n in range(1, ultimo + 1):
            directorios.add("/".join(partes[:n]))
        if not miembro.is_dir():
            total += asignado(miembro.file_size, unidad)
            archivos += 1
    return {"archivos": archivos, "directorios": len(directorios),
            "requerido": total + len(directorios) * unidad}


def comprobar_extraccion(ruta_zip, carpeta, margen=0):
    """Comprueba el pico de extracción en el destino antes de tocar su contenido."""
    if isinstance(margen, bool) or not isinstance(margen, int) or margen < 0:
        raise ValueError("margen debe ser un entero no negativo")
    bloque = unidad(carpeta)
    with zipfile.ZipFile(ruta_zip) as paquete:
        estimacion = inventario_zip(paquete.infolist(), bloque)
    libre = shutil.disk_usage(_existente(carpeta)).free
    requerido = estimacion["requerido"] + margen
    resultado = dict(estimacion, unidad=bloque, requerido=requerido, libre=libre)
    if libre < requerido:
        error = OSError(errno.ENOSPC, tr("La extracción necesita {necesario} bytes libres en el destino; hay {libre}. "
                                        "El cálculo incluye la unidad de asignación del disco.").format(
                                            necesario=requerido, libre=libre), os.fspath(carpeta))
        error.requerido, error.libre, error.unidad = requerido, libre, bloque
        raise error
    return resultado
