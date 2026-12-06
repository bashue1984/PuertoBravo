"""Copiar un texto al portapapeles: un solo ayudante para todo el juego (issue 118, A7d).

Primero con pygame. Si no puede, con clip.exe de Windows, llamado por su ruta entera dentro de System32 y sin pasar por
la consola: con «shell=True», cmd buscaba antes en la carpeta actual, y un clip.bat que hubiera allí se habría ejecutado."""
import os
import subprocess


def ruta_clip():
    """clip.exe de System32, o None si no está (fuera de Windows)."""
    for raiz in (os.environ.get("SystemRoot"), os.environ.get("windir")):
        ruta = os.path.join(raiz, "System32", "clip.exe") if raiz else ""
        if ruta and os.path.isfile(ruta):
            return ruta
    return None


def _con_pygame(texto):
    try:
        import pygame
        pygame.scrap.put_text(texto)
        return True
    except (ImportError, AttributeError, NotImplementedError):
        return False
    except Exception as e:                       # pygame.error u otro del portapapeles de SDL: se prueba con clip.exe
        from . import registro
        registro.una_vez("portapapeles", "pygame no ha podido copiar al portapapeles", error=type(e).__name__)
        return False


def copiar(texto):
    """Copia un texto al portapapeles. Devuelve si se ha podido."""
    if _con_pygame(texto):
        return True
    clip = ruta_clip()
    if not clip:
        return False
    try:
        subprocess.run([clip], input=str(texto).encode("utf-16-le"), shell=False, timeout=5, check=True,
                       creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        return True
    except (OSError, subprocess.SubprocessError) as e:
        from . import registro
        registro.aviso("portapapeles", "clip.exe no ha podido copiar al portapapeles", error=type(e).__name__)
        return False
