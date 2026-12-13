"""Destructive cleanup prerequisites exercised only with a read-only synthetic API."""
import copy
import json
from pathlib import Path

import pytest

from herramientas import limpiar_releases_comunidad as M

ROOT = Path(__file__).resolve().parents[1]


class FakeApi:
    def __init__(self):
        self.rows = {}
        self.releases = {}
        self.calls = []
        self.delete_paths = None

    def call(self, path, method="GET", absent=False):
        assert method == "GET", "This test never deletes or publishes"
        assert path in self.rows, path
        self.calls.append(path)
        return copy.deepcopy(self.rows[path])

    def release(self, ident):
        return copy.deepcopy(self.releases[ident])

    def pages(self, path):
        assert path == M.PREFIX + "/releases"
        return copy.deepcopy(list(self.releases.values()))


def asset(ident, name, tag, digest, size=1000):
    return {"id": ident, "name": name, "size": size, "digest": "sha256:" + digest, "state": "uploaded",
            "browser_download_url": "https://github.com/" + M.REPO + "/releases/download/" + tag + "/" + name}


def add_attempt(api, ident, attempt, source, branch, workflow, names, conclusion="success"):
    path = M.PREFIX + "/actions/runs/" + str(ident) + "/attempts/" + str(attempt)
    api.rows[path] = {"id": ident, "run_attempt": attempt, "head_sha": source, "head_branch": branch,
                      "path": workflow, "event": "push", "status": "completed", "conclusion": conclusion,
                      "repository": {"id": M.REPOSITORY_ID, "full_name": M.REPO}}
    api.rows[path + "/jobs?per_page=100"] = {
        "total_count": len(names),
        "jobs": [{"id": 10000 + i, "name": name, "run_id": ident, "run_attempt": attempt,
                  "head_sha": source, "status": "completed", "conclusion": "success"}
                 for i, name in enumerate(names)]}
    return path


@pytest.fixture
def scenario(monkeypatch):
    cfg = json.loads((ROOT / "docs/release-cleanup-1.8.6.1.json").read_text(encoding="utf-8"))
    cfg.update(ready=True, publication_run=int(cfg["publication_run"]),
               candidate_attempt=1, publication_attempt=2,
               default_branch_ref="refs/heads/community/cheats-1.8.5.1", default_merge_commit="d" * 40)
    cfg["activation"].update(run_id=9101, attempt=3, source_sha="c" * 40, receipt_sha256="c" * 64)
    latest = cfg["latest"]
    latest.update(release_id=9201, receipt_sha256="a" * 64)
    latest["version_asset"] = asset(9301, "version.json", latest["tag"], "b" * 64)
    latest["activation_asset"] = asset(9303, "activation-receipt.json", latest["tag"], "c" * 64)
    stable = cfg["retained_releases"][0]
    old = next(a for a in stable["assets"] if a["id"] == M.OLD_VERSION_ASSET)
    old.update(name=M.OLD_BACKUP, browser_download_url="https://github.com/" + M.REPO + "/releases/download/cheats-stable/" + M.OLD_BACKUP)
    stable_version = asset(9302, "version.json", "cheats-stable", "b" * 64)
    stable["assets"].append(stable_version)
    cfg["manifest_hashes"]["version.json"] = "b" * 64
    api = FakeApi()
    candidate_path = add_attempt(api, cfg["publication_run"], 1, cfg["candidate_source"],
                                 cfg["publication_branch"], cfg["publication_workflow"],
                                 M.CANDIDATE_JOBS, conclusion="failure")
    publication_path = add_attempt(api, cfg["publication_run"], 2, cfg["candidate_source"],
                                   cfg["publication_branch"], cfg["publication_workflow"], [M.PUBLICATION_JOB])
    activation_path = add_attempt(api, 9101, 3, cfg["activation"]["source_sha"],
                                  cfg["activation"]["branch"], cfg["activation"]["workflow"], ["activate"])
    api.rows[M.PREFIX] = {"id": M.REPOSITORY_ID, "full_name": M.REPO,
                          "default_branch": cfg["default_branch_ref"].removeprefix("refs/heads/")}
    ref_path = M.PREFIX + "/git/ref/" + cfg["default_branch_ref"].removeprefix("refs/")
    api.rows[ref_path] = {"ref": cfg["default_branch_ref"], "object": {"type": "commit", "sha": "d" * 40}}
    api.rows[M.PREFIX + "/git/commits/" + "d" * 40] = {
        "sha": "d" * 40, "tree": {"sha": "f" * 40},
        "parents": [{"sha": "e" * 40}, {"sha": cfg["candidate_source"]}]}
    api.rows[M.PREFIX + "/git/commits/" + cfg["candidate_source"]] = {
        "sha": cfg["candidate_source"], "tree": {"sha": "f" * 40}, "parents": []}
    api.rows[M.PREFIX + "/git/matching-refs/"] = [
        {"ref": cfg["default_branch_ref"], "object": {"type": "commit", "sha": "d" * 40}},
        {"ref": "refs/heads/community/next-update", "object": {"type": "commit", "sha": cfg["candidate_source"]}},
        {"ref": "refs/tags/cheats-v1.8.5.8", "object": {"type": "commit", "sha": cfg["delete_releases"][0]["target_commitish"]}}]
    packages = {}
    assets = [latest["version_asset"], latest["activation_asset"]]
    for i, kind in enumerate(("windows-x64", "portable", "source"), 1):
        name = "PuertoBravo-" + latest["tag"] + "-" + kind + ".zip"
        row = asset(9400 + i, name, latest["tag"], str(i) * 64, 100 + i)
        assets.append(row)
        packages[kind] = {"file": name, "bytes": row["size"], "sha256": str(i) * 64}
    receipt_asset = asset(9404, "release-receipt.json", latest["tag"], latest["receipt_sha256"])
    assets.append(receipt_asset)
    release = {"id": latest["release_id"], "tag_name": latest["tag"], "target_commitish": cfg["candidate_source"],
               "draft": False, "prerelease": False, "assets": assets,
               "body": "<!-- puertobravo-manual-release " + cfg["candidate_source"] + " " + latest["receipt_sha256"] + " -->"}
    api.releases = {row["id"]: copy.deepcopy(row) for row in [*cfg["delete_releases"], stable, release]}
    api.rows[M.PREFIX + "/releases/latest"] = release
    api.rows[M.PREFIX + "/git/ref/tags/" + latest["tag"]] = {"object": {"type": "commit", "sha": cfg["candidate_source"]}}
    manual = {"schema": 1, "published": False, "signed": False,
              "edition": {"formato": 1, "edicion": "bashue1984-puertobravo-cheats", "repositorio": M.REPO,
                          "canal": "cheats-stable", "version": latest["version"], "version_base": latest["base_version"]},
              "tag": latest["tag"], "source_sha": cfg["candidate_source"], "run_id": cfg["publication_run"],
              "run_attempt": "1", "previous_version": latest["previous_version"],
              "candidate_sha256": "4" * 64, "assets": packages}
    by_name = {a["name"]: a for a in stable["assets"]}
    names = {"music": M.MUSIC, "radio": "PuertoBravo-cheats-v1.8.5.1-radio.zip",
             "model": "phonon-model-q8-f5b769a942dab2a3.zip", "comunidad": "comunidad.json"}
    activation = {
        "schema": 1, "version": latest["version"], "source_sha": cfg["candidate_source"],
        "receipt_sha256": latest["receipt_sha256"], "release_id": str(latest["release_id"]),
        "manual_run": str(cfg["publication_run"]), "activation_run": "9101",
        "activation_source_sha": cfg["activation"]["source_sha"], "automatic_updates": True,
        "music_entry_removed": False, "ambient_music_zip_retained": True, "local_music_modified": False,
        "signatures_verified": {"core": True, "components": True},
        "candidate_attempt": "1", "publication_attempt": "2", "activation_attempt": "3",
        "core_manifest": {"stable_asset_id": 9302, "versioned_asset_id": 9301, "bytes": 1000,
                          "sha256": "b" * 64, "backup_asset_id": M.OLD_VERSION_ASSET,
                          "backup_name": M.OLD_BACKUP, "previous_sha256": M.OLD_VERSION_HASH},
        "component_manifest": {"stable_asset_id": 865786680, "bytes": 1821,
                               "sha256": cfg["manifest_hashes"]["componentes.json"],
                               "previous_sha256": cfg["manifest_hashes"]["componentes.json"],
                               "backup_asset_id": None, "backup_name": None,
                               "remaining_component_ids": cfg["remaining_component_ids"]},
        "preserved_assets": {key: M.asset_record(by_name[name]) for key, name in names.items()},
    }
    core_url = next(a["browser_download_url"] for a in assets if a["name"].endswith("-windows-x64.zip"))
    manifests = {
        "version.json": {"version": latest["version"], "url": core_url, "firma_ed25519": "synthetic-proof-fixture"},
        "componentes.json": {"componentes": [{"id": ident, "url": by_name[name]["browser_download_url"]}
                                            for ident, name in zip(cfg["remaining_component_ids"], (M.MUSIC, names["radio"]))],
                            "firma_ed25519": "synthetic-proof-fixture"},
        "comunidad.json": {"model": cfg["candidate_seed"]}}
    cfg["live_dependencies"] = sorted(set().union(*(M.links(doc) for doc in manifests.values())))
    documents = {receipt_asset["id"]: (manual, latest["receipt_sha256"]),
                 latest["activation_asset"]["id"]: (activation, cfg["activation"]["receipt_sha256"])}
    documents.update({by_name[name]["id"]: (doc, cfg["manifest_hashes"][name]) for name, doc in manifests.items()})
    monkeypatch.setattr(M, "public_json", lambda a, limit: copy.deepcopy(documents[a["id"]]))
    def factory(paths):
        api.delete_paths = set(paths)
        return api
    monkeypatch.setattr(M, "Github", factory)
    monkeypatch.setenv("GITHUB_REPOSITORY", M.REPO)
    monkeypatch.setenv("GITHUB_EVENT_NAME", "push")
    monkeypatch.setenv("GITHUB_REF", "refs/heads/" + cfg["trigger_branch"])
    return cfg, api, candidate_path, publication_path, activation_path, ref_path, manual, activation, release


def test_unready_draft_and_new_pin_types_fail_closed(scenario):
    cfg, *_ = scenario
    draft = json.loads((ROOT / "docs/release-cleanup-1.8.6.1.json").read_text(encoding="utf-8"))
    with pytest.raises(ValueError):
        M.validate_config(draft)
    M.validate_config(cfg)
    for key in ("publication_run", "candidate_attempt", "publication_attempt"):
        changed = copy.deepcopy(cfg)
        changed[key] = str(changed[key])
        with pytest.raises(ValueError):
            M.validate_config(changed)
    for bad in (None, 0, -1, True, "3"):
        changed = copy.deepcopy(cfg)
        changed["activation"]["attempt"] = bad
        with pytest.raises(ValueError):
            M.validate_config(changed)
    for key in ("default_branch_ref", "default_merge_commit"):
        changed = copy.deepcopy(cfg)
        changed[key] = None
        with pytest.raises(ValueError):
            M.validate_config(changed)


def test_complete_dry_run_preserves_all_assets_and_refs(scenario, capsys):
    cfg, api, *_ = scenario
    before = copy.deepcopy(api.releases)
    M.main(cfg, apply=False)
    assert api.releases == before
    assert api.delete_paths == {M.PREFIX + "/releases/479704126", M.PREFIX + "/releases/assets/871228540"}
    assert '"apply": false' in capsys.readouterr().out
    assert M.PREFIX in api.calls
    assert sum("/git/ref/heads/" in path for path in api.calls) >= 2
    assert all("/attempts/" in p for p in api.calls if "/actions/runs/" in p)


def test_later_publication_attempt_does_not_require_candidate_attempt_overall_success(scenario):
    cfg, api, candidate, publication, activation, *_ = scenario
    assert api.rows[candidate]["conclusion"] == "failure"
    assert M.completed_publication(api, cfg)["run_attempt"] == 2
    assert M.completed_activation(api, cfg)["run_attempt"] == 3
    assert publication in api.calls and activation in api.calls


def test_same_attempt_requires_all_ten_named_jobs(scenario):
    cfg, api, candidate, *_ = scenario
    cfg["publication_attempt"] = 1
    add_attempt(api, cfg["publication_run"], 1, cfg["candidate_source"], cfg["publication_branch"],
                cfg["publication_workflow"], (*M.CANDIDATE_JOBS, M.PUBLICATION_JOB))
    assert M.completed_publication(api, cfg)["run_attempt"] == 1


@pytest.mark.parametrize("defect", [
    "source", "run", "attempt", "repository", "repository_id", "branch", "workflow", "event",
    "pending", "publication_failed", "missing_job", "duplicate_name", "duplicate_id",
    "incomplete", "oversized", "job_source", "job_run", "job_attempt", "job_pending", "job_failed"])
def test_attempt_provenance_rejects_exact_defect(scenario, defect):
    cfg, api, candidate, publication, *_ = scenario
    run = api.rows[candidate]
    listing = api.rows[candidate + "/jobs?per_page=100"]
    job = listing["jobs"][0]
    changes = {
        "source": lambda: run.update(head_sha="0" * 40),
        "run": lambda: run.update(id=1),
        "attempt": lambda: run.update(run_attempt=2),
        "repository": lambda: run["repository"].update(full_name="other/repo"),
        "repository_id": lambda: run["repository"].update(id=1),
        "branch": lambda: run.update(head_branch="main"),
        "workflow": lambda: run.update(path=".github/workflows/other.yml"),
        "event": lambda: run.update(event="workflow_dispatch"),
        "pending": lambda: run.update(status="in_progress"),
        "publication_failed": lambda: api.rows[publication].update(conclusion="failure"),
        "missing_job": lambda: job.update(name="Not the required job"),
        "incomplete": lambda: listing.update(total_count=listing["total_count"] + 1),
        "oversized": lambda: listing.update(total_count=101),
        "job_source": lambda: job.update(head_sha="0" * 40),
        "job_run": lambda: job.update(run_id=1),
        "job_attempt": lambda: job.update(run_attempt=2),
        "job_pending": lambda: job.update(status="in_progress"),
        "job_failed": lambda: job.update(conclusion="failure"),
    }
    if defect in ("duplicate_name", "duplicate_id"):
        extra = dict(job)
        extra.update(id=job["id"] if defect == "duplicate_id" else 99999,
                     name=job["name"] if defect == "duplicate_name" else "Extra job")
        listing["jobs"].append(extra)
        listing["total_count"] += 1
    else:
        changes[defect]()
    with pytest.raises(ValueError):
        M.completed_publication(api, cfg)


@pytest.mark.parametrize("which", ["candidate_attempt", "publication_attempt", "activation_attempt"])
def test_activation_receipt_rejects_nonexact_attempts(scenario, which):
    cfg, api, _, _, _, _, _, receipt, release = scenario
    receipt[which] = str(int(receipt[which]) + 1)
    with pytest.raises(ValueError, match="exact reviewed pins"):
        M.activation_receipt(api, cfg, release, cfg["retained_releases"][0])


def test_manual_receipt_requires_exact_candidate_attempt(scenario):
    cfg, api, _, _, _, _, report, *_ = scenario
    report["run_attempt"] = "2"
    with pytest.raises(ValueError, match="Latest receipt provenance"):
        M.latest_release(api, cfg)


@pytest.mark.parametrize("defect", ["default_name", "default_ref", "tree", "source_parent",
                                   "single_parent", "source_identity", "merge_identity"])
def test_default_merge_rejects_exact_defect(scenario, defect):
    cfg, api, _, _, _, route, *_ = scenario
    merged = api.rows[M.PREFIX + "/git/commits/" + cfg["default_merge_commit"]]
    source = api.rows[M.PREFIX + "/git/commits/" + cfg["candidate_source"]]
    changes = {
        "default_name": lambda: api.rows[M.PREFIX].update(default_branch="other"),
        "default_ref": lambda: api.rows[route]["object"].update(sha="0" * 40),
        "tree": lambda: merged["tree"].update(sha="0" * 40),
        "source_parent": lambda: merged["parents"][1].update(sha="0" * 40),
        "single_parent": lambda: merged.update(parents=merged["parents"][:1]),
        "source_identity": lambda: source.update(sha="0" * 40),
        "merge_identity": lambda: merged.update(sha="0" * 40),
    }
    changes[defect]()
    with pytest.raises(ValueError):
        M.default_merge(api, cfg)


def test_ref_change_during_guard_stops_before_any_delete(scenario):
    cfg, api, *_ = scenario
    original = api.call
    reads = 0
    def changed(path, method="GET", absent=False):
        nonlocal reads
        result = original(path, method, absent)
        if path.endswith("/git/matching-refs/"):
            reads += 1
            if reads > 1:
                result[0]["object"]["sha"] = "0" * 40
        return result
    api.call = changed
    with pytest.raises(ValueError, match="Git refs changed"):
        M.main(cfg, apply=True)


def test_exact_deletion_scope_and_backup_bytes_remain_required(scenario):
    cfg, *_ = scenario
    for mutate in (
        lambda c: c["delete_releases"][0].update(id=1),
        lambda c: c["retained_releases"][0].update(delete_asset_ids=[865784629]),
        lambda c: next(a for a in c["retained_releases"][0]["assets"] if a["id"] == M.OLD_VERSION_ASSET).update(size=5930),
        lambda c: c.update(remove_ambient_music=True),
    ):
        changed = copy.deepcopy(cfg)
        mutate(changed)
        with pytest.raises(ValueError):
            M.validate_config(changed)
