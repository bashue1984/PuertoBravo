"""Signed feed retirement uses only a fake transport and synthetic keys."""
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
    music = dict(M.RADIO, id=M.REMOVE, tipo="musica", file="ambient.zip",
                 url=M.E.BASE_URL + "ambient.zip", espejos={"github": M.E.BASE_URL + "ambient.zip"})
    doc = {"edicion": M.E.ID, "formato": 1, "componentes": [music, copy.deepcopy(M.RADIO)]}
    old = M.V.json_bytes(M.F.firmar(doc, SEED))
    pin = dict(M.OLD, bytes=len(old), sha256=M.V.sha(old))
    monkeypatch.setattr(M, "OLD", pin)
    monkeypatch.setattr(M, "BACKUP", "componentes-backup-" + pin["sha256"][:16] + ".json")
    s.api.add(X.STABLE_ID, M.OLD["file"], old, ident=M.OLD["id"])
    X.PROTECTED[M.OLD["file"]] = (M.OLD["id"], len(old), M.V.sha(old))
    for name, row in s.api.groups[X.STABLE_ID].items():
        row["browser_download_url"] = M.E.BASE_URL + name
    s.component_old = old
    s.env = {"GITHUB_RUN_ID": "765", "GITHUB_RUN_ATTEMPT": "1", "GITHUB_SHA": "c" * 40}
    return s


def test_remove_only_musica_signs_native_radio_catalog(state):
    raw = M.new_manifest(state.component_old)
    doc = M.verify_new(raw, state.component_old)
    assert doc["componentes"] == [M.RADIO]
    assert_no_mutations(state.api)
    assert set(doc) == {"edicion", "formato", "componentes", "firma_ed25519"}


@pytest.mark.parametrize("failure", ["unsigned", "wrong-key", "radio-edit", "extra-component", "wrong-edition"])
def test_tampered_catalog_is_rejected_even_if_resigned(state, failure):
    doc = json.loads(M.new_manifest(state.component_old))
    if failure == "radio-edit":
        doc["componentes"][0]["version"] += 1
    elif failure == "extra-component":
        doc["componentes"].append(dict(M.RADIO, id="unreviewed"))
    elif failure == "wrong-edition":
        doc["edicion"] = "other"
    seed = bytes(reversed(range(32))) if failure == "wrong-key" else SEED
    doc = M.F.firmar(doc, seed)
    if failure == "unsigned":
        doc.pop(M.A.CAMPO_FIRMA)
    with pytest.raises((ValueError, M.A.ErrorFirma)):
        M.verify_new(M.V.json_bytes(doc), state.component_old)
    assert_no_mutations(state.api)


def test_full_transition_retains_archives_and_publishes_sixth_verified_receipt(state):
    s = state
    before = copy.deepcopy(s.api.groups[X.STABLE_ID])
    result = M.activate(s.api, s.cfg, s.directory(), s.env)
    assert result["automatic_updates"] and result["music_entry_removed"]
    assert result["signatures_verified"] == {"core": True, "components": True}
    assert result["component_manifest"]["remaining_component_ids"] == [M.KEEP]
    assert result["core_manifest"]["backup_name"] == X.BACKUP
    assert result["component_manifest"]["backup_name"] == M.BACKUP
    assert result["ambient_music_zip_retained"] and not result["local_music_modified"]
    stable = s.api.groups[X.STABLE_ID]
    for name, row in before.items():
        if name not in ("version.json", "componentes.json"):
            assert stable[name] == row
    release = s.api.groups["44"]
    assert set(release) == set(s.cfg["release_assets"]) | {"version.json", M.RECEIPT}
    assert result["activation_receipt_asset_id"] == release[M.RECEIPT]["id"]
    raw = s.api.data[release[M.RECEIPT]["id"]]
    assert M.V.sha(raw) == result["activation_receipt_sha256"]
    saved = json.loads(raw)
    assert saved["activation_run"] == "765" and saved["source_sha"] == X.SOURCE
    assert saved["preserved_assets"]["radio"] == before[M.PRESERVED["radio"]]
    assert not any(e[0] == "DELETE" for e in s.api.events)


def test_repeat_same_reviewed_attempt_is_read_only(state):
    s = state
    first = M.activate(s.api, s.cfg, s.directory(), s.env)
    s.api.events.clear()
    again = M.activate(s.api, s.cfg, s.directory("retry"), s.env)
    assert again["activation_receipt_asset_id"] == first["activation_receipt_asset_id"]
    assert_no_mutations(s.api)


@pytest.mark.parametrize("failure", ["rename", "public", "lost-response"])
def test_component_failure_rolls_back_component_feed_and_leaves_core_verified(state, monkeypatch, failure):
    s = state
    original_json, original_public = s.api.json, s.api.public_bytes
    failed = [False]
    def transaction(method, path, payload=None):
        if method == "PATCH" and payload == {"name": M.OLD["file"]} and not path.endswith("/" + str(M.OLD["id"])):
            if failure == "rename":
                raise RuntimeError("synthetic failure")
            if failure == "lost-response" and not failed[0]:
                failed[0] = True
                original_json(method, path, payload)
                raise RuntimeError("lost response")
        return original_json(method, path, payload)
    def public(url, max_bytes):
        name = url.rsplit("/", 1)[-1]
        if failure == "public" and name == M.OLD["file"] and s.api.groups[X.STABLE_ID][name]["id"] != M.OLD["id"]:
            return s.component_old
        return original_public(url, max_bytes)
    monkeypatch.setattr(s.api, "json", transaction)
    monkeypatch.setattr(s.api, "public_bytes", public)
    with pytest.raises(X.TransitionFailed) as caught:
        M.activate(s.api, s.cfg, s.directory(), s.env)
    assert caught.value.restored
    assert s.api.groups[X.STABLE_ID][M.OLD["file"]]["id"] == M.OLD["id"]
    assert s.api.groups[X.STABLE_ID]["version.json"]["id"] != X.OLD_ID
    assert M.RECEIPT not in s.api.groups["44"]
    assert not any(e[0] == "DELETE" for e in s.api.events)


@pytest.mark.parametrize("field,value", [("ready", False), ("release_id", ""), ("receipt_sha256", ""),
                                       ("prepared_artifact_ids", {}), ("release_assets", {})])
def test_incomplete_final_provenance_blocks_every_mutation(state, field, value):
    with pytest.raises(ValueError):
        M.activate(state.api, dict(state.cfg, **{field: value}), state.directory(), state.env)
    assert_no_mutations(state.api)


@pytest.mark.parametrize("label", ["radio", "model", "comunidad"])
def test_changed_protected_dependency_aborts_before_switch(state, label):
    state.api.groups[X.STABLE_ID][M.PRESERVED[label]]["id"] += 99999
    with pytest.raises(ValueError):
        M.activate(state.api, state.cfg, state.directory(), state.env)
    assert not any(e[0] == "PATCH" for e in state.api.events)


def test_same_key_validates_core_but_predecessor_is_four_not_manual_five(state):
    assert X.OLD_VERSION == "1.8.5.4" and M.P.PREVIOUS_VERSION == "1.8.5.5"
    assert X.verify_old(state.old)["version"] == X.OLD_VERSION


def test_removed_community_musica_never_falls_back_to_author_music(state, monkeypatch, tmp_path):
    community = M.new_manifest(state.component_old)
    author_seed = bytes(reversed(range(32)))
    author_music = dict(M.RADIO, id=M.REMOVE, tipo="musica", version=999,
                        file="musica.zip", url="https://github.com/hxebolax/PuertoBravo/releases/download/componentes/musica.zip",
                        espejos={"github": "https://github.com/hxebolax/PuertoBravo/releases/download/componentes/musica.zip"})
    author_radio = dict(author_music, id=M.KEEP, tipo="radio")
    author = M.V.json_bytes(M.F.firmar({"formato": 1, "componentes": [author_music, author_radio]}, author_seed))
    monkeypatch.setattr(M.A, "CLAVES_PUBLICAS", (ed25519.publica(author_seed).hex(),))
    monkeypatch.setattr(M.E, "activa", lambda: True)
    monkeypatch.setattr(M.E, "validar", lambda: None)
    local = tmp_path / "data" / "musica"
    local.mkdir(parents=True)
    track = local / "private.mp3"
    track.write_bytes(b"private untouched track")
    def open_manifest(url, *args, **kwargs):
        return io.BytesIO(community if url == M.E.BASE_URL + "componentes.json" else author)
    found = CC.consultar(abrir=open_manifest)
    assert set(found) == {M.KEEP}
    assert found[M.KEEP].urls == [M.RADIO["url"]]
    assert found[M.KEEP]._componente_firmado[3] == "comunidad"
    assert track.read_bytes() == b"private untouched track"
    assert MC.leer(raiz=tmp_path)["musica"] == "conservar"


def test_checked_in_operational_configuration_is_inert():
    config = json.loads((M.P.ROOT / "docs/release-activation-1.8.5.6.json").read_text(encoding="utf-8"))
    assert config["ready"] is False
    with pytest.raises(ValueError):
        X.configuration(config)
    assert not (M.P.ROOT / ".github/workflows/activar_actualizacion.yml").exists()
