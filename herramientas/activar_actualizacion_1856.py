"""Activate only the reviewed 1.8.5.6 release, preserving and verifying rollback."""
import argparse
import json
import os
from pathlib import Path
import re
import sys
import time

from herramientas import firmar_activacion_1856 as F, publicar_release as P, verificar_release as V
from herramientas.github_activacion_1856 import Github, PREFIX, REPOSITORY
from juego import actualizador as A, edicion_comunidad as E

SOURCE = "5d52650dbe0c99f0ae2ecdf0a1a24c974984bed1"
RUN = "48979943942"
REPOSITORY_ID = "1473257834"
CANDIDATE_JOBS = ("Architecture and lint", "Unit tests and negative controls", "Focused gameplay checks",
                  "Focused updater checks", "Compile and verify a candidate artifact",
                  "Prepare verified manual release packages")
PUBLICATION_JOB = "Publish verified manual community release"
MAX_PROVENANCE_JOBS = 100
PUBLIC_ATTEMPTS = 16
PUBLIC_RETRY_SECONDS = 2
PUBLIC_WINDOW_SECONDS = 30
CANONICAL_ATTEMPTS = 41
CANONICAL_RETRY_SECONDS = 15
CANONICAL_WINDOW_SECONDS = 600
BRANCH = "release/activate-1.8.5.6"
MARKER = "[activate-updater-1.8.5.6]"
STABLE_ID = "469026240"
OLD_VERSION = "1.8.5.4"
OLD_ID = 865748763
OLD_BYTES = 3165
OLD_HASH = "a6011284282406128d6bbc3166609adbe3dcc31aef84bf0bb732a22139276474"
BACKUP = "version-backup-" + OLD_VERSION + "-" + OLD_HASH[:16] + ".json"
LIMITATION = ("These are manual-download packages. Automatic updates do not yet advertise 1.8.5.6; "
              "the existing cheats-stable channel and component releases remain unchanged.")
ACTIVE_NOTES = ("Automatic updates now advertise these verified 1.8.5.6 packages through the existing "
                "cheats-stable channel and community signing key. Existing local music remains protected.")
MANUAL_STATUS = ("Manual packages only. The cheats-stable channel is unchanged; "
                 "automatic updates do not yet advertise 1.8.5.6.")
ACTIVE_STATUS = "Automatic updates are enabled for 1.8.5.6. The established community signing key is unchanged."
ERRORS = (OSError, RuntimeError, ValueError, KeyError, A.ErrorActualizacion)
PROTECTED = {
    "componentes-backup-bf5973baa312c1b7.json": (863045927, 1829, "bf5973baa312c1b70e4f854e143b84c9d90cf3218b1fef8abd25e6ce74685880"),
    "componentes.json": (865786680, 1821, "aa3ccfeb639412c308859ac15e3843e8e31f02870852583d2f4ba64701d2eb05"),
    "comunidad.json": (831711679, 266, "35f90cf898fa873ada5914682e47cfafbfbd38cbbae40b60b261b108b5d794f2"),
    "phonon-model-q8-f5b769a942dab2a3.zip": (865785971, 95185031, "afd3e8d2421e21b59764a08fc068101cf396926da3c4ebbdf43f19d0e13b3329"),
    "PuertoBravo-cheats-v1.8.5.1-musica.zip": (865784629, 121810536, "b3dd06dd91abae76df62e7e6bb15c7a2dba537a73bcb8fe978fb5d45ed3ec088"),
    "PuertoBravo-cheats-v1.8.5.1-radio.zip": (865785485, 51077352, "49b74799698f545dd8a7c58a62ca8fab52dba7ff7d9546ca9e78d8800bedd220"),
    "version-backup-1.8.5.1-6b23bc0e4a6f8ecd.json": (863046071, 1474, "6b23bc0e4a6f8ecdef28cff846ddf63b597c7f2aa9511d83f2b5409b255194c5"),
    "version-backup-1.8.5.2-b7e07da4b67f150c.json": (864914102, 3029, "b7e07da4b67f150c1e7df8a130f7154a8bc23d818492aa729340ddf635767355"),
    "version-backup-1.8.5.3-d7097bc77f041cfa.json": (865368543, 2777, "d7097bc77f041cfa8b202a299f70b0d7f57a1e42b0da35f22272bd17d5953662"),
}


class StatusUpdateFailed(RuntimeError):
    pass


class TransitionFailed(RuntimeError):
    def __init__(self, restored, transition=None, rollback=None):
        self.restored = restored
        self.transition = transition or {}
        self.rollback = rollback or {}
        super().__init__("Stable transition failed; rollback verified: " + str(restored))


class PublicVerificationFailed(ValueError):
    def __init__(self, details):
        self.details = details
        super().__init__("The public stable download does not match the verified manifest")


def safe_error(error):
    details = {"error_type": re.sub(r"[^A-Za-z0-9_]", "", type(error).__name__)[:64] or "Error"}
    status = getattr(error, "status", None)
    if type(status) is int and 100 <= status <= 599:
        details["http_status"] = status
    if isinstance(error, PublicVerificationFailed):
        details.update(error.details)
    return details


def configuration(data):
    if (data.get("schema") != 1 or data.get("ready") is not True or data.get("remove_ambient_music") is not False
            or data.get("source_sha") != SOURCE or str(data.get("run_id")) != RUN
            or data.get("repository") != REPOSITORY or data.get("version") != P.VERSION):
        raise ValueError("The reviewed activation configuration is incomplete or different")
    candidate = P.positive(data.get("run_attempt", ""))
    publication = P.positive(data.get("publication_attempt", ""))
    if int(publication) < int(candidate):
        raise ValueError("Publication cannot precede the candidate attempt")
    P.positive(data.get("candidate_artifact_id", ""))
    P.hash_value(data.get("candidate_sha256"))
    P.hash_value(data.get("receipt_sha256"))
    P.hash_value(data.get("manual_notes_sha256"))
    P.hash_value(data.get("reviewed_notes_sha256"))
    ids = data.get("prepared_artifact_ids", {})
    if set(ids) != set(P.KINDS) | {"receipt"}:
        raise ValueError("All four prepared artifact identifiers are required")
    if len({P.positive(v) for v in ids.values()}) != 4:
        raise ValueError("Prepared artifact identifiers must be distinct")
    P.positive(data.get("release_id", ""))
    pins = data.get("release_assets", {})
    names = {P.RECEIPT, *("PuertoBravo-" + P.TAG + "-" + kind + ".zip" for kind in P.KINDS)}
    if not isinstance(pins, dict) or set(pins) != names:
        raise ValueError("All four reviewed publication asset pins are required")
    for pin in pins.values():
        if not isinstance(pin, dict):
            raise ValueError("Invalid reviewed publication pin")
        P.positive(pin.get("id", ""))
        if type(pin.get("bytes")) is not int or pin["bytes"] <= 0:
            raise ValueError("Invalid reviewed publication size")
        P.hash_value(pin.get("sha256"))
    if len({str(pin["id"]) for pin in pins.values()}) != 4:
        raise ValueError("Publication asset identities must be distinct")
    return data


def authorised_context(env, event):
    if (env.get("GITHUB_ACTIONS") != "true" or env.get("GITHUB_REPOSITORY") != REPOSITORY
            or env.get("GITHUB_REF") != "refs/heads/" + BRANCH or env.get("GITHUB_EVENT_NAME") != "push"
            or not re.fullmatch(r"[0-9a-f]{40}", env.get("GITHUB_SHA", ""))
            or event.get("head_commit", {}).get("id") != env["GITHUB_SHA"]
            or not event.get("head_commit", {}).get("message", "").startswith(MARKER)
            or event.get("repository", {}).get("full_name") != REPOSITORY
            or str(event.get("repository", {}).get("id")) != REPOSITORY_ID):
        raise ValueError("An explicitly marked push to the fixed activation branch is required")


def successful_jobs(api, ctx, required):
    """Comprueba una lista completa y acotada del intento, nunca sus alias posteriores."""
    path = (PREFIX + "/actions/runs/" + ctx["run_id"] + "/attempts/" + ctx["run_attempt"]
            + "/jobs?per_page=" + str(MAX_PROVENANCE_JOBS))
    result = api.json("GET", path)
    if not isinstance(result, dict):
        raise ValueError("The attempt job listing is not an object")
    total, jobs = result.get("total_count"), result.get("jobs")
    if (type(total) is not int or not 1 <= total <= MAX_PROVENANCE_JOBS
            or not isinstance(jobs, list) or len(jobs) != total):
        raise ValueError("The attempt job listing is incomplete or exceeds its bound")
    names, identities = {}, set()
    for job in jobs:
        if (not isinstance(job, dict) or not isinstance(job.get("name"), str) or not job["name"]
                or str(job.get("run_id")) != ctx["run_id"] or str(job.get("run_attempt")) != ctx["run_attempt"]
                or job.get("head_sha") != ctx["source_sha"]):
            raise ValueError("An Actions job does not match the exact attempt provenance")
        ident = P.positive(job.get("id", ""))
        if job["name"] in names or ident in identities:
            raise ValueError("The attempt contains ambiguous duplicate jobs")
        names[job["name"]] = job
        identities.add(ident)
    for name in required:
        job = names.get(name, {})
        if job.get("status") != "completed" or job.get("conclusion") != "success":
            raise ValueError("A required Actions job did not finish successfully")


def authenticate(api, cfg):
    configuration(cfg)
    ctx = {"source_sha": SOURCE, "run_id": RUN, "run_attempt": str(cfg["run_attempt"]),
           "repository_id": REPOSITORY_ID}
    candidate = P.authenticate_run(api, ctx)
    publication_ctx = dict(ctx, run_attempt=str(cfg["publication_attempt"]))
    same_attempt = publication_ctx["run_attempt"] == ctx["run_attempt"]
    publication = candidate if same_attempt else P.authenticate_run(api, publication_ctx)
    for run in (candidate, publication):
        if (run.get("status") != "completed"
                or not run.get("head_commit", {}).get("message", "").startswith(P.MARKER)):
            raise ValueError("The exact manual publication run must finish successfully first")
    if publication.get("conclusion") != "success":
        raise ValueError("The exact manual publication run must finish successfully first")
    successful_jobs(api, ctx, CANDIDATE_JOBS)
    successful_jobs(api, publication_ctx, (PUBLICATION_JOB,))
    P.authenticate_artifact(api, ctx, cfg["candidate_artifact_id"], cfg["candidate_sha256"],
                            "PuertoBravo-candidate-" + SOURCE + ".zip")
    return ctx


def active_notes(report):
    notes = report["notes"]
    if notes.count(LIMITATION) != 1:
        raise ValueError("Reviewed manual-only notes differ from the expected release")
    return notes.replace(LIMITATION, ACTIVE_NOTES)


def active_body(report, receipt_hash, manifest_hash):
    body = P.release_body(report, receipt_hash)
    if body.count(MANUAL_STATUS) != 1:
        raise ValueError("Unexpected original release status")
    return (body.replace(LIMITATION, ACTIVE_NOTES).replace(MANUAL_STATUS, ACTIVE_STATUS)
            + "\n<!-- puertobravo-auto-update " + manifest_hash + " " + receipt_hash + " -->")


def signed_manifest(raw, version):
    if not isinstance(raw, bytes) or len(raw) > A.MAX_MANIFIESTO:
        raise ValueError("Invalid manifest length")
    doc = json.loads(raw)
    if not isinstance(doc, dict) or doc.get("version") != version:
        raise ValueError("Unexpected signed version")
    A.verificar_firma(doc, claves=E.CLAVES_PUBLICAS)
    E.manifiesto(doc)
    E.url(doc.get("url", ""))
    return doc


def verify_old(raw):
    if len(raw) != OLD_BYTES or V.sha(raw) != OLD_HASH:
        raise ValueError("The stable predecessor differs from the reviewed manifest")
    return signed_manifest(raw, OLD_VERSION)


def verify_new(raw, report):
    doc = signed_manifest(raw, P.VERSION)
    core = report["assets"]["windows-x64"]
    url = "https://github.com/" + REPOSITORY + "/releases/download/" + P.TAG + "/" + core["file"]
    expected = {"edicion": E.ID, "version": P.VERSION, "file": core["file"], "size": core["bytes"],
                "sha256": core["sha256"], "url": url, "espejos": {"github": url},
                "novedades": active_notes(report), "novedades_por_idioma": {"en": active_notes(report)},
                "source_sha": SOURCE}
    if ({k: doc.get(k) for k in expected} != expected
            or set(doc) != set(expected) | {"fecha", A.CAMPO_FIRMA}
            or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", doc.get("fecha", ""))):
        raise ValueError("Signed manifest does not match the verified release")
    return doc


def read_asset(api, asset, expected=None):
    raw = api.download_bytes(asset["id"], max_bytes=A.MAX_MANIFIESTO)
    if len(raw) != asset.get("size") or asset.get("digest") not in (None, "sha256:" + V.sha(raw)):
        raise ValueError("Downloaded manifest differs from asset metadata")
    if expected is not None and raw != expected:
        raise ValueError("Downloaded manifest differs from verified bytes")
    return raw


def ensure_asset(api, release_id, directory, name, raw):
    assets = P.remote_assets(api, release_id)
    if name in assets:
        read_asset(api, assets[name], raw)
        return assets[name]
    path = directory / name
    if path.exists():
        if path.read_bytes() != raw:
            raise ValueError("Manifest staging file changed")
    else:
        path.write_bytes(raw)
    asset = api.upload(release_id, path)
    P.asset_matches(asset, name, {"bytes": len(raw), "sha256": V.sha(raw)})
    read_asset(api, asset, raw)
    return asset


def public_verified(api, name, raw, attempts=None):
    url = E.BASE_URL + name
    if name == "version.json":
        limit, interval, window = CANONICAL_ATTEMPTS, CANONICAL_RETRY_SECONDS, CANONICAL_WINDOW_SECONDS
    else:
        limit, interval, window = PUBLIC_ATTEMPTS, PUBLIC_RETRY_SECONDS, PUBLIC_WINDOW_SECONDS
    attempts = limit if attempts is None else attempts
    if type(attempts) is not int or not 1 <= attempts <= limit:
        raise ValueError("Invalid bounded public verification attempt limit")
    observed = {}
    last_error = {}
    deadline = time.monotonic() + window
    used = 0
    for attempt in range(attempts):
        if attempt and time.monotonic() >= deadline:
            break
        used += 1
        try:
            received = api.public_bytes(url, max_bytes=A.MAX_MANIFIESTO)
            observed = {"observed_sha256": V.sha(received), "observed_bytes": len(received)}
            last_error = {}
            if received == raw:
                return
        except (OSError, RuntimeError, ValueError) as error:
            last_error = safe_error(error)
        remaining = deadline - time.monotonic()
        if attempt + 1 < attempts and remaining > 0:
            time.sleep(min(interval, remaining))
    raise PublicVerificationFailed(dict(expected_sha256=V.sha(raw), attempts=used,
                                        retry_window_seconds=window,
                                        **observed, last_error=last_error))


def snapshot(assets):
    return {name: (a.get("id"), a.get("size"), a.get("digest"), a.get("state")) for name, a in assets.items()}


def unchanged(api, before, excluded):
    current = snapshot(P.remote_assets(api, STABLE_ID))
    for name, values in snapshot(before).items():
        if name not in excluded and current.get(name) != values:
            raise ValueError("An unrelated stable asset changed")


def rename(api, asset_id, name):
    return api.json("PATCH", PREFIX + "/releases/assets/" + str(asset_id), {"name": name})


def restore(api, old, pending_name, new_id, before, diagnostic=None):
    diagnostic = {} if diagnostic is None else diagnostic
    phase = "inspect-current"
    try:
        current = P.remote_assets(api, STABLE_ID)
        version = current.get("version.json")
        if version is not None and version["id"] != OLD_ID:
            if version["id"] != new_id or pending_name in current:
                raise ValueError("Unexpected current or pending identity during rollback")
            phase = "stage-new-name"
            rename(api, new_id, pending_name)
        phase = "inspect-predecessor"
        current = P.remote_assets(api, STABLE_ID)
        old_asset = current.get("version.json") or current.get(BACKUP)
        if old_asset is None or old_asset["id"] != OLD_ID:
            raise ValueError("The original predecessor is unavailable during rollback")
        phase = "verify-predecessor-api"
        verify_old(read_asset(api, old_asset, old))
        if old_asset["name"] != "version.json":
            phase = "restore-old-name"
            rename(api, OLD_ID, "version.json")
        phase = "verify-restored-identities"
        current = P.remote_assets(api, STABLE_ID)
        if current.get("version.json", {}).get("id") != OLD_ID:
            raise ValueError("The restored predecessor has an unexpected identity")
        phase = "verify-restored-api"
        verify_old(read_asset(api, current["version.json"], old))
        phase = "verify-restored-public"
        public_verified(api, "version.json", old)
        phase = "verify-protected-assets"
        unchanged(api, before, {"version.json", BACKUP, pending_name})
        diagnostic.update(phase="complete")
        return True
    except ERRORS as error:
        diagnostic.update(phase=phase, **safe_error(error))
        return False


def check_protected(api, protected=None):
    assets = P.remote_assets(api, STABLE_ID)
    for name, (ident, size, digest) in (PROTECTED if protected is None else protected).items():
        row = assets.get(name, {})
        if (row.get("id"), row.get("size"), row.get("digest"), row.get("state")) != (ident, size, "sha256:" + digest, "uploaded"):
            raise ValueError("Protected component metadata changed")
    return assets


def switch_stable(api, directory, raw, *, protected=None):
    stable = api.json("GET", PREFIX + "/releases/tags/cheats-stable")
    if str(stable.get("id")) != STABLE_ID or stable.get("draft") is not False:
        raise ValueError("Unexpected stable release")
    before = P.remote_assets(api, STABLE_ID)
    for name, (ident, size, digest) in (PROTECTED if protected is None else protected).items():
        a = before.get(name, {})
        if (a.get("id"), a.get("size"), a.get("digest")) != (ident, size, "sha256:" + digest):
            raise ValueError("Protected component metadata changed")
    pending_name = "version-pending-" + P.VERSION + "-" + V.sha(raw)[:16] + ".json"
    current = before.get("version.json")
    old_asset = before.get(BACKUP)
    if current is not None and current["id"] == OLD_ID:
        if old_asset is not None:
            raise ValueError("Unexpected duplicate predecessor backup")
        old_asset = current
    if old_asset is None or old_asset["id"] != OLD_ID:
        raise ValueError("The verified stable predecessor is unavailable")
    old = read_asset(api, old_asset)
    verify_old(old)
    if current is not None and current["id"] != OLD_ID:
        read_asset(api, current, raw)
        public_verified(api, "version.json", raw)
        unchanged(api, before, set())
        return {"stable_asset_id": current["id"], "backup_asset_id": OLD_ID, "resumed": True}
    if current is not None:
        public_verified(api, "version.json", old)
    else:
        public_verified(api, BACKUP, old)
    staged = ensure_asset(api, STABLE_ID, directory, pending_name, raw)
    public_verified(api, pending_name, raw)
    unchanged(api, before, set())
    fresh = P.remote_assets(api, STABLE_ID)
    if snapshot(fresh).get("version.json") != snapshot(before).get("version.json"):
        raise ValueError("Stable manifest changed before transition")
    if fresh.get(pending_name, {}).get("id") != staged["id"]:
        raise ValueError("Staged manifest changed before transition")
    phase = "rename-old"
    try:
        if current is not None:
            rename(api, OLD_ID, BACKUP)
        phase = "rename-new"
        rename(api, staged["id"], "version.json")
        phase = "verify-renamed-identities"
        after = P.remote_assets(api, STABLE_ID)
        if after.get("version.json", {}).get("id") != staged["id"] or after.get(BACKUP, {}).get("id") != OLD_ID:
            raise ValueError("Manifest rename did not complete")
        phase = "verify-new-api"
        read_asset(api, after["version.json"], raw)
        phase = "verify-backup-api"
        verify_old(read_asset(api, after[BACKUP], old))
        phase = "verify-new-public"
        public_verified(api, "version.json", raw)
        phase = "verify-backup-public"
        public_verified(api, BACKUP, old)
        phase = "verify-protected-assets"
        unchanged(api, before, {"version.json", BACKUP, pending_name})
    except ERRORS as error:
        transition = dict(phase=phase, **safe_error(error))
        rollback = {}
        restored = restore(api, old, pending_name, staged["id"], before, rollback)
        raise TransitionFailed(restored, transition, rollback) from None
    return {"stable_asset_id": staged["id"], "backup_asset_id": OLD_ID, "resumed": False}


def activate(api, cfg, directory, *, protected=None):
    ctx = authenticate(api, cfg)
    check_protected(api, protected)
    report, packages = P.verified_packages(directory, cfg["receipt_sha256"], ctx, cfg["candidate_sha256"])
    if (V.sha(report["notes"].encode("utf-8")) != cfg["manual_notes_sha256"]
            or V.sha(active_notes(report).encode("utf-8")) != cfg["reviewed_notes_sha256"]):
        raise ValueError("Release notes differ from the independently reviewed hashes")
    for kind, (name, expected) in zip((*P.KINDS, "receipt"), packages.items(), strict=True):
        P.authenticate_artifact(api, ctx, cfg["prepared_artifact_ids"][kind], expected["sha256"], name)
    release = api.json("GET", PREFIX + "/releases/tags/" + P.TAG)
    release_id = P.positive(release.get("id", ""))
    if (release_id != str(cfg["release_id"]) or release.get("draft") is not False or release.get("prerelease") is not False
            or release.get("target_commitish") != SOURCE or P.tag_commit(api) != SOURCE):
        raise ValueError("The exact versioned release is not published")
    latest = api.json("GET", PREFIX + "/releases/latest")
    if str(latest.get("id")) != release_id:
        raise ValueError("The intended manual release is no longer Latest")
    remote = P.remote_assets(api, release_id)
    if not set(packages) <= set(remote) or set(remote) - set(packages) - {"version.json", "activation-receipt.json"}:
        raise ValueError("Unexpected versioned release assets")
    for name, expected in packages.items():
        pin = cfg["release_assets"][name]
        if remote[name]["id"] != int(pin["id"]) or pin["bytes"] != expected["bytes"] or pin["sha256"] != expected["sha256"]:
            raise ValueError("Published assets differ from the reviewed identity pins")
        P.asset_matches(remote[name], name, expected)
        if api.download_hash(remote[name]["id"], expected["bytes"]) != expected["sha256"]:
            raise ValueError("Published package bytes differ from preparation")
    original = P.release_body(report, cfg["receipt_sha256"])
    existing = read_asset(api, remote["version.json"]) if "version.json" in remote else None
    if existing is not None:
        verify_new(existing, report)
    allowed_body = {original}
    if existing is not None:
        allowed_body.add(active_body(report, cfg["receipt_sha256"], V.sha(existing)))
    if release.get("body") not in allowed_body:
        raise ValueError("Release ownership or status differs from the reviewed preparation")
    F.sign(directory, receipt_sha256=cfg["receipt_sha256"], reviewed_notes=active_notes(report))
    generated = (directory / "version.json").read_bytes()
    verify_new(generated, report)
    raw = existing if existing is not None else generated
    # A previous valid manifest is reused across retries even if the signing date changed.
    versioned = ensure_asset(api, release_id, directory, "version.json", raw)
    read_asset(api, versioned, raw)
    result = switch_stable(api, directory, raw, protected=protected)
    body = active_body(report, cfg["receipt_sha256"], V.sha(raw))
    try:
        fresh = api.json("GET", PREFIX + "/releases/" + release_id)
        if fresh.get("body") not in allowed_body:
            raise ValueError("Release body changed during activation")
        if fresh.get("body") != body:
            api.json("PATCH", PREFIX + "/releases/" + release_id, {"body": body})
        if api.json("GET", PREFIX + "/releases/" + release_id).get("body") != body:
            raise ValueError("Visible release status could not be verified")
    except ERRORS:
        raise StatusUpdateFailed("Stable activation is verified; release status needs recovery") from None
    return dict(result, version=P.VERSION, source_sha=SOURCE, manual_run=RUN,
                run_attempt=ctx["run_attempt"], publication_attempt=str(cfg["publication_attempt"]),
                receipt_sha256=cfg["receipt_sha256"], manifest_sha256=V.sha(raw),
                automatic_updates=True, previous_manifest_sha256=OLD_HASH)


def result_receipt(result):
    """Persist only public identities and bounded diagnostics, including failures."""
    result = {"version": P.VERSION, "source_sha": SOURCE, "manual_run": RUN, **result}
    try:
        path = Path(os.environ["RUNNER_TEMP"]) / "release-activation-result.json"
        path.write_bytes(V.json_bytes(result))
    except (OSError, KeyError):
        print(json.dumps({"receipt_written": False, "automatic_updates": result.get("automatic_updates")}),
              file=sys.stderr)
        return False
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("plan", "activate"))
    parser.add_argument("--directory", type=Path)
    args = parser.parse_args()
    attempts = {}
    try:
        event = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text(encoding="utf-8"))
        authorised_context(os.environ, event)
        cfg = configuration(json.loads((P.ROOT / "docs/release-activation-1.8.5.6.json").read_text(encoding="utf-8")))
        attempts = {key: str(cfg[key]) for key in ("run_attempt", "publication_attempt")}
        api = Github(os.environ.get("GH_TOKEN", ""))
        authenticate(api, cfg)
        if args.stage == "plan":
            release = api.json("GET", PREFIX + "/releases/tags/" + P.TAG)
            if release.get("draft") is not False or release.get("target_commitish") != SOURCE:
                raise ValueError("The intended manual release is not published")
            P.emit_outputs({"artifact_ids": ",".join(str(cfg["prepared_artifact_ids"][k]) for k in (*P.KINDS, "receipt")),
                            "manual_run": RUN})
        else:
            result = activate(api, cfg, args.directory)
            saved = result_receipt(result)
            print(json.dumps(result, indent=2))
            if not saved:
                return 1
        return 0
    except TransitionFailed as error:
        result = {**attempts, "automatic_updates": False if error.restored else None,
                  "rollback_verified": error.restored, "transition": error.transition, "rollback": error.rollback}
        result_receipt(result)
        print(json.dumps(result), file=sys.stderr)
        return 1
    except StatusUpdateFailed as error:
        result = {**attempts, "automatic_updates": True, "release_status_verified": False,
                  "phase": "update-release-status", **safe_error(error)}
        result_receipt(result)
        print(json.dumps(result), file=sys.stderr)
        return 1
    except ERRORS as error:
        result = {**attempts, "automatic_updates": None, "phase": "activation-preflight-or-verification", **safe_error(error)}
        result_receipt(result)
        print(json.dumps(result), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
