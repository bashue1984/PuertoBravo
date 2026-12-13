"""Credential-free activation checks against exact native helpers and synthetic receipts."""
import copy
import hashlib
import importlib
import json
from pathlib import Path
import secrets
import zipfile

import pytest

from herramientas import activar_actualizacion_comunidad as X
from herramientas import conservar_componentes_activacion as K
from herramientas import firmar_actualizacion_comunidad as F
from herramientas import github_actualizacion_comunidad as G
from herramientas import preparar_release as S, publicar_release as P, verificar_release as V
from juego import actualizador as A, ed25519, edicion_comunidad as E

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "docs/release-activation-1.8.6.1.json"
NOTES = ROOT / "docs/manual-release-1.8.6.1.md"


def config():
    return json.loads(CONFIG.read_text(encoding="utf-8"))


def synthetic_config(publication_attempt="1"):
    value = config()
    value.update(ready=True, candidate_artifact_id=7001, candidate_sha256="a" * 64,
                 receipt_sha256="b" * 64, release_id=8001,
                 publication_attempt=publication_attempt,
                 prepared_artifact_ids=dict(zip((*P.KINDS, "receipt"), range(7101, 7105))))
    names = [*("PuertoBravo-" + P.TAG + "-" + kind + ".zip" for kind in P.KINDS), P.RECEIPT]
    value["release_assets"] = {name: {"id": 8101 + i, "bytes": 100 + i, "sha256": "c" * 64}
                               for i, name in enumerate(names)}
    return value


class FakeApi:
    """Only exact GETs exist; any network mutation or unplanned request fails."""
    def __init__(self, cfg):
        self.calls = []
        self.rows = {}
        attempts = {str(cfg["run_attempt"]), str(cfg["publication_attempt"])}
        for attempt in attempts:
            path = G.PREFIX + "/actions/runs/" + X.RUN + "/attempts/" + attempt
            self.rows[path] = {
                "id": int(X.RUN), "run_attempt": int(attempt), "head_sha": X.SOURCE,
                "head_branch": P.BRANCH, "event": "push", "path": ".github/workflows/pruebas.yml",
                "repository": {"id": int(X.REPOSITORY_ID), "full_name": G.REPOSITORY},
                "status": "completed", "conclusion": "success",
                "head_commit": {"message": P.MARKER + " synthetic test"},
            }
            names = list(X.CANDIDATE_JOBS) if attempt == str(cfg["run_attempt"]) else []
            if attempt == str(cfg["publication_attempt"]):
                names.append(X.PUBLICATION_JOB)
            self.rows[path + "/jobs?per_page=100"] = {
                "total_count": len(names),
                "jobs": [{"id": 9000 + i, "name": name, "run_id": int(X.RUN),
                          "run_attempt": int(attempt), "head_sha": X.SOURCE,
                          "status": "completed", "conclusion": "success"}
                         for i, name in enumerate(names)],
            }
        if len(attempts) > 1:
            self.rows[G.PREFIX + "/actions/runs/" + X.RUN + "/attempts/1"]["conclusion"] = "failure"
        self.rows[G.PREFIX + "/actions/artifacts/" + str(cfg["candidate_artifact_id"])] = {
            "id": cfg["candidate_artifact_id"], "name": "PuertoBravo-candidate-" + X.SOURCE + ".zip",
            "expired": False, "digest": "sha256:" + cfg["candidate_sha256"],
            "workflow_run": {"id": int(X.RUN), "head_sha": X.SOURCE, "head_branch": P.BRANCH,
                             "repository_id": int(X.REPOSITORY_ID),
                             "head_repository_id": int(X.REPOSITORY_ID)},
        }

    def json(self, method, path, payload=None):
        assert method == "GET" and payload is None
        assert path in self.rows, path
        self.calls.append(path)
        return copy.deepcopy(self.rows[path])


def test_exact_import_closure_and_unready_configuration():
    for name in ("activar_actualizacion_comunidad", "conservar_componentes_activacion",
                 "firmar_actualizacion_comunidad", "github_actualizacion_comunidad",
                 "preparar_release", "candidato_ci", "publicar", "publicar_release", "verificar_release"):
        assert importlib.import_module("herramientas." + name)
    value = config()
    assert value["ready"] is False and value["remove_ambient_music"] is False
    assert value["candidate_artifact_id"] is None and value["release_id"] is None
    with pytest.raises(ValueError, match="incomplete or different"):
        X.configuration(value)


@pytest.mark.parametrize("attempt", ["1", "2"])
def test_exact_attempt_provenance_accepts_only_complete_verified_jobs(attempt):
    cfg = synthetic_config(attempt)
    api = FakeApi(cfg)
    ctx = X.authenticate(api, cfg)
    assert ctx == {"source_sha": X.SOURCE, "run_id": X.RUN, "run_attempt": "1",
                   "repository_id": X.REPOSITORY_ID}
    assert all("/attempts/" in path or "/artifacts/" in path for path in api.calls)
    assert G.PREFIX + "/actions/runs/" + X.RUN + "/attempts/" + attempt in api.calls


@pytest.mark.parametrize("defect", [
    "source", "run", "attempt", "branch", "event", "workflow", "repository", "repository_id",
    "pending", "unmarked", "publication_failed", "job_source", "job_run", "job_attempt",
    "missing_job", "duplicate_name", "duplicate_id", "incomplete_list", "oversize_list",
    "pending_job", "failed_job", "artifact_source", "artifact_run", "artifact_name",
    "artifact_digest", "artifact_expired",
])
def test_native_provenance_rejects_mismatches_before_signing(defect):
    cfg = synthetic_config()
    api = FakeApi(cfg)
    path = G.PREFIX + "/actions/runs/" + X.RUN + "/attempts/1"
    run = api.rows[path]
    listing = api.rows[path + "/jobs?per_page=100"]
    job = listing["jobs"][0]
    artifact = api.rows[G.PREFIX + "/actions/artifacts/" + str(cfg["candidate_artifact_id"])]
    changes = {
        "source": lambda: run.update(head_sha="0" * 40),
        "run": lambda: run.update(id=1),
        "attempt": lambda: run.update(run_attempt=2),
        "branch": lambda: run.update(head_branch="main"),
        "event": lambda: run.update(event="workflow_dispatch"),
        "workflow": lambda: run.update(path=".github/workflows/other.yml"),
        "repository": lambda: run["repository"].update(full_name="other/repo"),
        "repository_id": lambda: run["repository"].update(id=1),
        "pending": lambda: run.update(status="in_progress"),
        "unmarked": lambda: run.update(head_commit={"message": "ordinary commit"}),
        "publication_failed": lambda: run.update(conclusion="failure"),
        "job_source": lambda: job.update(head_sha="0" * 40),
        "job_run": lambda: job.update(run_id=1),
        "job_attempt": lambda: job.update(run_attempt=2),
        "missing_job": lambda: job.update(name="Other successful job"),
        "duplicate_name": lambda: listing["jobs"][1].update(name=job["name"]),
        "duplicate_id": lambda: listing["jobs"][1].update(id=job["id"]),
        "incomplete_list": lambda: listing.update(total_count=listing["total_count"] + 1),
        "oversize_list": lambda: listing.update(total_count=101),
        "pending_job": lambda: job.update(status="in_progress"),
        "failed_job": lambda: job.update(conclusion="failure"),
        "artifact_source": lambda: artifact["workflow_run"].update(head_sha="0" * 40),
        "artifact_run": lambda: artifact["workflow_run"].update(id=1),
        "artifact_name": lambda: artifact.update(name="unrelated.zip"),
        "artifact_digest": lambda: artifact.update(digest="sha256:" + "0" * 64),
        "artifact_expired": lambda: artifact.update(expired=True),
    }
    changes[defect]()
    with pytest.raises(ValueError):
        X.authenticate(api, cfg)


def test_activation_context_requires_exact_marked_push():
    env = {"GITHUB_ACTIONS": "true", "GITHUB_REPOSITORY": G.REPOSITORY,
           "GITHUB_REF": "refs/heads/" + X.BRANCH, "GITHUB_EVENT_NAME": "push", "GITHUB_SHA": "d" * 40}
    event = {"head_commit": {"id": env["GITHUB_SHA"], "message": X.MARKER + " synthetic"},
             "repository": {"id": int(X.REPOSITORY_ID), "full_name": G.REPOSITORY}}
    X.authorised_context(env, event)
    event["head_commit"]["message"] = "Review without activation"
    with pytest.raises(ValueError):
        X.authorised_context(env, event)


def test_reviewed_notes_use_exact_packaging_stripped_text():
    value = config()
    raw = NOTES.read_text(encoding="utf-8")
    manual = raw.strip()
    active = X.active_notes({"notes": manual})
    assert manual.count(X.LIMITATION) == 1
    assert active == manual.replace(X.LIMITATION, X.ACTIVE_NOTES)
    assert len(manual) <= 6000 and len(active) <= 6000
    assert hashlib.sha256(manual.encode("utf-8")).hexdigest() == value["manual_notes_sha256"]
    assert hashlib.sha256(active.encode("utf-8")).hexdigest() == value["reviewed_notes_sha256"]
    with pytest.raises(ValueError):
        X.active_notes({"notes": manual + X.LIMITATION})


def test_exact_preserved_component_music_and_model_contract():
    assert X.STABLE_ID == "469026240"
    assert (X.OLD_ID, X.OLD_BYTES, X.OLD_HASH) == (
        871228540, 5929, "7038dd192ba6a7ecfc2bd4a0bbee99bf8cfc718e297f53a57337a506fb0a878c")
    assert X.PROTECTED == {
        "componentes.json": (865786680, 1821, "aa3ccfeb639412c308859ac15e3843e8e31f02870852583d2f4ba64701d2eb05"),
        "comunidad.json": (831711679, 266, "35f90cf898fa873ada5914682e47cfafbfbd38cbbae40b60b261b108b5d794f2"),
        "phonon-model-q8-f5b769a942dab2a3.zip": (865785971, 95185031, "afd3e8d2421e21b59764a08fc068101cf396926da3c4ebbdf43f19d0e13b3329"),
        "PuertoBravo-cheats-v1.8.5.1-musica.zip": (865784629, 121810536, "b3dd06dd91abae76df62e7e6bb15c7a2dba537a73bcb8fe978fb5d45ed3ec088"),
        "PuertoBravo-cheats-v1.8.5.1-radio.zip": (865785485, 51077352, "49b74799698f545dd8a7c58a62ca8fab52dba7ff7d9546ca9e78d8800bedd220"),
    }
    for row, name in ((K.MUSIC, K.PRESERVED["music"]), (K.RADIO, K.PRESERVED["radio"])):
        assert row["borra"] == [] and row["file"] == name and row["url"] == E.BASE_URL + name
        assert row["size"] == X.PROTECTED[name][1] and row["sha256"] == X.PROTECTED[name][2]
        native = K.CO.Componente(row, E.BASE_URL + K.COMPONENT["file"], "github", origen="comunidad")
        K.MC.validar_origen(native.tipo, "comunidad")
        assert native.id == row["id"] and native.urls == [row["url"]]
    assert set(K.PRESERVED) == {"music", "radio", "model", "comunidad"}
    assert K.COMPONENT["sha256"] == X.PROTECTED["componentes.json"][2]


@pytest.fixture
def prepared(tmp_path, monkeypatch):
    seed = secrets.token_bytes(32)
    monkeypatch.setenv(S.SEED_ENV, seed.hex())
    monkeypatch.setattr(E, "CLAVES_PUBLICAS", (ed25519.publica(seed).hex(),))
    assets = {}
    for kind in P.KINDS:
        name = "PuertoBravo-" + P.TAG + "-" + kind + ".zip"
        path = tmp_path / name
        with zipfile.ZipFile(path, "w") as output:
            output.writestr("fixture.txt", "Ephemeral " + kind + " package")
        assets[kind] = {"file": name, "bytes": path.stat().st_size, "sha256": V.sha(path.read_bytes())}
    report = {"schema": 1, "signed": False, "published": False,
              "edition": V.marker(P.VERSION, P.BASE_VERSION), "previous_version": P.PREVIOUS_VERSION,
              "tag": P.TAG, "source_sha": X.SOURCE, "assets": assets,
              "notes": NOTES.read_text(encoding="utf-8").strip()}
    raw = V.json_bytes(report)
    (tmp_path / P.RECEIPT).write_bytes(raw)
    return tmp_path, report, V.sha(raw)


def test_extracted_signer_directly_signs_exact_bytes_with_ephemeral_key(prepared):
    directory, report, digest = prepared
    notes = X.active_notes(report)
    signed = F.sign(directory, receipt_sha256=digest, reviewed_notes=notes)
    manifest = json.loads((directory / "version.json").read_text(encoding="utf-8"))
    A.verificar_firma(manifest, claves=E.CLAVES_PUBLICAS)
    E.manifiesto(manifest)
    assert signed["preparation_sha256"] == digest and signed["source_sha"] == X.SOURCE
    assert signed["notes_sha256"] == V.sha(notes.encode("utf-8"))
    assert manifest["novedades"] == notes and manifest["novedades_por_idioma"] == {"en": notes}
    assert manifest["file"] == report["assets"]["windows-x64"]["file"]
    assert manifest["sha256"] == report["assets"]["windows-x64"]["sha256"]
    assert manifest["size"] == report["assets"]["windows-x64"]["bytes"]
    assert signed["manifest_sha256"] == V.sha((directory / "version.json").read_bytes())
    before = (directory / "version.json").read_bytes()
    with pytest.raises(FileExistsError):
        F.sign(directory, receipt_sha256=digest, reviewed_notes=notes)
    assert (directory / "version.json").read_bytes() == before


@pytest.mark.parametrize("defect", ["receipt", "package", "wrong_key", "missing_key"])
def test_extracted_signer_refuses_changed_inputs_without_output(prepared, monkeypatch, defect):
    directory, report, digest = prepared
    if defect == "receipt":
        path = directory / P.RECEIPT
        path.write_bytes(path.read_bytes() + b" ")
    elif defect == "package":
        path = directory / report["assets"]["portable"]["file"]
        path.write_bytes(path.read_bytes() + b"changed")
    elif defect == "wrong_key":
        monkeypatch.setenv(S.SEED_ENV, secrets.token_bytes(32).hex())
    else:
        monkeypatch.delenv(S.SEED_ENV)
    with pytest.raises(ValueError):
        F.sign(directory, receipt_sha256=digest, reviewed_notes=X.active_notes(report))
    assert not (directory / "version.json").exists()
    assert not (directory / "signed-receipt.json").exists()


def test_activation_transport_rejects_other_repository_before_network():
    class Closed:
        def open(self, *args, **kwargs):
            raise AssertionError("No network call is allowed in this preflight")
    api = G.Github("synthetic-noncredential", opener=Closed())
    with pytest.raises(ValueError, match="fixed community repository"):
        api.json("GET", "/repos/unrelated/repository/releases")
