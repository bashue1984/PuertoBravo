"""Prepare community release ZIPs, then optionally sign their update manifest; never publish."""
import argparse
import base64
import datetime
import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import re
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from herramientas import candidato_ci as C, publicar as P, verificar_release as V, restaurar_fuente as S  # noqa: E402
from juego import actualizador as A, ed25519, edicion_comunidad as E  # noqa: E402

SEED_ENV = "PUERTOBRAVO_COMMUNITY_SIGNING_SEED"
SOURCE_IDENTITY = "COMMUNITY_SOURCE.json"
BRIDGE = "traduccion/en/hechos/lote_ci_fragmentos.json"
PUBLIC_SOURCE_GUIDES = {
    "data/radio/mi_musica/MUSIC_REFERENCE.txt": (2179, "1830fa1eb5ca1b49ebc95e866433de76eb39394d"),
}


def signing_seed():
    """Read only the environment contract, never write or print the credential."""
    value = os.environ.get(SEED_ENV, "").strip()
    if not re.fullmatch(r"[0-9a-fA-F]{64}", value):
        raise ValueError("The community signing credential is missing or malformed")
    seed = bytes.fromhex(value)
    if ed25519.publica(seed).hex() not in E.CLAVES_PUBLICAS:
        raise ValueError("The signing credential does not match the established community public key")
    return seed


def copy_member(target, name, stream, expected=None):
    info = zipfile.ZipInfo(name)
    info.compress_type = (zipfile.ZIP_STORED if PurePosixPath(name).suffix.lower()
                          in V.AUDIO | {".zip", ".png", ".jpg", ".gguf"} else zipfile.ZIP_DEFLATED)
    digest, size = hashlib.sha256(), 0
    with target.open(info, "w", force_zip64=True) as output:
        while block := stream.read(1024 * 1024):
            output.write(block)
            digest.update(block)
            size += len(block)
    result = {"bytes": size, "sha256": digest.hexdigest()}
    if expected is not None and result != expected:
        raise ValueError("Package input changed while reading: " + name)
    return result


def bytes_member(target, name, data):
    return copy_member(target, name, io.BytesIO(data))


def check_zip(path, update=False):
    with zipfile.ZipFile(path) as archive:
        files = V.members(archive)
        broken = archive.testzip()
        if broken:
            raise ValueError("Release ZIP integrity failure: " + broken)
        if update and (A.EJECUTABLE not in files or len(archive.infolist()) > A.MAX_MIEMBROS
                       or sum(i.file_size for i in archive.infolist()) > A.MAX_EXPANDIDO
                       or path.stat().st_size > A.MAX_DESCARGA):
            raise ValueError("Update archive exceeds the native updater layout or size limits")
    return {"file": path.name, "bytes": path.stat().st_size, "sha256": C.digest(path)}


def tracked_source_archive(root, source_sha, destination):
    """Archive exact committed blobs, bypassing checkout and export conversions."""
    entries, seen = [], set()
    for row in V.git(root, "ls-tree", "-r", "-z", source_sha).split(b"\0"):
        if not row:
            continue
        metadata, raw_name = row.split(b"\t", 1)
        mode, kind, oid = metadata.decode("ascii").split()
        name = raw_name.decode("utf-8")
        V.member_name(zipfile.ZipInfo(name))
        if mode not in ("100644", "100755") or kind != "blob" or name.casefold() in seen:
            raise ValueError("Tracked source must contain unique ordinary files")
        if not re.fullmatch(r"[0-9a-f]{40}", oid):
            raise ValueError("Invalid committed blob identity")
        seen.add(name.casefold())
        entries.append((name, oid))
    with subprocess.Popen(["git", "cat-file", "--batch"], cwd=root, stdin=subprocess.PIPE,
                          stdout=subprocess.PIPE, stderr=subprocess.DEVNULL) as process:
        try:
            with zipfile.ZipFile(destination, "x", zipfile.ZIP_DEFLATED, allowZip64=True) as output:
                for name, oid in entries:
                    process.stdin.write((oid + "\n").encode("ascii"))
                    process.stdin.flush()
                    header = process.stdout.readline(256).split()
                    if (len(header) != 3 or header[:2] != [oid.encode("ascii"), b"blob"]
                            or not header[2].isdigit()):
                        raise ValueError("Git returned an unexpected committed blob")
                    remaining = int(header[2])
                    info = zipfile.ZipInfo(name)
                    info.compress_type = zipfile.ZIP_DEFLATED
                    with output.open(info, "w", force_zip64=True) as target:
                        while remaining:
                            block = process.stdout.read(min(remaining, 1024 * 1024))
                            if not block:
                                raise ValueError("Git returned an incomplete committed blob")
                            target.write(block)
                            remaining -= len(block)
                    if process.stdout.read(1) != b"\n":
                        raise ValueError("Git returned an invalid committed blob terminator")
            process.stdin.close()
            if process.wait() != 0:
                raise ValueError("Git could not read the committed source")
        except BaseException:
            process.kill()
            raise



def public_source_guide(archive, name):
    """Only the reviewed documentation blob may occupy this private source path."""
    expected = PUBLIC_SOURCE_GUIDES.get(name)
    if expected is None or archive.getinfo(name).file_size != expected[0]:
        return False
    data = archive.read(name)
    identity = hashlib.sha1(b"blob " + str(len(data)).encode("ascii") + b"\0" + data).hexdigest()
    return identity == expected[1]


def source_zip(root, archive, destination, stage, state, bridge, candidate_sha256):
    tracked = stage / "tracked-source.zip"
    tracked_source_archive(root, state["source_sha"], tracked)
    identity = {
        "schema": 1, "source_sha": state["source_sha"], "run_id": state["run_id"],
        "run_attempt": state["run_attempt"], "candidate_sha256": candidate_sha256,
        "edition": state["edition"], "tracked_archive_sha256": C.digest(tracked),
        "music": "Audio tracks omitted; format guides and tracked music metadata retained.",
    }
    additions = {"data/" + E.MARCADOR: V.json_bytes(state["edition"]),
                 SOURCE_IDENTITY: V.json_bytes(identity), BRIDGE: bridge}
    inventory = {}
    with zipfile.ZipFile(tracked) as source, zipfile.ZipFile(destination, "x", zipfile.ZIP_DEFLATED,
                                                          compresslevel=6, allowZip64=True) as output:
        for name, info in sorted(V.members(source).items()):
            if V.private(name) and not public_source_guide(source, name):
                raise ValueError("Tracked source contains personal or private files: " + name)
            if name in additions or name == C.MODEL_MEMBER:
                raise ValueError("Tracked source collides with a verified build addition: " + name)
            if V.include_source(name):
                with source.open(info) as stream:
                    inventory[name] = copy_member(output, name, stream)
        if not set(state["tracked_code"]) <= set(inventory):
            raise ValueError("Tracked build source is missing from the source archive")
        for name, content in additions.items():
            inventory[name] = bytes_member(output, name, content)
        with archive.open("PuertoBravo/" + C.MODEL_MEMBER) as stream:
            inventory[C.MODEL_MEMBER] = copy_member(
                output, C.MODEL_MEMBER, stream,
                {"bytes": archive.getinfo("PuertoBravo/" + C.MODEL_MEMBER).file_size,
                 "sha256": state["seed"]["sha256"]})
    tracked.unlink()
    return inventory


def shared_source_assets(files, original, source_inventory):
    """Share only large ordinary asset bytes included in both runtime packages."""
    identities = {}
    for name in sorted(files):
        row = original[name]
        if (name.startswith(("data/sonidos/", "data/phonon/", "lib/")) and V.include_update(name)
                and PurePosixPath(name).suffix.lower() in S.ASSET_SUFFIXES
                and S.MINIMUM_BYTES <= row["bytes"] <= S.MAXIMUM_BYTES):
            S.runtime_asset(name)
            identities.setdefault((row["bytes"], row["sha256"]), name)
    shared = {}
    for name, row in sorted(source_inventory.items()):
        if PurePosixPath(name).suffix.lower() not in S.ASSET_SUFFIXES:
            continue
        runtime = identities.get((row["bytes"], row["sha256"]))
        if runtime is not None:
            S.asset_name(name)
            shared[name] = dict(runtime=runtime, **row)
    return shared


def runtime_zip(archive, files, original, source, source_inventory, destination, portable):
    prefix = "PuertoBravo/" if portable else ""
    shared = shared_source_assets(files, original, source_inventory)
    with zipfile.ZipFile(destination, "x", zipfile.ZIP_DEFLATED, compresslevel=6,
                         allowZip64=True) as output, zipfile.ZipFile(source) as embedded:
        source_members = V.members(embedded)
        if set(source_members) != set(source_inventory) or {S.MANIFEST, S.INSTRUCTIONS} & set(source_members):
            raise ValueError("Embedded source inventory or reserved layout names changed")
        if shared and "herramientas/restaurar_fuente.py" not in source_members:
            raise ValueError("Shared source requires its standalone restoration tool")
        identity = json.loads(embedded.read(SOURCE_IDENTITY))
        for name, info in sorted(files.items()):
            if portable or V.include_update(name):
                with archive.open(info) as stream:
                    copy_member(output, prefix + name, stream, original[name])
        for name, info in sorted(source_members.items()):
            with embedded.open(info) as stream:
                if name in shared:
                    size = info.file_size
                    actual = {"bytes": size, "sha256": hashlib.file_digest(stream, "sha256").hexdigest()}
                    if actual != source_inventory[name]:
                        raise ValueError("Shared source input changed while reading: " + name)
                else:
                    copy_member(output, prefix + "data/source/" + name, stream, source_inventory[name])
        if shared:
            layout = {"schema": 1, "source_sha": identity["source_sha"], "assets": shared}
            bytes_member(output, prefix + "data/source/" + S.MANIFEST, V.json_bytes(layout))
            instructions = (
                "This folder contains the exact release source code. Large assets that are byte-identical "
                "to installed runtime files are stored once. SOURCE_ASSETS.json records their original "
                "source paths, installed paths, sizes and SHA-256 hashes.\n\n"
                "Before rebuilding, run from this folder:\n"
                "  python herramientas/restaurar_fuente.py\n\n"
                "The tool checks every shared input before copying missing files. It never overwrites "
                "a changed source file. If you moved this folder, add --runtime followed by the game "
                "directory. Correctly restored assets can be reused without copying them again.\n\n"
                "The separate source ZIP on this release contains all source assets directly. "
                "Game components and portable music are unchanged. No network access is needed "
                "to restore from this installed copy.\n")
            bytes_member(output, prefix + "data/source/" + S.INSTRUCTIONS, instructions.encode("utf-8"))
    return {"shared_assets": len(shared), "shared_bytes": sum(row["bytes"] for row in shared.values())}


def prepare(root, candidate, output, *, candidate_sha256, source_sha, run_id, run_attempt,
            previous_version, notes):
    """All inputs must belong to the successful, independently verified Actions candidate."""
    root, candidate, output = Path(root).resolve(), Path(candidate).absolute(), Path(output).absolute()
    if (not re.fullmatch(r"[0-9a-f]{64}", candidate_sha256) or candidate.is_symlink()
            or not candidate.is_file() or C.digest(candidate) != candidate_sha256):
        raise ValueError("Candidate archive does not match its trusted SHA-256")
    if candidate.resolve().is_relative_to(root) or output.resolve().is_relative_to(root):
        raise ValueError("Candidate and output must be outside the clean source checkout")
    if output.exists() or output.is_symlink() or output.is_junction():
        raise FileExistsError("The release output must be a new directory")
    if not output.parent.is_dir() or any(p.is_symlink() or p.is_junction() for p in (output.parent, *output.parents)):
        raise ValueError("The release output parent must be an existing directory without links")
    if not isinstance(notes, str) or not notes.strip() or len(notes) > P.NOVEDADES_MAX:
        raise ValueError("Provide nonempty, reviewed English notes of at most 6000 characters")
    with zipfile.ZipFile(candidate) as archive:
        state, original, files, bridge = V.verify(
            archive, root, source_sha, run_id, run_attempt, previous_version)
        version = state["edition"]["version"]
        tag = "cheats-v" + version
        names = {kind: "PuertoBravo-" + tag + "-" + kind + ".zip"
                 for kind in ("windows-x64", "portable", "source")}
        # The only recursive cleanup is TemporaryDirectory's own fresh staging tree.
        with tempfile.TemporaryDirectory(prefix="puertobravo-release-", dir=output.parent) as temporary:
            stage = Path(temporary)
            source = stage / names["source"]
            source_inventory = source_zip(root, archive, source, stage, state, bridge, candidate_sha256)
            embedded_sources = {}
            for kind in ("windows-x64", "portable"):
                embedded_sources[kind] = runtime_zip(archive, files, original, source, source_inventory,
                                                      stage / names[kind], portable=kind == "portable")
            receipts = {kind: check_zip(stage / name, update=kind == "windows-x64")
                        for kind, name in names.items()}
            report = {"schema": 1, "published": False, "signed": False, "tag": tag,
                      "edition": state["edition"], "source_sha": source_sha,
                      "previous_version": previous_version, "notes": notes.strip(),
                      "run_id": str(run_id), "run_attempt": str(run_attempt),
                      "candidate_sha256": candidate_sha256, "assets": receipts,
                      "source_files": source_inventory, "embedded_sources": embedded_sources}
            (stage / "release-receipt.json").write_bytes(V.json_bytes(report))
            receipt_sha256 = C.digest(stage / "release-receipt.json")
            # Recheck absence immediately before the atomic directory rename.
            if output.exists() or output.is_symlink():
                raise FileExistsError("Release output appeared during packaging")
            stage.rename(output)
    return dict(report, receipt_sha256=receipt_sha256)


def _cambios(directory, report, previous, previous_sha256, stage):
    """Solo el núcleo de la edición comunitaria sirve de base. Nunca el ZIP portátil."""
    from herramientas import paquete_cambios as cambios
    if previous is None and previous_sha256 is None:
        return []
    if previous is None or not re.fullmatch(r"[0-9a-f]{64}", previous_sha256 or ""):
        raise ValueError("Missing previous update archive or SHA-256")
    version, desde = report["edition"]["version"], report["previous_version"]
    if A.clave_version(desde) < A.clave_version("1.8.10.1"):
        return []  # El cliente anterior solo entiende descargas completas.
    previous = Path(previous).absolute()
    if (previous.name != f"PuertoBravo-cheats-v{desde}-windows-x64.zip"
            or previous.is_symlink() or not previous.is_file() or C.digest(previous) != previous_sha256):
        raise ValueError("Invalid previous community update")
    with zipfile.ZipFile(previous) as archive:
        marker = json.loads(archive.read("data/" + E.MARCADOR))
        if marker != V.marker(desde, desde.rsplit(".", 1)[0]):
            raise ValueError("Unexpected previous community edition")
    core = report["assets"]["windows-x64"]
    name = cambios.nombre(desde, version)
    path = stage / name
    _, expanded = cambios.crear(previous, directory / core["file"], str(path), desde, version)
    if path.stat().st_size >= core["bytes"] * cambios.PARTE_MAXIMA:
        return []
    receipt = check_zip(path, update=True)
    url = f"https://github.com/{E.REPOSITORIO}/releases/download/{report['tag']}/{name}"
    E.url(url)
    return [{"desde": desde, "file": name, "sha256": receipt["sha256"], "size": receipt["bytes"],
             "extraido": expanded, "url": url, "espejos": {"github": url}}]


def sign(directory, *, receipt_sha256, previous_core=None, previous_sha256=None):
    """Sign only files already bound to a trusted preparation receipt; never overwrite."""
    directory = Path(directory).absolute()
    receipt_path = directory / "release-receipt.json"
    if (not directory.is_dir() or any(p.is_symlink() or p.is_junction() for p in (directory, *directory.parents))
            or receipt_path.is_symlink() or not receipt_path.is_file()
            or not re.fullmatch(r"[0-9a-f]{64}", receipt_sha256)
            or receipt_path.stat().st_size > 32 * 1024 * 1024 or C.digest(receipt_path) != receipt_sha256):
        raise ValueError("Release preparation receipt does not match its trusted SHA-256")
    report = json.loads(receipt_path.read_text(encoding="utf-8"))
    edition = report["edition"]
    version, base = edition["version"], edition["version_base"]
    if (report.get("schema") != 1 or report.get("signed") is not False
            or report.get("published") is not False or edition != V.marker(version, base)
            or not A.version_valida(version) or not A.version_valida(base)
            or not A.es_mas_nueva(version, V.MINIMUM_RELEASE)
            or not A.es_mas_nueva(version, report["previous_version"])
            or not re.fullmatch(r"[0-9a-f]{40}", report["source_sha"])):
        raise ValueError("Invalid release preparation identity")
    tag = "cheats-v" + version
    if report["tag"] != tag or set(report["assets"]) != {"windows-x64", "portable", "source"}:
        raise ValueError("Invalid release preparation assets")
    for kind, asset in report["assets"].items():
        expected_name = "PuertoBravo-" + tag + "-" + kind + ".zip"
        path = directory / expected_name
        if (asset["file"] != expected_name or path.is_symlink() or not path.is_file()
                or path.stat().st_size != asset["bytes"] or C.digest(path) != asset["sha256"]):
            raise ValueError("Prepared release package changed: " + kind)
    for name in ("version.json", "signed-receipt.json"):
        if (directory / name).exists() or (directory / name).is_symlink():
            raise FileExistsError("Signing output already exists")
    notes = report["notes"]
    if not isinstance(notes, str) or not notes.strip() or len(notes) > P.NOVEDADES_MAX:
        raise ValueError("Invalid reviewed release notes")
    with tempfile.TemporaryDirectory(prefix="puertobravo-sign-", dir=directory) as temporary:
        stage = Path(temporary)
        patches = _cambios(directory, report, previous_core, previous_sha256, stage)
        seed = signing_seed()
        core = report["assets"]["windows-x64"]
        url = "https://github.com/" + E.REPOSITORIO + "/releases/download/" + tag + "/" + core["file"]
        manifest = P.firmar({
            **({"parches": patches} if patches else {}),
            "edicion": E.ID, "version": version, "file": core["file"], "size": core["bytes"],
            "sha256": core["sha256"], "url": url, "espejos": {"github": url},
            "fecha": datetime.datetime.now(datetime.UTC).date().isoformat(),
            "novedades": notes, "novedades_por_idioma": {"en": notes}, "source_sha": report["source_sha"],
        }, seed)
        E.manifiesto(manifest)
        signature = base64.b64decode(manifest[A.CAMPO_FIRMA], validate=True)
        if not any(ed25519.verificar(bytes.fromhex(key), A.serializar_canonico(manifest), signature)
                   for key in E.CLAVES_PUBLICAS):
            raise ValueError("The release manifest did not verify")
        manifest_bytes = V.json_bytes(manifest)
        signed = {"schema": 1, "published": False, "signed": True, "tag": tag,
                  "source_sha": report["source_sha"], "preparation_sha256": receipt_sha256,
                  "manifest_sha256": V.sha(manifest_bytes), "public_key": ed25519.publica(seed).hex()}
        if patches:
            signed["parches"] = patches
        (stage / "version.json").write_bytes(manifest_bytes)
        (stage / "signed-receipt.json").write_bytes(V.json_bytes(signed))
        for name in (*(patch["file"] for patch in patches), "signed-receipt.json", "version.json"):
            if (directory / name).exists() or (directory / name).is_symlink():
                raise FileExistsError("Signing output appeared during signing")
            (stage / name).rename(directory / name)
    return signed


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="stage", required=True)
    prepare_parser = sub.add_parser("prepare")
    prepare_parser.add_argument("--candidate", required=True, type=Path)
    prepare_parser.add_argument("--candidate-sha256", required=True)
    prepare_parser.add_argument("--source-sha", required=True)
    prepare_parser.add_argument("--run-id", required=True)
    prepare_parser.add_argument("--run-attempt", required=True)
    prepare_parser.add_argument("--previous-version", required=True)
    prepare_parser.add_argument("--notes-file", required=True, type=Path)
    prepare_parser.add_argument("--output", required=True, type=Path)
    sign_parser = sub.add_parser("sign")
    sign_parser.add_argument("--directory", required=True, type=Path)
    sign_parser.add_argument("--receipt-sha256", required=True)
    sign_parser.add_argument("--previous-core", type=Path)
    sign_parser.add_argument("--previous-sha256")
    args = parser.parse_args(argv)
    if (os.environ.get("GITHUB_ACTIONS") != "true" or os.environ.get("GITHUB_REPOSITORY") != E.REPOSITORIO
            or os.name != "nt"):
        raise SystemExit("Release preparation requires the authorised GitHub Windows runner")
    try:
        if args.stage == "prepare":
            report = prepare(ROOT, args.candidate, args.output, candidate_sha256=args.candidate_sha256,
                             source_sha=args.source_sha, run_id=args.run_id, run_attempt=args.run_attempt,
                             previous_version=args.previous_version,
                             notes=args.notes_file.read_text(encoding="utf-8"))
        else:
            report = sign(args.directory, receipt_sha256=args.receipt_sha256,
                          previous_core=args.previous_core, previous_sha256=args.previous_sha256)
    except (OSError, ValueError, KeyError, zipfile.BadZipFile, subprocess.CalledProcessError) as error:
        # Never print environment contents, subprocess output or credential representations.
        print("Release preparation failed (" + type(error).__name__ + "). No release was published.", file=sys.stderr)
        return 1
    fields = ("published", "signed", "tag", "source_sha", "assets", "receipt_sha256", "manifest_sha256")
    print(json.dumps({k: report[k] for k in fields if k in report}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
