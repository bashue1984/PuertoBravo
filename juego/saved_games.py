"""Explicit, confirmed removal of this build's recognized local save files."""
import os
from pathlib import Path
import re

from . import rutas
from .cheats import text
from .menus import Menu, Opcion


class UnsafeSavePath(ValueError):
    pass


def _component(value):
    value = str(value)
    if not value or value in (".", "..") or any(c in value for c in ("/", "\\", ":")):
        raise UnsafeSavePath("Invalid save directory component")
    return value


def _redirected(path):
    return path.is_symlink() or bool(getattr(path, "is_junction", lambda: False)())


def _scope():
    from . import menus_juego as saves
    data = Path(os.path.abspath(rutas.DATA))
    folder = data / _component(saves.CARPETA)
    previous = folder / _component(saves.ANTERIORES)
    if _redirected(data) or _redirected(folder):
        raise UnsafeSavePath("Save directory is redirected")
    if folder.resolve().parent != data.resolve():
        raise UnsafeSavePath("Save directory is outside this build's data")
    return data, folder, previous


def _safe_file(path, folder):
    if _redirected(path.parent) or _redirected(path):
        return False
    return path.parent.resolve() == folder.resolve() and path.resolve().parent == folder.resolve() and path.is_file()


def inventory():
    """Known filenames only, without creating directories or following links."""
    from . import menus_juego as saves
    _, folder, previous = _scope()
    extensions = {".json", rutas.EXT_PARTIDA}
    if any(not re.fullmatch(r"\.[a-zA-Z0-9]+", ext) for ext in extensions):
        raise UnsafeSavePath("Invalid save extension")
    found, rejected = [], []
    for backup, directory in ((False, folder), (True, previous)):
        if _redirected(directory):
            rejected.append(directory.name)
            continue
        if directory.resolve().parent != (folder.resolve() if backup else folder.parent.resolve()):
            rejected.append(directory.name)
            continue
        for slot in dict.fromkeys(str(r) for r in saves.RANURAS):
            if not re.fullmatch(r"(?:auto|rapido|[0-9]+)", slot):
                raise UnsafeSavePath("Invalid save slot")
            for ext in sorted(extensions):
                path = directory / ("partida_" + slot + ext)
                if not os.path.lexists(path):
                    continue
                if _safe_file(path, directory):
                    found.append({"path": path, "slot": slot, "backup": backup})
                else:
                    rejected.append(path.name)
    return {"files": found, "rejected": rejected,
            "slots": len({f["slot"] for f in found if not f["backup"]}),
            "current": sum(not f["backup"] for f in found),
            "backups": sum(f["backup"] for f in found)}


def delete_known_saves():
    """Called only by the confirmed action; each candidate is revalidated."""
    report = {"deleted": 0, "failed": [], "rejected": []}
    try:
        before = inventory()
    except (OSError, UnsafeSavePath) as exc:
        report["failed"].append(type(exc).__name__)
        return report
    report["rejected"].extend(before["rejected"])
    for item in before["files"]:
        path = item["path"]
        try:
            _, current, previous = _scope()
            directory = previous if item["backup"] else current
            if path.parent != directory or not _safe_file(path, directory):
                report["rejected"].append(path.name)
                continue
            path.unlink()
            report["deleted"] += 1
        except FileNotFoundError:
            continue
        except (OSError, UnsafeSavePath) as exc:
            report["failed"].append(path.name + ": " + type(exc).__name__)
    return report


def _refresh(app):
    # Dynamic Continue/Load sources are rebuilt and Menu clamps stale indices.
    for screen in list(app.pila):
        if isinstance(screen, Menu):
            screen.refrescar(False)


def confirm(app):
    if getattr(app, "partida", None) is not None:
        app.decir(text("Vuelve al menú principal antes de borrar las partidas guardadas.",
                       "Return to the main menu before clearing saved games."), True)
        return
    try:
        before = inventory()
    except (OSError, UnsafeSavePath):
        app.decir(text("No se puede comprobar de forma segura la carpeta de partidas. No se ha borrado nada.",
                       "The save folder could not be checked safely. Nothing was deleted."), True)
        return
    description = text("{slots} ranuras: {current} archivos actuales y {backups} copias anteriores. Incluye guardados automáticos y rápidos.",
                       "{slots} slots: {current} current files and {backups} previous backups. Includes automatic and quick saves.").format(**before)
    if before["rejected"]:
        description += text(" Hay {n} rutas no seguras que se conservarán.",
                            " {n} unsafe paths will be kept.").format(n=len(before["rejected"]))

    def clear():
        result = delete_known_saves()
        app.cerrar(menu)
        _refresh(app)
        message = text("Borrados {n} archivos de partidas guardadas.",
                       "Deleted {n} saved-game files.").format(n=result["deleted"])
        if result["failed"]:
            message += text(" No se pudieron borrar {n}: {names}.",
                            " Could not delete {n}: {names}.").format(n=len(result["failed"]), names=", ".join(result["failed"]))
        if result["rejected"]:
            message += text(" Se conservaron {n} rutas no seguras.",
                            " Kept {n} unsafe paths.").format(n=len(result["rejected"]))
        app.decir(message, True)

    menu = Menu(app, text("¿Borrar todas las partidas guardadas? No se puede deshacer.",
                          "Clear all saved games? This cannot be undone."), [
        Opcion(text("No, conservar las partidas", "No, keep saved games"), lambda: app.cerrar(menu),
               ayuda=text("Vuelve sin borrar nada.", "Return without deleting anything.")),
        Opcion(text("Sí, borrar estas partidas y sus copias", "Yes, delete these saves and their backups"), clear,
               ayuda=description + " " + text("Solo afecta a las partidas locales de esta copia del juego; conserva las opciones.",
                                             "Only local saves in this build are removed; settings are kept.")),
    ], intro=description)
    app.abrir(menu)


def menu_option(app):
    return Opcion(text("Borrar todas las partidas guardadas", "Clear all saved games"), lambda: confirm(app),
                  ayuda=text("Pide confirmación antes de borrar las ranuras, guardados automáticos, rápidos y copias anteriores de esta copia del juego. Conserva las opciones y los personajes del servidor.",
                             "Asks for confirmation before clearing this build's save slots, automatic saves, quick saves and previous backups. Keeps settings and server characters."))
