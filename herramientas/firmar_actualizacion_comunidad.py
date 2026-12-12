"""Sign reviewed release notes and packages with the established community key."""
import base64
import datetime
import json
from pathlib import Path
import re
import tempfile

from herramientas import preparar_release as S, candidato_ci as C, publicar as P, verificar_release as V
from juego import actualizador as A, ed25519, edicion_comunidad as E


def sign(directory, *, receipt_sha256, reviewed_notes=None):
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
    notes = report["notes"] if reviewed_notes is None else reviewed_notes
    if not isinstance(notes, str) or not notes.strip() or len(notes) > P.NOVEDADES_MAX:
        raise ValueError("Invalid reviewed release notes")
    seed = S.signing_seed()
    core = report["assets"]["windows-x64"]
    url = "https://github.com/" + E.REPOSITORIO + "/releases/download/" + tag + "/" + core["file"]
    manifest = P.firmar({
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
              "manifest_sha256": V.sha(manifest_bytes), "public_key": ed25519.publica(seed).hex(),
              "notes_sha256": V.sha(notes.encode("utf-8"))}
    with tempfile.TemporaryDirectory(prefix="puertobravo-sign-", dir=directory) as temporary:
        stage = Path(temporary)
        (stage / "version.json").write_bytes(manifest_bytes)
        (stage / "signed-receipt.json").write_bytes(V.json_bytes(signed))
        for name in ("signed-receipt.json", "version.json"):
            if (directory / name).exists() or (directory / name).is_symlink():
                raise FileExistsError("Signing output appeared during signing")
            (stage / name).rename(directory / name)
    return signed


