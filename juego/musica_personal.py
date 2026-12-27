"""Sustituciones privadas de música, radio y efectos por nombre de archivo."""
import os


def es_personal(relativa):
    """Reserva player en música y radio y dentro de cada pack, incluso en sus tomas."""
    partes = [p.rstrip(" .") for p in os.fspath(relativa).replace("\\", "/").casefold().split("/")
              if p not in ("", ".")]
    if len(partes) < 3:
        return False
    if partes[0] == "componentes_extra" and partes[1].startswith("sonidos_") and partes[2] == "pack":
        # Los extras se empaquetan desde el árbol de fuentes.
        return "player" in partes[3:]
    if partes[0] != "data":
        return False
    if partes[1] == "sonidos":
        # El propio pack puede llamarse player; solo es privada la subcarpeta.
        return "player" in partes[3:]
    return partes[1] in ("musica", "radio") and "player" in partes[2:]


def sustituir(archivo):
    """Conserva el nombre lógico de la pista y cambia solo el archivo que se lee."""
    carpeta, nombre = os.path.split(archivo)
    personal = os.path.join(carpeta, "player", nombre)
    return personal if os.path.isfile(personal) else archivo

