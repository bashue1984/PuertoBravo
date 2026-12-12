"""Exercise signed activation and rollback with a fake GitHub; no real credentials."""
import copy
import json
from pathlib import Path
from types import SimpleNamespace
import urllib.parse

import pytest

from herramientas import activar_actualizacion_comunidad as T, preparar_release as S, publicar_release as P
from herramientas import verificar_release as V
from herramientas.github_publicacion import PREFIX, ApiError
from juego import ed25519, edicion_comunidad as E

pytestmark = pytest.mark.unit
SEED = bytes(range(32))


# Nombres de la ejecución publicada: los alias del segundo intento no prueban el primero.
SOURCE_JOBS = ("Architecture and lint", "Unit tests and negative controls", "Focused gameplay checks",
               "Focused updater checks", "Compile and verify a candidate artifact",
               "Prepare verified manual release packages")
PUBLISHER = "Publish verified manual community release"


def attempt_jobs(attempt):
    names = (*SOURCE_JOBS, PUBLISHER)
    jobs = [dict(id=attempt * 100 + index, name=name, run_id=int(T.RUN), run_attempt=attempt,
                 head_sha=T.SOURCE, status="completed", conclusion="success") for index, name in enumerate(names, 1)]
    return {"total_count": len(jobs), "jobs": jobs}


def publication_retry(s):
    s.cfg["publication_attempt"] = "2"
    s.api.conclusion = "failure"
    s.api.job_lists[1]["jobs"][-1]["conclusion"] = "failure"


def assert_no_mutations(api):
    assert not any(e[0] in ("PATCH", "POST", "upload", "DELETE") for e in api.events)


class FakeGithub:
    def __init__(self, cfg, report, files, old):
        self.cfg, self.report, self.files = cfg, report, files
        self.events, self.data, self.groups = [], {}, {"44": {}, T.STABLE_ID: {}}
        self.next_id = 1000
        self.release = {"id": 44, "tag_name": P.TAG, "target_commitish": T.SOURCE,
                        "draft": False, "prerelease": False,
                        "body": P.release_body(report, cfg["receipt_sha256"])}
        self.status, self.conclusion = "completed", "success"
        self.attempts, self.job_lists = {}, {1: attempt_jobs(1), 2: attempt_jobs(2)}
        self.fail_new_rename = self.fail_restore = self.fail_public_new = False
        self.corrupt_package = False
        for name, raw in files.items():
            self.add("44", name, raw)
        self.add(T.STABLE_ID, "version.json", old, ident=T.OLD_ID)
        for name, ident in (*((name, values[0]) for name, values in T.PROTECTED.items()),
                            ("unrelated.txt", 999)):
            self.add(T.STABLE_ID, name, (name + " retained").encode(), ident=ident)

    def add(self, release, name, raw, ident=None):
        if ident is None:
            ident, self.next_id = self.next_id, self.next_id + 1
        asset = {"id": ident, "name": name, "size": len(raw), "state": "uploaded",
                 "digest": "sha256:" + V.sha(raw)}
        self.groups[release][name], self.data[ident] = asset, raw
        return copy.deepcopy(asset)

    def asset(self, ident):
        return next(a for group in self.groups.values() for a in group.values() if a["id"] == int(ident))

    def json(self, method, path, payload=None):
        self.events.append((method, path, copy.deepcopy(payload)))
        if path.startswith(PREFIX + "/actions/runs/" + T.RUN + "/attempts/"):
            tail = path.split("/attempts/", 1)[1]
            attempt = int(tail.split("/", 1)[0])
            if attempt not in (1, 2):
                raise ApiError(404)
            if tail.endswith("/jobs?per_page=100"):
                return copy.deepcopy(self.job_lists[attempt])
            value = {"id": int(T.RUN), "run_attempt": attempt, "head_sha": T.SOURCE, "head_branch": P.BRANCH,
                     "event": "push", "path": ".github/workflows/pruebas.yml",
                     "status": self.status if attempt == 1 else "completed",
                     "conclusion": self.conclusion if attempt == 1 else "success",
                     "head_commit": {"message": "[candidate] [release] verified"},
                     "repository": {"id": int(T.REPOSITORY_ID), "full_name": T.REPOSITORY}}
            value.update(self.attempts.get(attempt, {}))
            return copy.deepcopy(value)
        if path.startswith(PREFIX + "/actions/artifacts/"):
            ident = int(path.rsplit("/", 1)[-1])
            if ident == 100:
                name, digest = "PuertoBravo-candidate-" + T.SOURCE + ".zip", self.cfg["candidate_sha256"]
            else:
                kind = next(k for k, v in self.cfg["prepared_artifact_ids"].items() if int(v) == ident)
                name = P.RECEIPT if kind == "receipt" else self.report["assets"][kind]["file"]
                digest = V.sha(self.files[name])
            return {"id": ident, "name": name, "digest": "sha256:" + digest, "expired": False,
                    "workflow_run": {"id": int(T.RUN), "head_sha": T.SOURCE, "head_branch": P.BRANCH,
                                     "repository_id": int(T.REPOSITORY_ID),
                                     "head_repository_id": int(T.REPOSITORY_ID)}}
        if path == PREFIX + "/git/ref/tags/" + P.TAG:
            return {"object": {"type": "commit", "sha": T.SOURCE}}
        if path == PREFIX + "/releases/tags/cheats-stable":
            return {"id": int(T.STABLE_ID), "tag_name": "cheats-stable", "draft": False}
        if path in (PREFIX + "/releases/tags/" + P.TAG, PREFIX + "/releases/latest"):
            return copy.deepcopy(self.release)
        if path.endswith("/assets?per_page=100"):
            ident = path.split("/")[-2]
            return copy.deepcopy(list(self.groups[ident].values()))
        if path == PREFIX + "/releases/44":
            if method == "PATCH":
                self.release.update(payload)
            return copy.deepcopy(self.release)
        if method == "PATCH" and path.startswith(PREFIX + "/releases/assets/"):
            ident, name = int(path.rsplit("/", 1)[-1]), payload["name"]
            if name == "version.json":
                if ident != T.OLD_ID and self.fail_new_rename:
                    raise RuntimeError("Simulated new-name failure")
                if ident == T.OLD_ID and self.fail_restore:
                    raise RuntimeError("Simulated restore failure")
            for group in self.groups.values():
                old_name = next((n for n, a in group.items() if a["id"] == ident), None)
                if old_name is not None:
                    assert name not in group
                    asset = group.pop(old_name)
                    asset["name"] = name
                    group[name] = asset
                    return copy.deepcopy(asset)
        raise AssertionError("Unexpected API operation")

    def upload(self, release, path):
        self.events.append(("upload", str(release), Path(path).name))
        assert Path(path).name not in self.groups[str(release)]
        return self.add(str(release), Path(path).name, Path(path).read_bytes())

    def download_hash(self, ident, expected_bytes):
        raw = self.data[ident]
        assert len(raw) == expected_bytes
        if self.corrupt_package:
            return "0" * 64
        self.events.append(("download_hash", ident, None))
        return V.sha(raw)

    def download_bytes(self, ident, max_bytes):
        raw = self.data[ident]
        assert len(raw) <= max_bytes
        self.events.append(("download_bytes", ident, None))
        return raw

    def public_bytes(self, url, max_bytes):
        name = urllib.parse.urlparse(url).path.rsplit("/", 1)[-1]
        asset = self.groups[T.STABLE_ID].get(name)
        if asset is None:
            raise ApiError(404)
        if name == "version.json" and asset["id"] != T.OLD_ID and self.fail_public_new:
            raise RuntimeError("Public new manifest unavailable")
        self.events.append(("public", name, asset["id"]))
        return self.download_bytes(asset["id"], max_bytes)


@pytest.fixture
def setup(tmp_path, monkeypatch):
    monkeypatch.setattr(T, "SOURCE", "a" * 40)
    monkeypatch.setattr(T, "RUN", "990001")
    monkeypatch.setenv(S.SEED_ENV, SEED.hex())
    monkeypatch.setattr(E, "CLAVES_PUBLICAS", (ed25519.publica(SEED).hex(),))
    monkeypatch.setattr(E, "activa", lambda: False)
    monkeypatch.setattr(T.time, "sleep", lambda seconds: None)
    cfg = {"schema": 1, "ready": True, "remove_ambient_music": False, "source_sha": T.SOURCE, "run_id": T.RUN,
           "run_attempt": "1", "publication_attempt": "1", "repository": T.REPOSITORY, "version": P.VERSION,
           "candidate_artifact_id": "100", "candidate_sha256": "b" * 64,
           "prepared_artifact_ids": dict(zip((*P.KINDS, "receipt"), ("101", "102", "103", "104")))}
    files, assets = {}, {}
    for kind in P.KINDS:
        name = "PuertoBravo-" + P.TAG + "-" + kind + ".zip"
        raw = ("verified " + kind).encode()
        files[name] = raw
        assets[kind] = {"file": name, "bytes": len(raw), "sha256": V.sha(raw)}
    report = {"schema": 1, "published": False, "signed": False, "tag": P.TAG,
              "edition": V.marker(P.VERSION, P.BASE_VERSION), "source_sha": T.SOURCE,
              "run_id": T.RUN, "run_attempt": "1", "previous_version": P.PREVIOUS_VERSION,
              "candidate_sha256": cfg["candidate_sha256"], "notes": "Reviewed build.\n\n" + T.LIMITATION,
              "assets": assets, "source_files": {}}
    files[P.RECEIPT] = V.json_bytes(report)
    cfg["receipt_sha256"] = V.sha(files[P.RECEIPT])
    cfg["manual_notes_sha256"] = V.sha(report["notes"].encode("utf-8"))
    cfg["reviewed_notes_sha256"] = V.sha(T.active_notes(report).encode("utf-8"))
    old_doc = {"version": T.OLD_VERSION, "edicion": E.ID,
               "url": "https://github.com/" + T.REPOSITORY + "/releases/download/cheats-v" + T.OLD_VERSION + "/game.zip"}
    old = V.json_bytes(S.P.firmar(old_doc, SEED))
    monkeypatch.setattr(T, "OLD_HASH", V.sha(old))
    monkeypatch.setattr(T, "OLD_BYTES", len(old))
    monkeypatch.setattr(T, "BACKUP", "version-backup-" + T.OLD_VERSION + "-" + V.sha(old)[:16] + ".json")
    api = FakeGithub(cfg, report, files, old)
    cfg["release_id"] = "44"
    cfg["release_assets"] = {name: {"id": row["id"], "bytes": row["size"], "sha256": row["digest"][7:]}
                             for name, row in api.groups["44"].items()}
    monkeypatch.setattr(T, "PROTECTED", {
        n: (a["id"], a["size"], a["digest"].split(":", 1)[1])
        for n, a in api.groups[T.STABLE_ID].items() if n in T.PROTECTED})
    def directory(name="prepared"):
        folder = tmp_path / name
        folder.mkdir()
        for filename, raw in files.items():
            (folder / filename).write_bytes(raw)
        return folder
    return SimpleNamespace(cfg=cfg, report=report, api=api, old=old, directory=directory)


def test_activation_signs_published_bytes_switches_last_and_retains_old_manifest(setup):
    s = setup
    protected = {n: copy.deepcopy(a) for n, a in s.api.groups[T.STABLE_ID].items() if n != "version.json"}
    folder = s.directory()
    result = T.activate(s.api, s.cfg, folder)
    assert result["automatic_updates"]
    assert (folder / P.RECEIPT).read_bytes() == s.api.files[P.RECEIPT]
    assert json.loads((folder / "signed-receipt.json").read_bytes())["notes_sha256"] == V.sha(T.active_notes(s.report).encode("utf-8"))
    stable = s.api.groups[T.STABLE_ID]
    assert stable[T.BACKUP]["id"] == T.OLD_ID
    assert s.api.data[stable[T.BACKUP]["id"]] == s.old
    raw = s.api.data[stable["version.json"]["id"]]
    T.verify_new(raw, s.report)
    assert raw == s.api.data[s.api.groups["44"]["version.json"]["id"]]
    assert {n: stable[n] for n in protected} == protected
    assert T.LIMITATION not in s.api.release["body"] and T.MANUAL_STATUS not in s.api.release["body"]
    assert "<!-- puertobravo-manual-release " in s.api.release["body"]
    switched = next(i for i, e in enumerate(s.api.events) if e[0] == "PATCH" and e[2] == {"name": "version.json"})
    assert len([e for e in s.api.events[:switched] if e[0] == "download_hash"]) == 4
    assert any(e[0] == "public" and str(e[1]).startswith("version-pending-") for e in s.api.events[:switched])
    assert not any(e[0] == "DELETE" for e in s.api.events)


def test_successful_activation_retry_is_read_only_and_reuses_manifest(setup):
    s = setup
    first = T.activate(s.api, s.cfg, s.directory())
    s.api.events.clear()
    again = T.activate(s.api, s.cfg, s.directory("retry"))
    assert again["manifest_sha256"] == first["manifest_sha256"] and again["resumed"]
    assert not any(e[0] in ("PATCH", "upload", "DELETE") for e in s.api.events)


@pytest.mark.parametrize("failure", ["fail_new_rename", "fail_public_new"])
def test_failed_transition_restores_and_verifies_the_original_manifest(setup, failure):
    s = setup
    setattr(s.api, failure, True)
    with pytest.raises(T.TransitionFailed) as caught:
        T.activate(s.api, s.cfg, s.directory())
    assert caught.value.restored is True
    assert s.api.groups[T.STABLE_ID]["version.json"]["id"] == T.OLD_ID
    assert s.api.public_bytes(E.BASE_URL + "version.json", A_LIMIT) == s.old
    assert T.ACTIVE_STATUS not in s.api.release["body"]
    retained = s.api.groups[T.STABLE_ID]["componentes.json"]
    assert retained["id"] == 865786680
    assert s.api.data[retained["id"]] == b"componentes.json retained"


A_LIMIT = 256 * 1024


def test_rollback_failure_is_reported_and_exact_partial_state_can_resume(setup):
    s = setup
    s.api.fail_new_rename = s.api.fail_restore = True
    with pytest.raises(T.TransitionFailed) as caught:
        T.activate(s.api, s.cfg, s.directory())
    assert caught.value.restored is False
    assert "version.json" not in s.api.groups[T.STABLE_ID]
    assert s.api.groups[T.STABLE_ID][T.BACKUP]["id"] == T.OLD_ID
    s.api.fail_new_rename = s.api.fail_restore = False
    assert T.activate(s.api, s.cfg, s.directory("recovery"))["automatic_updates"]


@pytest.mark.parametrize("field,value", [("status", "in_progress"), ("conclusion", "failure")])
def test_manual_run_must_complete_successfully_before_any_mutation(setup, field, value):
    s = setup
    setattr(s.api, field, value)
    with pytest.raises(ValueError, match="finish successfully"):
        T.activate(s.api, s.cfg, s.directory())
    assert not any(e[0] in ("PATCH", "upload", "DELETE") for e in s.api.events)


def test_changed_package_or_unreviewed_config_cannot_activate(setup):
    s = setup
    untouched = s.directory()
    for overrides in ({"ready": False}, {"source_sha": "5fb4889901bdfdbad165195efa2d88137f4ed5ec"},
                      {"run_id": "48730009793"},
                      {"source_sha": "389d684a3ec76f6efd13327362d02443ae5cc33e"},
                      {"run_id": "48742426544"},
                      {"source_sha": "cc1d0bb8fe8fd69169ad3c953a46fcc5713bee02"},
                      {"run_id": "48750171363"},
                      {"source_sha": "130b5efd5367d8c4431376222f36d197ed08c8da"},
                      {"run_id": "48755669371"}, {"version": "1.8.5.2"},
                      {"source_sha": "c0b1137bb80058367bbab85f6c44e867456d6de5"},
                      {"run_id": "48775073932"}, {"source_sha": "d9916d0242ed58125866e5c4771d886964a0a0a6"},
                      {"run_id": "48777018595"}, {"version": "1.8.5.3"},
                      {"source_sha": "88ed8814e175f0f3b601a3d449df6757d71a7243"}, {"run_id": "48786970211"}):
        with pytest.raises(ValueError, match="configuration"):
            T.activate(s.api, dict(s.cfg, **overrides), untouched)
    folder = s.directory("tampered")
    (folder / s.report["assets"]["source"]["file"]).write_bytes(b"changed")
    with pytest.raises(ValueError, match="changed"):
        T.activate(s.api, s.cfg, folder)
    assert not any(e[0] in ("PATCH", "upload", "DELETE") for e in s.api.events)


def test_existing_unsigned_or_unexpected_stable_manifest_is_never_replaced(setup, monkeypatch):
    s = setup
    changed = V.json_bytes({"version": "1.8.4", "edicion": E.ID})
    s.api.data[T.OLD_ID] = changed
    s.api.groups[T.STABLE_ID]["version.json"].update(size=len(changed), digest="sha256:" + V.sha(changed))
    monkeypatch.setattr(T, "OLD_HASH", V.sha(changed))
    monkeypatch.setattr(T, "OLD_BYTES", len(changed))
    with pytest.raises(ValueError, match="Unexpected signed version"):
        T.activate(s.api, s.cfg, s.directory())
    assert not any(e[0] == "PATCH" and "/releases/assets/" in e[1] for e in s.api.events)
    assert s.api.groups[T.STABLE_ID]["version.json"]["id"] == T.OLD_ID


def test_altered_published_bytes_fail_before_signing_or_manifest_upload(setup):
    s = setup
    s.api.corrupt_package = True
    folder = s.directory()
    with pytest.raises(ValueError, match="Published package bytes"):
        T.activate(s.api, s.cfg, folder)
    assert not (folder / "version.json").exists()
    assert not any(e[0] in ("PATCH", "upload") for e in s.api.events)


def test_only_fixed_explicit_activation_push_is_authorised():
    env = {"GITHUB_ACTIONS": "true", "GITHUB_REPOSITORY": T.REPOSITORY,
           "GITHUB_REF": "refs/heads/" + T.BRANCH, "GITHUB_EVENT_NAME": "push", "GITHUB_SHA": "a" * 40}
    event = {"head_commit": {"id": "a" * 40, "message": T.MARKER + " reviewed provenance"},
             "repository": {"full_name": T.REPOSITORY, "id": int(T.REPOSITORY_ID)}}
    T.authorised_context(env, event)
    for key, value in (("GITHUB_EVENT_NAME", "workflow_dispatch"), ("GITHUB_REF", "refs/heads/main"),
                       ("GITHUB_REF", "refs/heads/community/activate-1.8.5.4"),
                       ("GITHUB_REF", "refs/heads/release/activate-1.8.5.3"),
                       ("GITHUB_REPOSITORY", "another/game")):
        with pytest.raises(ValueError):
            T.authorised_context(dict(env, **{key: value}), event)

    old_event = copy.deepcopy(event)
    old_event["head_commit"]["message"] = "[activate-updater-1.8.5.3] previous release"
    with pytest.raises(ValueError):
        T.authorised_context(env, old_event)


def test_changed_artifact_metadata_is_rejected_before_signing(setup, monkeypatch):
    s = setup
    original = s.api.json
    def response(method, path, payload=None):
        value = original(method, path, payload)
        if path.endswith("/actions/artifacts/103"):
            value["digest"] = "sha256:" + "0" * 64
        return value
    monkeypatch.setattr(s.api, "json", response)
    folder = s.directory()
    with pytest.raises(ValueError, match="artifact"):
        T.activate(s.api, s.cfg, folder)
    assert not (folder / "version.json").exists()
    assert not any(e[0] in ("PATCH", "upload") for e in s.api.events)


def test_signed_manifest_with_wrong_core_hash_is_rejected(setup):
    s = setup
    folder = s.directory()
    T.F.sign(folder, receipt_sha256=s.cfg["receipt_sha256"], reviewed_notes=T.active_notes(s.report))
    raw = (folder / "version.json").read_bytes()
    doc = json.loads(raw)
    doc["sha256"] = "0" * 64
    changed = V.json_bytes(S.P.firmar(doc, SEED))
    with pytest.raises(ValueError, match="verified release"):
        T.verify_new(changed, s.report)


def test_invalid_predecessor_signature_never_switches_stable(setup, monkeypatch):
    s = setup
    import json
    doc = json.loads(s.old)
    doc["firma_ed25519"] = "invalid"
    raw = V.json_bytes(doc)
    s.api.data[T.OLD_ID] = raw
    s.api.groups[T.STABLE_ID]["version.json"].update(size=len(raw), digest="sha256:" + V.sha(raw))
    monkeypatch.setattr(T, "OLD_HASH", V.sha(raw))
    monkeypatch.setattr(T, "OLD_BYTES", len(raw))
    with pytest.raises(T.A.ErrorActualizacion):
        T.activate(s.api, s.cfg, s.directory())
    assert s.api.groups[T.STABLE_ID]["version.json"]["id"] == T.OLD_ID
    assert not any(e[0] == "PATCH" and "/releases/assets/" in e[1] for e in s.api.events)


def test_transient_stale_public_bytes_and_http_error_require_exact_new_bytes(setup, monkeypatch):
    s = setup
    original = s.api.public_bytes
    calls, sleeps = [], []
    def response(url, max_bytes):
        if (url == T.E.BASE_URL + "version.json"
                and s.api.groups[T.STABLE_ID]["version.json"]["id"] != T.OLD_ID):
            calls.append(url)
            if len(calls) == 1:
                return s.old
            if len(calls) == 2:
                raise ApiError(404)
        return original(url, max_bytes)
    monkeypatch.setattr(s.api, "public_bytes", response)
    monkeypatch.setattr(T.time, "sleep", sleeps.append)
    assert T.activate(s.api, s.cfg, s.directory())["automatic_updates"]
    assert calls == [T.E.BASE_URL + "version.json"] * 3
    assert sleeps == [T.CANONICAL_RETRY_SECONDS] * 2


@pytest.mark.parametrize("mismatch", ["signed-predecessor", "corrupted", "reformatted"])
def test_permanent_public_mismatch_is_bounded_and_requires_verified_rollback(setup, monkeypatch, mismatch):
    s = setup
    original = s.api.public_bytes
    seen = []
    def response(url, max_bytes):
        raw = original(url, max_bytes)
        if (url == T.E.BASE_URL + "version.json"
                and s.api.groups[T.STABLE_ID]["version.json"]["id"] != T.OLD_ID):
            if mismatch == "signed-predecessor":
                raw = s.old
            elif mismatch == "corrupted":
                raw = b"?" * len(raw)
            else:
                raw = json.dumps(json.loads(raw), separators=(",", ":")).encode()
            seen.append(raw)
        return raw
    monkeypatch.setattr(s.api, "public_bytes", response)
    with pytest.raises(T.TransitionFailed) as caught:
        T.activate(s.api, s.cfg, s.directory())
    error = caught.value
    assert error.restored is True and error.rollback == {"phase": "complete"}
    assert error.transition["phase"] == "verify-new-public"
    assert error.transition["error_type"] == "PublicVerificationFailed"
    assert error.transition["attempts"] == T.CANONICAL_ATTEMPTS and len(seen) == T.CANONICAL_ATTEMPTS
    assert error.transition["observed_sha256"] == V.sha(seen[-1])
    assert error.transition["observed_sha256"] != error.transition["expected_sha256"]
    assert s.api.groups[T.STABLE_ID]["version.json"]["id"] == T.OLD_ID


def test_protocol_read_failure_after_switch_is_sanitized_and_rolls_back(setup, monkeypatch):
    import http.client
    import io
    from herramientas.github_actualizacion_comunidad import Github
    s = setup
    secret = "not-a-real-token; https://cdn.invalid/file?signature=private"
    class BrokenResponse(io.BytesIO):
        def read(self, amount=-1):
            raise http.client.IncompleteRead(secret.encode(), 10)
    class BrokenOpener:
        def open(self, request, timeout):
            return BrokenResponse()
    transport = Github("synthetic-token", BrokenOpener())
    original = s.api.public_bytes
    def response(url, max_bytes):
        if (url == T.E.BASE_URL + "version.json"
                and s.api.groups[T.STABLE_ID]["version.json"]["id"] != T.OLD_ID):
            return transport.public_bytes(url, max_bytes)
        return original(url, max_bytes)
    monkeypatch.setattr(s.api, "public_bytes", response)
    with pytest.raises(T.TransitionFailed) as caught:
        T.activate(s.api, s.cfg, s.directory())
    assert caught.value.restored is True
    assert caught.value.transition["phase"] == "verify-new-public"
    assert caught.value.transition["last_error"] == {"error_type": "RuntimeError"}
    assert secret not in json.dumps(caught.value.transition)


def test_lost_rename_response_discovers_remote_change_before_restoring(setup, monkeypatch):
    s = setup
    original = s.api.json
    lost = False
    def response(method, path, payload=None):
        nonlocal lost
        value = original(method, path, payload)
        if (method == "PATCH" and payload == {"name": "version.json"}
                and not path.endswith("/" + str(T.OLD_ID)) and not lost):
            lost = True
            raise RuntimeError("Simulated lost response after successful rename")
        return value
    monkeypatch.setattr(s.api, "json", response)
    with pytest.raises(T.TransitionFailed) as caught:
        T.activate(s.api, s.cfg, s.directory())
    assert caught.value.transition == {"phase": "rename-new", "error_type": "RuntimeError"}
    assert caught.value.restored is True and caught.value.rollback == {"phase": "complete"}
    assert s.api.groups[T.STABLE_ID]["version.json"]["id"] == T.OLD_ID


def test_failed_rollback_keeps_its_own_phase_and_type(setup):
    s = setup
    s.api.fail_new_rename = s.api.fail_restore = True
    with pytest.raises(T.TransitionFailed) as caught:
        T.activate(s.api, s.cfg, s.directory())
    assert caught.value.restored is False
    assert caught.value.transition == {"phase": "rename-new", "error_type": "RuntimeError"}
    assert caught.value.rollback == {"phase": "restore-old-name", "error_type": "RuntimeError"}


def test_changed_unrelated_asset_prevents_claiming_verified_rollback(setup, monkeypatch):
    s = setup
    original = s.api.public_bytes
    changed = False
    def response(url, max_bytes):
        nonlocal changed
        raw = original(url, max_bytes)
        if (url == T.E.BASE_URL + "version.json"
                and s.api.groups[T.STABLE_ID]["version.json"]["id"] != T.OLD_ID and not changed):
            changed = True
            s.api.groups[T.STABLE_ID]["unrelated.txt"]["digest"] = "sha256:" + "0" * 64
        return raw
    monkeypatch.setattr(s.api, "public_bytes", response)
    with pytest.raises(T.TransitionFailed) as caught:
        T.activate(s.api, s.cfg, s.directory())
    assert caught.value.transition["phase"] == "verify-protected-assets"
    assert caught.value.rollback["phase"] == "verify-protected-assets"
    assert caught.value.restored is False
    assert s.api.groups[T.STABLE_ID]["version.json"]["id"] == T.OLD_ID
    assert not any(event[0] == "DELETE" for event in s.api.events)


def test_main_persists_safe_failure_receipt_even_after_verified_rollback(setup, monkeypatch, tmp_path, capsys):
    s = setup
    publication_retry(s)
    folder = s.directory()
    root = tmp_path / "root"
    (root / "docs").mkdir(parents=True)
    (root / "docs/release-activation-1.8.5.7.json").write_text(json.dumps(s.cfg), encoding="utf-8")
    event = tmp_path / "event.json"
    event.write_text("{}", encoding="utf-8")
    monkeypatch.setenv("RUNNER_TEMP", str(tmp_path))
    monkeypatch.setenv("GITHUB_EVENT_PATH", str(event))
    monkeypatch.setattr(P, "ROOT", root)
    monkeypatch.setattr(T, "authorised_context", lambda env, event: None)
    monkeypatch.setattr(T, "Github", lambda token: s.api)
    monkeypatch.setattr(T.sys, "argv", ["activation", "activate", "--directory", str(folder)])
    secret = "not-a-real-token; Authorization: hidden; https://cdn.invalid/?signature=hidden"
    original = s.api.json
    def response(method, path, payload=None):
        if (method == "PATCH" and payload == {"name": "version.json"}
                and not path.endswith("/" + str(T.OLD_ID))):
            raise RuntimeError(secret)
        return original(method, path, payload)
    monkeypatch.setattr(s.api, "json", response)
    assert T.main() == 1
    receipt = (tmp_path / "release-activation-result.json").read_text(encoding="utf-8")
    result = json.loads(receipt)
    assert result["automatic_updates"] is False and result["rollback_verified"] is True
    assert result["transition"] == {"phase": "rename-new", "error_type": "RuntimeError"}
    assert result["rollback"] == {"phase": "complete"}
    assert result["source_sha"] == T.SOURCE and result["manual_run"] == T.RUN
    assert result["run_attempt"] == "1" and result["publication_attempt"] == "2"
    assert secret not in receipt and secret not in capsys.readouterr().err


@pytest.mark.parametrize("name,limit,window", [
    ("version.json", T.CANONICAL_ATTEMPTS, T.CANONICAL_WINDOW_SECONDS),
    ("version-pending-test.json", T.PUBLIC_ATTEMPTS, T.PUBLIC_WINDOW_SECONDS),
])
def test_public_retry_deadline_stops_without_accepting_stale_bytes(monkeypatch, name, limit, window):
    clock = [0.0]
    calls, sleeps = [], []
    def sleep(seconds):
        sleeps.append(seconds)
        clock[0] += seconds
    def public_bytes(url, max_bytes):
        calls.append((url, clock[0]))
        clock[0] += 1.0
        return b"stale"
    monkeypatch.setattr(T.time, "monotonic", lambda: clock[0])
    monkeypatch.setattr(T.time, "sleep", sleep)
    with pytest.raises(T.PublicVerificationFailed) as caught:
        T.public_verified(SimpleNamespace(public_bytes=public_bytes), name, b"expected")
    assert 1 < len(calls) <= limit
    assert all(url == T.E.BASE_URL + name and started < window for url, started in calls)
    assert clock[0] == window
    assert sum(sleeps) <= window
    assert caught.value.details["attempts"] == len(calls)
    assert caught.value.details["retry_window_seconds"] == window
    assert caught.value.details["observed_sha256"] == V.sha(b"stale")
    assert caught.value.details["expected_sha256"] == V.sha(b"expected")


def test_exact_canonical_bytes_can_converge_near_the_window_end(monkeypatch):
    clock = [0.0]
    starts = []
    def sleep(seconds):
        clock[0] += seconds
    def public_bytes(url, max_bytes):
        starts.append((url, clock[0]))
        return b"expected" if clock[0] >= 585 else b"stale"
    monkeypatch.setattr(T.time, "monotonic", lambda: clock[0])
    monkeypatch.setattr(T.time, "sleep", sleep)
    T.public_verified(SimpleNamespace(public_bytes=public_bytes), "version.json", b"expected")
    assert starts[-1] == (T.E.BASE_URL + "version.json", 585)
    assert len(starts) <= T.CANONICAL_ATTEMPTS
    assert all(url == T.E.BASE_URL + "version.json" for url, _ in starts)


def test_rollback_gets_its_own_full_canonical_convergence_window(setup, monkeypatch):
    s = setup
    clock = [0.0]
    state = {"switched": False, "rollback_start": None, "new": None}
    original = s.api.public_bytes
    def sleep(seconds):
        clock[0] += seconds
    def public_bytes(url, max_bytes):
        raw = original(url, max_bytes)
        if url == T.E.BASE_URL + "version.json":
            if s.api.groups[T.STABLE_ID]["version.json"]["id"] != T.OLD_ID:
                state["switched"], state["new"] = True, raw
                return s.old
            if state["switched"]:
                if state["rollback_start"] is None:
                    state["rollback_start"] = clock[0]
                if clock[0] - state["rollback_start"] < 585:
                    return state["new"]
        return raw
    monkeypatch.setattr(T.time, "monotonic", lambda: clock[0])
    monkeypatch.setattr(T.time, "sleep", sleep)
    monkeypatch.setattr(s.api, "public_bytes", public_bytes)
    with pytest.raises(T.TransitionFailed) as caught:
        T.activate(s.api, s.cfg, s.directory())
    assert caught.value.restored is True and caught.value.rollback == {"phase": "complete"}
    assert caught.value.transition["phase"] == "verify-new-public"
    assert caught.value.transition["retry_window_seconds"] == T.CANONICAL_WINDOW_SECONDS
    assert state["rollback_start"] == T.CANONICAL_WINDOW_SECONDS
    assert clock[0] == T.CANONICAL_WINDOW_SECONDS + 585
    assert s.api.groups[T.STABLE_ID]["version.json"]["id"] == T.OLD_ID


def test_already_activated_resume_uses_the_same_canonical_window_without_writes(setup, monkeypatch):
    s = setup
    T.activate(s.api, s.cfg, s.directory())
    s.api.events.clear()
    clock = [0.0]
    original = s.api.public_bytes
    def sleep(seconds):
        clock[0] += seconds
    def public_bytes(url, max_bytes):
        if url == T.E.BASE_URL + "version.json" and clock[0] < 585:
            return s.old
        return original(url, max_bytes)
    monkeypatch.setattr(T.time, "monotonic", lambda: clock[0])
    monkeypatch.setattr(T.time, "sleep", sleep)
    monkeypatch.setattr(s.api, "public_bytes", public_bytes)
    result = T.activate(s.api, s.cfg, s.directory("retry"))
    assert result["automatic_updates"] and result["resumed"] and clock[0] == 585
    assert not any(event[0] in ("PATCH", "upload", "DELETE") for event in s.api.events)


@pytest.mark.parametrize("name,attempts", [
    ("version.json", 42), ("version-pending-test.json", 17),
    ("version.json", 0), ("version.json", True),
])
def test_public_attempt_override_cannot_remove_the_policy_bound(name, attempts):
    def unexpected(*args, **kwargs):
        raise AssertionError("No read is permitted with an invalid retry bound")
    with pytest.raises(ValueError, match="bounded"):
        T.public_verified(SimpleNamespace(public_bytes=unexpected), name, b"expected", attempts=attempts)


def test_reviewed_release_notes_match_the_versioned_manual_document():
    notes = (P.ROOT / ("docs/manual-release-" + P.VERSION + ".md")).read_text(encoding="utf-8")
    assert notes.count(T.LIMITATION) == 1
    active = T.active_notes({"notes": notes})
    assert T.LIMITATION not in active and active.count(T.ACTIVE_NOTES) == 1
    assert notes.replace(T.LIMITATION, T.ACTIVE_NOTES) == active


def test_publication_only_retry_preserves_original_receipt_and_candidate_attempt(setup, monkeypatch, tmp_path):
    s = setup
    publication_retry(s)
    ctx = T.authenticate(s.api, s.cfg)
    assert ctx["run_attempt"] == "1"
    assert ctx["source_sha"] == T.SOURCE and ctx["run_id"] == T.RUN
    assert_no_mutations(s.api)
    paths = [event[1] for event in s.api.events if event[0] == "GET"]
    for attempt in (1, 2):
        assert PREFIX + "/actions/runs/" + T.RUN + "/attempts/" + str(attempt) + "/jobs?per_page=100" in paths
    folder = s.directory()
    result = T.activate(s.api, s.cfg, folder)
    assert result["automatic_updates"] and result["run_attempt"] == "1" and result["publication_attempt"] == "2"
    monkeypatch.setenv("RUNNER_TEMP", str(tmp_path))
    assert T.result_receipt(result)
    public = json.loads((tmp_path / "release-activation-result.json").read_bytes())
    assert public["run_attempt"] == "1" and public["publication_attempt"] == "2"
    assert (folder / P.RECEIPT).read_bytes() == s.api.files[P.RECEIPT]
    assert json.loads((folder / P.RECEIPT).read_bytes())["run_attempt"] == "1"


@pytest.mark.parametrize("publication", [None, "", 0, -1, True, "0", "1.0"])
def test_publication_attempt_is_required_positive_and_not_guessed(setup, publication):
    s = setup
    if publication is None:
        s.cfg.pop("publication_attempt")
    else:
        s.cfg["publication_attempt"] = publication
    with pytest.raises(ValueError):
        T.authenticate(s.api, s.cfg)
    assert not s.api.events


def test_publication_cannot_precede_candidate_or_refer_to_future_attempt(setup):
    s = setup
    with pytest.raises(ValueError, match="precede"):
        T.authenticate(s.api, dict(s.cfg, run_attempt="2", publication_attempt="1"))
    assert not s.api.events
    with pytest.raises(ApiError):
        T.authenticate(s.api, dict(s.cfg, publication_attempt="3"))
    assert_no_mutations(s.api)


@pytest.mark.parametrize("attempt", [1, 2])
@pytest.mark.parametrize("field,value", [
    ("id", 9), ("run_attempt", 3), ("head_sha", "e" * 40), ("head_branch", "another"),
    ("event", "workflow_dispatch"), ("path", ".github/workflows/another.yml"),
    ("repository", {"id": 9, "full_name": T.REPOSITORY}),
    ("repository", {"id": int(T.REPOSITORY_ID), "full_name": "other/repo"}),
    ("status", "in_progress"), ("head_commit", {"message": "[candidate] no release"}),
])
def test_both_attempt_identities_and_completion_are_authenticated(setup, attempt, field, value):
    s = setup
    publication_retry(s)
    s.api.attempts[attempt] = {field: value}
    with pytest.raises(ValueError):
        T.activate(s.api, s.cfg, s.directory())
    assert_no_mutations(s.api)


@pytest.mark.parametrize("conclusion", ["failure", "cancelled", "skipped", None])
def test_publication_attempt_must_itself_succeed(setup, conclusion):
    s = setup
    publication_retry(s)
    s.api.attempts[2] = {"conclusion": conclusion}
    with pytest.raises(ValueError, match="finish successfully"):
        T.authenticate(s.api, s.cfg)
    assert_no_mutations(s.api)


@pytest.mark.parametrize("name", SOURCE_JOBS)
@pytest.mark.parametrize("failure", ["missing", "failed", "incomplete", "skipped"])
def test_every_original_source_gate_is_required_even_if_retry_aliases_succeed(setup, name, failure):
    s = setup
    publication_retry(s)
    listing = s.api.job_lists[1]
    job = next(j for j in listing["jobs"] if j["name"] == name)
    if failure == "missing":
        listing["jobs"].remove(job)
        listing["total_count"] -= 1
    elif failure == "incomplete":
        job["status"] = "in_progress"
    else:
        job["conclusion"] = "failure" if failure == "failed" else "skipped"
    with pytest.raises(ValueError, match="required Actions job"):
        T.activate(s.api, s.cfg, s.directory())
    assert_no_mutations(s.api)


@pytest.mark.parametrize("failure", ["missing", "failed", "incomplete", "skipped"])
def test_exact_retry_publisher_is_required_not_just_successful_run_metadata(setup, failure):
    s = setup
    publication_retry(s)
    listing = s.api.job_lists[2]
    job = next(j for j in listing["jobs"] if j["name"] == PUBLISHER)
    if failure == "missing":
        listing["jobs"].remove(job)
        listing["total_count"] -= 1
    elif failure == "incomplete":
        job["status"] = "in_progress"
    else:
        job["conclusion"] = "failure" if failure == "failed" else "skipped"
    with pytest.raises(ValueError, match="required Actions job"):
        T.authenticate(s.api, s.cfg)
    assert_no_mutations(s.api)


@pytest.mark.parametrize("attempt", [1, 2])
@pytest.mark.parametrize("failure", ["duplicate-name", "duplicate-id", "missing-page", "too-many", "boolean-count",
                                     "wrong-run", "wrong-attempt", "wrong-source", "non-object"])
def test_job_evidence_is_complete_bounded_unique_and_exact(setup, attempt, failure):
    s = setup
    publication_retry(s)
    listing = s.api.job_lists[attempt]
    jobs = listing["jobs"]
    if failure == "duplicate-name":
        jobs[1]["name"] = jobs[0]["name"]
    elif failure == "duplicate-id":
        jobs[1]["id"] = jobs[0]["id"]
    elif failure == "missing-page":
        listing["total_count"] += 1
    elif failure == "too-many":
        listing["jobs"] = [dict(jobs[0], id=i + 1, name="other" + str(i)) for i in range(101)]
        listing["total_count"] = 101
    elif failure == "boolean-count":
        listing["total_count"] = True
    elif failure == "wrong-run":
        jobs[0]["run_id"] = int(T.RUN) + 1
    elif failure == "wrong-attempt":
        jobs[0]["run_attempt"] = attempt + 1
    elif failure == "wrong-source":
        jobs[0]["head_sha"] = "e" * 40
    else:
        jobs[0] = None
    with pytest.raises(ValueError):
        T.authenticate(s.api, s.cfg)
    assert_no_mutations(s.api)


@pytest.mark.parametrize("name", tuple(T.PROTECTED))
@pytest.mark.parametrize("change", ["missing", "identity", "digest"])
def test_every_retained_backup_and_component_blocks_a_changed_stable_transition(setup, name, change):
    s = setup
    group = s.api.groups[T.STABLE_ID]
    if change == "missing":
        del group[name]
    elif change == "identity":
        group[name]["id"] += 1
    else:
        group[name]["digest"] = "sha256:" + "0" * 64
    s.api.events.clear()
    with pytest.raises(ValueError, match="Protected component metadata changed"):
        T.switch_stable(s.api, s.directory(), b"not reached")
    assert_no_mutations(s.api)
    assert group["version.json"]["id"] == T.OLD_ID


@pytest.mark.parametrize("field", ["manual_notes_sha256", "reviewed_notes_sha256"])
def test_reviewed_note_hash_is_independent_and_cannot_be_silently_changed(setup, field):
    s = setup
    with pytest.raises(ValueError, match="independently reviewed"):
        T.activate(s.api, dict(s.cfg, **{field: "0" * 64}), s.directory())
    assert_no_mutations(s.api)


def test_unreviewed_operational_pins_cannot_be_enabled_by_only_flipping_ready():
    cfg = json.loads((P.ROOT / "docs/release-activation-1.8.5.7.json").read_text(encoding="utf-8"))
    assert cfg["ready"] is False and T.SOURCE == "" and T.RUN == ""
    cfg["ready"] = True
    cfg.update(run_attempt="1", publication_attempt="1", candidate_artifact_id=1,
               candidate_sha256="a" * 64, receipt_sha256="b" * 64,
               manual_notes_sha256="c" * 64, reviewed_notes_sha256="d" * 64)
    api = SimpleNamespace(json=lambda *args: pytest.fail("Unreviewed pins reached the API"))
    with pytest.raises(ValueError, match="source pin"):
        T.authenticate(api, cfg)
