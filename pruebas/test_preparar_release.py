"""Release preparation binds real ZIP bytes, source identity, receipts and signatures."""
import copy
import json
from pathlib import Path
import subprocess
from types import SimpleNamespace
import zipfile

import pytest

from herramientas import candidato_ci as C, preparar_release as R, publicar_release as P, verificar_release as V
from juego import actualizador as A, componentes_comunidad as CC, ed25519, edicion_comunidad as E
from pruebas.test_cheats_componentes_origen import _base, _instalar, _pack

TEST_SEED = bytes(range(32))


def commit(root):
    subprocess.run(["git", "add", "."], cwd=root, check=True, capture_output=True)
    subprocess.run(["git", "-c", "user.name=Release test", "-c", "user.email=release@example.invalid",
                    "commit", "-m", "Fixture"], cwd=root, check=True, capture_output=True)
    return V.git(root, "rev-parse", "HEAD").decode().strip()


@pytest.fixture
def build(tmp_path, monkeypatch):
    monkeypatch.setenv(R.SEED_ENV, TEST_SEED.hex())
    monkeypatch.setattr(E, "CLAVES_PUBLICAS", (ed25519.publica(TEST_SEED).hex(),))
    monkeypatch.setattr(E, "activa", lambda: False)

    def make(version="1.8.5.8", extra_source=None, extra_runtime=None, omit_runtime=(), *, base="1.8.5"):
        root = tmp_path / "source"
        root.mkdir()
        subprocess.run(["git", "init", "-q"], cwd=root, check=True, capture_output=True)
        originals = {
            "data/docs/component-original.html": b"original",
            "data/docs/component-local.html": b"original",
            "data/idiomas/en/component.json": V.json_bytes(dict(common="original", custom="original")),
        }
        baseline = V.json_bytes({"formato": 1, "archivos": {
            name: CC._fila(content, name) for name, content in originals.items()}})
        source = {
            V.COMPONENT_BASE: baseline.decode("utf-8"),
            "juego/__init__.py": 'VERSION = "' + version + '"\nVERSION_BASE = "' + base + '"\n',
            "juego/example.py": "answer = 42\n", "requirements.txt": "# fixture\n",
            "traduccion/en/en.json": json.dumps({"textos": {}}),
            "data/idiomas/en/mods/new.json": json.dumps({"textos": {"Nuevo texto": "New text"}}),
            "data/datos/world.json": "{}",
            "data/musica/MUSIC_REFERENCE.txt": "Music reference",
            "data/radio/MUSIC_REFERENCE.txt": "Radio reference",
            "data/musica/song.mp3": "tracked music",
            "data/radio/program.flac": "tracked radio",
            "data/radio/stations.json": "{}",
            "LICENSE": "Fixture licence",
        }
        source.update(extra_source or {})
        for name, content in source.items():
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8", newline="\n")
        source_sha = commit(root)
        edition = V.marker(version, base)
        runtime = {
            **originals,
            V.COMPONENT_BASE: baseline,
            "data/docs/component-local.html": b"community overlay",
            "data/idiomas/en/component.json": V.json_bytes(dict(common="original", custom="community")),
            "PuertoBravo.exe": b"MZ game", "PuertoBravoActualizar.exe": b"MZ updater",
            "PuertoBravoActualizar.exe.config": b"<configuration/>",
            "lib/juego/__init__.pyc": b"compiled version",
            "data/" + E.MARCADOR: V.json_bytes(edition),
            C.MODEL_MEMBER: b"GGUF verified voice model",
            "data/musica/song.mp3": b"runtime music", "data/radio/program.flac": b"runtime radio",
            "data/musica/MUSIC_REFERENCE.txt": b"Music reference",
            "data/radio/MUSIC_REFERENCE.txt": b"Radio reference",
            "data/radio/stations.json": b"{}",
        }
        runtime.update(extra_runtime or {})
        for name in omit_runtime:
            runtime.pop(name)
        inventory = {name: {"bytes": len(data), "sha256": V.sha(data)} for name, data in runtime.items()}
        updater = {"passed": True, "compiled_utc": "2026-12-11", "compiler_sha256": "a" * 64,
                   "output_sha256": inventory["PuertoBravoActualizar.exe"]["sha256"],
                   "runtime_config_sha256": inventory["PuertoBravoActualizar.exe.config"]["sha256"]}
        evidence = {"native-updater.json": V.json_bytes(updater),
                    "runtime-files.json": V.json_bytes(inventory),
                    "compiled-smoke.json": V.json_bytes({
                        "schema": 1, "kind": "compiled-library-smoke", "passed": True,
                        "version": version, "version_base": base,
                        "checks": [{"name": n, "passed": True} for n in
                                   ("compiled_module_provenance", "community_identity", "game_workers_closed",
                                     "childhood_public_venue_binding",
                                     "childhood_playground_native_reward",
                                     "youth_club_closing_guard",
                                     "youth_memory_native_practice",
                                     "youth_memory_native_reward",
                                     "youth_memory_save_reload",
                                     "adult_public_native_reward",
                                     "adult_public_saved_receipt",
                                     "civic_cafe_native_purchase",
                                     "heritage_native_entry",
                                     "heritage_native_floor_movement",
                                     "heritage_takeaway_native_purchase",
                                     "heritage_takeaway_replay",
                                     "heritage_floor_save_reload",
                                     "heritage_native_stairs",
                                     "heritage_table_service_native_purchase",
                                     "heritage_table_service_replay",
                                     "heritage_closed_native_lift_exit",
                                     "heritage_vehicle_engine_off_flight_preserved",
                                     "roadside_native_arrival",
                                     "roadside_breakfast_native_table",
                                     "roadside_takeaway_nonfood_lot",
                                     "roadside_same_vehicle_route",
                                     "roadside_pump_engine_off",
                                     "roadside_pump_native_payment",
                                     "roadside_rest_native_effects",
                                     "roadside_services_separate_till",
                                     "milk_native_cargo_purchase",
                                     "milk_native_vehicle_cargo",
                                     "milk_native_household_transfers",
                                     "milk_reserved_wage_once",
                                     "collector_native_exact_sale",
                                     "collector_native_buyback_provenance",
                                     "collector_native_component_repair",
                                     "neighbourhood_saved_ledgers_receipts",
                                     "q_conversion_selected_vehicle",
                                     "q_conversion_stale_selection",
                                     "q_conversion_occupied_fallback",
                                     "q_conversion_cruise_preserved",
                                     "q_conversion_gps_item",
                                     "english_options_native_f1",
                                     "vehicle_explicit_takeoff",
                                     "vehicle_cardinal_native_controls",
                                     "private_ambient_native_decode",
                                     "private_radio_native_decode",
                                     "private_music_update_extraction",
                                     "family_birth_named_identity",
                                     "childhood_journal_native_results",
                                     "childhood_record_native_readonly",
                                     "family_adult_phone_identity",
                                     "family_journal_prison_save_reload",
                                     "family_journal_release_phone",
                                     "family_native_adjacent_home_visits",
                                     "family_dead_contact_save_reload",
                                     "protected_progress_native_lifecycle",
                                     "immortal_native_damage_and_vehicle",
                                     "mortal_double_native_handoff_save",
                                     "mortal_double_native_reward_once",
                                     "mortal_double_native_retirement_guards")],
                    })}
        state = {"source_sha": source_sha, "run_id": "12345", "run_attempt": "1",
                 "prepared": True, "built": True, "smoked": True, "candidate_only": True,
                 "edition": edition, "tracked_code": V.checkout(root, source_sha)[1],
                 "seed": {"sha256": inventory[C.MODEL_MEMBER]["sha256"]}}
        for key, filename in (("build", "native-build.log"), ("native_voice", "frozen-voice.log"),
                              ("compiled_probe", "compiled-gameplay.log"), ("clean", "clean-distribution.log")):
            evidence[filename] = V.json_bytes(updater) if key == "build" else b"Passed\n"
            state[key] = {"exit_code": 0, "log": filename, "log_sha256": V.sha(evidence[filename])}
        bridge = V.json_bytes(C.translation_pairs(root))
        state["translations"] = {"pairs": 1, "sha256": V.sha(bridge)}
        evidence["state.json"] = V.json_bytes(state)
        candidate = tmp_path / "candidate.zip"
        with zipfile.ZipFile(candidate, "w") as archive:
            for name, data in runtime.items():
                archive.writestr("PuertoBravo/" + name, data)
            for name, data in evidence.items():
                archive.writestr("candidate-evidence/" + name, data)
        return SimpleNamespace(root=root, candidate=candidate, output=tmp_path / "release", state=state,
                               runtime=runtime, candidate_hash=C.digest(candidate), source_sha=source_sha)
    return make


def package(f, **overrides):
    args = dict(candidate_sha256=f.candidate_hash, source_sha=f.source_sha, run_id="12345",
                run_attempt="1", previous_version="1.8.5.7", notes="Reviewed English release notes.")
    args.update(overrides)
    return R.prepare(f.root, f.candidate, f.output, **args)


def replace_member(f, name, content, trust_new_archive=True):
    with zipfile.ZipFile(f.candidate) as archive:
        files = {info.filename: archive.read(info) for info in archive.infolist()}
    files[name] = content
    replacement = f.candidate.with_suffix(".replacement")
    with zipfile.ZipFile(replacement, "w") as archive:
        for path, data in files.items():
            archive.writestr(path, data)
    replacement.replace(f.candidate)
    if trust_new_archive:
        f.candidate_hash = C.digest(f.candidate)


@pytest.mark.parametrize("name", [
    "childhood_public_venue_binding",
    "childhood_playground_native_reward",
    "youth_club_closing_guard",
    "youth_memory_native_practice",
    "youth_memory_native_reward",
    "youth_memory_save_reload",
    "adult_public_native_reward",
    "adult_public_saved_receipt",
    "civic_cafe_native_purchase",
    "heritage_native_entry",
    "heritage_native_floor_movement",
    "heritage_takeaway_native_purchase",
    "heritage_takeaway_replay",
    "heritage_floor_save_reload",
    "heritage_native_stairs",
    "heritage_table_service_native_purchase",
    "heritage_table_service_replay",
    "heritage_closed_native_lift_exit",
    "heritage_vehicle_engine_off_flight_preserved",
    "roadside_native_arrival",
    "roadside_breakfast_native_table",
    "roadside_takeaway_nonfood_lot",
    "roadside_same_vehicle_route",
    "roadside_pump_engine_off",
    "roadside_pump_native_payment",
    "roadside_rest_native_effects",
    "roadside_services_separate_till",
    "milk_native_cargo_purchase",
    "milk_native_vehicle_cargo",
    "milk_native_household_transfers",
    "milk_reserved_wage_once",
    "collector_native_exact_sale",
    "collector_native_buyback_provenance",
    "collector_native_component_repair",
    "neighbourhood_saved_ledgers_receipts",
    "q_conversion_selected_vehicle",
    "q_conversion_stale_selection",
    "q_conversion_occupied_fallback",
    "q_conversion_cruise_preserved",
    "q_conversion_gps_item",
    "english_options_native_f1",
    "vehicle_explicit_takeoff",
    "vehicle_cardinal_native_controls",
    "private_ambient_native_decode",
    "private_radio_native_decode",
    "private_music_update_extraction",
    "family_birth_named_identity",
    "childhood_journal_native_results",
    "childhood_record_native_readonly",
    "family_adult_phone_identity",
    "family_journal_prison_save_reload",
    "family_journal_release_phone",
    "family_native_adjacent_home_visits",
    "family_dead_contact_save_reload",
    "protected_progress_native_lifecycle",
    "immortal_native_damage_and_vehicle",
    "mortal_double_native_handoff_save",
    "mortal_double_native_reward_once",
    "mortal_double_native_retirement_guards"
])
@pytest.mark.parametrize("defect", ["missing", "failed"])
def test_public_life_compiled_checks_are_required(build, name, defect):
    f = build()
    member = "candidate-evidence/compiled-smoke.json"
    with zipfile.ZipFile(f.candidate) as archive:
        smoke = json.loads(archive.read(member))
    if defect == "missing":
        smoke["checks"] = [check for check in smoke["checks"] if check["name"] != name]
    else:
        next(check for check in smoke["checks"] if check["name"] == name)["passed"] = False
    replace_member(f, member, V.json_bytes(smoke))
    with pytest.raises(ValueError, match="Compiled version or smoke receipt mismatch"):
        package(f)


def test_public_life_smoke_routines_use_real_game_menus(robot):
    # Source-backed rehearsal only: the candidate runs these against compiled modules
    # with -I -S and additionally enforces native module provenance.
    import pygame
    from herramientas import candidato_smoke as S

    receipt = {"checks": []}
    S.infancia(robot.app, pygame, receipt)
    S.infancia_publica(robot.app, pygame, receipt)
    S.adulto(robot.app, pygame, receipt)
    S.vida_publica(robot.app, pygame, receipt)
    assert all(check["passed"] for check in receipt["checks"])
    assert {
        "childhood_public_venue_binding",
        "childhood_playground_native_reward",
        "youth_club_closing_guard",
        "youth_memory_native_practice",
        "youth_memory_native_reward",
        "youth_memory_save_reload",
        "adult_public_native_reward",
        "adult_public_saved_receipt",
        "civic_cafe_native_purchase"
    } <= {check["name"] for check in receipt["checks"]}


def test_paquetes_de_la_revision_actual_pasan_el_control_de_publicacion(build):
    f = build(P.VERSION, base=P.BASE_VERSION)
    notas = P.NOTES_FILE.read_text(encoding="utf-8").strip()
    resultado = package(f, previous_version=P.PREVIOUS_VERSION, notes=notas)
    contexto = {"source_sha": f.source_sha, "run_id": "12345", "run_attempt": "1"}
    informe, archivos = P.verified_packages(f.output, resultado["receipt_sha256"], contexto, f.candidate_hash)
    assert informe["notes"] == notas and informe["edition"] == V.marker(P.VERSION, P.BASE_VERSION)
    assert set(archivos) == {P.RECEIPT, *("PuertoBravo-" + P.TAG + "-" + tipo + ".zip" for tipo in P.KINDS)}
    assert not (f.output / "version.json").exists()


def test_packages_have_native_update_layout_matching_source_and_valid_signature(build, tmp_path):
    f = build()
    before = f.candidate.read_bytes()
    result = package(f)
    assert result["published"] is False and result["signed"] is False
    assert not (f.output / "version.json").exists()
    signed = R.sign(f.output, receipt_sha256=result["receipt_sha256"])
    assert signed["signed"] is True and signed["source_sha"] == f.source_sha
    manifest = json.loads((f.output / "version.json").read_text(encoding="utf-8"))
    A.verificar_firma(manifest, claves=E.CLAVES_PUBLICAS)
    E.manifiesto(manifest)
    assert manifest["version"] == "1.8.5.8" and manifest["source_sha"] == f.source_sha
    assert "/bashue1984/PuertoBravo/releases/download/cheats-v1.8.5.8/" in manifest["url"]
    update = f.output / manifest["file"]
    assert manifest["size"] == update.stat().st_size and manifest["sha256"] == C.digest(update)
    extracted = Path(A.extraer(str(update), str(tmp_path / "update-extracted")))
    assert (extracted / "PuertoBravo.exe").read_bytes() == f.runtime["PuertoBravo.exe"]
    source = f.output / result["assets"]["source"]["file"]
    portable = f.output / result["assets"]["portable"]["file"]
    with zipfile.ZipFile(source) as src, zipfile.ZipFile(update) as upd, zipfile.ZipFile(portable) as port:
        assert "PuertoBravo.exe" in upd.namelist()
        assert "PuertoBravo/PuertoBravo.exe" in port.namelist()
        for name in src.namelist():
            assert src.read(name) == upd.read("data/source/" + name)
            assert src.read(name) == port.read("PuertoBravo/data/source/" + name)
        assert src.read("data/" + E.MARCADOR) == upd.read("data/" + E.MARCADOR)
        baseline = (f.root / V.COMPONENT_BASE).read_bytes()
        assert src.read(V.COMPONENT_BASE) == baseline
        assert upd.read(V.COMPONENT_BASE) == baseline
        assert port.read("PuertoBravo/" + V.COMPONENT_BASE) == baseline
        identity = json.loads(src.read(R.SOURCE_IDENTITY))
        assert identity["source_sha"] == f.source_sha and identity["candidate_sha256"] == f.candidate_hash
        assert src.read("juego/example.py") == V.git(f.root, "show", f.source_sha + ":juego/example.py")
        assert C.MODEL_MEMBER in src.namelist() and R.BRIDGE in src.namelist()
        assert not any("candidate-evidence" in n for n in port.namelist())
    assert f.candidate.read_bytes() == before
    assert not V.git(f.root, "status", "--porcelain").strip()
    assert not list(tmp_path.glob("puertobravo-release-*"))


@pytest.mark.parametrize("kind", ["windows-x64", "portable"])
def test_packaged_baseline_updates_originals_and_keeps_community_edits(build, tmp_path, monkeypatch, kind):
    f = build()
    result = package(f)
    install = tmp_path / "installed"
    with zipfile.ZipFile(f.output / result["assets"][kind]["file"]) as archive:
        archive.extractall(install)
    runtime = install / "PuertoBravo" if kind == "portable" else install
    expected = (f.root / V.COMPONENT_BASE).read_bytes()
    assert (runtime / V.COMPONENT_BASE).read_bytes() == expected
    assert not (runtime / "data" / CC.ESTADO).exists()
    _base(monkeypatch, runtime)
    monkeypatch.setattr(E, "activa", lambda: True)
    assert CC._leer(CC.BASE) == json.loads(expected)["archivos"]
    _instalar(*_pack([
        ("data/docs/component-original.html", b"updated"),
        ("data/docs/component-local.html", b"updated"),
        ("data/idiomas/en/component.json", V.json_bytes(dict(common="updated", custom="original"))),
    ], tipo="idioma"))
    assert (runtime / "data/docs/component-original.html").read_bytes() == b"updated"
    assert (runtime / "data/docs/component-local.html").read_bytes() == b"community overlay"
    assert json.loads((runtime / "data/idiomas/en/component.json").read_text(encoding="utf-8")) == {
        "common": "updated", "custom": "community"}
    assert (runtime / V.COMPONENT_BASE).read_bytes() == expected
    assert (runtime / "data" / CC.ESTADO).is_file()


def test_candidate_without_runtime_baseline_is_rejected(build):
    f = build(omit_runtime=[V.COMPONENT_BASE])
    with pytest.raises(ValueError, match="runtime inventory mismatch"):
        package(f)
    assert not f.output.exists()


def test_candidate_baseline_must_match_source_even_with_consistent_inventory(build):
    f = build(extra_runtime={V.COMPONENT_BASE: V.json_bytes({"formato": 1, "archivos": {}})})
    with pytest.raises(ValueError, match="component baseline differs"):
        package(f)
    assert not f.output.exists()


def test_music_policy_preserves_portable_tracks_but_not_update_or_source_tracks(build):
    f = build()
    result = package(f)
    for kind, prefix in (("windows-x64", ""), ("portable", "PuertoBravo/"), ("source", "")):
        with zipfile.ZipFile(f.output / result["assets"][kind]["file"]) as archive:
            names = set(archive.namelist())
            assert prefix + "data/musica/MUSIC_REFERENCE.txt" in names
            assert prefix + "data/radio/MUSIC_REFERENCE.txt" in names
            assert (prefix + "data/musica/song.mp3" in names) == (kind == "portable")
            assert (prefix + "data/radio/program.flac" in names) == (kind == "portable")
            assert (prefix + "data/radio/stations.json" in names) == (kind != "windows-x64")
            assert not any(n.startswith("data/source/data/musica/") and n.endswith(".mp3") for n in names)


def test_changed_candidate_hash_is_rejected_before_output(build):
    f = build()
    replace_member(f, "PuertoBravo/PuertoBravo.exe", b"tampered", trust_new_archive=False)
    with pytest.raises(ValueError, match="trusted SHA"):
        package(f)
    assert not f.output.exists()


def test_runtime_tampering_is_rejected_even_if_the_archive_pin_is_updated(build):
    f = build()
    replace_member(f, "PuertoBravo/PuertoBravo.exe", b"tampered")
    with pytest.raises(ValueError, match="runtime file changed"):
        package(f)
    assert not f.output.exists()


@pytest.mark.parametrize("version", ["1.8.5", "1.8.5.1", "1.8.5.2", "1.8.5.3", "1.8.5.4", "1.8.5.5", "1.8.5.6", "1.8.5.7"])
def test_same_or_older_compiled_release_cannot_be_signed(build, version):
    f = build(version)
    with pytest.raises(ValueError, match="newer than"):
        package(f)
    assert not f.output.exists()


def test_explicit_latest_release_also_blocks_duplicate_version(build):
    f = build()
    with pytest.raises(ValueError, match="newer than"):
        package(f, previous_version="1.8.5.8")


@pytest.mark.parametrize("field,value", [("version", "1.8.5.5"), ("version_base", "1.8.4"), ("passed", False)])
def test_compiled_receipt_must_match_source_version_and_pass(build, field, value):
    f = build()
    with zipfile.ZipFile(f.candidate) as archive:
        receipt = json.loads(archive.read("candidate-evidence/compiled-smoke.json"))
    receipt[field] = value
    replace_member(f, "candidate-evidence/compiled-smoke.json", V.json_bytes(receipt))
    with pytest.raises(ValueError, match="Compiled version or smoke"):
        package(f)


@pytest.mark.parametrize("changes", [{"source_sha": "0" * 40}, {"run_id": "999"}, {"run_attempt": "2"}])
def test_candidate_run_and_exact_commit_are_required(build, changes):
    f = build()
    state = copy.deepcopy(f.state)
    state.update(changes)
    replace_member(f, "candidate-evidence/state.json", V.json_bytes(state))
    with pytest.raises(ValueError, match="source or run"):
        package(f)


def test_modified_source_checkout_cannot_be_packaged(build):
    f = build()
    (f.root / "juego/example.py").write_text("answer = 99\n", encoding="utf-8")
    with pytest.raises(ValueError, match="checkout must be clean"):
        package(f)
    assert not f.output.exists()


@pytest.mark.parametrize("location", ["runtime", "source"])
@pytest.mark.parametrize("private_path", ["data/partidas/save.json", "data/musica/menu/Player/pista.mp3",
                                         "data/radio/player/sub/notas.txt"])
def test_personal_files_are_never_distributed(build, location, private_path):
    extra = {"extra_runtime": {private_path: b"personal save"}} if location == "runtime" else {
        "extra_source": {private_path: "personal save"}}
    f = build(**extra)
    with pytest.raises(ValueError, match="personal"):
        package(f)
    assert not f.output.exists()
    assert (f.root / "juego/example.py").is_file()


def test_evidence_tampering_is_rejected(build):
    f = build()
    replace_member(f, "candidate-evidence/frozen-voice.log", b"Failed")
    with pytest.raises(ValueError, match="stage evidence"):
        package(f)


def test_signature_detects_a_changed_update_hash(build):
    f = build()
    result = package(f)
    R.sign(f.output, receipt_sha256=result["receipt_sha256"])
    manifest = json.loads((f.output / "version.json").read_text(encoding="utf-8"))
    manifest["sha256"] = "0" * 64
    with pytest.raises(A.ErrorFirma):
        A.verificar_firma(manifest, claves=E.CLAVES_PUBLICAS)


@pytest.mark.parametrize("value", ["", "not hex", "ff" * 32])
def test_missing_invalid_or_unrelated_seed_keeps_manual_packages_without_manifest(build, monkeypatch, value, capsys):
    f = build()
    monkeypatch.setenv(R.SEED_ENV, value)
    result = package(f)
    assert result["signed"] is False
    for asset in result["assets"].values():
        assert (f.output / asset["file"]).is_file()
    with pytest.raises(ValueError, match="credential") as caught:
        R.sign(f.output, receipt_sha256=result["receipt_sha256"])
    if value:
        assert value not in str(caught.value)
        assert value not in capsys.readouterr().out
    assert not (f.output / "version.json").exists()
    assert not (f.output / "signed-receipt.json").exists()
    assert C.digest(f.output / "release-receipt.json") == result["receipt_sha256"]


def test_signing_rechecks_prepared_package_bytes(build):
    f = build()
    result = package(f)
    core = f.output / result["assets"]["windows-x64"]["file"]
    core.write_bytes(b"changed after preparation")
    with pytest.raises(ValueError, match="package changed"):
        R.sign(f.output, receipt_sha256=result["receipt_sha256"])
    assert not (f.output / "version.json").exists()


def test_signing_rejects_changed_preparation_receipt(build):
    f = build()
    result = package(f)
    receipt = f.output / "release-receipt.json"
    report = json.loads(receipt.read_text(encoding="utf-8"))
    report["source_sha"] = "f" * 40
    receipt.write_bytes(V.json_bytes(report))
    with pytest.raises(ValueError, match="trusted SHA"):
        R.sign(f.output, receipt_sha256=result["receipt_sha256"])
    assert not (f.output / "version.json").exists()


def test_signing_never_replaces_an_existing_manifest(build):
    f = build()
    result = package(f)
    R.sign(f.output, receipt_sha256=result["receipt_sha256"])
    before = (f.output / "version.json").read_bytes()
    with pytest.raises(FileExistsError):
        R.sign(f.output, receipt_sha256=result["receipt_sha256"])
    assert (f.output / "version.json").read_bytes() == before


def test_existing_output_is_preserved(build):
    f = build()
    f.output.mkdir()
    important = f.output / "keep.txt"
    important.write_text("existing release", encoding="utf-8")
    with pytest.raises(FileExistsError):
        package(f)
    assert important.read_text(encoding="utf-8") == "existing release"

@pytest.mark.unit
def test_candidate_bridge_file_matches_release_verifier_bytes_on_windows(tmp_path):
    pairs = {"Niñez y cumpleaños": "Childhood and birthdays",
             "Primera línea.\nSegunda línea.": "First line.\nSecond line."}
    lot = tmp_path / "traduccion/en/hechos/lote_ci_fragmentos.json"
    C.write_json(lot, pairs)
    # The candidate hashes the file; release verification reconstructs its bytes.
    expected = V.json_bytes(pairs)
    assert lot.read_bytes() == expected
    assert C.digest(lot) == V.sha(expected)
    assert C.read_json(lot) == pairs

@pytest.mark.unit
def test_source_archive_ignores_checkout_and_export_conversions(build):
    f = build(extra_source={
        ".gitattributes": "*.py text eol=crlf\n*.bat text eol=crlf\n*.txt export-subst\nliteral.bin -text\n",
        "tools/run.bat": "@echo off\necho Exact committed bytes\n",
        "identity.txt": "$Format:%H$\n",
        "literal.bin": "Committed CRLF\r\nremains CRLF\r\n",
    })
    V.git(f.root, "config", "core.autocrlf", "true")
    result = package(f)
    with zipfile.ZipFile(f.output / result["assets"]["source"]["file"]) as src:
        for name in ("juego/example.py", "tools/run.bat", "identity.txt", "literal.bin"):
            committed = V.git(f.root, "show", f.source_sha + ":" + name)
            assert src.read(name) == committed
        assert b"\r\n" not in src.read("tools/run.bat")
        assert src.read("identity.txt") == b"$Format:%H$\n"
        assert src.read("literal.bin") == b"Committed CRLF\r\nremains CRLF\r\n"
    assert not V.git(f.root, "status", "--porcelain").strip()


PUBLIC_GUIDE = "data/radio/mi_musica/MUSIC_REFERENCE.txt"


def reviewed_guide():
    root = Path(R.__file__).resolve().parents[1]
    return V.git(root, "show", "HEAD:" + PUBLIC_GUIDE).decode("utf-8")


def test_reviewed_music_guide_survives_all_three_source_packages(build):
    content = reviewed_guide()
    f = build(extra_source={PUBLIC_GUIDE: content})
    report = package(f)
    expected = content.encode("utf-8")
    for kind, prefix in (("source", ""), ("windows-x64", "data/source/"),
                         ("portable", "PuertoBravo/data/source/")):
        with zipfile.ZipFile(f.output / report["assets"][kind]["file"]) as archive:
            assert archive.read(prefix + PUBLIC_GUIDE) == expected
            if kind != "source":
                runtime_prefix = "" if kind == "windows-x64" else "PuertoBravo/"
                assert runtime_prefix + PUBLIC_GUIDE not in archive.namelist()
    assert report["source_files"][PUBLIC_GUIDE] == {"bytes": len(expected), "sha256": V.sha(expected)}
    assert V.private(PUBLIC_GUIDE)
    assert not V.git(f.root, "status", "--porcelain").strip()


@pytest.mark.parametrize("change", ["same_size", "longer"])
def test_changed_private_path_guide_is_rejected(build, change):
    content = reviewed_guide()
    changed = ("X" + content[1:]) if change == "same_size" else content + "\nprivate content"
    f = build(extra_source={PUBLIC_GUIDE: changed})
    with pytest.raises(ValueError, match="Tracked source contains personal"):
        package(f)
    assert not f.output.exists()


@pytest.mark.parametrize("name", [
    "data/radio/mi_musica/private.mp3",
    "data/radio/mi_musica/settings.json",
    "data/radio/mi_musica/README.txt",
    "data/radio/mi_musica/MUSIC_REFERENCE.txt.bak",
    "data/radio/mi_musica/nested/MUSIC_REFERENCE.txt",
    "data/radio/mi_musica/music_reference.txt",
])
def test_music_source_allowance_does_not_admit_other_private_files(build, name):
    f = build(extra_source={PUBLIC_GUIDE: reviewed_guide(), name: "private data"})
    with pytest.raises(ValueError, match="Tracked source contains personal"):
        package(f)
    assert not f.output.exists()


def test_reviewed_music_guide_remains_forbidden_in_runtime(build):
    f = build(extra_runtime={PUBLIC_GUIDE: reviewed_guide().encode("utf-8")})
    with pytest.raises(ValueError, match="Candidate contains personal"):
        package(f)
    assert not f.output.exists()
