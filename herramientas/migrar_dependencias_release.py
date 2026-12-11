"""Migrate pinned build/music dependencies without deleting releases or rotating keys."""
import argparse
import copy
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import tempfile
import time
import urllib.request
import zipfile

from herramientas import candidato_ci as C, preparar_release as S, publicar as F
from herramientas import publicar_release as P, verificar_release as V
from herramientas import activar_actualizacion as X
from herramientas.github_publicacion import Github, PREFIX, REPOSITORY, _read
from juego import actualizador as A, componentes as CO, edicion_comunidad as E

REPOSITORY_ID = "1473257834"
BRANCH = "release/migrate-dependencies"
MARKER = "[migrate-release-dependencies]"
STABLE_ID = 469026240
SOURCE = {
    "release_id": 478134911, "tag": "cheats-v1.8.5.3",
    "source_sha": "d9916d0242ed58125866e5c4771d886964a0a0a6",
    "id": 865318996, "file": "PuertoBravo-cheats-v1.8.5.3-source.zip",
    "bytes": 887704004, "sha256": "6cd20dd24972a2b994b0dbe754e6dd3c50c6be883bf6555b5281b79841784e1e",
}
MUSIC = (
    {"component": "community-music-musica", "tipo": "musica", "id": 863044429,
     "release_id": 477506958, "tag": "cheats-v1.8.5.1",
     "file": "PuertoBravo-cheats-v1.8.5.1-musica.zip", "bytes": 121810536,
     "sha256": "b3dd06dd91abae76df62e7e6bb15c7a2dba537a73bcb8fe978fb5d45ed3ec088"},
    {"component": "community-music-radio", "tipo": "radio", "id": 863045314,
     "release_id": 477506958, "tag": "cheats-v1.8.5.1",
     "file": "PuertoBravo-cheats-v1.8.5.1-radio.zip", "bytes": 51077352,
     "sha256": "49b74799698f545dd8a7c58a62ca8fab52dba7ff7d9546ca9e78d8800bedd220"},
)
OLD = {"id": 863045927, "file": "componentes.json", "bytes": 1829,
       "sha256": "bf5973baa312c1b70e4f854e143b84c9d90cf3218b1fef8abd25e6ce74685880"}
COMMUNITY = {"id": 831711679, "file": "comunidad.json", "bytes": 266,
             "sha256": "35f90cf898fa873ada5914682e47cfafbfbd38cbbae40b60b261b108b5d794f2"}
LICENSE_MEMBER = "data/phonon/LICENCIA.txt"
LICENSE_BLOB = "2a02fb7332caa826c4938cc344ca8d7aca732afb"
RECEIPT = "migration-receipt.json"
ORIGINAL = "componentes-original.json"
BACKUP = "componentes-backup-" + OLD["sha256"][:16] + ".json"
ERRORS = (OSError, RuntimeError, ValueError, KeyError, TypeError, zipfile.BadZipFile, A.ErrorActualizacion)


def url(tag, name):
    return "https://github.com/" + REPOSITORY + "/releases/download/" + tag + "/" + name


def checked_file(path, pin):
    path = Path(path)
    if path.is_symlink() or not path.is_file() or path.stat().st_size != pin["bytes"] or C.digest(path) != pin["sha256"]:
        raise ValueError("A pinned dependency differs from its reviewed bytes")


def metadata(asset, pin):
    P.asset_matches(asset, pin["file"], pin)
    if asset["id"] != pin["id"]:
        raise ValueError("The source asset identity changed")


def source_release(api, pin):
    release = api.json("GET", PREFIX + "/releases/" + str(pin["release_id"]))
    if (release.get("id") != pin["release_id"] or release.get("tag_name") != pin["tag"]
            or release.get("draft") is not False or release.get("prerelease") is not False):
        raise ValueError("The pinned source release is not published")
    if pin is SOURCE:
        ref = api.json("GET", PREFIX + "/git/ref/tags/" + pin["tag"]).get("object", {})
        if ref.get("type") != "commit" or ref.get("sha") != pin["source_sha"]:
            raise ValueError("The source tag does not resolve directly to its reviewed commit")
    assets = P.remote_assets(api, pin["release_id"])
    metadata(assets.get(pin["file"], {}), pin)


def download_file(api, pin, destination):
    """Stream through the reviewed transport: API credentials never follow redirects."""
    source_release(api, pin)
    digest, size = hashlib.sha256(), 0
    with api._download_response(api._asset_request(pin["id"])) as response, Path(destination).open("xb") as output:
        while block := _read(response, 1024 * 1024):
            size += len(block)
            if size > pin["bytes"]:
                raise ValueError("The source dependency exceeds its pinned size")
            output.write(block)
            digest.update(block)
    if size != pin["bytes"] or digest.hexdigest() != pin["sha256"]:
        raise ValueError("The downloaded dependency does not match its pin")


def old_manifest(raw):
    if len(raw) != OLD["bytes"] or V.sha(raw) != OLD["sha256"]:
        raise ValueError("The predecessor component manifest changed")
    doc = json.loads(raw)
    A.verificar_firma(doc, claves=E.CLAVES_PUBLICAS)
    E.manifiesto(doc)
    rows = doc.get("componentes")
    if not isinstance(rows, list) or len(rows) != len(MUSIC):
        raise ValueError("The reviewed component catalog changed")
    for row, pin in zip(rows, MUSIC, strict=True):
        expected = {"id": pin["component"], "tipo": pin["tipo"], "version": 1,
                    "file": pin["file"], "size": pin["bytes"], "sha256": pin["sha256"],
                    "url": url(pin["tag"], pin["file"]), "espejos": {"github": url(pin["tag"], pin["file"])}}
        if any(row.get(k) != v for k, v in expected.items()):
            raise ValueError("A reviewed music component changed")
    return doc


def model_archive(source, directory):
    """Retain the authenticated model, its complete original licence and provenance."""
    directory = Path(directory)
    model = directory / "model.q8.gguf"
    seed = C.seed_model(source, model, SOURCE["bytes"], SOURCE["sha256"])
    with zipfile.ZipFile(source) as archive:
        members = V.members(archive)
        if C.MODEL_MEMBER not in members or LICENSE_MEMBER not in members or S.SOURCE_IDENTITY not in members:
            raise ValueError("The source archive lacks model provenance or attribution")
        if members[LICENSE_MEMBER].file_size > 128 * 1024 or members[S.SOURCE_IDENTITY].file_size > 64 * 1024:
            raise ValueError("Oversized source attribution")
        identity = json.loads(archive.read(members[S.SOURCE_IDENTITY]))
        if (identity.get("source_sha") != SOURCE["source_sha"]
                or identity.get("edition", {}).get("edicion") != E.ID):
            raise ValueError("The authenticated source identity differs from its release")
        licence = archive.read(members[LICENSE_MEMBER])
    blob = hashlib.sha1(b"blob " + str(len(licence)).encode("ascii") + b"\0" + licence).hexdigest()
    if blob != LICENSE_BLOB:
        raise ValueError("The original model licence changed")
    provenance = {"schema": 1, "source": SOURCE, "model": {"file": C.MODEL_MEMBER, "bytes": seed["bytes"],
                  "sha256": seed["sha256"]}, "licence": {"file": LICENSE_MEMBER, "bytes": len(licence),
                  "sha256": V.sha(licence), "git_blob": LICENSE_BLOB},
                  "changes": "Model and licence bytes are unchanged; repackaged as an independent build seed."}
    name = "phonon-model-q8-" + seed["sha256"][:16] + ".zip"
    with zipfile.ZipFile(directory / name, "x", zipfile.ZIP_STORED) as target:
        for member, value in ((LICENSE_MEMBER, licence), ("MODEL_SOURCE.json", V.json_bytes(provenance))):
            target.writestr(zipfile.ZipInfo(member), value)
        info = zipfile.ZipInfo(C.MODEL_MEMBER)
        with target.open(info, "w", force_zip64=True) as stream, model.open("rb") as original:
            shutil.copyfileobj(original, stream, length=1024 * 1024)
    model.unlink()
    return {"file": name, "bytes": (directory / name).stat().st_size,
            "sha256": C.digest(directory / name), "model": provenance["model"], "licence": provenance["licence"]}


def prepare(api, directory):
    """Read-only preparation; no signing credential or release mutation is used."""
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=False)
    # Avoid accumulating a partial archive on an obviously insufficient runner.
    if shutil.disk_usage(directory).free < SOURCE["bytes"] + sum(x["bytes"] for x in MUSIC) + 3 * C.MODEL_LIMIT:
        raise OSError("Insufficient runner disk space for verified dependency preparation")
    stable = api.json("GET", PREFIX + "/releases/tags/cheats-stable")
    if stable.get("id") != STABLE_ID or stable.get("draft") is not False:
        raise ValueError("Unexpected stable release")
    assets = P.remote_assets(api, STABLE_ID)
    current = assets.get(OLD["file"])
    old_asset = current if current is not None and current.get("id") == OLD["id"] else assets.get(BACKUP)
    if old_asset is None or old_asset.get("id") != OLD["id"]:
        raise ValueError("The original component asset is unavailable")
    raw = X.read_asset(api, old_asset)
    old_manifest(raw)
    (directory / ORIGINAL).write_bytes(raw)
    for pin in MUSIC:
        download_file(api, pin, directory / pin["file"])
    with tempfile.TemporaryDirectory(prefix="dependency-source-", dir=directory) as temp:
        source = Path(temp) / SOURCE["file"]
        download_file(api, SOURCE, source)
        model = model_archive(source, directory)
    receipt = {"schema": 1, "source": SOURCE, "components_predecessor": OLD,
               "music": list(MUSIC), "seed": model, "signed": False, "published": False}
    (directory / RECEIPT).write_bytes(V.json_bytes(receipt))
    return receipt


def configuration(cfg):
    if (not isinstance(cfg, dict) or cfg.get("schema") != 1 or cfg.get("ready") is not True or cfg.get("repository") != REPOSITORY
            or cfg.get("source") != SOURCE or cfg.get("music") != list(MUSIC) or cfg.get("components_predecessor") != OLD):
        raise ValueError("The reviewed migration configuration is disabled or differs")
    P.hash_value(cfg.get("receipt_sha256"))
    seed = cfg.get("seed", {})
    if (not isinstance(seed, dict) or not re.fullmatch(r"phonon-model-q8-[0-9a-f]{16}\.zip", seed.get("file", ""))
            or not 0 < int(P.positive(seed.get("bytes", ""))) <= 2 * C.MODEL_LIMIT):
        raise ValueError("The reviewed seed archive is missing")
    P.hash_value(seed.get("sha256"))
    model, licence = seed.get("model", {}), seed.get("licence", {})
    if (not isinstance(model, dict) or not isinstance(licence, dict)
            or model.get("file") != C.MODEL_MEMBER or licence.get("file") != LICENSE_MEMBER
            or licence.get("git_blob") != LICENSE_BLOB
            or not 4 <= int(P.positive(model.get("bytes", ""))) <= C.MODEL_LIMIT
            or not 0 < int(P.positive(licence.get("bytes", ""))) <= 128 * 1024):
        raise ValueError("The reviewed seed model or licence identity is incomplete")
    P.hash_value(model.get("sha256"))
    P.hash_value(licence.get("sha256"))
    activation = cfg.get("activation", {})
    if not isinstance(activation, dict):
        raise ValueError("The completed activation identity is missing")
    for name in ("run_id", "run_attempt", "release_id"):
        P.positive(activation.get(name, ""))
    for name in ("head_sha", "source_sha"):
        if not re.fullmatch(r"[0-9a-f]{40}", activation.get(name, "")):
            raise ValueError("The completed activation identity is missing")
    pin = activation.get("manifest", {})
    if not isinstance(pin, dict):
        raise ValueError("The completed activation manifest is missing")
    P.positive(pin.get("id", ""))
    P.positive(pin.get("bytes", ""))
    P.hash_value(pin.get("sha256"))
    if pin.get("file") != "version.json":
        raise ValueError("The activation manifest must be canonical")
    return cfg


def authorised_context(env, event):
    if (env.get("GITHUB_ACTIONS") != "true" or env.get("GITHUB_REPOSITORY") != REPOSITORY
            or env.get("GITHUB_REF") != "refs/heads/" + BRANCH or env.get("GITHUB_EVENT_NAME") != "push"
            or not re.fullmatch(r"[0-9a-f]{40}", env.get("GITHUB_SHA", ""))
            or event.get("head_commit", {}).get("id") != env["GITHUB_SHA"]
            or not event.get("head_commit", {}).get("message", "").startswith(MARKER)
            or str(event.get("repository", {}).get("id")) != REPOSITORY_ID
            or event.get("repository", {}).get("full_name") != REPOSITORY):
        raise ValueError("A reviewed marked push on the fixed migration branch is required")


def public_exact(api, name, raw, *, canonical=False):
    attempts, interval, window = (41, 15, 600) if canonical else (16, 2, 30)
    deadline, used, observed, error = time.monotonic() + window, 0, {}, {}
    for attempt in range(attempts):
        if attempt and time.monotonic() >= deadline:
            break
        used += 1
        try:
            received = api.public_bytes(E.BASE_URL + name, max_bytes=A.MAX_MANIFIESTO)
            observed = {"observed_sha256": V.sha(received), "observed_bytes": len(received)}
            error = {}
            if received == raw:
                return
        except (OSError, RuntimeError, ValueError) as exc:
            error = X.safe_error(exc)
        remaining = deadline - time.monotonic()
        if attempt + 1 < attempts and remaining > 0:
            time.sleep(min(interval, remaining))
    raise X.PublicVerificationFailed({"expected_sha256": V.sha(raw), "attempts": used,
                                      "retry_window_seconds": window, **observed, "last_error": error})


def activation_complete(api, cfg):
    a = cfg["activation"]
    run = api.json("GET", PREFIX + "/actions/runs/" + str(a["run_id"]))
    if (run.get("status") != "completed" or run.get("conclusion") != "success"
            or run.get("head_sha") != a["head_sha"] or str(run.get("run_attempt")) != str(a["run_attempt"])
            or run.get("head_branch") != "release/activate-1.8.5.4" or run.get("event") != "push"
            or str(run.get("repository", {}).get("id")) != REPOSITORY_ID
            or str(run.get("head_repository", {}).get("id")) != REPOSITORY_ID):
        raise ValueError("The reviewed 1.8.5.4 activation has not completed")
    release = api.json("GET", PREFIX + "/releases/tags/cheats-v1.8.5.4")
    latest = api.json("GET", PREFIX + "/releases/latest")
    ref = api.json("GET", PREFIX + "/git/ref/tags/cheats-v1.8.5.4").get("object", {})
    if (release.get("id") != a["release_id"] or latest.get("id") != a["release_id"]
            or release.get("draft") is not False or release.get("prerelease") is not False
            or ref.get("type") != "commit" or ref.get("sha") != a["source_sha"]):
        raise ValueError("The reviewed 1.8.5.4 publication changed")
    stable = api.json("GET", PREFIX + "/releases/tags/cheats-stable")
    if stable.get("id") != STABLE_ID or stable.get("draft") is not False:
        raise ValueError("Unexpected stable release")
    assets = P.remote_assets(api, STABLE_ID)
    for pin in (a["manifest"], COMMUNITY):
        metadata(assets.get(pin["file"], {}), pin)
        raw = X.read_asset(api, assets[pin["file"]])
        if len(raw) != pin["bytes"] or V.sha(raw) != pin["sha256"]:
            raise ValueError("A protected stable manifest changed")
        doc = json.loads(raw)
        A.verificar_firma(doc, claves=E.CLAVES_PUBLICAS)
        E.manifiesto(doc)
        if pin is a["manifest"] and (doc.get("version") != "1.8.5.4" or doc.get("source_sha") != a["source_sha"]):
            raise ValueError("The active game manifest differs from the completed release")
        public_exact(api, pin["file"], raw, canonical=pin is a["manifest"])


def verified_preparation(directory, cfg):
    directory = Path(directory)
    checked_file(directory / RECEIPT, {"bytes": (directory / RECEIPT).stat().st_size, "sha256": cfg["receipt_sha256"]})
    receipt = json.loads((directory / RECEIPT).read_bytes())
    if (receipt.get("schema") != 1 or receipt.get("source") != SOURCE
            or receipt.get("components_predecessor") != OLD or receipt.get("music") != list(MUSIC)
            or receipt.get("signed") is not False or receipt.get("published") is not False
            or receipt.get("seed") != cfg["seed"]):
        raise ValueError("Prepared provenance differs from the reviewed plan")
    checked_file(directory / ORIGINAL, OLD)
    old_manifest((directory / ORIGINAL).read_bytes())
    pins = [*MUSIC, receipt["seed"]]
    for pin in pins:
        checked_file(directory / pin["file"], pin)
    with tempfile.TemporaryDirectory(prefix="seed-recheck-") as temp:
        seed = C.seed_model(directory / receipt["seed"]["file"], Path(temp) / "model", receipt["seed"]["bytes"], receipt["seed"]["sha256"])
        if seed["bytes"] != receipt["seed"]["model"]["bytes"] or seed["sha256"] != receipt["seed"]["model"]["sha256"]:
            raise ValueError("The prepared model differs from its authenticated source")
    with zipfile.ZipFile(directory / receipt["seed"]["file"]) as archive:
        if set(V.members(archive)) != {C.MODEL_MEMBER, LICENSE_MEMBER, "MODEL_SOURCE.json"}:
            raise ValueError("Unexpected seed archive contents")
        licence = archive.read(LICENSE_MEMBER)
        provenance = json.loads(archive.read("MODEL_SOURCE.json"))
        if (V.sha(licence) != receipt["seed"]["licence"]["sha256"] or provenance.get("source") != SOURCE
                or provenance.get("model") != receipt["seed"]["model"] or provenance.get("licence") != receipt["seed"]["licence"]):
            raise ValueError("The prepared seed attribution differs")
    return receipt


def new_manifest(old):
    doc = copy.deepcopy(old_manifest(old))
    for row in doc["componentes"]:
        link = E.BASE_URL + row["file"]
        row["url"], row["espejos"]["github"] = link, link
    doc.pop(A.CAMPO_FIRMA, None)
    signed = F.firmar(doc, S.signing_seed())
    A.verificar_firma(signed, claves=E.CLAVES_PUBLICAS)
    E.manifiesto(signed)
    for row in signed["componentes"]:
        item = CO.Componente(row, E.BASE_URL + OLD["file"], "github", origen="comunidad")
        if item.urls != [E.BASE_URL + row["file"]]:
            raise ValueError("The native component resolver did not select the stable copy")
    return V.json_bytes(signed)


def ensure_file(api, directory, pin):
    assets = P.remote_assets(api, STABLE_ID)
    asset = assets.get(pin["file"])
    if asset is None:
        checked_file(Path(directory) / pin["file"], pin)
        asset = api.upload(STABLE_ID, Path(directory) / pin["file"])
    P.asset_matches(asset, pin["file"], pin)
    if api.download_hash(asset["id"], pin["bytes"]) != pin["sha256"]:
        raise ValueError("The uploaded immutable asset differs from its prepared bytes")
    # Verify its actual unauthenticated canonical route too, streaming without a token.
    request = urllib.request.Request(E.BASE_URL + pin["file"], headers={"User-Agent": "PuertoBravo-dependency-verifier"})
    digest, size = hashlib.sha256(), 0
    with api._download_response(request) as response:
        while block := _read(response, 1024 * 1024):
            size += len(block)
            if size > pin["bytes"]:
                raise ValueError("Oversized public dependency")
            digest.update(block)
    if size != pin["bytes"] or digest.hexdigest() != pin["sha256"]:
        raise ValueError("The public immutable dependency differs")
    return asset


def protected(api, before, excluded):
    current = X.snapshot(P.remote_assets(api, STABLE_ID))
    for name, identity in X.snapshot(before).items():
        if name not in excluded and current.get(name) != identity:
            raise ValueError("An unrelated stable asset changed")


def restore(api, before, old, pending, new_id, detail):
    phase = "inspect-current"
    try:
        assets = P.remote_assets(api, STABLE_ID)
        current = assets.get(OLD["file"])
        if current is not None and current["id"] != OLD["id"]:
            if current["id"] != new_id or pending in assets:
                raise ValueError("Unexpected component identity during rollback")
            phase = "stage-new"
            X.rename(api, new_id, pending)
        assets = P.remote_assets(api, STABLE_ID)
        original = assets.get(OLD["file"]) or assets.get(BACKUP)
        if original is None or original["id"] != OLD["id"]:
            raise ValueError("The original component manifest is unavailable")
        phase = "verify-original"
        old_manifest(X.read_asset(api, original, old))
        if original["name"] != OLD["file"]:
            phase = "rename-original"
            X.rename(api, OLD["id"], OLD["file"])
        phase = "verify-restored"
        assets = P.remote_assets(api, STABLE_ID)
        if assets.get(OLD["file"], {}).get("id") != OLD["id"]:
            raise ValueError("The restored component identity differs")
        old_manifest(X.read_asset(api, assets[OLD["file"]], old))
        phase = "verify-restored-public"
        public_exact(api, OLD["file"], old, canonical=True)
        phase = "verify-protected"
        protected(api, before, {OLD["file"], BACKUP, pending})
        detail.update(phase="complete")
        return True
    except ERRORS as exc:
        detail.update(phase=phase, **X.safe_error(exc))
        return False


def switch_components(api, directory, raw, old):
    before = P.remote_assets(api, STABLE_ID)
    current, original = before.get(OLD["file"]), before.get(BACKUP)
    if current is not None and current["id"] == OLD["id"]:
        if original is not None:
            raise ValueError("Duplicate predecessor identity")
        original = current
    if original is None or original.get("id") != OLD["id"]:
        raise ValueError("The pinned original component manifest is unavailable")
    old_manifest(X.read_asset(api, original, old))
    pending = "componentes-pending-" + V.sha(raw)[:16] + ".json"
    if current is not None and current["id"] != OLD["id"]:
        X.read_asset(api, current, raw)
        public_exact(api, OLD["file"], raw, canonical=True)
        protected(api, before, set())
        return {"component_asset_id": current["id"], "backup_asset_id": OLD["id"], "resumed": True}
    public_exact(api, original["name"], old, canonical=original["name"] == OLD["file"])
    staged = X.ensure_asset(api, STABLE_ID, Path(directory), pending, raw)
    public_exact(api, pending, raw)
    protected(api, before, set())
    fresh = P.remote_assets(api, STABLE_ID)
    if (X.snapshot(fresh).get(OLD["file"]) != X.snapshot(before).get(OLD["file"])
            or fresh.get(pending, {}).get("id") != staged["id"]):
        raise ValueError("The component identities changed before transition")
    phase = "rename-old"
    try:
        if current is not None:
            X.rename(api, OLD["id"], BACKUP)
        phase = "rename-new"
        X.rename(api, staged["id"], OLD["file"])
        phase = "verify-identities"
        after = P.remote_assets(api, STABLE_ID)
        if after.get(OLD["file"], {}).get("id") != staged["id"] or after.get(BACKUP, {}).get("id") != OLD["id"]:
            raise ValueError("The component rename did not complete")
        phase = "verify-api"
        X.read_asset(api, after[OLD["file"]], raw)
        old_manifest(X.read_asset(api, after[BACKUP], old))
        phase = "verify-public"
        public_exact(api, OLD["file"], raw, canonical=True)
        phase = "verify-backup"
        public_exact(api, BACKUP, old)
        phase = "verify-protected"
        protected(api, before, {OLD["file"], BACKUP, pending})
    except ERRORS as exc:
        transition, rollback = {"phase": phase, **X.safe_error(exc)}, {}
        restored = restore(api, before, old, pending, staged["id"], rollback)
        raise X.TransitionFailed(restored, transition, rollback) from None
    return {"component_asset_id": staged["id"], "backup_asset_id": OLD["id"], "resumed": False}


def migrate(api, cfg, directory):
    configuration(cfg)
    receipt = verified_preparation(directory, cfg)
    activation_complete(api, cfg)
    old = (Path(directory) / ORIGINAL).read_bytes()
    raw = new_manifest(old)
    before = P.remote_assets(api, STABLE_ID)
    immutable = {}
    for pin in [*MUSIC, receipt["seed"]]:
        immutable[pin["file"]] = ensure_file(api, directory, pin)["id"]
    protected(api, before, set())
    activation_complete(api, cfg)
    result = switch_components(api, directory, raw, old)
    result.update(schema=1, migrated=True, deleted=False, receipt_sha256=cfg["receipt_sha256"],
                  component_sha256=V.sha(raw), immutable_assets=immutable, seed=receipt["seed"])
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("check", "prepare", "migrate"))
    parser.add_argument("--directory", type=Path, default=Path("prepared-dependencies"))
    parser.add_argument("--config", type=Path, default=Path("docs/release-dependency-migration.json"))
    args = parser.parse_args(argv)
    phase = args.stage
    try:
        event = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text(encoding="utf-8"))
        authorised_context(os.environ, event)
        cfg = configuration(json.loads(args.config.read_text(encoding="utf-8")))
        api = Github(os.environ.get("GH_TOKEN", ""))
        if args.stage == "check":
            activation_complete(api, cfg)
            result = {"ready": True}
        elif args.stage == "prepare":
            result = prepare(api, args.directory)
            verified_preparation(args.directory, cfg)
        else:
            result = migrate(api, cfg, args.directory)
    except X.TransitionFailed as exc:
        result = {"migrated": False, "rollback_verified": exc.restored,
                  "transition": exc.transition, "rollback": exc.rollback}
    except ERRORS as exc:
        result = {"migrated": False, "phase": phase, **X.safe_error(exc)}
    Path("dependency-result.json").write_bytes(V.json_bytes(result))
    print(json.dumps(result, indent=2))
    return 0 if result.get("ready") or result.get("migrated") or result.get("schema") == 1 and args.stage == "prepare" else 1


if __name__ == "__main__":
    raise SystemExit(main())
