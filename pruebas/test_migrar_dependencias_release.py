"""Native signatures, deterministic seed provenance and transactional component migration."""
import copy
import hashlib
import io
import json
from pathlib import Path
from types import SimpleNamespace
import urllib.parse
import urllib.request
import zipfile

import pytest

from herramientas import migrar_dependencias_release as M
from juego import ed25519

pytestmark = pytest.mark.unit
SEED = bytes(range(32))


def signed(doc):
    return M.V.json_bytes(M.F.firmar(doc, SEED))


class Github:
    def __init__(self):
        self.groups, self.data, self.events = {}, {}, []
        self.next_id = 2000
        self.fail_rename = self.fail_rollback = self.lost_rename = False
        self.stale = self.corrupt_public = self.corrupt_download = False
        self.public_queue = []
        self.cfg = None

    def add(self, release, name, raw, ident):
        self.data[ident] = raw
        a = {"name": name, "id": ident, "size": len(raw), "digest": "sha256:" + M.V.sha(raw), "state": "uploaded"}
        self.groups.setdefault(release, {})[name] = a
        return a

    def asset(self, ident):
        return next(a for g in self.groups.values() for a in g.values() if a["id"] == ident)

    def json(self, method, path, payload=None):
        self.events.append((method, path, payload))
        if method == "PATCH":
            ident = int(path.rsplit("/", 1)[1])
            name = payload["name"]
            if name == M.OLD["file"]:
                if ident != M.OLD["id"] and self.fail_rename:
                    raise RuntimeError("private response body must never be printed")
                if ident == M.OLD["id"] and self.fail_rollback:
                    raise RuntimeError("private rollback response must never be printed")
            group = self.groups[M.STABLE_ID]
            previous = next(k for k, a in group.items() if a["id"] == ident)
            if name in group:
                raise ValueError("collision")
            a = group.pop(previous)
            a["name"] = name
            group[name] = a
            if self.lost_rename and name == M.OLD["file"] and ident != M.OLD["id"]:
                self.lost_rename = False
                raise RuntimeError("PATCH response was lost")
            return copy.deepcopy(a)
        if path.endswith("/assets?per_page=100"):
            ident = int(path.split("/")[-2])
            return copy.deepcopy(list(self.groups[ident].values()))
        if "/actions/runs/" in path:
            a = self.cfg["activation"]
            return {"status": "completed", "conclusion": "success", "head_sha": a["head_sha"],
                    "run_attempt": a["run_attempt"], "head_branch": "release/activate-1.8.5.4",
                    "event": "push", "repository": {"id": int(M.REPOSITORY_ID)},
                    "head_repository": {"id": int(M.REPOSITORY_ID)}}
        if "/git/ref/tags/" in path:
            tag = path.rsplit("/", 1)[1]
            sha = M.SOURCE["source_sha"] if tag == M.SOURCE["tag"] else self.cfg["activation"]["source_sha"]
            return {"object": {"type": "commit", "sha": sha}}
        if path.endswith("/releases/tags/cheats-stable"):
            return {"id": M.STABLE_ID, "draft": False}
        if path.endswith("/releases/latest") or path.endswith("/releases/tags/cheats-v1.8.5.4"):
            return {"id": self.cfg["activation"]["release_id"], "draft": False, "prerelease": False}
        if "/releases/" in path:
            ident = int(path.rsplit("/", 1)[1])
            pin = next(p for p in [M.SOURCE, *M.MUSIC] if p["release_id"] == ident)
            return {"id": ident, "tag_name": pin["tag"], "draft": False, "prerelease": False}
        raise AssertionError(path)

    def _asset_request(self, ident):
        return urllib.request.Request("https://api.github.com" + M.PREFIX + "/releases/assets/" + str(ident),
                                      headers={"Authorization": "Bearer synthetic-fixture"})

    def _download_response(self, request):
        if request.full_url.startswith("https://api.github.com/"):
            ident = int(request.full_url.rsplit("/", 1)[1])
        else:
            assert not request.has_header("Authorization")
            name = urllib.parse.urlsplit(request.full_url).path.rsplit("/", 1)[1]
            ident = self.groups[M.STABLE_ID][name]["id"]
        return io.BytesIO(self.data[ident])

    def download_bytes(self, ident, max_bytes):
        raw = self.data[ident]
        assert len(raw) <= max_bytes
        return raw

    def public_bytes(self, url, max_bytes):
        name = url.rsplit("/", 1)[1]
        self.events.append(("public", name, None))
        raw = self.data[self.groups[M.STABLE_ID][name]["id"]]
        if name == M.OLD["file"]:
            if self.public_queue:
                value = self.public_queue.pop(0)
                if isinstance(value, Exception):
                    raise value
                return value
            if raw != self.old and self.stale:
                return self.old
            if raw != self.old and self.corrupt_public:
                return raw[:-1] + bytes([raw[-1] ^ 1])
        assert len(raw) <= max_bytes
        return raw

    def download_hash(self, ident, expected_bytes):
        raw = self.data[ident]
        assert len(raw) == expected_bytes
        return "0" * 64 if self.corrupt_download else M.V.sha(raw)

    def upload(self, release, path):
        self.events.append(("upload", path.name, None))
        a = self.add(release, path.name, path.read_bytes(), self.next_id)
        self.next_id += 1
        return copy.deepcopy(a)


@pytest.fixture
def setup(tmp_path, monkeypatch):
    monkeypatch.setattr(M.E, "CLAVES_PUBLICAS", (ed25519.publica(SEED).hex(),))
    monkeypatch.setattr(M.E, "activa", lambda: False)
    monkeypatch.setattr(M.S, "signing_seed", lambda: SEED)
    clock = [0.]
    monkeypatch.setattr(M.time, "monotonic", lambda: clock[0])
    monkeypatch.setattr(M.time, "sleep", lambda seconds: clock.__setitem__(0, clock[0] + seconds))
    licence = b"Gradium model attribution\nOriginal licence terms retained.\n"
    blob = hashlib.sha1(b"blob " + str(len(licence)).encode() + b"\0" + licence).hexdigest()
    monkeypatch.setattr(M, "LICENSE_BLOB", blob)
    source = dict(M.SOURCE)
    model = b"GGUF" + bytes(range(256)) * 8
    z = io.BytesIO()
    with zipfile.ZipFile(z, "w") as archive:
        archive.writestr(M.C.MODEL_MEMBER, model)
        archive.writestr(M.LICENSE_MEMBER, licence)
        archive.writestr(M.S.SOURCE_IDENTITY, json.dumps(
            {"source_sha": source["source_sha"], "edition": {"edicion": M.E.ID}}))
        archive.writestr("other-source.py", b"retained only in the original release")
    raw_source = z.getvalue()
    source.update(bytes=len(raw_source), sha256=M.V.sha(raw_source))
    monkeypatch.setattr(M, "SOURCE", source)
    music, rows, api = [], [], Github()
    for pin in M.MUSIC:
        p = dict(pin)
        raw = b"unchanged synthetic archive for " + p["tipo"].encode()
        p.update(bytes=len(raw), sha256=M.V.sha(raw))
        music.append(p)
        rows.append({"id": p["component"], "tipo": p["tipo"], "version": 1, "file": p["file"],
                     "size": p["bytes"], "sha256": p["sha256"], "url": M.url(p["tag"], p["file"]),
                     "espejos": {"github": M.url(p["tag"], p["file"])},
                     "nombre": "Original name", "descripcion": "Original description", "requiere_juego": "1.8.5.1"})
        api.add(p["release_id"], p["file"], raw, p["id"])
    monkeypatch.setattr(M, "MUSIC", tuple(music))
    old = signed({"formato": 1, "edicion": M.E.ID, "componentes": rows})
    pin = dict(M.OLD, bytes=len(old), sha256=M.V.sha(old))
    monkeypatch.setattr(M, "OLD", pin)
    monkeypatch.setattr(M, "BACKUP", "componentes-backup-" + pin["sha256"][:16] + ".json")
    api.old = old
    api.add(M.STABLE_ID, M.OLD["file"], old, M.OLD["id"])
    api.add(source["release_id"], source["file"], raw_source, source["id"])
    community = signed({"edicion": M.E.ID, "formato": 1, "revision": 1, "datos": {}, "textos": {}})
    community_pin = dict(M.COMMUNITY, bytes=len(community), sha256=M.V.sha(community))
    monkeypatch.setattr(M, "COMMUNITY", community_pin)
    api.add(M.STABLE_ID, community_pin["file"], community, community_pin["id"])
    game = signed({"version": "1.8.5.4", "edicion": M.E.ID, "source_sha": "a" * 40})
    game_pin = {"id": 987, "file": "version.json", "bytes": len(game), "sha256": M.V.sha(game)}
    api.add(M.STABLE_ID, "version.json", game, 987)
    api.add(M.STABLE_ID, "unrelated.zip", b"unrelated retained", 988)
    folder = tmp_path / "prepared"
    receipt = M.prepare(api, folder)
    cfg = {"schema": 1, "ready": True, "repository": M.REPOSITORY, "source": M.SOURCE,
           "music": list(M.MUSIC), "components_predecessor": M.OLD,
           "receipt_sha256": M.C.digest(folder / M.RECEIPT), "seed": receipt["seed"],
           "activation": {"run_id": 17, "run_attempt": 1, "head_sha": "b" * 40, "source_sha": "a" * 40,
                          "release_id": 18, "manifest": game_pin}}
    api.cfg = cfg
    api.events.clear()
    return SimpleNamespace(api=api, cfg=cfg, folder=folder, receipt=receipt, clock=clock,
                           model=model, licence=licence, raw_source=raw_source)


def writes(api):
    return [e for e in api.events if e[0] in ("PATCH", "POST", "upload", "DELETE")]


def test_prepare_is_read_only_exact_music_and_root_model_attribution(setup):
    s = setup
    assert not writes(s.api)
    for p in M.MUSIC:
        assert (s.folder / p["file"]).read_bytes() == s.api.data[p["id"]]
    with zipfile.ZipFile(s.folder / s.receipt["seed"]["file"]) as z:
        assert set(z.namelist()) == {M.C.MODEL_MEMBER, M.LICENSE_MEMBER, "MODEL_SOURCE.json"}
        assert z.read(M.C.MODEL_MEMBER) == s.model
        assert z.read(M.LICENSE_MEMBER) == s.licence
        proof = json.loads(z.read("MODEL_SOURCE.json"))
        assert proof["source"] == M.SOURCE
        assert proof["model"]["sha256"] == M.V.sha(s.model)
        assert proof["licence"]["git_blob"] == M.LICENSE_BLOB
    assert M.verified_preparation(s.folder, s.cfg) == s.receipt


def test_repeat_preparation_is_byte_reproducible(setup, tmp_path):
    receipt = M.prepare(setup.api, tmp_path / "second")
    assert receipt == setup.receipt
    assert (tmp_path / "second" / M.RECEIPT).read_bytes() == (setup.folder / M.RECEIPT).read_bytes()
    assert M.C.digest(tmp_path / "second" / receipt["seed"]["file"]) == receipt["seed"]["sha256"]


@pytest.mark.parametrize("target", ["source-bytes", "source-tag", "source-id", "source-identity", "licence", "duplicate-model"])
def test_prepare_rejects_changed_source_provenance(setup, tmp_path, monkeypatch, target):
    s = setup
    if target == "source-bytes":
        s.api.data[M.SOURCE["id"]] += b"tamper"
    elif target == "source-id":
        s.api.groups[M.SOURCE["release_id"]][M.SOURCE["file"]]["id"] += 1
    elif target == "source-tag":
        native = s.api.json
        def json_call(method, path, payload=None):
            value = native(method, path, payload)
            if "/git/ref/tags/" in path:
                value["object"]["sha"] = "0" * 40
            return value
        monkeypatch.setattr(s.api, "json", json_call)
    else:
        original, output = zipfile.ZipFile(io.BytesIO(s.raw_source)), io.BytesIO()
        with original, zipfile.ZipFile(output, "w") as z:
            for info in original.infolist():
                raw = original.read(info)
                if target == "source-identity" and info.filename == M.S.SOURCE_IDENTITY:
                    raw = b'{"source_sha":"wrong","edition":{}}'
                if target == "licence" and info.filename == M.LICENSE_MEMBER:
                    raw += b"changed"
                z.writestr(info, raw)
            if target == "duplicate-model":
                z.writestr("duplicate/" + M.C.MODEL_MEMBER, s.model)
        raw = output.getvalue()
        M.SOURCE.update(bytes=len(raw), sha256=M.V.sha(raw))
        s.api.add(M.SOURCE["release_id"], M.SOURCE["file"], raw, M.SOURCE["id"])
    with pytest.raises((ValueError, KeyError)):
        M.prepare(s.api, tmp_path / "rejected")
    assert not writes(s.api)


def test_invalid_native_signature_refuses_before_any_write(setup, monkeypatch):
    doc = json.loads(setup.api.old)
    doc[M.A.CAMPO_FIRMA] = "A" * 88
    raw = M.V.json_bytes(doc)
    monkeypatch.setattr(M, "OLD", dict(M.OLD, bytes=len(raw), sha256=M.V.sha(raw)))
    with pytest.raises(M.A.ErrorFirma):
        M.old_manifest(raw)
    assert not writes(setup.api)


def test_signed_manifest_changes_only_two_music_urls(setup):
    old = json.loads(setup.api.old)
    raw = M.new_manifest(setup.api.old)
    doc = json.loads(raw)
    M.A.verificar_firma(doc, claves=M.E.CLAVES_PUBLICAS)
    old.pop(M.A.CAMPO_FIRMA)
    doc.pop(M.A.CAMPO_FIRMA)
    for row in old["componentes"]:
        row["url"] = row["espejos"]["github"] = M.E.BASE_URL + row["file"]
    assert doc == old
    assert [r["version"] for r in doc["componentes"]] == [1, 1]


@pytest.mark.parametrize("field", ["ready", "source", "music", "components_predecessor", "receipt_sha256", "seed", "activation"])
def test_incomplete_or_foreign_config_refuses(setup, field):
    cfg = copy.deepcopy(setup.cfg)
    cfg[field] = False if field == "ready" else {} if field in ("source", "seed", "activation") else None
    with pytest.raises((ValueError, TypeError)):
        M.migrate(setup.api, cfg, setup.folder)
    assert not writes(setup.api)


@pytest.mark.parametrize("name", [M.RECEIPT, M.ORIGINAL, "music", "seed"])
def test_prepared_tampering_refuses_before_upload(setup, name):
    if name == "music":
        name = M.MUSIC[0]["file"]
    elif name == "seed":
        name = setup.receipt["seed"]["file"]
    with (setup.folder / name).open("ab") as f:
        f.write(b"tamper")
    with pytest.raises(ValueError):
        M.migrate(setup.api, setup.cfg, setup.folder)
    assert not writes(setup.api)


@pytest.mark.parametrize("field,value", [("status", "in_progress"), ("conclusion", "failure"),
                                       ("head_sha", "0" * 40), ("run_attempt", 2),
                                       ("head_branch", "community/next-update"), ("event", "workflow_dispatch")])
def test_unfinished_or_different_activation_refuses(setup, monkeypatch, field, value):
    native = setup.api.json
    def call(method, path, payload=None):
        result = native(method, path, payload)
        if "/actions/runs/" in path:
            result[field] = value
        return result
    monkeypatch.setattr(setup.api, "json", call)
    with pytest.raises(ValueError):
        M.migrate(setup.api, setup.cfg, setup.folder)
    assert not writes(setup.api)


def test_success_preserves_protected_assets_and_retry_has_no_writes(setup):
    s = setup
    before = copy.deepcopy(s.api.groups[M.STABLE_ID])
    result = M.migrate(s.api, s.cfg, s.folder)
    assert result["migrated"] and not result["deleted"]
    after = s.api.groups[M.STABLE_ID]
    for name in ("version.json", "comunidad.json", "unrelated.zip"):
        assert after[name] == before[name]
    assert after[M.BACKUP]["id"] == M.OLD["id"]
    assert s.api.data[after[M.BACKUP]["id"]] == s.api.old
    new = s.api.data[after[M.OLD["file"]]["id"]]
    M.A.verificar_firma(json.loads(new), claves=M.E.CLAVES_PUBLICAS)
    assert json.loads(new)["componentes"][0]["version"] == 1
    assert not any(e[0] == "DELETE" for e in s.api.events)
    s.api.events.clear()
    again = M.migrate(s.api, s.cfg, s.folder)
    assert again["resumed"]
    assert not writes(s.api)
    fresh = M.prepare(s.api, s.folder.parent / "fresh-retry")
    assert fresh == s.receipt


def test_immutable_upload_download_corruption_leaves_old_feed(setup):
    setup.api.corrupt_download = True
    with pytest.raises(ValueError):
        M.migrate(setup.api, setup.cfg, setup.folder)
    assert setup.api.groups[M.STABLE_ID][M.OLD["file"]]["id"] == M.OLD["id"]
    assert not any(e[0] == "PATCH" for e in setup.api.events)


@pytest.mark.parametrize("failure", ["rename", "stale", "corrupt", "lost-response"])
def test_failed_transition_requires_verified_rollback(setup, failure):
    api = setup.api
    setattr(api, {"rename": "fail_rename", "stale": "stale", "corrupt": "corrupt_public", "lost-response": "lost_rename"}[failure], True)
    with pytest.raises(M.X.TransitionFailed) as caught:
        M.migrate(api, setup.cfg, setup.folder)
    error = caught.value
    assert error.restored is True
    assert error.rollback["phase"] == "complete"
    assert api.groups[M.STABLE_ID][M.OLD["file"]]["id"] == M.OLD["id"]
    assert "private" not in json.dumps(error.transition)
    assert not any(e[0] == "DELETE" for e in api.events)


def test_permanent_stale_public_bytes_never_count_as_success(setup):
    setup.api.stale = True
    with pytest.raises(M.X.TransitionFailed) as caught:
        M.migrate(setup.api, setup.cfg, setup.folder)
    assert caught.value.restored
    detail = caught.value.transition
    assert detail["phase"] == "verify-public"
    assert detail["observed_sha256"] == M.OLD["sha256"]
    assert 1 < detail["attempts"] <= 41
    assert setup.clock[0] == 600


def test_rollback_failure_is_reported_independently(setup):
    setup.api.stale = setup.api.fail_rollback = True
    with pytest.raises(M.X.TransitionFailed) as caught:
        M.migrate(setup.api, setup.cfg, setup.folder)
    assert caught.value.restored is False
    assert caught.value.transition["phase"] == "verify-public"
    assert caught.value.rollback == {"phase": "rename-original", "error_type": "RuntimeError"}


def test_transient_stale_bytes_then_exact_match_on_canonical_url(setup):
    new = M.new_manifest(setup.api.old)
    setup.api.public_queue = [setup.api.old, RuntimeError("private signed redirect query"), new]
    M.public_exact(setup.api, M.OLD["file"], new, canonical=True)
    assert setup.clock[0] == 30
    assert [e[1] for e in setup.api.events if e[0] == "public"] == [M.OLD["file"]] * 3


def test_no_new_request_after_deadline(setup, monkeypatch):
    calls = []
    def delayed(url, max_bytes):
        calls.append(url)
        setup.clock[0] += 301
        return setup.api.old
    monkeypatch.setattr(setup.api, "public_bytes", delayed)
    with pytest.raises(M.X.PublicVerificationFailed) as caught:
        M.public_exact(setup.api, M.OLD["file"], b"different", canonical=True)
    assert len(calls) == 2
    assert caught.value.details["attempts"] == 2
    assert setup.clock[0] == 617


def test_foreign_canonical_and_pending_collision_are_never_renamed(setup):
    api = setup.api
    old = api.groups[M.STABLE_ID].pop(M.OLD["file"])
    old["name"] = M.BACKUP
    api.groups[M.STABLE_ID][M.BACKUP] = old
    api.add(M.STABLE_ID, M.OLD["file"], b"foreign manifest", 1999)
    with pytest.raises(ValueError):
        M.migrate(api, setup.cfg, setup.folder)
    assert not any(e[0] == "PATCH" for e in api.events)
    assert api.groups[M.STABLE_ID][M.OLD["file"]]["id"] == 1999


def test_pending_collision_refuses_before_rename(setup):
    new = M.new_manifest(setup.api.old)
    name = "componentes-pending-" + M.V.sha(new)[:16] + ".json"
    setup.api.add(M.STABLE_ID, name, b"foreign", 1998)
    with pytest.raises(ValueError):
        M.migrate(setup.api, setup.cfg, setup.folder)
    assert not any(e[0] == "PATCH" for e in setup.api.events)


def test_protected_change_after_switch_causes_rollback_failure_not_success(setup, monkeypatch):
    native = setup.api.public_bytes
    changed = [False]
    def read(url, max_bytes):
        raw = native(url, max_bytes)
        if url.endswith("/" + M.OLD["file"]) and raw != setup.api.old and not changed[0]:
            changed[0] = True
            setup.api.groups[M.STABLE_ID]["unrelated.zip"]["size"] += 1
        return raw
    monkeypatch.setattr(setup.api, "public_bytes", read)
    with pytest.raises(M.X.TransitionFailed) as caught:
        M.migrate(setup.api, setup.cfg, setup.folder)
    assert caught.value.restored is False
    assert caught.value.transition["phase"] == "verify-protected"
    assert caught.value.rollback["phase"] == "verify-protected"
    assert setup.api.groups[M.STABLE_ID][M.OLD["file"]]["id"] == M.OLD["id"]


@pytest.mark.parametrize("field", ["GITHUB_REF", "GITHUB_REPOSITORY", "GITHUB_EVENT_NAME", "GITHUB_SHA"])
def test_wrong_production_context_refuses(field):
    env = {"GITHUB_ACTIONS": "true", "GITHUB_REPOSITORY": M.REPOSITORY,
           "GITHUB_REF": "refs/heads/" + M.BRANCH, "GITHUB_EVENT_NAME": "push", "GITHUB_SHA": "a" * 40}
    event = {"head_commit": {"id": "a" * 40, "message": M.MARKER + " reviewed"},
             "repository": {"id": int(M.REPOSITORY_ID), "full_name": M.REPOSITORY}}
    M.authorised_context(env, event)
    env[field] = "wrong"
    with pytest.raises(ValueError):
        M.authorised_context(env, event)


def test_interrupted_predecessor_rename_resumes_without_replacing_backup(setup):
    api = setup.api
    M.X.rename(api, M.OLD["id"], M.BACKUP)
    api.events.clear()
    result = M.migrate(api, setup.cfg, setup.folder)
    assert result["migrated"]
    assert api.groups[M.STABLE_ID][M.BACKUP]["id"] == M.OLD["id"]
    assert not any(e[0] == "PATCH" and e[2]["name"] == M.BACKUP for e in api.events)


def test_cli_persists_safe_failure_receipt_with_verified_rollback(setup, monkeypatch, tmp_path, capsys):
    api = setup.api
    api.stale = True
    event = {"head_commit": {"id": "a" * 40, "message": M.MARKER + " reviewed"},
             "repository": {"id": int(M.REPOSITORY_ID), "full_name": M.REPOSITORY}}
    event_path, config_path = tmp_path / "event.json", tmp_path / "config.json"
    event_path.write_text(json.dumps(event), encoding="utf-8")
    config_path.write_text(json.dumps(setup.cfg), encoding="utf-8")
    for key, value in {"GITHUB_ACTIONS": "true", "GITHUB_REPOSITORY": M.REPOSITORY,
                       "GITHUB_REF": "refs/heads/" + M.BRANCH, "GITHUB_EVENT_NAME": "push",
                       "GITHUB_SHA": "a" * 40, "GITHUB_EVENT_PATH": str(event_path),
                       "GH_TOKEN": "synthetic-token-never-output"}.items():
        monkeypatch.setenv(key, value)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(M, "Github", lambda token: api)
    assert M.main(["migrate", "--directory", str(setup.folder), "--config", str(config_path)]) == 1
    receipt = json.loads((tmp_path / "dependency-result.json").read_bytes())
    assert receipt["migrated"] is False
    assert receipt["rollback_verified"] is True
    assert receipt["transition"]["phase"] == "verify-public"
    assert receipt["rollback"] == {"phase": "complete"}
    output = capsys.readouterr()
    assert "synthetic-token" not in output.out + output.err
    assert "private" not in json.dumps(receipt)
