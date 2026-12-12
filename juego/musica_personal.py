"""Sustituciones privadas por nombre, independientes de la música de serie."""
import os


def es_personal(relativa):
    """Reserva player dentro de música y radio; no otras carpetas del programa."""
    partes = os.fspath(relativa).replace("\\", "/").strip("/").casefold().split("/")
    return (len(partes) >= 3 and partes[0] == "data" and partes[1] in ("musica", "radio")
            and "player" in partes[2:])


def sustituir(archivo):
    """Conserva el nombre lógico de la pista y cambia solo el archivo que se lee."""
    carpeta, nombre = os.path.split(archivo)
    personal = os.path.join(carpeta, "player", nombre)
    return personal if os.path.isfile(personal) else archivo

