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


def _partidas():
    from . import menus_partidas as saves
    return saves


def _scope():
    saves = _partidas()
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


def _firma(path):
    st = path.lstat()
    return st.st_ino, st.st_size, st.st_mtime_ns


def inventory():
    """Solo nombres nativos; no crea carpetas ni recorre subcarpetas arbitrarias."""
    saves = _partidas()
    folder, previous, lives = _scope()
    extensions = {".json", rutas.EXT_PARTIDA}
    if any(not re.fullmatch(r"\.[a-zA-Z0-9]+", e) for e in extensions):
        raise UnsafeSavePath("Invalid save extension")
    slots = tuple(dict.fromkeys([str(r) for r in saves.RANURAS] + [saves.recuperado.RANURA]))
    if any(not re.fullmatch(r"(?:auto|rapido|recuperado|[0-9]+)", r) for r in slots):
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
                found.append({"path": path, "slot": slot, "kind": kind, "firma": _firma(path)})
            else:
                rejected.append(str(path))
    return {"scope": (folder, previous, lives), "files": found, "rejected": rejected,
            "slots": len({f["slot"] for f in found if f["kind"] == "current"}),
            **{kind: sum(f["kind"] == kind for f in found) for kind in ("current", "backups", "lives")}}


def delete_known_saves(expected_scope=None, expected_files=None):
    """Se invoca al confirmar; comprueba de nuevo cada ruta antes de desvincularla."""
    report = {"deleted": 0, "failed": [], "rejected": [], "removed": set()}
    try:
        before = inventory()
        if expected_scope is not None and before["scope"] != expected_scope:
            raise UnsafeSavePath(str(before["scope"][0]))
        if expected_files is not None and _firmas(before) != expected_files:
            report["failed"].append(tr("Las partidas han cambiado. Vuelve a comprobar la lista."))
            return report
    except (OSError, UnsafeSavePath) as exc:
        report["failed"].append(str(exc))
        return report
    report["rejected"].extend(before["rejected"])
    for item in before["files"]:
        path = item["path"]
        try:
            current = _scope()
            directory = current[("current", "backups", "lives").index(item["kind"])]
            if current != before["scope"] or not _safe_file(path, directory) or _firma(path) != item["firma"]:
                report["rejected"].append(str(path))
                continue
            path.unlink()
            report["removed"].add(path)
            report["deleted"] += 1
        except FileNotFoundError:
            continue
        except (OSError, UnsafeSavePath) as exc:
            report["failed"].append(str(path) + ": " + type(exc).__name__)
    return report


def _firmas(info):
    return {item["path"]: item["firma"] for item in info["files"]}


def _desvincular(partida, before, result):
    """Si una ranura sigue en disco tras un fallo parcial, conserva su vínculo y su guardado automático."""
    if partida is None or not result["deleted"]:
        return False
    if not result["failed"] and not result["rejected"]:
        return True
    ranura = getattr(partida, "ranura", None)
    actuales = {item["path"] for item in before["files"] if item["kind"] == "current" and item["slot"] == ranura}
    return bool(actuales and actuales <= result["removed"])


def local(app, partida):
    """El menú solo puede actuar sobre la partida sin conexión que lo abrió."""
    if getattr(app, "partida", None) is not partida or getattr(app, "enlace", None) is not None:
        return False
    return partida is None or (partida.app is app and partida in app.pila and not partida.transicion
                               and not partida.en_servidor and not partida.online_activo() and not partida.es_anfitrion())


def _aviso():
    return tr("La partida actual sigue abierta. Guarda a mano antes de salir o perderás tu progreso. El guardado automático se pausa hasta que guardes. La recuperación de emergencia va aparte.")


def confirm(app, partida=None, ranuras=None):
    if not local(app, partida) or (ranuras and (not app.pila or app.pila[-1] is not ranuras())):
        app.decir(tr("Vuelve al menú principal antes de borrar las partidas guardadas."), True)
        return
    try:
        _scope()
        _partidas().poner_ranuras(app.cfg)
        before = inventory()
    except (OSError, UnsafeSavePath):
        app.decir(tr("No se puede comprobar de forma segura la carpeta de partidas. No se ha borrado nada."), True)
        return
    description = tr("{slots} ranuras: {current} archivos actuales, {backups} copias anteriores y {lives} vidas anteriores. Incluye guardados automáticos y rápidos.").format(**before)
    description += " " + tr("También se borran las copias de recuperación de esta instalación.")
    if partida is not None:
        description += " " + _aviso()
    if before["rejected"]:
        description += tr(" Hay {n} rutas no seguras que se conservarán.").format(n=len(before["rejected"]))
    used = False

    def clear():
        nonlocal used
        if used or not app.pila or app.pila[-1] is not menu:
            return
        if not local(app, partida) or (ranuras and (len(app.pila) < 2 or app.pila[-2] is not ranuras())):
            app.decir(tr("Vuelve al menú principal antes de borrar las partidas guardadas."), True)
            return
        used = True
        result = delete_known_saves(before["scope"], _firmas(before))
        en_curso = _desvincular(partida, before, result)
        if en_curso:
            app._sin_autoguardado = _partidas().id_partida(partida)
            partida.ranura = None
            if ranuras:
                ranuras().i = 0
        app.cerrar(menu)
        if partida is None:
            for screen in list(app.pila):
                if isinstance(screen, Menu):
                    screen.refrescar(False)
        message = tr("Borrados {n} archivos de partidas guardadas.").format(n=result["deleted"])
        if result["failed"]:
            message += tr(" No se pudieron borrar {n}: {names}.").format(n=len(result["failed"]), names=", ".join(result["failed"]))
        if result["rejected"]:
            message += tr(" Se conservaron {n} rutas no seguras: {names}.").format(n=len(result["rejected"]), names=", ".join(result["rejected"]))
        if en_curso:
            message += " " + _aviso()
        app.decir(message, True)

    menu = Menu(app, tr("¿Borrar todas las partidas guardadas? No se puede deshacer."), [
        Opcion(tr("No, conservar las partidas"), lambda: app.cerrar(menu), ayuda=tr("Vuelve sin borrar nada.")),
        Opcion(tr("Sí, borrar estas partidas y sus copias"), clear,
               ayuda=description + " " + tr("Solo afecta a las partidas locales de esta instalación; conserva las opciones, los personajes del servidor y las partidas de otras instalaciones.")),
    ], intro=description)
    app.abrir(menu)


def menu_option(app, ranuras=None):
    partida = getattr(app, "partida", None)
    ayuda = tr("Pide confirmación antes de borrar las partidas, las copias de recuperación y las vidas anteriores de esta instalación. Conserva las opciones, los personajes del servidor y las demás instalaciones. No se puede deshacer.")
    if partida is not None:
        ayuda += " " + _aviso()
    return Opcion(tr("Borrar todas las partidas guardadas"), lambda: confirm(app, partida, ranuras), ayuda=ayuda)
