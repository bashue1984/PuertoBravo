"""Borrado confirmado y acotado de las partidas de esta instalación."""
import os
from pathlib import Path
import re
import stat

from . import rutas
from .i18n import tr
from .menus import Menu, Opcion


class UnsafeSavePath(ValueError):
    pass


def _component(value):
    value = str(value)
    if not value or value in (".", "..") or any(c in value for c in "/\\:"):
        raise UnsafeSavePath("Invalid save path component")
    return value


def _redirected(path):
    # Incluye junctions y otros reparse points de Windows, también si están rotos.
    try:
        info = path.lstat()
    except FileNotFoundError:
        return False
    return stat.S_ISLNK(info.st_mode) or bool(getattr(info, "st_file_attributes", 0) & 0x400)


def _plain(path):
    return not any(_redirected(p) for p in (path, *path.parents))


def _scope():
    from . import menus_partidas as saves
    data = Path(os.path.abspath(rutas.DATA))
    folder = data / _component(saves.CARPETA)
    previous = folder / _component(saves.ANTERIORES)
    lives = folder / "vidas_anteriores"
    if not _plain(folder) or folder.resolve().parent != data.resolve():
        raise UnsafeSavePath(str(folder))
    return folder, previous, lives


def _safe_file(path, directory):
    return (_plain(path) and path.parent == directory and
            path.resolve().parent == directory.resolve() and path.is_file())


def inventory():
    """Solo nombres nativos; no crea carpetas ni recorre subcarpetas arbitrarias."""
    from . import menus_partidas as saves
    folder, previous, lives = _scope()
    extensions = {".json", rutas.EXT_PARTIDA}
    if any(not re.fullmatch(r"\.[a-zA-Z0-9]+", e) for e in extensions):
        raise UnsafeSavePath("Invalid save extension")
    slots = tuple(dict.fromkeys(str(r) for r in saves.RANURAS))
    if any(not re.fullmatch(r"(?:auto|rapido|[0-9]+)", r) for r in slots):
        raise UnsafeSavePath("Invalid save slot")
    found, rejected = [], []
    for kind, directory in (("current", folder), ("backups", previous), ("lives", lives)):
        if not _plain(directory) or (directory != folder and directory.resolve().parent != folder.resolve()):
            rejected.append(str(directory))
            continue
        if not directory.exists():
            continue
        if not directory.is_dir():
            rejected.append(str(directory))
            continue
        if kind == "lives":
            pattern = r"vida_[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}" + re.escape(rutas.EXT_PARTIDA)
            candidates = [(p, None) for p in directory.iterdir() if re.fullmatch(pattern, p.name)]
        else:
            candidates = [(directory / ("partida_" + r + e), r) for r in slots for e in sorted(extensions)]
        for path, slot in candidates:
            if not os.path.lexists(path):
                continue
            if _safe_file(path, directory):
                found.append({"path": path, "slot": slot, "kind": kind})
            else:
                rejected.append(str(path))
    return {"scope": (folder, previous, lives), "files": found, "rejected": rejected,
            "slots": len({f["slot"] for f in found if f["kind"] == "current"}),
            **{kind: sum(f["kind"] == kind for f in found) for kind in ("current", "backups", "lives")}}


def delete_known_saves(expected_scope=None):
    """Se invoca al confirmar; comprueba de nuevo cada ruta antes de desvincularla."""
    report = {"deleted": 0, "failed": [], "rejected": []}
    try:
        before = inventory()
        if expected_scope is not None and before["scope"] != expected_scope:
            raise UnsafeSavePath(str(before["scope"][0]))
    except (OSError, UnsafeSavePath) as exc:
        report["failed"].append(str(exc))
        return report
    report["rejected"].extend(before["rejected"])
    for item in before["files"]:
        path = item["path"]
        try:
            current = _scope()
            directory = current[("current", "backups", "lives").index(item["kind"])]
            if current != before["scope"] or not _safe_file(path, directory):
                report["rejected"].append(str(path))
                continue
            path.unlink()
            report["deleted"] += 1
        except FileNotFoundError:
            continue
        except (OSError, UnsafeSavePath) as exc:
            report["failed"].append(str(path) + ": " + type(exc).__name__)
    return report


def confirm(app):
    if getattr(app, "partida", None) is not None or getattr(app, "enlace", None) is not None:
        app.decir(tr("Vuelve al menú principal antes de borrar las partidas guardadas."), True)
        return
    try:
        before = inventory()
    except (OSError, UnsafeSavePath):
        app.decir(tr("No se puede comprobar de forma segura la carpeta de partidas. No se ha borrado nada."), True)
        return
    description = tr("{slots} ranuras: {current} archivos actuales, {backups} copias anteriores y {lives} vidas anteriores. Incluye guardados automáticos y rápidos.").format(**before)
    if before["rejected"]:
        description += tr(" Hay {n} rutas no seguras que se conservarán.").format(n=len(before["rejected"]))
    used = False

    def clear():
        nonlocal used
        if used or not app.pila or app.pila[-1] is not menu:
            return
        if getattr(app, "partida", None) is not None or getattr(app, "enlace", None) is not None:
            app.decir(tr("Vuelve al menú principal antes de borrar las partidas guardadas."), True)
            return
        used = True
        result = delete_known_saves(before["scope"])
        app.cerrar(menu)
        for screen in list(app.pila):
            if isinstance(screen, Menu):
                screen.refrescar(False)
        message = tr("Borrados {n} archivos de partidas guardadas.").format(n=result["deleted"])
        if result["failed"]:
            message += tr(" No se pudieron borrar {n}: {names}.").format(n=len(result["failed"]), names=", ".join(result["failed"]))
        if result["rejected"]:
            message += tr(" Se conservaron {n} rutas no seguras: {names}.").format(n=len(result["rejected"]), names=", ".join(result["rejected"]))
        app.decir(message, True)

    menu = Menu(app, tr("¿Borrar todas las partidas guardadas? No se puede deshacer."), [
        Opcion(tr("No, conservar las partidas"), lambda: app.cerrar(menu), ayuda=tr("Vuelve sin borrar nada.")),
        Opcion(tr("Sí, borrar estas partidas y sus copias"), clear,
               ayuda=description + " " + tr("Solo afecta a las partidas locales de esta instalación; conserva las opciones, los personajes del servidor y las partidas de otras instalaciones.")),
    ], intro=description)
    app.abrir(menu)


def menu_option(app):
    return Opcion(tr("Borrar todas las partidas guardadas"), lambda: confirm(app),
                  ayuda=tr("Desde el menú principal, pide confirmación antes de borrar las ranuras, guardados automáticos, rápidos, copias anteriores y vidas anteriores de esta instalación. Conserva las opciones, los personajes del servidor, los archivos ajenos y las partidas de otras instalaciones. No se puede deshacer."))
