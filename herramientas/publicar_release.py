"""Publish verified manual downloads while leaving the updater channel unchanged."""
import argparse
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

from herramientas.github_publicacion import ApiError, Github, PREFIX, REPOSITORY

ROOT = Path(__file__).resolve().parents[1]
VERSION = "1.8.10.16"
BASE_VERSION = "1.8.10"
PREVIOUS_VERSION = "1.8.10.15"
TAG = "cheats-v" + VERSION
NOTES_FILE = ROOT / "docs" / ("manual-release-" + VERSION + ".md")
BRANCH = "community/next-update"
KINDS = ("windows-x64", "portable", "source")
RECEIPT = "release-receipt.json"
MARKER = "[candidate] [release]"


class LatestMismatch(ValueError):
    """The verified version is published, but another release is marked Latest."""


PROGRESS_STAGES = ("release-preflight", "upload", "remote-metadata-verification",
                   "downloaded-byte-verification", "final-release-check")
PUBLICATION_ERRORS = (OSError, ValueError, KeyError, ApiError, RuntimeError, subprocess.CalledProcessError)


def safe_failure(error):
    """Solo categorías fijas y un estado HTTP numérico; nunca el texto de la excepción."""
    kinds = ((LatestMismatch, "latest-mismatch"), (ApiError, "http-error"),
             (FileNotFoundError, "file-not-found"), (PermissionError, "permission-error"),
             (OSError, "io-error"), (ValueError, "integrity-error"), (KeyError, "structure-error"),
             (RuntimeError, "runtime-error"), (subprocess.CalledProcessError, "subprocess-error"))
    base, code = next(((base, code) for base, code in kinds if isinstance(error, base)), (None, "publication-error"))
    result = {"error_type": base.__name__ if base else "PublicationError", "failure_code": code}
    status = getattr(error, "status", None)
    if type(status) is int and 100 <= status <= 599:
        result["http_status"] = status
    return result


def publication_progress(stage, status, name=None, expected=None, error=None):
    """Una línea JSON acotada: solo nombres de nuestros cuatro archivos y datos públicos."""
    row = {"event": "release-publication",
           "stage": stage if stage in PROGRESS_STAGES else "invalid-stage",
           "status": status if status in ("started", "succeeded", "failed") else "invalid-status"}
    allowed = (RECEIPT, *("PuertoBravo-" + TAG + "-" + kind + ".zip" for kind in KINDS))
    if name is not None:
        row["asset"] = name if name in allowed else "unrecognized-asset"
    if isinstance(expected, dict):
        size, digest = expected.get("bytes"), expected.get("sha256")
        if type(size) is int and 0 < size <= 2 ** 63 - 1:
            row["expected_bytes"] = size
        if isinstance(digest, str) and re.fullmatch(r"[0-9a-f]{64}", digest):
            row["expected_sha256"] = digest
    if error is not None:
        row.update(safe_failure(error))
    print(json.dumps(row, separators=(",", ":")), flush=True)


@contextmanager
def publication_step(stage, name=None, expected=None):
    publication_progress(stage, "started", name, expected)
    try:
        yield
    except PUBLICATION_ERRORS as error:
        publication_progress(stage, "failed", name, expected, error)
        raise
    publication_progress(stage, "succeeded", name, expected)


def sha256(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def hash_value(value):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9a-f]{64}", value):
        raise ValueError("A trusted SHA-256 digest is required")
    return value


def positive(value):
    text = str(value)
    if not re.fullmatch(r"[1-9][0-9]*", text):
        raise ValueError("A positive GitHub identifier is required")
    return text


def context(env, event):
    sha = env.get("GITHUB_SHA", "")
    if (env.get("GITHUB_ACTIONS") != "true" or env.get("GITHUB_REPOSITORY") != REPOSITORY
            or env.get("GITHUB_EVENT_NAME") != "push" or env.get("GITHUB_REF") != "refs/heads/" + BRANCH
            or not re.fullmatch(r"[0-9a-f]{40}", sha)
            or event.get("repository", {}).get("full_name") != REPOSITORY
            or event.get("head_commit", {}).get("id") != sha
            or not event.get("head_commit", {}).get("message", "").startswith(MARKER)):
        raise ValueError("Publication requires the authorised marked push and exact repository")
    return {"source_sha": sha, "run_id": positive(env.get("GITHUB_RUN_ID", "")),
            "current_attempt": positive(env.get("GITHUB_RUN_ATTEMPT", "")),
            "repository_id": positive(event["repository"].get("id", ""))}


def provenance(ctx, attempt):
    attempt = positive(attempt)
    if int(attempt) > int(ctx["current_attempt"]):
        raise ValueError("Candidate provenance comes from a future run attempt")
    return dict(ctx, run_attempt=attempt)


def authenticate_run(api, ctx):
    run = api.json("GET", PREFIX + "/actions/runs/" + ctx["run_id"] + "/attempts/" + ctx["run_attempt"])
    if (str(run.get("id")) != ctx["run_id"] or str(run.get("run_attempt")) != ctx["run_attempt"]
            or run.get("head_sha") != ctx["source_sha"] or run.get("head_branch") != BRANCH
            or run.get("event") != "push" or run.get("path") != ".github/workflows/pruebas.yml"
            or str(run.get("repository", {}).get("id")) != ctx["repository_id"]
            or run.get("repository", {}).get("full_name") != REPOSITORY):
        raise ValueError("The Actions run does not match candidate provenance")
    return run


def authenticate_artifact(api, ctx, artifact_id, digest, name):
    artifact_id, digest = positive(artifact_id), hash_value(digest)
    a = api.json("GET", PREFIX + "/actions/artifacts/" + artifact_id)
    w = a.get("workflow_run", {})
    if (str(a.get("id")) != artifact_id or a.get("name") != name or a.get("expired") is not False
            or a.get("digest") != "sha256:" + digest or str(w.get("id")) != ctx["run_id"]
            or w.get("head_sha") != ctx["source_sha"] or w.get("head_branch") != BRANCH
            or str(w.get("repository_id")) != ctx["repository_id"]
            or str(w.get("head_repository_id")) != ctx["repository_id"]):
        raise ValueError("The Actions artifact does not match its authenticated run and digest")
    return a


def regular(path):
    path = Path(path)
    if not path.is_file() or any(p.is_symlink() or p.is_junction() for p in (path, *path.parents)):
        raise ValueError("Release input must be an ordinary file without links")
    return path


def verified_packages(directory, receipt_sha256, ctx, candidate_sha256):
    directory = Path(directory)
    receipt = regular(directory / RECEIPT)
    if receipt.stat().st_size > 32 * 1024 * 1024 or sha256(receipt) != hash_value(receipt_sha256):
        raise ValueError("The prepared receipt does not match its trusted hash")
    report = json.loads(receipt.read_text(encoding="utf-8"))
    if not isinstance(report, dict) or not isinstance(report.get("assets"), dict):
        raise ValueError("Invalid release receipt structure")
    edition = {"formato": 1, "edicion": "bashue1984-puertobravo-cheats", "repositorio": REPOSITORY,
               "canal": "cheats-stable", "version": VERSION, "version_base": BASE_VERSION}
    if (report.get("schema") != 1 or report.get("published") is not False or report.get("signed") is not False
            or report.get("tag") != TAG or report.get("edition") != edition
            or report.get("source_sha") != ctx["source_sha"] or report.get("run_id") != ctx["run_id"]
            or report.get("run_attempt") != ctx["run_attempt"] or report.get("previous_version") != PREVIOUS_VERSION
            or report.get("candidate_sha256") != hash_value(candidate_sha256)
            or set(report.get("assets", {})) != set(KINDS)
            or not isinstance(report.get("notes"), str) or not report["notes"].strip()
            or len(report["notes"]) > 6000):
        raise ValueError("The manual release identity or provenance is invalid")
    expected = {RECEIPT}
    assets = {}
    for kind in KINDS:
        asset = report["assets"][kind]
        if not isinstance(asset, dict):
            raise ValueError("Invalid release asset structure")
        name = "PuertoBravo-" + TAG + "-" + kind + ".zip"
        # GitHub exige que cada archivo publicado ocupe menos de 2 GiB.
        if asset.get("file") != name or type(asset.get("bytes")) is not int or not 0 < asset["bytes"] < 2 ** 31:
            raise ValueError("Invalid manual release filename or size")
        path = regular(directory / name)
        if path.stat().st_size != asset["bytes"] or sha256(path) != hash_value(asset.get("sha256")):
            raise ValueError("A prepared package changed")
        expected.add(name)
        assets[name] = {"file": path, "bytes": asset["bytes"], "sha256": asset["sha256"]}
    if set(p.name for p in directory.iterdir()) != expected:
        raise ValueError("Unexpected files: manual publication cannot upload a signing manifest")
    assets[RECEIPT] = {"file": receipt, "bytes": receipt.stat().st_size, "sha256": receipt_sha256}
    return report, assets


def release_body(report, receipt_sha256):
    return (report["notes"].strip() + "\n\n"
            f"Manual packages only. The cheats-stable channel is unchanged; automatic updates do not yet advertise {VERSION}.\n\n"
            "Source: https://github.com/" + REPOSITORY + "/commit/" + report["source_sha"] + "\n"
            "Candidate run: https://github.com/" + REPOSITORY + "/actions/runs/" + report["run_id"] + "\n"
            "Candidate attempt: " + report["run_attempt"] + "\n"
            "Candidate SHA-256: " + report["candidate_sha256"] + "\n"
            "Preparation receipt SHA-256: " + receipt_sha256 + "\n"
            "<!-- puertobravo-manual-release " + report["source_sha"] + " " + receipt_sha256 + " -->")


def tag_commit(api):
    try:
        ref = api.json("GET", PREFIX + "/git/ref/tags/" + TAG)
    except ApiError as error:
        if error.status == 404:
            return None
        raise
    obj = ref.get("object", {})
    for _ in range(5):
        if obj.get("type") == "commit" and re.fullmatch(r"[0-9a-f]{40}", obj.get("sha", "")):
            return obj["sha"]
        if obj.get("type") != "tag" or not re.fullmatch(r"[0-9a-f]{40}", obj.get("sha", "")):
            break
        obj = api.json("GET", PREFIX + "/git/tags/" + obj["sha"]).get("object", {})
    raise ValueError("The version tag does not resolve to a commit")


def asset_matches(asset, name, expected):
    if (asset.get("name") != name or asset.get("state") != "uploaded" or asset.get("size") != expected["bytes"]
            or not str(asset.get("id", "")).isdigit()
            or asset.get("digest") not in (None, "sha256:" + expected["sha256"])):
        raise ValueError("A remote release asset conflicts with the verified package")


def remote_assets(api, release_id):
    assets = api.json("GET", PREFIX + "/releases/" + str(release_id) + "/assets?per_page=100")
    if not isinstance(assets, list) or len(assets) >= 100:
        raise ValueError("Unexpected release asset list")
    result = {}
    for asset in assets:
        name = asset.get("name")
        if not isinstance(name, str) or name in result:
            raise ValueError("Duplicate or unnamed remote release asset")
        result[name] = asset
    return result


def find_release(api):
    """By-tag lookup excludes drafts; authenticated listings allow safe resume."""
    try:
        return api.json("GET", PREFIX + "/releases/tags/" + TAG)
    except ApiError as error:
        if error.status != 404:
            raise
    matches = []
    for page in range(1, 11):
        rows = api.json("GET", PREFIX + "/releases?per_page=100&page=" + str(page))
        if not isinstance(rows, list):
            raise ValueError("Invalid release listing")
        matches.extend(r for r in rows if isinstance(r, dict) and r.get("tag_name") == TAG)
        if len(rows) < 100:
            if len(matches) > 1:
                raise ValueError("Several releases already use this version tag")
            if matches:
                return api.json("GET", PREFIX + "/releases/" + positive(matches[0].get("id", "")))
            return None
    raise ValueError("Release listing limit reached; refusing to create a possible duplicate")


def publish_manual(api, report, assets, receipt_sha256):
    """Every local file is preverified; only this fixed versioned release may mutate."""
    with publication_step("release-preflight"):
        sha = report["source_sha"]
        previous = api.json("GET", PREFIX + "/releases/tags/cheats-v" + PREVIOUS_VERSION)
        if previous.get("tag_name") != "cheats-v" + PREVIOUS_VERSION or previous.get("draft") is not False:
            raise ValueError("The retained previous release is not available")
        target = tag_commit(api)
        if target is not None and target != sha:
            raise ValueError("The version tag already points to a different source commit")
        body = release_body(report, receipt_sha256)
        release = find_release(api)
        if release is None:
            release = api.json("POST", PREFIX + "/releases",
                               {"tag_name": TAG, "target_commitish": sha, "name": "Puerto Bravo cheats " + VERSION,
                                "body": body, "draft": True, "prerelease": False, "make_latest": "false"})
        if (release.get("tag_name") != TAG or release.get("target_commitish") != sha or release.get("body") != body
                or release.get("prerelease") is not False or not isinstance(release.get("draft"), bool)):
            raise ValueError("The existing release belongs to different source or preparation")
        release_id = positive(release.get("id", ""))
        current = remote_assets(api, release_id)
        if not set(current).issubset(assets):
            raise ValueError("Existing release contains assets outside this manual publication")
        if not release["draft"] and set(current) != set(assets):
            raise ValueError("Published releases are never repaired or changed automatically")
    verified_ids = {}
    for name, expected in assets.items():
        asset = current.get(name)
        if asset is None:
            with publication_step("upload", name, expected):
                asset = api.upload(release_id, expected["file"])
        with publication_step("remote-metadata-verification", name, expected):
            asset_matches(asset, name, expected)
        with publication_step("downloaded-byte-verification", name, expected):
            if api.download_hash(asset["id"], expected["bytes"]) != expected["sha256"]:
                raise ValueError("A release asset failed download hash verification; draft retained")
        verified_ids[name] = asset["id"]
    with publication_step("final-release-check"):
        current = remote_assets(api, release_id)
        if set(current) != set(assets) or {name: a["id"] for name, a in current.items()} != verified_ids:
            raise ValueError("Release assets changed during verification")
        for name, asset in current.items():
            with publication_step("remote-metadata-verification", name, assets[name]):
                asset_matches(asset, name, assets[name])
        if release["draft"]:
            release = api.json("PATCH", PREFIX + "/releases/" + release_id,
                               {"draft": False, "make_latest": "true"})
        if release.get("draft") is not False or release.get("tag_name") != TAG or tag_commit(api) != sha:
            raise ValueError("Published release verification failed")
        latest = api.json("GET", PREFIX + "/releases/latest")
        if (str(latest.get("id")) != release_id or latest.get("tag_name") != TAG
                or latest.get("draft") is not False or latest.get("prerelease") is not False):
            raise LatestMismatch("Published release is not GitHub Latest; no existing release was moved")
    return {"release_id": release_id, "tag": TAG, "source_sha": sha,
            "receipt_sha256": receipt_sha256, "manual_published": True, "github_latest": True,
            "automatic_updates": False, "cheats_stable_changed": False}


def emit_outputs(values):
    path = os.environ.get("GITHUB_OUTPUT")
    if not path:
        raise ValueError("GitHub step output is unavailable")
    with open(path, "a", encoding="utf-8") as stream:
        for key, value in values.items():
            if not re.fullmatch(r"[a-z_][a-z0-9_]*", key) or re.search(r"[\x00-\x1f\x7f]", str(value)):
                raise ValueError("Unsafe Actions output")
            stream.write(key + "=" + str(value) + "\n")


def prepare(api, ctx, args):
    authenticate_run(api, ctx)
    name = "PuertoBravo-candidate-" + ctx["source_sha"] + ".zip"
    authenticate_artifact(api, ctx, args.artifact_id, args.candidate_sha256, name)
    candidate = regular(args.input / name)
    if set(p.name for p in args.input.iterdir()) != {name} or sha256(candidate) != args.candidate_sha256:
        raise ValueError("The downloaded candidate does not match its authenticated artifact")
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    if head != ctx["source_sha"]:
        raise ValueError("The publication checkout differs from candidate source")
    notes = regular(NOTES_FILE)
    note_copy = Path(os.environ["RUNNER_TEMP"]) / "puertobravo-release-notes.txt"
    if note_copy.exists():
        raise FileExistsError("Release notes staging already exists")
    shutil.copyfile(notes, note_copy)
    subprocess.run([sys.executable, str(ROOT / "herramientas/preparar_release.py"), "prepare",
                    "--candidate", str(candidate), "--candidate-sha256", args.candidate_sha256,
                    "--source-sha", ctx["source_sha"], "--run-id", ctx["run_id"],
                    "--run-attempt", ctx["run_attempt"], "--previous-version", PREVIOUS_VERSION,
                    "--notes-file", str(note_copy), "--output", str(args.directory)], check=True, cwd=ROOT)
    digest = sha256(args.directory / RECEIPT)
    verified_packages(args.directory, digest, ctx, args.candidate_sha256)
    emit_outputs({"receipt_sha256": digest})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("prepare", "publish"))
    parser.add_argument("--directory", type=Path, required=True)
    parser.add_argument("--candidate-sha256", required=True)
    parser.add_argument("--candidate-attempt", required=True)
    parser.add_argument("--input", type=Path)
    parser.add_argument("--artifact-id")
    parser.add_argument("--receipt-sha256")
    parser.add_argument("--prepared-artifact-ids")
    args = parser.parse_args()
    try:
        event = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text(encoding="utf-8"))
        ctx = provenance(context(os.environ, event), args.candidate_attempt)
        hash_value(args.candidate_sha256)
        api = Github(os.environ.get("GH_TOKEN", ""))
        if args.stage == "prepare":
            prepare(api, ctx, args)
        else:
            authenticate_run(api, ctx)
            report, assets = verified_packages(args.directory, args.receipt_sha256, ctx, args.candidate_sha256)
            ids = (args.prepared_artifact_ids or "").split(",")
            if len(ids) != len(assets) or len(set(ids)) != len(ids):
                raise ValueError("Prepared artifact identifiers are incomplete or repeated")
            for artifact_id, (name, expected) in zip(ids, assets.items(), strict=True):
                authenticate_artifact(api, ctx, artifact_id, expected["sha256"], name)
            result = publish_manual(api, report, assets, args.receipt_sha256)
            print(json.dumps(result, indent=2))
            summary = os.environ.get("GITHUB_STEP_SUMMARY")
            if summary:
                with open(summary, "a", encoding="utf-8") as stream:
                    stream.write("\nPublished manual release: https://github.com/" + REPOSITORY + "/releases/tag/" + TAG
                                 + "\n\ncheats-stable is unchanged. Automatic updates do not yet advertise " + VERSION + ".\n")
    except LatestMismatch:
        print("The verified release is published, but GitHub Latest points elsewhere. "
              "No existing release or updater channel was moved.", file=sys.stderr)
        return 1
    except (OSError, ValueError, KeyError, ApiError, RuntimeError, subprocess.CalledProcessError) as error:
        print("Release publication stopped (" + safe_failure(error)["error_type"]
              + "). No updater manifest or stable alias was changed.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
