"""Core activation preserves signed music and uses a fake transport and test key."""
import copy
import io
import json

import pytest

from herramientas import conservar_componentes_activacion as M
from herramientas import activar_actualizacion_comunidad as X
from juego import componentes_comunidad as CC, musica_componentes as MC, ed25519
from pruebas.test_activar_actualizacion_comunidad import setup as core_setup, SEED, assert_no_mutations

pytestmark = pytest.mark.unit


@pytest.fixture
def state(core_setup, monkeypatch):
    s = core_setup
    doc = {"edicion": M.E.ID, "formato": 1, "componentes": [copy.deepcopy(M.MUSIC), copy.deepcopy(M.RADIO)]}
    raw = M.V.json_bytes(X.F.P.firmar(doc, SEED))
    pin = dict(M.COMPONENT, bytes=len(raw), sha256=M.V.sha(raw))
    monkeypatch.setattr(M, "COMPONENT", pin)
    s.api.add(X.STABLE_ID, pin["file"], raw, ident=pin["id"])
    X.PROTECTED[pin["file"]] = (pin["id"], len(raw), M.V.sha(raw))
    for name, row in s.api.groups[X.STABLE_ID].items():
        row["browser_download_url"] = M.E.BASE_URL + name
    s.component_raw = raw
    s.env = {"GITHUB_RUN_ID": "765", "GITHUB_RUN_ATTEMPT": "1", "GITHUB_SHA": "c" * 40}
    return s


def test_core_activation_preserves_music_and_publishes_sixth_verified_receipt(state):
    s = state
    before = copy.deepcopy(s.api.groups[X.STABLE_ID])
    result = M.activate(s.api, s.cfg, s.directory(), s.env)
    assert result["automatic_updates"] and result["music_entry_removed"] is False
    assert result["signatures_verified"] == {"core": True, "components": True}
    component = result["component_manifest"]
    assert component["remaining_component_ids"] == [M.MUSIC["id"], M.RADIO["id"]]
    assert component["backup_asset_id"] is None and component["backup_name"] is None
    assert component["previous_sha256"] == component["sha256"] == M.V.sha(s.component_raw)
    assert result["core_manifest"]["backup_name"] == X.BACKUP
    assert result["ambient_music_zip_retained"] and not result["local_music_modified"]
    stable = s.api.groups[X.STABLE_ID]
    for name, row in before.items():
        if name != "version.json":
            assert stable[name] == row
    assert s.api.data[stable["componentes.json"]["id"]] == s.component_raw
    release = s.api.groups["44"]
    assert set(release) == set(s.cfg["release_assets"]) | {"version.json", M.RECEIPT}
    assert result["activation_receipt_asset_id"] == release[M.RECEIPT]["id"]
    raw = s.api.data[release[M.RECEIPT]["id"]]
    assert M.V.sha(raw) == result["activation_receipt_sha256"]
    saved = json.loads(raw)
    assert saved["activation_run"] == "765" and saved["source_sha"] == X.SOURCE
    for label, name in M.PRESERVED.items():
        assert saved["preserved_assets"][label] == before[name]
    assert not any(e[0] == "DELETE" for e in s.api.events)
    assert not any(e[0] == "PATCH" and e[2] == {"name": "componentes.json"} for e in s.api.events)


def test_repeat_same_reviewed_attempt_is_read_only(state):
    s = state
    first = M.activate(s.api, s.cfg, s.directory(), s.env)
    s.api.events.clear()
    again = M.activate(s.api, s.cfg, s.directory("retry"), s.env)
    assert again["activation_receipt_asset_id"] == first["activation_receipt_asset_id"]
    assert_no_mutations(s.api)


@pytest.mark.parametrize("failure", ["unsigned", "wrong-key", "radio-edit", "missing-music", "wrong-edition"])
def test_catalog_tampering_cannot_activate_core(state, monkeypatch, failure):
    doc = json.loads(state.component_raw)
    if failure == "radio-edit":
        doc["componentes"][1]["version"] += 1
    elif failure == "missing-music":
        doc["componentes"].pop(0)
    elif failure == "wrong-edition":
        doc["edicion"] = "other"
    seed = bytes(reversed(range(32))) if failure == "wrong-key" else SEED
    doc = X.F.P.firmar(doc, seed)
    if failure == "unsigned":
        doc.pop(M.A.CAMPO_FIRMA)
    raw = M.V.json_bytes(doc)
    state.api.add(X.STABLE_ID, M.COMPONENT["file"], raw, ident=M.COMPONENT["id"])
    monkeypatch.setattr(M, "COMPONENT", dict(M.COMPONENT, bytes=len(raw), sha256=M.V.sha(raw)))
    X.PROTECTED[M.COMPONENT["file"]] = (M.COMPONENT["id"], len(raw), M.V.sha(raw))
    with pytest.raises((ValueError, M.A.ErrorFirma)):
        M.activate(state.api, state.cfg, state.directory(), state.env)
    assert_no_mutations(state.api)


@pytest.mark.parametrize("field,value", [("ready", False), ("release_id", ""), ("receipt_sha256", ""),
                                       ("prepared_artifact_ids", {}), ("release_assets", {}),
                                       ("remove_ambient_music", True), ("remove_ambient_music", None)])
def test_incomplete_or_music_removal_configuration_blocks_every_mutation(state, field, value):
    with pytest.raises(ValueError):
        M.activate(state.api, dict(state.cfg, **{field: value}), state.directory(), state.env)
    assert_no_mutations(state.api)


@pytest.mark.parametrize("label", tuple(M.PRESERVED))
def test_changed_protected_dependency_aborts_before_every_mutation(state, label):
    state.api.groups[X.STABLE_ID][M.PRESERVED[label]]["id"] += 99999
    with pytest.raises(ValueError):
        M.activate(state.api, state.cfg, state.directory(), state.env)
    assert_no_mutations(state.api)


def test_predecessor_is_exactly_the_retained_signed_six(state):
    assert X.OLD_VERSION == "1.8.5.6" and M.P.PREVIOUS_VERSION == "1.8.5.6"
    assert X.verify_old(state.old)["version"] == X.OLD_VERSION


def test_native_resolver_keeps_ours_rejects_author_music_and_preserves_local_policies(state, monkeypatch, tmp_path):
    author_seed = bytes(reversed(range(32)))
    music = dict(M.MUSIC, version=999, file="musica.zip",
                 url="https://github.com/hxebolax/PuertoBravo/releases/download/componentes/musica.zip",
                 espejos={"github": "https://github.com/hxebolax/PuertoBravo/releases/download/componentes/musica.zip"})
    radio = dict(music, id=M.RADIO["id"], tipo="radio")
    author = M.V.json_bytes(X.F.P.firmar({"formato": 1, "componentes": [music, radio]}, author_seed))
    monkeypatch.setattr(M.A, "CLAVES_PUBLICAS", (ed25519.publica(author_seed).hex(),))
    monkeypatch.setattr(M.E, "activa", lambda: True)
    monkeypatch.setattr(M.E, "validar", lambda: None)
    local = tmp_path / "data" / "musica"
    local.mkdir(parents=True)
    track = local / "private.mp3"
    track.write_bytes(b"private untouched track")
    settings = tmp_path / "data" / "config" / "config.json"
    settings.parent.mkdir()
    settings.write_text(json.dumps({"comp_musica_politica": "actualizar", "comp_radio_politica": "reemplazar"}), encoding="utf-8")
    before = settings.read_bytes()
    def open_manifest(url, *args, **kwargs):
        return io.BytesIO(state.component_raw if url == M.E.BASE_URL + "componentes.json" else author)
    found = CC.consultar(abrir=open_manifest)
    assert set(found) == {M.MUSIC["id"], M.RADIO["id"]}
    for row in (M.MUSIC, M.RADIO):
        assert found[row["id"]].urls == [row["url"]]
        assert found[row["id"]]._componente_firmado[3] == "comunidad"
    assert track.read_bytes() == b"private untouched track"
    assert MC.leer(raiz=tmp_path) == {"musica": "actualizar", "radio": "reemplazar"}
    assert settings.read_bytes() == before


def test_checked_in_operational_configuration_is_inert():
    config = json.loads((M.P.ROOT / "docs/release-activation-1.8.5.7.json").read_text(encoding="utf-8"))
    assert config["ready"] is False and config["remove_ambient_music"] is False
    with pytest.raises(ValueError):
        X.configuration(config)
    assert not (M.P.ROOT / ".github/workflows/activar_actualizacion.yml").exists()


@pytest.mark.parametrize("failure,phase", [("body", "release-status"), ("receipt-upload", "publish-activation-receipt"),
                                         ("receipt-verify", "publish-activation-receipt")])
def test_late_failure_reports_verified_active_core_and_requires_review(state, monkeypatch, failure, phase):
    s = state
    old_json, old_upload, old_download = s.api.json, s.api.upload, s.api.download_bytes
    def json_call(method, path, payload=None):
        if failure == "body" and method == "PATCH" and path.endswith("/releases/44"):
            raise RuntimeError("private diagnostic should not be reported")
        return old_json(method, path, payload)
    def upload(release, path):
        if failure == "receipt-upload" and path.name == M.RECEIPT:
            raise RuntimeError("private diagnostic should not be reported")
        return old_upload(release, path)
    def download(ident, max_bytes):
        raw = old_download(ident, max_bytes)
        if failure == "receipt-verify" and s.api.asset(ident)["name"] == M.RECEIPT:
            return raw + b"changed"
        return raw
    monkeypatch.setattr(s.api, "json", json_call)
    monkeypatch.setattr(s.api, "upload", upload)
    monkeypatch.setattr(s.api, "download_bytes", download)
    with pytest.raises(M.ActivationIncomplete) as caught:
        M.activate(s.api, s.cfg, s.directory(), s.env)
    result = caught.value.result
    assert result["phase"] == phase
    assert result["automatic_updates"] is True and result["effective_version"] == "1.8.5.7"
    assert result["public_bytes_verified"] is True and result["recovery_requires_review"] is True
    assert "private diagnostic" not in json.dumps(result)
    assert s.api.groups[X.STABLE_ID]["componentes.json"]["id"] == M.COMPONENT["id"]
    assert not any(e[0] == "DELETE" for e in s.api.events)
    if failure == "body":
        assert X.ACTIVE_STATUS not in s.api.release["body"]


def test_effective_state_never_claims_active_after_verified_rollback(state):
    result = M.effective_feed(state.api, state.cfg)
    assert result["automatic_updates"] is False and result["effective_version"] == "1.8.5.6"
    assert result["public_bytes_verified"] is True
    assert_no_mutations(state.api)
