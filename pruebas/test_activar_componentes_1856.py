"""Core activation preserves signed music and uses a fake transport and test key."""
import copy
import io
import json

import pytest

from herramientas import activar_componentes_1856 as M
from herramientas import activar_actualizacion_1856 as X
from juego import componentes_comunidad as CC, musica_componentes as MC, ed25519
from pruebas.test_activar_actualizacion_1856 import setup as core_setup, SEED, assert_no_mutations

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


def test_predecessor_is_signed_four_independent_of_manual_five(state):
    assert X.OLD_VERSION == "1.8.5.4" and M.P.PREVIOUS_VERSION == "1.8.5.5"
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
    config = json.loads((M.P.ROOT / "docs/release-activation-1.8.5.6.json").read_text(encoding="utf-8"))
    assert config["ready"] is False and config["remove_ambient_music"] is False
    with pytest.raises(ValueError):
        X.configuration(config)
    assert not (M.P.ROOT / ".github/workflows/activar_actualizacion.yml").exists()
