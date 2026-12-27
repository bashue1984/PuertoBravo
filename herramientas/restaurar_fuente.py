"""Restore byte-identical source assets shared with an installed game."""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import shutil

MANIFEST = "SOURCE_ASSETS.json"
INSTRUCTIONS = "SOURCE_RESTORE.txt"
MINIMUM_BYTES = 8 * 1024
VOICE_BRIDGE = "data/datos/voces_puente/"
VOICE_INSTALLED = "data/voces/"
RUNTIME_DIRS = ("data/sonidos/", "data/phonon/", "lib/", VOICE_BRIDGE, VOICE_INSTALLED)
ASSET_SUFFIXES = frozenset((".wav", ".ogg", ".flac", ".mp3", ".opus", ".gguf", ".safetensors",
                            ".onnx", ".bin", ".png", ".jpg", ".jpeg", ".dll", ".pyd"))
MAXIMUM_BYTES = 1024 * 1024 * 1024
MAXIMUM_MANIFEST = 16 * 1024 * 1024
MAXIMUM_ASSETS = 100000


def asset_name(name):
    if (not isinstance(name, str) or not name or "\\" in name or ":" in name or "\0" in name
            or name.startswith("/") or any(p in ("", ".", "..") for p in name.split("/"))
            or any(p.endswith((" ", ".")) for p in name.split("/"))
            or any(re.fullmatch(r"(?:CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])", p.split(".")[0], re.I)
                   for p in name.split("/"))
            or PurePosixPath(name).suffix.lower() not in ASSET_SUFFIXES):
        raise ValueError("Invalid shared asset path")
    return name


def runtime_asset(name):
    asset_name(name)
    if not name.startswith(RUNTIME_DIRS):
        raise ValueError("Shared assets require a stable runtime asset directory")
    if name.startswith((VOICE_BRIDGE, VOICE_INSTALLED)):
        if (PurePosixPath(name).suffix.lower() not in (".ogg", ".flac")
                or {"propias", "player"}.intersection(name.casefold().split("/"))):
            raise ValueError("Shared voices require bundled game recordings")
    return name


def _runtime_names(name):
    """The first launch moves the bundled recordings out of the update bridge."""
    yield runtime_asset(name)
    for old, new in ((VOICE_BRIDGE, VOICE_INSTALLED), (VOICE_INSTALLED, VOICE_BRIDGE)):
        if name.startswith(old):
            yield runtime_asset(new + name[len(old):])


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def _ordinary_path(root, name):
    path = root.joinpath(*asset_name(name).split("/"))
    for parent in (path, *path.parents):
        if parent.is_symlink() or getattr(parent, "is_junction", lambda: False)():
            raise ValueError("Shared asset paths cannot use links or junctions")
        if parent != path and parent.exists() and not parent.is_dir():
            raise ValueError("Shared asset parent is not a directory")
        if parent == root:
            break
    if not path.resolve().is_relative_to(root):
        raise ValueError("Shared asset escaped its root")
    return path


def _root(path):
    path = Path(path).absolute()
    if not path.is_dir():
        raise ValueError("The source and runtime roots must be existing directories")
    if any(p.is_symlink() or getattr(p, "is_junction", lambda: False)() for p in (path, *path.parents)):
        raise ValueError("The source and runtime roots cannot use links or junctions")
    return path.resolve()


def restore(source_root, runtime_root=None):
    source_root = _root(source_root)
    manifest = source_root / MANIFEST
    if not manifest.exists():
        return {"shared": 0, "restored": 0, "existing": 0}
    if manifest.is_symlink() or not manifest.is_file() or manifest.stat().st_size > MAXIMUM_MANIFEST:
        raise ValueError("Invalid shared source manifest")
    data = json.loads(manifest.read_text(encoding="utf-8"))
    if (not isinstance(data, dict) or data.get("schema") != 1
            or not re.fullmatch(r"[0-9a-f]{40}", str(data.get("source_sha", "")))
            or not isinstance(data.get("assets"), dict) or len(data["assets"]) > MAXIMUM_ASSETS):
        raise ValueError("Invalid shared source layout")
    identity = source_root / "COMMUNITY_SOURCE.json"
    if identity.is_symlink() or not identity.is_file() or identity.stat().st_size > MAXIMUM_MANIFEST:
        raise ValueError("Missing source identity")
    identity_data = json.loads(identity.read_text(encoding="utf-8"))
    if not isinstance(identity_data, dict) or identity_data.get("source_sha") != data["source_sha"]:
        raise ValueError("Shared assets belong to a different source revision")
    missing, existing, names = [], 0, set()
    for name, row in sorted(data["assets"].items()):
        target = _ordinary_path(source_root, name)
        if name.casefold() in names or not isinstance(row, dict):
            raise ValueError("Duplicate or malformed shared source asset")
        names.add(name.casefold())
        size, expected = row.get("bytes"), row.get("sha256")
        if (type(size) is not int or not MINIMUM_BYTES <= size <= MAXIMUM_BYTES
                or not isinstance(expected, str) or not re.fullmatch(r"[0-9a-f]{64}", expected)):
            raise ValueError("Invalid shared source asset identity")
        runtime_asset(row.get("runtime"))
        if target.exists():
            if not target.is_file() or target.stat().st_size != size or digest(target) != expected:
                raise ValueError("An existing source asset differs; it was preserved: " + name)
            existing += 1
        else:
            missing.append((target, row))
    if not missing:
        return {"shared": len(data["assets"]), "restored": 0, "existing": existing}
    if runtime_root is None:
        if source_root.name != "source" or source_root.parent.name != "data":
            raise ValueError("Specify --runtime when the source folder has been moved")
        runtime_root = source_root.parent.parent
    runtime_root = _root(runtime_root)
    if runtime_root == source_root or runtime_root.is_relative_to(source_root):
        raise ValueError("Runtime files must be separate from the source tree")
    planned = []
    for target, row in missing:
        size, expected = row["bytes"], row["sha256"]
        for location in _runtime_names(row["runtime"]):
            original = _ordinary_path(runtime_root, location)
            if original.is_relative_to(source_root):
                raise ValueError("Shared runtime assets cannot refer back to source")
            if original.is_file() and original.stat().st_size == size and digest(original) == expected:
                break
        else:
            raise ValueError("The installed asset is missing or changed: " + row["runtime"])
        planned.append((original, target, size, expected))
    restored = 0
    for original, target, size, expected in planned:
        # Recheck just before opening; never replace any existing source file.
        original = _ordinary_path(runtime_root, original.relative_to(runtime_root).as_posix())
        target = _ordinary_path(source_root, target.relative_to(source_root).as_posix())
        target.parent.mkdir(parents=True, exist_ok=True)
        _ordinary_path(source_root, target.relative_to(source_root).as_posix())
        created = False
        try:
            with original.open("rb") as incoming, target.open("xb") as outgoing:
                created = True
                shutil.copyfileobj(incoming, outgoing, 1024 * 1024)
            if target.stat().st_size != size or digest(target) != expected:
                raise ValueError("Installed asset changed during restoration")
        except BaseException:
            if created:
                target.unlink(missing_ok=True)
            raise
        restored += 1
    return {"shared": len(data["assets"]), "restored": restored, "existing": existing}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runtime", type=Path, help="Game directory if the source folder was moved")
    args = parser.parse_args(argv)
    try:
        result = restore(Path(__file__).resolve().parents[1], args.runtime)
    except (OSError, ValueError, TypeError, KeyError) as error:
        parser.exit(1, "Source assets were not restored: " + str(error) + "\n")
    print("Shared source assets: {shared}; restored: {restored}; already present: {existing}.".format(**result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
