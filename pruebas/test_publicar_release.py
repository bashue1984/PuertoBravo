"""Pure provenance and mocked publication checks; never use real GitHub credentials."""
import copy
import hashlib
import io
import json
from pathlib import Path
import urllib.error

import pytest

from herramientas import publicar_release as P
from herramientas.github_publicacion import ApiError, Github, PREFIX, REPOSITORY
from juego import VERSION, VERSION_BASE, actualizador

pytestmark = pytest.mark.unit


def test_versiones_y_archivos_del_flujo_de_publicacion():
    assert (P.BASE_VERSION, P.VERSION, P.PREVIOUS_VERSION) == ("1.8.10", "1.8.10.13", "1.8.10.12")
    assert (P.BASE_VERSION, P.VERSION) == (VERSION_BASE, VERSION)
    assert actualizador.es_mas_nueva(VERSION, P.PREVIOUS_VERSION)
    assert P.TAG == "cheats-v" + VERSION
    assert P.NOTES_FILE == P.ROOT / "docs" / ("manual-release-" + VERSION + ".md")
    notas = P.NOTES_FILE.read_text(encoding="utf-8")
    limite = ("Only the separately verified signed update channel advertises automatic updates. "
              "Publishing these manual packages alone does not activate that channel.")
    assert notas.startswith("# PuertoBravo cheats " + VERSION + "\n")
    anuncio = (f"Automatic updates now advertise these verified {VERSION} packages through the existing "
               "cheats-stable channel and community signing key. Existing local music remains protected.")
    assert notas.count(limite) == 1 and len(notas) <= 6000
    assert len(notas.replace(limite, anuncio)) <= 6000
    flujo = (P.ROOT / ".github/workflows/pruebas.yml").read_text(encoding="utf-8")
    assert flujo.count("github.ref == 'refs/heads/" + P.BRANCH + "'") == 2
    assert flujo.count("startsWith(github.event.head_commit.message, '" + P.MARKER + "')") == 2
    assert "group: publish-puertobravo-" + P.TAG in flujo
    archivos = [linea.strip().split("release-ready/", 1)[1] for linea in flujo.splitlines()
                if linea.strip().startswith("path: ") and "release-ready/" in linea]
    assert sorted(archivos) == sorted([P.RECEIPT] + ["PuertoBravo-" + P.TAG + "-" + tipo + ".zip" for tipo in P.KINDS])
    assert "PUERTOBRAVO_COMMUNITY_SIGNING_SEED" not in flujo


def ctx():
    return {"source_sha": "a" * 40, "run_id": "1234", "run_attempt": "1",
            "current_attempt": "1", "repository_id": "55"}


@pytest.fixture
def prepared(tmp_path):
    c = ctx()
    assets = {}
    for kind in P.KINDS:
        name = "PuertoBravo-" + P.TAG + "-" + kind + ".zip"
        payload = ("verified-" + kind).encode()
        (tmp_path / name).write_bytes(payload)
        assets[kind] = {"file": name, "bytes": len(payload), "sha256": hashlib.sha256(payload).hexdigest()}
    report = {"schema": 1, "published": False, "signed": False, "tag": P.TAG,
              "edition": {"formato": 1, "edicion": "bashue1984-puertobravo-cheats", "repositorio": REPOSITORY,
                          "canal": "cheats-stable", "version": P.VERSION, "version_base": P.BASE_VERSION},
              "source_sha": c["source_sha"], "run_id": c["run_id"], "run_attempt": c["run_attempt"],
              "previous_version": P.PREVIOUS_VERSION, "candidate_sha256": "b" * 64,
              "notes": "Reviewed English release notes.", "assets": assets, "source_files": {}}
    (tmp_path / P.RECEIPT).write_text(json.dumps(report), encoding="utf-8")
    digest = P.sha256(tmp_path / P.RECEIPT)
    return tmp_path, report, digest, c


class FakeGithub:
    def __init__(self):
        self.release = None
        self.assets = {}
        self.data = {}
        self.events = []
        self.tag = None
        self.latest = None
        self.corrupt = None
        self.fail_upload = None
        self.artifacts = {}
        self.run = {"id": 1234, "run_attempt": 1, "head_sha": "a" * 40, "head_branch": P.BRANCH,
                    "event": "push", "path": ".github/workflows/pruebas.yml",
                    "repository": {"id": 55, "full_name": REPOSITORY}}

    def json(self, method, path, payload=None):
        self.events.append((method, path))
        if method == "GET" and path == PREFIX + "/actions/runs/1234/attempts/1":
            return copy.deepcopy(self.run)
        if method == "GET" and path.startswith(PREFIX + "/actions/artifacts/"):
            return copy.deepcopy(self.artifacts[path.rsplit("/", 1)[-1]])
        if method == "GET" and path == PREFIX + "/releases/tags/cheats-v" + P.PREVIOUS_VERSION:
            return {"id": 1, "tag_name": "cheats-v" + P.PREVIOUS_VERSION, "draft": False}
        if method == "GET" and path == PREFIX + "/git/ref/tags/" + P.TAG:
            if self.tag is None:
                raise ApiError(404)
            return {"object": {"type": "commit", "sha": self.tag}}
        if method == "GET" and path == PREFIX + "/releases/latest":
            if self.latest == 44:
                return copy.deepcopy(self.release)
            return {"id": self.latest, "tag_name": "some-other-release", "draft": False, "prerelease": False}
        if method == "GET" and path == PREFIX + "/releases/tags/" + P.TAG:
            if self.release is None or self.release["draft"]:
                raise ApiError(404)
            return copy.deepcopy(self.release)
        if method == "GET" and path == PREFIX + "/releases?per_page=100&page=1":
            return [copy.deepcopy(self.release)] if self.release else []
        if method == "GET" and path == PREFIX + "/releases/44":
            return copy.deepcopy(self.release)
        if method == "POST" and path == PREFIX + "/releases":
            self.release = dict(copy.deepcopy(payload), id=44)
            return copy.deepcopy(self.release)
        if method == "GET" and path == PREFIX + "/releases/44/assets?per_page=100":
            return copy.deepcopy(list(self.assets.values()))
        if method == "PATCH" and path == PREFIX + "/releases/44":
            self.release.update(payload)
            self.tag = self.release["target_commitish"]
            if payload.get("make_latest") == "true":
                self.latest = 44
            return copy.deepcopy(self.release)
        raise AssertionError("Unexpected mocked API call: " + method + " " + path)

    def upload(self, release_id, path):
        assert release_id == "44"
        path = Path(path)
        if self.fail_upload == path.name:
            raise RuntimeError("Simulated interrupted upload")
        assert path.name not in self.assets
        payload = path.read_bytes()
        ident = len(self.data) + 100
        asset = {"id": ident, "name": path.name, "state": "uploaded", "size": len(payload),
                 "digest": "sha256:" + hashlib.sha256(payload).hexdigest()}
        self.assets[path.name] = asset
        self.data[ident] = payload
        self.events.append(("upload", path.name))
        return copy.deepcopy(asset)

    def download_hash(self, asset_id, expected_bytes):
        payload = self.data[asset_id]
        assert len(payload) == expected_bytes
        self.events.append(("download", asset_id))
        if asset_id == self.corrupt:
            return "0" * 64
        return hashlib.sha256(payload).hexdigest()


def validated(prepared):
    directory, _, digest, c = prepared
    return P.verified_packages(directory, digest, c, "b" * 64)


def test_only_explicit_authorised_push_can_release():
    env = {"GITHUB_ACTIONS": "true", "GITHUB_REPOSITORY": REPOSITORY, "GITHUB_EVENT_NAME": "push",
           "GITHUB_REF": "refs/heads/" + P.BRANCH, "GITHUB_SHA": "a" * 40,
           "GITHUB_RUN_ID": "1234", "GITHUB_RUN_ATTEMPT": "2"}
    event = {"repository": {"full_name": REPOSITORY, "id": 55},
             "head_commit": {"id": "a" * 40, "message": "[candidate] [release] reviewed build"}}
    actual = P.context(env, event)
    assert P.provenance(actual, "1")["run_attempt"] == "1"
    with pytest.raises(ValueError):
        P.provenance(actual, "3")
    for key, value in (("GITHUB_EVENT_NAME", "pull_request"), ("GITHUB_REF", "refs/heads/main"),
                       ("GITHUB_REPOSITORY", "other/game"), ("GITHUB_SHA", "c" * 40)):
        with pytest.raises(ValueError):
            P.context(dict(env, **{key: value}), event)
    for message in ("[candidate] build", "changes [release]", "[candidate] unrelated [release]"):
        wrong = copy.deepcopy(event)
        wrong["head_commit"]["message"] = message
        with pytest.raises(ValueError):
            P.context(env, wrong)


def test_run_and_artifact_are_bound_to_repository_commit_and_digest():
    api = FakeGithub()
    c = ctx()
    artifact = {"id": 900, "name": "candidate.zip", "expired": False, "digest": "sha256:" + "b" * 64,
                "workflow_run": {"id": 1234, "repository_id": 55, "head_repository_id": 55,
                                 "head_branch": P.BRANCH, "head_sha": "a" * 40}}
    api.artifacts["900"] = artifact
    assert P.authenticate_run(api, c)["id"] == 1234
    assert P.authenticate_artifact(api, c, "900", "b" * 64, "candidate.zip")["id"] == 900
    for key, value in (("expired", True), ("digest", "sha256:" + "c" * 64), ("name", "other.zip")):
        api.artifacts["900"] = dict(artifact, **{key: value})
        with pytest.raises(ValueError):
            P.authenticate_artifact(api, c, "900", "b" * 64, "candidate.zip")
    for key, value in (("id", 999), ("head_sha", "c" * 40), ("head_repository_id", 999)):
        api.artifacts["900"] = dict(artifact, workflow_run=dict(artifact["workflow_run"], **{key: value}))
        with pytest.raises(ValueError):
            P.authenticate_artifact(api, c, "900", "b" * 64, "candidate.zip")
    api.run["head_sha"] = "c" * 40
    with pytest.raises(ValueError):
        P.authenticate_run(api, c)


def test_changed_local_package_is_rejected_before_publication(prepared):
    directory, report, digest, c = prepared
    target = directory / report["assets"]["source"]["file"]
    target.write_bytes(b"x" * target.stat().st_size)
    with pytest.raises(ValueError, match="changed"):
        P.verified_packages(directory, digest, c, "b" * 64)


@pytest.mark.parametrize("filename", ["version.json", "signed-receipt.json", "extra.zip"])
def test_manual_publication_never_accepts_a_manifest_or_extra_asset(prepared, filename):
    directory, _, digest, c = prepared
    (directory / filename).write_text("{}", encoding="utf-8")
    with pytest.raises(ValueError, match="Unexpected"):
        P.verified_packages(directory, digest, c, "b" * 64)


def test_changed_receipt_hash_or_source_is_rejected(prepared):
    directory, _, digest, c = prepared
    with pytest.raises(ValueError):
        P.verified_packages(directory, "0" * 64, c, "b" * 64)
    with pytest.raises(ValueError):
        P.verified_packages(directory, digest, dict(c, source_sha="c" * 40), "b" * 64)
    with pytest.raises(ValueError):
        P.verified_packages(directory, digest, c, "d" * 64)


def test_every_asset_is_downloaded_and_verified_before_publishing(prepared):
    report, assets = validated(prepared)
    api = FakeGithub()
    result = P.publish_manual(api, report, assets, prepared[2])
    assert result["manual_published"] and not result["automatic_updates"] and not result["cheats_stable_changed"]
    assert len(api.assets) == 4 and api.release["draft"] is False
    assert api.release["make_latest"] == "true" and api.latest == 44 and result["github_latest"]
    assert "automatic updates do not yet advertise" in api.release["body"]
    patch = next(i for i, e in enumerate(api.events) if e[0] == "PATCH")
    downloads = [i for i, e in enumerate(api.events) if e[0] == "download"]
    assert len(downloads) == 4 and max(downloads) < patch
    assert all("cheats-stable" not in path for method, path in api.events if method in ("POST", "PATCH", "DELETE"))
    assert not any(method == "DELETE" for method, _ in api.events)


def test_published_retry_verifies_without_mutating_release(prepared):
    report, assets = validated(prepared)
    api = FakeGithub()
    P.publish_manual(api, report, assets, prepared[2])
    api.events.clear()
    P.publish_manual(api, report, assets, prepared[2])
    assert len([e for e in api.events if e[0] == "download"]) == 4
    assert not any(e[0] in ("POST", "PATCH", "upload", "DELETE") for e in api.events)


def test_interrupted_upload_resumes_only_missing_assets(prepared):
    report, assets = validated(prepared)
    api = FakeGithub()
    api.fail_upload = report["assets"]["portable"]["file"]
    with pytest.raises(RuntimeError, match="interrupted"):
        P.publish_manual(api, report, assets, prepared[2])
    assert api.release["draft"] and len(api.assets) == 1
    with pytest.raises(ApiError):
        api.json("GET", PREFIX + "/releases/tags/" + P.TAG)
    first_id = next(iter(api.assets.values()))["id"]
    api.fail_upload = None
    P.publish_manual(api, report, assets, prepared[2])
    assert not api.release["draft"]
    assert api.assets[report["assets"]["windows-x64"]["file"]]["id"] == first_id


def test_corrupt_download_keeps_draft_and_does_not_publish(prepared):
    report, assets = validated(prepared)
    api = FakeGithub()
    api.corrupt = 100
    with pytest.raises(ValueError, match="download hash"):
        P.publish_manual(api, report, assets, prepared[2])
    assert api.release["draft"]
    assert not any(e[0] == "PATCH" for e in api.events)


def test_conflicting_tag_never_creates_or_moves_a_release(prepared):
    report, assets = validated(prepared)
    api = FakeGithub()
    api.tag = "c" * 40
    with pytest.raises(ValueError, match="different source"):
        P.publish_manual(api, report, assets, prepared[2])
    assert api.release is None
    assert not any(e[0] in ("POST", "PATCH", "upload") for e in api.events)


def test_existing_conflicting_asset_is_not_deleted_or_replaced(prepared):
    report, assets = validated(prepared)
    api = FakeGithub()
    api.corrupt = 100
    with pytest.raises(ValueError):
        P.publish_manual(api, report, assets, prepared[2])
    first_name = next(iter(api.assets))
    api.assets[first_name]["digest"] = "sha256:" + "e" * 64
    api.events.clear()
    with pytest.raises(ValueError, match="conflicts"):
        P.publish_manual(api, report, assets, prepared[2])
    assert not any(e[0] in ("PATCH", "upload", "DELETE") for e in api.events)


class RedirectOpener:
    def __init__(self, location, payload=b"asset"):
        self.location, self.payload, self.requests = location, payload, []

    def open(self, request, timeout):
        self.requests.append(request)
        if len(self.requests) == 1:
            raise urllib.error.HTTPError(request.full_url, 302, "Found", {"Location": self.location}, io.BytesIO())
        return io.BytesIO(self.payload)


def test_download_redirect_drops_token_before_storage_host():
    opener = RedirectOpener("https://release-assets.githubusercontent.com/signed/path")
    client = Github("test-token-not-a-credential", opener=opener)
    assert client.download_hash(100, 5) == hashlib.sha256(b"asset").hexdigest()
    assert opener.requests[0].get_header("Authorization") == "Bearer test-token-not-a-credential"
    assert opener.requests[1].get_header("Authorization") is None


@pytest.mark.parametrize("location", [
    "http://release-assets.githubusercontent.com/a",
    "https://api.github.com.evil.invalid/a",
    "https://release-assets.githubusercontent.com@evil.invalid/a",
])
def test_untrusted_download_redirect_is_rejected_without_following(location):
    opener = RedirectOpener(location)
    with pytest.raises(ValueError, match="Untrusted"):
        Github("test-token-not-a-credential", opener=opener).download_hash(100, 5)
    assert len(opener.requests) == 1


def test_transport_rejects_other_repositories_without_network():
    opener = RedirectOpener("https://release-assets.githubusercontent.com/a")
    client = Github("test-token-not-a-credential", opener=opener)
    with pytest.raises(ValueError):
        client.json("GET", "/repos/another/game/releases")
    with pytest.raises(ValueError):
        client.json("GET", PREFIX + "/../another/releases")
    assert opener.requests == []


def test_duplicate_drafts_fail_without_creating_a_third_release():
    class DuplicateDrafts:
        def __init__(self):
            self.writes = []
        def json(self, method, path, payload=None):
            assert method == "GET"
            if "/tags/" in path:
                raise ApiError(404)
            return [{"id": 1, "tag_name": P.TAG}, {"id": 2, "tag_name": P.TAG}]
    with pytest.raises(ValueError, match="Several releases"):
        P.find_release(DuplicateDrafts())


def test_published_retry_reports_latest_mismatch_without_moving_another_release(prepared):
    report, assets = validated(prepared)
    api = FakeGithub()
    P.publish_manual(api, report, assets, prepared[2])
    api.latest = 99
    api.events.clear()
    with pytest.raises(P.LatestMismatch):
        P.publish_manual(api, report, assets, prepared[2])
    assert api.latest == 99
    assert not any(e[0] in ("POST", "PATCH", "upload", "DELETE") for e in api.events)


@pytest.mark.parametrize("payload", [b"tiny", b"longer"])
def test_release_download_requires_exact_byte_count(payload):
    opener = RedirectOpener("https://release-assets.githubusercontent.com/a", payload)
    with pytest.raises(ValueError, match="expected|length"):
        Github("test-token-not-a-credential", opener=opener).download_hash(100, 5)


def test_actions_output_accepts_receipt_digest_key_and_appends_exact_value(tmp_path, monkeypatch):
    output = tmp_path / "github-output"
    output.write_text("existing=retained\n", encoding="utf-8")
    monkeypatch.setenv("GITHUB_OUTPUT", str(output))
    digest = "a1" * 32
    P.emit_outputs({"receipt_sha256": digest})
    assert output.read_text(encoding="utf-8") == "existing=retained\nreceipt_sha256=" + digest + "\n"


@pytest.mark.parametrize("key,value", [
    ("1receipt", "safe"), ("receipt-sha256", "safe"), ("receipt=sha256", "safe"),
    ("receipt\nsha256", "safe"), ("receipt_sha256", "value\nother=bad"),
    ("receipt_sha256", "value\rother=bad"), ("receipt_sha256", "value\x00"),
    ("receipt_sha256", "value\x1b"), ("receipt_sha256", "value\t"),
    ("receipt_sha256", "value\x7f"),
])
def test_actions_output_rejects_unsafe_identifiers_and_control_characters(tmp_path, monkeypatch, key, value):
    output = tmp_path / "github-output"
    output.write_text("existing=retained\n", encoding="utf-8")
    before = output.read_bytes()
    monkeypatch.setenv("GITHUB_OUTPUT", str(output))
    with pytest.raises(ValueError, match="Unsafe Actions output"):
        P.emit_outputs({key: value})
    assert output.read_bytes() == before


def progress_rows(capsys):
    captured = capsys.readouterr()
    return captured, [json.loads(line) for line in captured.out.splitlines()]


def test_safe_progress_names_every_asset_and_finishes_after_verification(prepared, capsys):
    report, assets = validated(prepared)
    api = FakeGithub()
    P.publish_manual(api, report, assets, prepared[2])
    captured, rows = progress_rows(capsys)
    assert not captured.err and len(rows) == 36
    assert all(len(line) < 512 for line in captured.out.splitlines())
    for name, expected in assets.items():
        asset_rows = [row for row in rows if row.get("asset") == name]
        assert [(row["stage"], row["status"]) for row in asset_rows] == [
            ("upload", "started"), ("upload", "succeeded"),
            ("remote-metadata-verification", "started"), ("remote-metadata-verification", "succeeded"),
            ("downloaded-byte-verification", "started"), ("downloaded-byte-verification", "succeeded"),
            ("remote-metadata-verification", "started"), ("remote-metadata-verification", "succeeded")]
        assert all(row["expected_bytes"] == expected["bytes"]
                   and row["expected_sha256"] == expected["sha256"] for row in asset_rows)
    assert rows[-1] == {"event": "release-publication", "stage": "final-release-check", "status": "succeeded"}
    assert len([event for event in api.events if event[0] == "download"]) == 4
    api.events.clear()
    P.publish_manual(api, report, assets, prepared[2])
    _, repeated = progress_rows(capsys)
    assert len(repeated) == 28 and not any(row["stage"] == "upload" for row in repeated)
    assert not any(event[0] in ("POST", "PATCH", "upload", "DELETE") for event in api.events)


@pytest.mark.parametrize("stage", ["upload", "remote-metadata-verification",
                                   "downloaded-byte-verification", "final-release-check"])
def test_diagnostics_identify_failure_without_leaking_secrets_or_urls(prepared, monkeypatch, capsys, stage):
    report, assets = validated(prepared)
    api = FakeGithub()
    secret = "Bearer SECRET-TEST-TOKEN; https://storage.invalid/file?signature=PRIVATE; C:/Private/User/release.zip"
    error = ApiError(503) if stage == "upload" else ValueError(secret) if stage == "downloaded-byte-verification" else RuntimeError(secret)
    error.args = (secret,)
    calls = []
    upload, download, request = api.upload, api.download_hash, api.json
    def failed_upload(release_id, path):
        calls.append("upload")
        if stage == "upload":
            raise error
        return dict(upload(release_id, path), digest=secret)
    def failed_download(ident, size):
        calls.append("download")
        raise error
    def failed_final(method, path, payload=None):
        if path == PREFIX + "/releases/latest":
            calls.append("final")
            raise error
        return request(method, path, payload)
    if stage in ("upload", "remote-metadata-verification"):
        monkeypatch.setattr(api, "upload", failed_upload)
    elif stage == "downloaded-byte-verification":
        monkeypatch.setattr(api, "download_hash", failed_download)
    else:
        monkeypatch.setattr(api, "json", failed_final)
    expected_type = ValueError if stage == "remote-metadata-verification" else type(error)
    with pytest.raises(expected_type) as caught:
        P.publish_manual(api, report, assets, prepared[2])
    if stage != "remote-metadata-verification":
        assert caught.value is error
    captured, rows = progress_rows(capsys)
    assert all(value not in captured.out + captured.err for value in
               (secret, "SECRET-TEST-TOKEN", "https://", "signature=", "C:/Private", str(prepared[0])))
    failed = [row for row in rows if row["status"] == "failed"]
    assert len(failed) == 1 and failed[0]["stage"] == stage
    assert failed[0]["error_type"] == expected_type.__name__
    if stage == "upload":
        assert failed[0]["failure_code"] == "http-error" and failed[0]["http_status"] == 503
    if stage != "final-release-check":
        name = next(iter(assets))
        assert failed[0]["asset"] == name
        assert failed[0]["expected_bytes"] == assets[name]["bytes"]
        assert failed[0]["expected_sha256"] == assets[name]["sha256"]
        assert not any(event[0] == "PATCH" for event in api.events)
    assert len(calls) == 1 and not any(event[0] == "DELETE" for event in api.events)


def test_final_metadata_conflict_identifies_asset_and_keeps_draft(prepared, monkeypatch, capsys):
    report, assets = validated(prepared)
    api = FakeGithub()
    request = api.json
    count = 0
    def changed(method, path, payload=None):
        nonlocal count
        result = request(method, path, payload)
        if path.endswith("/assets?per_page=100"):
            count += 1
            if count == 2:
                result[1]["digest"] = "PRIVATE-RESPONSE https://storage.invalid/?signature=secret"
        return result
    monkeypatch.setattr(api, "json", changed)
    with pytest.raises(ValueError, match="conflicts"):
        P.publish_manual(api, report, assets, prepared[2])
    captured, rows = progress_rows(capsys)
    assert "PRIVATE-RESPONSE" not in captured.out and "signature=" not in captured.out
    failed = [row for row in rows if row["status"] == "failed"]
    assert [row["stage"] for row in failed] == ["remote-metadata-verification", "final-release-check"]
    assert failed[0]["asset"] == list(assets)[1]
    assert api.release["draft"] and not any(event[0] in ("PATCH", "DELETE") for event in api.events)


@pytest.mark.parametrize("status", [99, 600, True, "403", "PRIVATE-HTTP-STATUS"])
def test_progress_ignores_untrusted_status_and_other_unbounded_fields(capsys, status):
    secret = "SECRET-TEST-TOKEN https://storage.invalid/?signature=PRIVATE C:/Private/User/file"
    error = type("PrivateTokenInClassName", (RuntimeError,), {})(secret)
    error.status = status
    P.publication_progress(secret, secret, secret,
                           {"bytes": 10 ** 100, "sha256": secret, "file": Path("C:/Private/User/file")}, error)
    captured, rows = progress_rows(capsys)
    assert len(rows) == 1 and len(captured.out) < 256
    assert rows[0] == {"event": "release-publication", "stage": "invalid-stage", "status": "invalid-status",
                       "asset": "unrecognized-asset", "error_type": "RuntimeError", "failure_code": "runtime-error"}
    assert all(value not in captured.out + captured.err for value in
               ("SECRET-TEST-TOKEN", "https://", "signature=", "C:/Private", "PrivateTokenInClassName", str(status)))


def test_main_does_not_print_private_exception_type_or_message(prepared, monkeypatch, tmp_path, capsys):
    secret = "SECRET-TEST-TOKEN https://storage.invalid/?signature=PRIVATE C:/Private/User/file"
    event_file = tmp_path / "event.json"
    event_file.write_text("{}", encoding="utf-8")
    monkeypatch.setenv("GITHUB_EVENT_PATH", str(event_file))
    monkeypatch.setattr(P, "context", lambda env, event: ctx())
    monkeypatch.setattr(P.sys, "argv", ["publisher", "publish", "--directory", str(prepared[0]),
                                     "--candidate-sha256", "b" * 64, "--candidate-attempt", "1"])
    def unavailable(token):
        raise type("PrivateTokenInClassName", (RuntimeError,), {})(secret)
    monkeypatch.setattr(P, "Github", unavailable)
    assert P.main() == 1
    captured = capsys.readouterr()
    assert "Release publication stopped (RuntimeError)" in captured.err
    assert all(value not in captured.out + captured.err for value in
               ("SECRET-TEST-TOKEN", "https://", "signature=", "C:/Private", "PrivateTokenInClassName"))


@pytest.mark.parametrize("kind", P.KINDS)
@pytest.mark.parametrize("size,allowed", [(2 ** 31 - 1, True), (2 ** 31, False), (2 ** 31 + 1, False)])
def test_package_size_boundary_before_any_publication(prepared, monkeypatch, kind, size, allowed):
    directory, report, _, c = prepared
    target = directory / report["assets"][kind]["file"]
    report["assets"][kind]["bytes"] = size
    receipt = directory / P.RECEIPT
    receipt.write_text(json.dumps(report), encoding="utf-8")
    digest = P.sha256(receipt)
    stat = Path.stat

    def measured(path, *args, **kwargs):
        info = stat(path, *args, **kwargs)
        if path != target:
            return info
        # Solo se simula el tamaño; los bytes, la huella y los demás controles son reales.
        fields = list(info)
        fields[6] = size
        return type(info)(fields)

    monkeypatch.setattr(Path, "stat", measured)
    api = FakeGithub()
    if allowed:
        validated_report, assets = P.verified_packages(directory, digest, c, "b" * 64)
        assert validated_report["assets"][kind]["bytes"] == size
        assert assets[target.name]["bytes"] == size
    else:
        with pytest.raises(ValueError, match="filename or size"):
            validated_report, assets = P.verified_packages(directory, digest, c, "b" * 64)
            P.publish_manual(api, validated_report, assets, digest)
    assert api.events == [] and api.release is None
    assert len(target.read_bytes()) < 100
