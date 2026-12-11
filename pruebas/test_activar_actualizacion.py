"""Exercise signed activation and rollback with a fake GitHub; no real credentials."""
import copy
import json
from pathlib import Path
from types import SimpleNamespace
import urllib.parse

import pytest

from herramientas import activar_actualizacion as T, preparar_release as S, publicar_release as P
from herramientas import verificar_release as V
from herramientas.github_publicacion import PREFIX, ApiError
from juego import ed25519, edicion_comunidad as E

pytestmark = pytest.mark.unit
SEED = bytes(range(32))


class FakeGithub:
    def __init__(self, cfg, report, files, old):
        self.cfg, self.report, self.files = cfg, report, files
        self.events, self.data, self.groups = [], {}, {"44": {}, T.STABLE_ID: {}}
        self.next_id = 1000
        self.release = {"id": 44, "tag_name": P.TAG, "target_commitish": T.SOURCE,
                        "draft": False, "prerelease": False,
                        "body": P.release_body(report, cfg["receipt_sha256"])}
        self.status, self.conclusion = "completed", "success"
        self.fail_new_rename = self.fail_restore = self.fail_public_new = False
        self.corrupt_package = False
        for name, raw in files.items():
            self.add("44", name, raw)
        self.add(T.STABLE_ID, "version.json", old, ident=T.OLD_ID)
        for name, ident in (("componentes.json", 863045927), ("comunidad.json", 831711679), ("unrelated.txt", 999)):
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
        if path == PREFIX + "/actions/runs/" + T.RUN + "/attempts/1":
            return {"id": int(T.RUN), "run_attempt": 1, "head_sha": T.SOURCE, "head_branch": P.BRANCH,
                    "event": "push", "path": ".github/workflows/pruebas.yml", "status": self.status,
                    "conclusion": self.conclusion, "head_commit": {"message": "[candidate] [release] verified"},
                    "repository": {"id": int(T.REPOSITORY_ID), "full_name": T.REPOSITORY}}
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
    monkeypatch.setenv(S.SEED_ENV, SEED.hex())
    monkeypatch.setattr(E, "CLAVES_PUBLICAS", (ed25519.publica(SEED).hex(),))
    monkeypatch.setattr(E, "activa", lambda: False)
    monkeypatch.setattr(T.time, "sleep", lambda seconds: None)
    cfg = {"schema": 1, "ready": True, "source_sha": T.SOURCE, "run_id": T.RUN,
           "run_attempt": "1", "repository": T.REPOSITORY, "version": P.VERSION,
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
    old_doc = {"version": P.PREVIOUS_VERSION, "edicion": E.ID,
               "url": "https://github.com/" + T.REPOSITORY + "/releases/download/cheats-v1.8.5.1/game.zip"}
    old = V.json_bytes(S.P.firmar(old_doc, SEED))
    monkeypatch.setattr(T, "OLD_HASH", V.sha(old))
    monkeypatch.setattr(T, "OLD_BYTES", len(old))
    monkeypatch.setattr(T, "BACKUP", "version-backup-1.8.5.1-" + V.sha(old)[:16] + ".json")
    api = FakeGithub(cfg, report, files, old)
    monkeypatch.setattr(T, "PROTECTED", {
        n: (a["id"], a["size"], a["digest"].split(":", 1)[1])
        for n, a in api.groups[T.STABLE_ID].items() if n in ("componentes.json", "comunidad.json")})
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
                      {"run_id": "48750171363"}):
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
                       ("GITHUB_REF", "refs/heads/community/activate-1.8.5.2"),
                       ("GITHUB_REPOSITORY", "another/game")):
        with pytest.raises(ValueError):
            T.authorised_context(dict(env, **{key: value}), event)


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
    S.sign(folder, receipt_sha256=s.cfg["receipt_sha256"], reviewed_notes=T.active_notes(s.report))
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
