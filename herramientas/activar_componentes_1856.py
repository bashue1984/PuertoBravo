"""Activate reviewed .6 feeds; retire only the ambient music catalog entry."""
import argparse
import copy
import json
import os
from pathlib import Path
import time

from herramientas import activar_actualizacion_1856 as X
from herramientas import preparar_release as S, publicar as F, publicar_release as P, verificar_release as V
from herramientas.github_publicacion import Github, REPOSITORY
from juego import actualizador as A, componentes as CO, edicion_comunidad as E

STABLE_ID = X.STABLE_ID
OLD = {"id": 865786680, "file": "componentes.json", "bytes": 1821,
       "sha256": "aa3ccfeb639412c308859ac15e3843e8e31f02870852583d2f4ba64701d2eb05"}
BACKUP = "componentes-backup-" + OLD["sha256"][:16] + ".json"
RECEIPT = "activation-receipt.json"
REMOVE = "community-music-musica"
KEEP = "community-music-radio"
RADIO = {
    "id": "community-music-radio",
    "tipo": "radio",
    "version": 1,
    "nombre": "Community radio music",
    "nombres": {
        "en": "Community radio music"
    },
    "descripcion": "Optional music package; each folder defaults to Preserve in Options, Updates.",
    "requiere_juego": "1.8.5.1",
    "borra": [],
    "espejos": {
        "github": "https://github.com/bashue1984/PuertoBravo/releases/download/cheats-stable/PuertoBravo-cheats-v1.8.5.1-radio.zip"
    },
    "file": "PuertoBravo-cheats-v1.8.5.1-radio.zip",
    "size": 51077352,
    "sha256": "49b74799698f545dd8a7c58a62ca8fab52dba7ff7d9546ca9e78d8800bedd220",
    "url": "https://github.com/bashue1984/PuertoBravo/releases/download/cheats-stable/PuertoBravo-cheats-v1.8.5.1-radio.zip"
}
PRESERVED = {"radio": "PuertoBravo-cheats-v1.8.5.1-radio.zip",
             "model": "phonon-model-q8-f5b769a942dab2a3.zip", "comunidad": "comunidad.json"}
ERRORS = (OSError, RuntimeError, ValueError, KeyError, TypeError, A.ErrorActualizacion)


def old_manifest(raw):
    if len(raw) != OLD["bytes"] or V.sha(raw) != OLD["sha256"]:
        raise ValueError("The reviewed component predecessor changed")
    doc = json.loads(raw)
    A.verificar_firma(doc, claves=E.CLAVES_PUBLICAS)
    E.manifiesto(doc)
    rows = doc.get("componentes")
    if (not isinstance(rows, list) or [row.get("id") for row in rows] != [REMOVE, KEEP]
            or rows[1] != RADIO):
        raise ValueError("The exact two-entry component catalog changed")
    return doc


def verify_new(raw, old):
    doc = json.loads(raw)
    A.verificar_firma(doc, claves=E.CLAVES_PUBLICAS)
    E.manifiesto(doc)
    expected = copy.deepcopy(old_manifest(old))
    expected["componentes"] = [row for row in expected["componentes"] if row["id"] != REMOVE]
    expected.pop(A.CAMPO_FIRMA, None)
    actual = {key: value for key, value in doc.items() if key != A.CAMPO_FIRMA}
    if actual != expected or doc["componentes"] != [RADIO]:
        raise ValueError("Component change exceeds the single authorized removal")
    resolved = CO.Componente(doc["componentes"][0], E.BASE_URL + OLD["file"], "github", origen="comunidad")
    if resolved.id != KEEP or resolved.tipo != "radio" or resolved.urls != [RADIO["url"]]:
        raise ValueError("The native resolver did not retain the community radio component")
    return doc


def new_manifest(old):
    doc = copy.deepcopy(old_manifest(old))
    doc["componentes"] = [row for row in doc["componentes"] if row["id"] != REMOVE]
    doc.pop(A.CAMPO_FIRMA, None)
    raw = V.json_bytes(F.firmar(doc, S.signing_seed()))
    verify_new(raw, old)
    return raw


def component_plan(api):
    assets = P.remote_assets(api, STABLE_ID)
    predecessor = assets.get(OLD["file"])
    if predecessor is None or predecessor["id"] != OLD["id"]:
        predecessor = assets.get(BACKUP)
    if predecessor is None or predecessor["id"] != OLD["id"]:
        raise ValueError("The pinned component predecessor is unavailable")
    old = X.read_asset(api, predecessor)
    old_manifest(old)
    raw = new_manifest(old)
    current = assets.get(OLD["file"])
    if current is not None:
        seen = X.read_asset(api, current)
        if current["id"] == OLD["id"]:
            old_manifest(seen)
        else:
            if seen != raw:
                raise ValueError("The current component feed is not this reviewed transition")
            verify_new(seen, old)
    return old, raw, assets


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



def preserved_records(api):
    assets = P.remote_assets(api, STABLE_ID)
    result = {}
    fields = ("id", "name", "size", "digest", "state", "browser_download_url")
    for label, name in PRESERVED.items():
        row = assets[name]
        ident, size, digest = X.PROTECTED[name]
        if (row.get("id"), row.get("size"), row.get("digest"), row.get("state"),
                row.get("browser_download_url")) != (ident, size, "sha256:" + digest, "uploaded", E.BASE_URL + name):
            raise ValueError("A retained stable dependency differs")
        result[label] = {key: row[key] for key in fields}
    return result


def receipt_document(api, cfg, env, core, components, old, raw, report):
    current = P.remote_assets(api, STABLE_ID)
    versioned = P.remote_assets(api, str(cfg["release_id"]))
    core_raw = X.read_asset(api, current["version.json"])
    X.verify_new(core_raw, report)
    X.read_asset(api, versioned["version.json"], core_raw)
    X.verify_old(X.read_asset(api, current[X.BACKUP]))
    X.public_verified(api, "version.json", core_raw)
    X.read_asset(api, current[OLD["file"]], raw)
    verify_new(raw, old)
    old_manifest(X.read_asset(api, current[BACKUP], old))
    public_exact(api, OLD["file"], raw, canonical=True)
    if (current[X.BACKUP]["id"] != X.OLD_ID or current[BACKUP]["id"] != OLD["id"]
            or current["version.json"]["id"] != core["stable_asset_id"]
            or current[OLD["file"]]["id"] != components["component_asset_id"]):
        raise ValueError("Final feed identities changed")
    return {
        "schema": 1, "version": P.VERSION, "source_sha": X.SOURCE, "manual_run": X.RUN,
        "candidate_attempt": str(cfg["run_attempt"]), "publication_attempt": str(cfg["publication_attempt"]),
        "activation_run": P.positive(env.get("GITHUB_RUN_ID", "")),
        "activation_attempt": P.positive(env.get("GITHUB_RUN_ATTEMPT", "")),
        "activation_source_sha": env["GITHUB_SHA"], "release_id": str(cfg["release_id"]),
        "receipt_sha256": cfg["receipt_sha256"], "automatic_updates": True, "music_entry_removed": True,
        "signatures_verified": {"core": True, "components": True},
        "core_manifest": {"versioned_asset_id": versioned["version.json"]["id"],
                          "stable_asset_id": current["version.json"]["id"],
                          "bytes": len(core_raw), "sha256": V.sha(core_raw),
                          "backup_asset_id": X.OLD_ID, "backup_name": X.BACKUP,
                          "previous_sha256": X.OLD_HASH},
        "component_manifest": {"stable_asset_id": current[OLD["file"]]["id"],
                               "bytes": len(raw), "sha256": V.sha(raw), "backup_asset_id": OLD["id"],
                               "backup_name": BACKUP, "previous_sha256": OLD["sha256"],
                               "remaining_component_ids": [KEEP]},
        "preserved_assets": preserved_records(api),
        "ambient_music_zip_retained": True, "local_music_modified": False,
    }


def activate(api, cfg, directory, env):
    X.authenticate(api, cfg)
    old, raw, before = component_plan(api)
    protect = dict(X.PROTECTED)
    current = before.get(OLD["file"])
    # A verified completed component step is safe to resume after a later receipt failure.
    if current is not None:
        protect[OLD["file"]] = (current["id"], current["size"], current["digest"][7:])
    else:
        # Recovery may find the exact predecessor under its verified backup name.
        protect.pop(OLD["file"])
        protect[BACKUP] = (OLD["id"], OLD["bytes"], OLD["sha256"])
    core = X.activate(api, cfg, directory, protected=protect)
    components = switch_components(api, directory, raw, old)
    report = json.loads((Path(directory) / P.RECEIPT).read_bytes())
    result = receipt_document(api, cfg, env, core, components, old, raw, report)
    encoded = V.json_bytes(result)
    if len(encoded) > 65536:
        raise ValueError("Oversized public activation receipt")
    release_id = str(cfg["release_id"])
    asset = X.ensure_asset(api, release_id, directory, RECEIPT, encoded)
    X.read_asset(api, asset, encoded)
    remote = P.remote_assets(api, release_id)
    expected = set(cfg["release_assets"]) | {"version.json", RECEIPT}
    if set(remote) != expected or remote[RECEIPT]["id"] != asset["id"]:
        raise ValueError("The final release must contain exactly six reviewed assets")
    # This last verification is read-only; no music ZIP or historical release is deleted.
    return dict(result, activation_receipt_asset_id=asset["id"],
                activation_receipt_sha256=V.sha(encoded), activation_receipt_bytes=len(encoded))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("plan", "activate"))
    parser.add_argument("--directory", type=Path)
    args = parser.parse_args()
    try:
        env = dict(os.environ)
        event = json.loads(Path(env["GITHUB_EVENT_PATH"]).read_text(encoding="utf-8"))
        X.authorised_context(env, event)
        cfg = X.configuration(json.loads((P.ROOT / "docs/release-activation-1.8.5.6.json").read_text(encoding="utf-8")))
        api = Github(env.get("GH_TOKEN", ""))
        X.authenticate(api, cfg)
        if args.stage == "plan":
            P.emit_outputs({"artifact_ids": ",".join(str(cfg["prepared_artifact_ids"][k]) for k in (*P.KINDS, "receipt")),
                            "manual_run": X.RUN})
            return 0
        result = activate(api, cfg, args.directory, env)
        X.result_receipt(result)
        print(json.dumps(result, sort_keys=True))
        return 0
    except X.TransitionFailed as error:
        result = {"completed": False, "rollback_verified": error.restored,
                  "transition": error.transition, "rollback": error.rollback}
    except ERRORS as error:
        result = {"completed": False, **X.safe_error(error)}
    X.result_receipt(result)
    print(json.dumps(result, sort_keys=True))
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
