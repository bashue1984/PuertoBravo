"""Activate reviewed core updates while preserving both signed music components."""
import argparse
import json
import os
from pathlib import Path

from herramientas import activar_actualizacion_comunidad as X
from herramientas import publicar_release as P, verificar_release as V
from herramientas.github_actualizacion_comunidad import Github
from juego import actualizador as A, componentes as CO, edicion_comunidad as E, musica_componentes as MC

STABLE_ID = X.STABLE_ID
COMPONENT = {"id": 865786680, "file": "componentes.json", "bytes": 1821,
             "sha256": "aa3ccfeb639412c308859ac15e3843e8e31f02870852583d2f4ba64701d2eb05"}
RECEIPT = "activation-receipt.json"
MUSIC = {
    "id": "community-music-musica",
    "tipo": "musica",
    "version": 1,
    "nombre": "Community ambient music",
    "nombres": {
        "en": "Community ambient music"
    },
    "descripcion": "Optional music package; each folder defaults to Preserve in Options, Updates.",
    "requiere_juego": "1.8.5.1",
    "borra": [],
    "espejos": {
        "github": "https://github.com/bashue1984/PuertoBravo/releases/download/cheats-stable/PuertoBravo-cheats-v1.8.5.1-musica.zip"
    },
    "file": "PuertoBravo-cheats-v1.8.5.1-musica.zip",
    "size": 121810536,
    "sha256": "b3dd06dd91abae76df62e7e6bb15c7a2dba537a73bcb8fe978fb5d45ed3ec088",
    "url": "https://github.com/bashue1984/PuertoBravo/releases/download/cheats-stable/PuertoBravo-cheats-v1.8.5.1-musica.zip"
}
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
PRESERVED = {"library": "PuertoBravo-The-Testament-of-Truth-2.zip",
             "music": "PuertoBravo-cheats-v1.8.5.1-musica.zip",
             "radio": "PuertoBravo-cheats-v1.8.5.1-radio.zip",
             "model": "phonon-model-q8-f5b769a942dab2a3.zip", "comunidad": "comunidad.json"}
ERRORS = (OSError, RuntimeError, ValueError, KeyError, TypeError, A.ErrorActualizacion)


def component_manifest(api):
    assets = X.check_protected(api)
    asset = assets[COMPONENT["file"]]
    if asset["id"] != COMPONENT["id"]:
        raise ValueError("The retained component manifest identity changed")
    raw = X.read_asset(api, asset)
    if len(raw) != COMPONENT["bytes"] or V.sha(raw) != COMPONENT["sha256"]:
        raise ValueError("The retained component bytes changed")
    doc = json.loads(raw)
    A.verificar_firma(doc, claves=E.CLAVES_PUBLICAS)
    E.manifiesto(doc)
    if doc.get("componentes") != [MUSIC, RADIO]:
        raise ValueError("Both exact community music entries must remain")
    for row in doc["componentes"]:
        item = CO.Componente(row, E.BASE_URL + COMPONENT["file"], "github", origen="comunidad")
        MC.validar_origen(item.tipo, "comunidad")
        if item.id != row["id"] or item.urls != [row["url"]]:
            raise ValueError("The native music resolver differs from the retained catalog")
    X.public_verified(api, COMPONENT["file"], raw)
    return raw


def preserved_records(api):
    assets = X.check_protected(api)
    result = {}
    fields = ("id", "name", "size", "digest", "state", "browser_download_url")
    for label, name in PRESERVED.items():
        row = assets[name]
        if row.get("browser_download_url") != E.BASE_URL + name:
            raise ValueError("A retained stable dependency URL differs")
        result[label] = {key: row[key] for key in fields}
    return result


def receipt_document(api, cfg, env, core, component_raw, report):
    current = X.check_protected(api)
    versioned = P.remote_assets(api, str(cfg["release_id"]))
    core_raw = X.read_asset(api, current["version.json"])
    X.verify_new(core_raw, report)
    X.read_asset(api, versioned["version.json"], core_raw)
    X.verify_old(X.read_asset(api, current[X.BACKUP]))
    X.public_verified(api, "version.json", core_raw)
    if component_manifest(api) != component_raw:
        raise ValueError("The component catalog changed during core activation")
    if (current[X.BACKUP]["id"] != X.OLD_ID
            or current["version.json"]["id"] != core["stable_asset_id"]):
        raise ValueError("Final core feed identities changed")
    return {
        "schema": 1, "version": P.VERSION, "source_sha": X.SOURCE, "manual_run": X.RUN,
        "candidate_attempt": str(cfg["run_attempt"]), "publication_attempt": str(cfg["publication_attempt"]),
        "activation_run": P.positive(env.get("GITHUB_RUN_ID", "")),
        "activation_attempt": P.positive(env.get("GITHUB_RUN_ATTEMPT", "")),
        "activation_source_sha": env["GITHUB_SHA"], "release_id": str(cfg["release_id"]),
        "receipt_sha256": cfg["receipt_sha256"], "automatic_updates": True, "music_entry_removed": False,
        "signatures_verified": {"core": True, "components": True},
        "core_manifest": {"versioned_asset_id": versioned["version.json"]["id"],
                          "stable_asset_id": current["version.json"]["id"],
                          "bytes": len(core_raw), "sha256": V.sha(core_raw),
                          "backup_asset_id": X.OLD_ID, "backup_name": X.BACKUP,
                          "previous_sha256": X.OLD_HASH},
        "component_manifest": {"stable_asset_id": COMPONENT["id"],
                               "bytes": len(component_raw), "sha256": V.sha(component_raw),
                               "backup_asset_id": None, "backup_name": None,
                               "previous_sha256": COMPONENT["sha256"],
                               "remaining_component_ids": [MUSIC["id"], RADIO["id"]]},
        "preserved_assets": preserved_records(api),
        "ambient_music_zip_retained": True, "local_music_modified": False,
    }


class ActivationIncomplete(RuntimeError):
    def __init__(self, result):
        self.result = result
        super().__init__("Activation stopped after a possible committed core transition")


def effective_feed(api, cfg):
    """Report verified current state, including when a later publication step failed."""
    result = {"automatic_updates": None, "effective_version": None, "public_bytes_verified": False}
    try:
        assets = P.remote_assets(api, STABLE_ID)
        asset = assets["version.json"]
        raw = X.read_asset(api, asset)
        doc = json.loads(raw)
        if doc.get("version") == X.OLD_VERSION:
            X.verify_old(raw)
            active = False
        elif doc.get("version") == P.VERSION:
            X.signed_manifest(raw, P.VERSION)
            name = "PuertoBravo-" + P.TAG + "-windows-x64.zip"
            pin = cfg["release_assets"][name]
            url = "https://github.com/" + P.REPOSITORY + "/releases/download/" + P.TAG + "/" + name
            if (doc.get("source_sha"), doc.get("file"), doc.get("size"), doc.get("sha256"),
                    doc.get("url"), doc.get("espejos")) != (X.SOURCE, name, pin["bytes"], pin["sha256"], url, {"github": url}):
                raise ValueError("Effective core feed differs from the reviewed publication")
            if V.sha(doc.get("novedades", "").encode("utf-8")) != cfg["reviewed_notes_sha256"]:
                raise ValueError("Effective core feed has unreviewed notes")
            active = True
        else:
            raise ValueError("Unexpected effective core version")
        result.update(automatic_updates=active, effective_version=doc["version"],
                      canonical_asset_id=asset["id"], manifest_sha256=V.sha(raw))
        public = api.public_bytes(E.BASE_URL + "version.json", max_bytes=A.MAX_MANIFIESTO)
        result["public_bytes_verified"] = public == raw
    except ERRORS as error:
        result["state_error"] = X.safe_error(error)
    return result


def incomplete(api, cfg, phase, error):
    return ActivationIncomplete({"completed": False, "phase": phase,
                                 **X.safe_error(error), **effective_feed(api, cfg),
                                 "recovery_requires_review": True, "release_status_requires_review": True})


def activate(api, cfg, directory, env):
    X.authenticate(api, cfg)
    component_raw = component_manifest(api)
    try:
        core = X.activate(api, cfg, directory)
    except X.StatusUpdateFailed as error:
        raise incomplete(api, cfg, "release-status", error) from None
    phase = "verify-final-feeds"
    try:
        report = json.loads((Path(directory) / P.RECEIPT).read_bytes())
        result = receipt_document(api, cfg, env, core, component_raw, report)
        encoded = V.json_bytes(result)
        if len(encoded) > 65536:
            raise ValueError("Oversized public activation receipt")
        release_id = str(cfg["release_id"])
        phase = "publish-activation-receipt"
        asset = X.ensure_asset(api, release_id, directory, RECEIPT, encoded)
        phase = "verify-activation-receipt"
        X.read_asset(api, asset, encoded)
        remote = P.remote_assets(api, release_id)
        expected = set(cfg["release_assets"]) | {"version.json", RECEIPT}
        if set(remote) != expected or remote[RECEIPT]["id"] != asset["id"]:
            raise ValueError("The final release must contain exactly six reviewed assets")
        phase = "verify-final-state"
        effective = effective_feed(api, cfg)
        if (effective.get("automatic_updates") is not True or effective.get("public_bytes_verified") is not True
                or effective.get("canonical_asset_id") != result["core_manifest"]["stable_asset_id"]
                or component_manifest(api) != component_raw
                or preserved_records(api) != result["preserved_assets"]):
            raise ValueError("Effective feeds changed after the activation receipt upload")
        return dict(result, activation_receipt_asset_id=asset["id"],
                    activation_receipt_sha256=V.sha(encoded), activation_receipt_bytes=len(encoded))
    except ERRORS as error:
        raise incomplete(api, cfg, phase, error) from None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("plan", "activate"))
    parser.add_argument("--directory", type=Path)
    args = parser.parse_args()
    api, cfg = None, None
    try:
        env = dict(os.environ)
        event = json.loads(Path(env["GITHUB_EVENT_PATH"]).read_text(encoding="utf-8"))
        X.authorised_context(env, event)
        cfg = X.configuration(json.loads((P.ROOT / "docs/release-activation-1.8.7.2.json").read_text(encoding="utf-8")))
        api = Github(env.get("GH_TOKEN", ""))
        X.authenticate(api, cfg)
        if args.stage == "plan":
            P.emit_outputs({"artifact_ids": ",".join(str(cfg["prepared_artifact_ids"][k]) for k in (*P.KINDS, "receipt")),
                            "manual_run": X.RUN})
            return 0
        result = activate(api, cfg, args.directory, env)
        if not X.result_receipt(result):
            return 1
        print(json.dumps(result, sort_keys=True))
        return 0
    except ActivationIncomplete as error:
        result = error.result
    except X.TransitionFailed as error:
        result = {"completed": False, "rollback_verified": error.restored,
                  "transition": error.transition, "rollback": error.rollback,
                  **effective_feed(api, cfg), "recovery_requires_review": True}
    except ERRORS as error:
        result = {"completed": False, **X.safe_error(error)}
    X.result_receipt(result)
    print(json.dumps(result, sort_keys=True))
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
