"""Download pinned official/collaborative source trees without running code.

These source-only updates are separate from the signed executable updater.
"""
import ast
from contextlib import contextmanager
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import sys
import tempfile
import urllib.parse
import zipfile

from . import actualizador as A, i18n, rutas

SOURCES = {
    "official": {"repository": "hxebolax/PuertoBravo", "branch": None, "path": ("data", "source")},
    "collaborative": {"repository": "bashue1984/PuertoBravo", "branch": "optional-local-cheats", "path": ("cheats_runtime", "data", "source")},
}
MAX_METADATA = 1024 * 1024
MAX_ARCHIVE = 768 * 1024 * 1024
MAX_EXPANDED = 2 * 1024 * 1024 * 1024
MAX_MEMBERS = 20000
CHUNK = 128 * 1024
RECEIPT = "SOURCE_UPDATE_RECEIPT.json"
RESERVED = {"CON", "PRN", "AUX", "NUL"} | {"COM" + str(n) for n in range(1, 10)} | {"LPT" + str(n) for n in range(1, 10)}


def _text(es, en):
    return es if i18n.actual() == "es" else en


class SourceUpdateError(A.ErrorActualizacion):
    pass


def installation_root():
    folder = Path(rutas.base()).absolute()
    return folder.parent if folder.name.casefold() == "cheats_runtime" else folder


def _redirected(path):
    return path.is_symlink() or bool(getattr(path, "is_junction", lambda: False)())


def _paths(kind):
    if kind not in SOURCES:
        raise SourceUpdateError(_text("Fuente de código desconocida.", "Unknown source-code origin."))
    root = installation_root().absolute()
    target = root.joinpath(*SOURCES[kind]["path"])
    current = root
    if _redirected(current):
        raise SourceUpdateError(_text("La carpeta del juego está redirigida.", "The game folder is redirected."))
    for part in SOURCES[kind]["path"]:
        current /= part
        if _redirected(current):
            raise SourceUpdateError(_text("La carpeta del código está redirigida; se conserva.", "The source folder is redirected; it was kept."))
        if current.exists() and not current.is_dir():
            raise SourceUpdateError(_text("Una ruta del código no es una carpeta.", "A source path is not a directory."))
        if not current.resolve().is_relative_to(root.resolve()):
            raise SourceUpdateError(_text("La ruta del código sale de la carpeta del juego.", "The source path leaves the game folder."))
    return root, target


def _cancel(cancelled):
    if cancelled and cancelled():
        raise A.Cancelado(_text("Descarga del código cancelada.", "Source download cancelled."))


def _final_url(response, original):
    geturl = getattr(response, "geturl", None)
    url = geturl() if callable(geturl) else original
    parsed = urllib.parse.urlsplit(url)
    if parsed.scheme != "https" or parsed.hostname not in {"api.github.com", "github.com", "codeload.github.com"}:
        raise SourceUpdateError(_text("GitHub redirigió la descarga a una dirección no permitida.", "GitHub redirected the download to an unsupported address."))


def _json(url, opener, cancelled):
    _cancel(cancelled)
    with opener(url) as response:
        _final_url(response, url)
        data = response.read(MAX_METADATA + 1)
    _cancel(cancelled)
    if len(data) > MAX_METADATA:
        raise SourceUpdateError(_text("La respuesta de GitHub es demasiado grande.", "The GitHub response is too large."))
    value = json.loads(data.decode("utf-8-sig"))
    if not isinstance(value, dict):
        raise SourceUpdateError(_text("La respuesta de GitHub no es válida.", "The GitHub response is invalid."))
    return value


def resolve_source(kind, opener=None, cancelled=None):
    spec = SOURCES.get(kind)
    if spec is None:
        raise SourceUpdateError(_text("Fuente de código desconocida.", "Unknown source-code origin."))
    opener = opener or A.abrir_red
    repo = spec["repository"]
    branch = spec["branch"]
    if branch is None:
        branch = _json("https://api.github.com/repos/" + repo, opener, cancelled).get("default_branch")
    if not isinstance(branch, str) or not branch or len(branch) > 200:
        raise SourceUpdateError(_text("GitHub no indica una rama válida.", "GitHub did not return a valid branch."))
    commit = _json("https://api.github.com/repos/" + repo + "/commits/" + urllib.parse.quote(branch, safe=""), opener, cancelled).get("sha")
    if not isinstance(commit, str) or not re.fullmatch(r"[0-9a-fA-F]{40}", commit):
        raise SourceUpdateError(_text("GitHub no indica una revisión válida.", "GitHub did not return a valid commit."))
    commit = commit.lower()
    return {"repository": repo, "ref": branch, "commit": commit,
            "archive_url": "https://codeload.github.com/" + repo + "/zip/" + commit,
            "origin": "https://github.com/" + repo + "/tree/" + commit}


def _download(info, path, opener, cancelled, progress):
    digest, total = hashlib.sha256(), 0
    with opener(info["archive_url"]) as response, path.open("wb") as output:
        _final_url(response, info["archive_url"])
        headers = getattr(response, "headers", {})
        size = int(headers.get("Content-Length", 0) or 0)
        if size < 0 or size > MAX_ARCHIVE:
            raise SourceUpdateError(_text("La descarga del código es demasiado grande.", "The source download is too large."))
        while True:
            _cancel(cancelled)
            block = response.read(CHUNK)
            if not block:
                break
            total += len(block)
            if total > MAX_ARCHIVE:
                raise SourceUpdateError(_text("La descarga del código es demasiado grande.", "The source download is too large."))
            output.write(block)
            digest.update(block)
            if progress:
                progress("download", total, size)
    if size and total != size:
        raise SourceUpdateError(_text("La descarga del código quedó incompleta.", "The source download is incomplete."))
    return digest.hexdigest(), total


def extract_source(archive, destination, info, cancelled=None, progress=None):
    destination = Path(destination)
    expected = info["repository"].split("/")[-1] + "-" + info["commit"]
    if destination.exists():
        raise SourceUpdateError(_text("La carpeta temporal del código ya existe.", "The temporary source folder already exists."))
    with zipfile.ZipFile(archive) as bundle:
        members = bundle.infolist()
        size = sum(m.file_size for m in members)
        if len(members) > MAX_MEMBERS or size > MAX_EXPANDED:
            raise SourceUpdateError(_text("El archivo del código supera los límites de tamaño.", "The source archive exceeds its size limits."))
        checked, seen = [], set()
        for entry in members:
            name = entry.orig_filename
            parts = name[:-1].split("/") if name.endswith("/") else name.split("/")
            mode = stat.S_IFMT(entry.external_attr >> 16)
            if (not parts or parts[0] != expected or "\\" in name or ":" in name or "\x00" in name
                    or any(part in ("", ".", "..") or part.endswith((".", " ")) or part.split(".")[0].upper() in RESERVED for part in parts)
                    or mode not in (0, stat.S_IFREG, stat.S_IFDIR)):
                raise SourceUpdateError(_text("El archivo del código contiene rutas o enlaces no permitidos.", "The source archive contains unsafe paths or links."))
            relative = Path(*parts[1:])
            folded = "/".join(parts[1:]).casefold()
            if folded in seen:
                raise SourceUpdateError(_text("El archivo del código repite una ruta.", "The source archive contains duplicate paths."))
            seen.add(folded)
            if relative.parts:
                checked.append((entry, relative))
        if shutil.disk_usage(destination.parent).free < size + 4 * 1024 * 1024:
            raise SourceUpdateError(_text("No queda espacio para preparar el código.", "There is not enough space to prepare the source."))
        destination.mkdir()
        expanded = 0
        for index, (entry, relative) in enumerate(checked):
            _cancel(cancelled)
            path = destination / relative
            if not path.resolve().is_relative_to(destination.resolve()):
                raise SourceUpdateError(_text("Una ruta del código sale de su carpeta.", "A source path leaves its folder."))
            if entry.is_dir():
                path.mkdir(parents=True, exist_ok=True)
                continue
            path.parent.mkdir(parents=True, exist_ok=True)
            actual = 0
            with bundle.open(entry) as source, path.open("xb") as output:
                while True:
                    _cancel(cancelled)
                    data = source.read(CHUNK)
                    if not data:
                        break
                    actual += len(data)
                    expanded += len(data)
                    if actual > entry.file_size or expanded > MAX_EXPANDED:
                        raise SourceUpdateError(_text("El código expandido supera su tamaño declarado.", "The expanded source exceeds its declared size."))
                    output.write(data)
            if actual != entry.file_size:
                raise SourceUpdateError(_text("El archivo del código está incompleto.", "The source archive is incomplete."))
            if progress:
                progress("extract", index + 1, len(checked))
    if not (destination / "juego/__init__.py").is_file() or not (destination / "LICENSE").is_file():
        raise SourceUpdateError(_text("La descarga no contiene el código completo de Puerto Bravo.", "The download does not contain the Puerto Bravo source tree."))
    return len(checked), expanded


def _version(folder):
    code = (folder / "juego/__init__.py").read_bytes()
    if len(code) > MAX_METADATA:
        return "unknown"
    try:
        for node in ast.parse(code.decode("utf-8-sig")).body:
            if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "VERSION" for t in node.targets):
                if isinstance(node.value, ast.Constant) and isinstance(node.value.value, str):
                    return node.value.value[:80]
    except (SyntaxError, UnicodeError):
        pass
    return "unknown"


def _cleanup(work, parent):
    if work.parent.resolve() != parent.resolve() or not work.name.startswith(".source-update-") or _redirected(parent) or _redirected(work):
        raise SourceUpdateError(_text("No se puede limpiar la carpeta temporal del código.", "The temporary source folder could not be cleaned safely."))
    shutil.rmtree(work)


def _update_source(kind, opener=None, cancelled=None, progress=None):
    """Resolve once, download/extract fully, then atomically replace one source."""
    _, target = _paths(kind)
    target.parent.mkdir(parents=True, exist_ok=True)
    opener = opener or A.abrir_red
    work = Path(tempfile.mkdtemp(prefix=".source-update-", dir=target.parent))
    backup, installed, preserve_work = None, False, False
    completed_result = None
    try:
        info = resolve_source(kind, opener, cancelled)
        archive = work / "source.zip"
        digest, downloaded = _download(info, archive, opener, cancelled, progress)
        fresh = work / "tree"
        count, expanded = extract_source(archive, fresh, info, cancelled, progress)
        receipt = dict(info, source_version=_version(fresh), sha256=digest, archive_bytes=downloaded,
                       expanded_bytes=expanded, entries=count, downloaded_utc=datetime.now(timezone.utc).isoformat())
        (fresh / RECEIPT).write_text(json.dumps(receipt, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        _cancel(cancelled)
        if progress:
            progress("commit", 0, 1)
        _cancel(cancelled)
        _, again = _paths(kind)
        if again != target:
            raise SourceUpdateError(_text("La carpeta del juego cambió durante la descarga.", "The game folder changed during the download."))
        if target.exists():
            backup = target.with_name("source_backup_" + datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S_") + work.name.rsplit("-", 1)[-1])
            if backup.exists() or _redirected(backup):
                raise SourceUpdateError(_text("La copia de seguridad del código ya existe.", "The source backup already exists."))
            os.replace(target, backup)
        try:
            _cancel(cancelled)
            os.replace(fresh, target)
            installed = True
            _cancel(cancelled)
        except BaseException:
            try:
                if installed:
                    os.replace(target, work / "cancelled-tree")
                if backup is not None:
                    os.replace(backup, target)
            except OSError as exc:
                preserve_work = True
                raise SourceUpdateError(_text("No se pudo restaurar el código anterior. Se conserva en {backup}.",
                                             "The previous source could not be restored. It is kept at {backup}.").format(backup=backup)) from exc
            raise
        completed_result = dict(receipt, destination=str(target), backup=str(backup) if backup else None)
        return completed_result
    except (A.ErrorActualizacion, KeyboardInterrupt):
        raise
    except (OSError, ValueError, zipfile.BadZipFile, RuntimeError) as exc:
        raise SourceUpdateError(_text("No se pudo actualizar el código: {error}", "Source update failed: {error}").format(error=exc)) from exc
    finally:
        if not preserve_work:
            pending = sys.exception()
            try:
                _cleanup(work, target.parent)
            except (OSError, SourceUpdateError) as exc:
                warning = _text("No se pudo limpiar la carpeta temporal {path}: {error}",
                                "Could not clean temporary folder {path}: {error}").format(path=work, error=exc)
                if completed_result is not None:
                    # The transaction succeeded; a locked download is a warning,
                    # never an incorrect failure/cancellation of installed code.
                    completed_result["cleanup_warning"] = warning
                elif pending is not None:
                    pending.args = (str(pending) + " " + warning,)
                else:
                    raise SourceUpdateError(warning) from exc



@contextmanager
def _target_lock(parent):
    path = parent / ".source-update.lock"
    if _redirected(path) or (path.exists() and not path.is_file()):
        raise SourceUpdateError(_text("El bloqueo del código no es seguro.", "The source-update lock is unsafe."))
    with path.open("a+b") as handle:
        locked = False
        try:
            try:
                if os.name == "nt":
                    import msvcrt
                    handle.seek(0)
                    msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
                else:
                    import fcntl
                    fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                locked = True
            except OSError as exc:
                raise SourceUpdateError(_text("Ya hay otra actualización de este código en marcha.", "An update of this source tree is already running.")) from exc
            yield
        finally:
            if locked:
                if os.name == "nt":
                    handle.seek(0)
                    msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
                else:
                    fcntl.flock(handle.fileno(), fcntl.LOCK_UN)


def update_source(kind, opener=None, cancelled=None, progress=None):
    _, target = _paths(kind)
    target.parent.mkdir(parents=True, exist_ok=True)
    with _target_lock(target.parent):
        return _update_source(kind, opener, cancelled, progress)


def _start(app, kind):
    from .menus_actualizar import Tarea, _abrir
    import pygame

    class SourceTask(Tarea):
        # The short atomic commit and its cleanup finish before reporting the
        # result. Escape cannot report cancellation after source was committed.
        commit_started = False

        def tecla(self, event):
            if event.key == pygame.K_ESCAPE and self.commit_started:
                self.app.decir(_text("Terminando la actualización del código. Espera.", "Finishing the source update. Please wait."), True)
                return
            return super().tecla(event)

        def actualizar(self, dt):
            if self.commit_started and self.cancelada and not self.hecho:
                while self.avisos:
                    self.app.decir(self.avisos.pop(0))
                return
            return super().actualizar(dt)

    def work(task):
        def progress(phase, done, total):
            if phase == "commit":
                task.commit_started = True
                task.estado = _text("Terminando la actualización del código", "Finishing the source update")
                task.decir(task.estado)
                return
            label = _text("Descargando código", "Downloading source") if phase == "download" else _text("Preparando código", "Preparing source")
            task.estado = label + (": " + str(int(done * 100 / total)) + "%" if total else ": " + str(done // (1024 * 1024)) + " MiB")
        return update_source(kind, opener=_abrir(app), cancelled=lambda: task.cancelada, progress=progress)
    def finish(result, error):
        if error is not None:
            app.son("error")
            app.decir(str(error), True)
        else:
            message = _text("Código {version}, revisión {commit}, guardado en {path}.", "Source {version}, commit {commit}, saved to {path}.").format(version=result["source_version"], commit=result["commit"][:12], path=result["destination"])
            if result["backup"]:
                message += _text(" Copia anterior: {path}.", " Previous copy: {path}.").format(path=result["backup"])
            if result.get("cleanup_warning"):
                message += " " + result["cleanup_warning"]
            app.son("guardado")
            app.decir(message, True)
    title = _text("Actualizando código oficial", "Updating official source") if kind == "official" else _text("Actualizando código colaborativo", "Updating collaborative source")
    task = SourceTask(app, title, work, finish)
    task.fondo = True
    app.abrir(task)


def menu_options(app):
    from .menus import Opcion
    return [
        Opcion(_text("Actualizar código oficial", "Update official source"), lambda: _start(app, "official"),
               ayuda=_text("Descarga la última revisión oficial en data/source. Conserva una copia anterior y un recibo con versión, revisión y SHA-256. No compila ni ejecuta el código.",
                           "Downloads the latest official commit to data/source. Keeps the previous folder and a receipt with version, commit and SHA-256. Does not build or run code.")),
        Opcion(_text("Actualizar código colaborativo", "Update collaborative source"), lambda: _start(app, "collaborative"),
               ayuda=_text("Descarga nuestra rama colaborativa en cheats_runtime/data/source, separada del código oficial. Conserva la carpeta anterior y un recibo. No cambia el ejecutable.",
                           "Downloads our collaborative branch to cheats_runtime/data/source, separately from official source. Keeps the previous folder and a receipt. Does not change the executable.")),
    ]
