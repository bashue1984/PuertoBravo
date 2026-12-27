"""Shared embedded source assets stay recoverable without duplicate ZIP payloads."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import zipfile

import pytest

from herramientas import candidato_ci as C, preparar_release as R, restaurar_fuente as S, verificar_release as V
from pruebas.test_preparar_release import build, package  # noqa: F401

TONE = "sample." * 12000
MODEL = b"GGUF" + b"0" * 70000
SOURCE = "componentes_extra/sonidos_fixture/pack/tone.flac"
RUNTIME = "data/sonidos/fixture/tone.flac"


def sample(build):
    helper = Path(S.__file__).read_text(encoding="utf-8")
    return build(extra_source={SOURCE: TONE, "herramientas/restaurar_fuente.py": helper,
                               "juego/retained.py": "# " + TONE},
                 extra_runtime={RUNTIME: TONE.encode(), C.MODEL_MEMBER: MODEL,
                                "data/same_bytes.bin": ("# " + TONE).encode()})


def installed(f, tmp_path):
    report = package(f)
    root = tmp_path / "installed"
    root.mkdir()
    with zipfile.ZipFile(f.output / report["assets"]["portable"]["file"]) as z:
        z.extractall(root)
    return report, root / "PuertoBravo"


def test_both_runtime_packages_share_only_exact_assets_and_complete_source_is_retained(build, tmp_path):
    f = sample(build)
    report = package(f)
    with zipfile.ZipFile(f.output / report["assets"]["source"]["file"]) as z:
        full = {n: z.read(n) for n in V.members(z)}
        assert full[SOURCE] == TONE.encode()
        assert full[C.MODEL_MEMBER] == MODEL
        assert S.MANIFEST not in full
    for kind, prefix in (("windows-x64", ""), ("portable", "PuertoBravo/")):
        with zipfile.ZipFile(f.output / report["assets"][kind]["file"]) as z:
            files = V.members(z)
            source_root = prefix + "data/source/"
            layout = json.loads(z.read(source_root + S.MANIFEST))
            assert set(layout["assets"]) == {SOURCE, C.MODEL_MEMBER}
            assert z.read(prefix + RUNTIME) == TONE.encode()
            assert z.read(prefix + C.MODEL_MEMBER) == MODEL
            assert source_root + SOURCE not in files and source_root + C.MODEL_MEMBER not in files
            assert z.read(source_root + "juego/retained.py") == full["juego/retained.py"]
            assert report["embedded_sources"][kind] == {
                "shared_assets": 2, "shared_bytes": len(TONE.encode()) + len(MODEL)}
            recovered = {}
            for name in full:
                row = layout["assets"].get(name)
                recovered[name] = z.read(prefix + row["runtime"] if row else source_root + name)
            assert recovered == full
            assert ("PuertoBravo/data/radio/program.flac" in files) == (kind == "portable")


def test_packaged_standalone_tool_restores_once_and_complete_source_can_move(build, tmp_path):
    f = sample(build)
    report, game = installed(f, tmp_path)
    source = game / "data/source"
    subprocess.run([sys.executable, str(source / "herramientas/restaurar_fuente.py")], check=True, cwd=source)
    assert (source / SOURCE).read_bytes() == TONE.encode()
    assert (source / C.MODEL_MEMBER).read_bytes() == MODEL
    assert S.restore(source) == {"shared": 2, "restored": 0, "existing": 2}
    moved = tmp_path / "source-alone"
    shutil.move(source, moved)
    assert S.restore(moved) == {"shared": 2, "restored": 0, "existing": 2}
    with zipfile.ZipFile(f.output / report["assets"]["source"]["file"]) as z:
        for name in V.members(z):
            assert (moved / name).read_bytes() == z.read(name)


@pytest.mark.parametrize("defect", ["missing", "changed", "existing", "source-identity"])
def test_all_inputs_are_checked_before_any_missing_source_asset_is_written(build, tmp_path, defect):
    _, game = installed(sample(build), tmp_path)
    source = game / "data/source"
    if defect == "missing":
        (game / RUNTIME).unlink()
    elif defect == "changed":
        (game / RUNTIME).write_bytes(b"X" * len(TONE.encode()))
    elif defect == "existing":
        target = source / SOURCE
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(b"personal edit")
    else:
        identity = source / "COMMUNITY_SOURCE.json"
        row = json.loads(identity.read_text(encoding="utf-8"))
        row["source_sha"] = "0" * 40
        identity.write_text(json.dumps(row), encoding="utf-8")
    with pytest.raises(ValueError):
        S.restore(source)
    assert not (source / C.MODEL_MEMBER).exists()
    if defect == "existing":
        assert (source / SOURCE).read_bytes() == b"personal edit"
    else:
        assert not (source / SOURCE).exists()


@pytest.mark.parametrize("name", ["../escape.flac", "/absolute.flac", "C:/outside.flac",
                                  "data\\escape.flac", "data//escape.flac", "data/NUL.flac",
                                  "data/dir./escape.flac", "data/tone.py"])
def test_shared_paths_cannot_escape_or_turn_into_code(build, tmp_path, name):
    _, game = installed(sample(build), tmp_path)
    source = game / "data/source"
    manifest = source / S.MANIFEST
    data = json.loads(manifest.read_text(encoding="utf-8"))
    row = data["assets"].pop(SOURCE)
    data["assets"][name] = row
    manifest.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(ValueError):
        S.restore(source)
    assert not (source / C.MODEL_MEMBER).exists()
    assert not (source / SOURCE).exists()


def test_moved_incomplete_source_uses_only_explicit_matching_runtime(build, tmp_path):
    _, game = installed(sample(build), tmp_path)
    moved = tmp_path / "moved"
    shutil.move(game / "data/source", moved)
    with pytest.raises(ValueError, match="Specify --runtime"):
        S.restore(moved)
    assert S.restore(moved, game)["restored"] == 2


def test_shared_asset_changed_during_copy_is_removed_without_overwriting_source(build, tmp_path, monkeypatch):
    _, game = installed(sample(build), tmp_path)
    source = game / "data/source"
    real_copy = shutil.copyfileobj
    def changed(incoming, outgoing, length):
        real_copy(incoming, outgoing, length)
        outgoing.write(b"changed")
    monkeypatch.setattr(S.shutil, "copyfileobj", changed)
    with pytest.raises(ValueError, match="changed during"):
        S.restore(source)
    assert not (source / C.MODEL_MEMBER).exists()
    assert not (source / SOURCE).exists()


def test_shared_assets_require_restoration_tool(build):
    f = build(extra_source={SOURCE: TONE}, extra_runtime={RUNTIME: TONE.encode()})
    with pytest.raises(ValueError, match="standalone restoration"):
        package(f)


def test_source_junction_is_rejected_without_writing_its_target(build, tmp_path):
    import os
    _, game = installed(sample(build), tmp_path)
    source = game / "data/source"
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    link = source / "componentes_extra"
    assert not link.exists()
    if os.name == "nt":
        subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(elsewhere)], check=True, capture_output=True)
    else:
        link.symlink_to(elsewhere, target_is_directory=True)
    try:
        with pytest.raises(ValueError, match="links or junctions"):
            S.restore(source)
        assert not list(elsewhere.iterdir())
        assert not (source / C.MODEL_MEMBER).exists()
    finally:
        if os.name == "nt":
            link.rmdir()
        else:
            link.unlink()


def test_case_alias_and_unsafe_runtime_references_are_rejected(build, tmp_path):
    _, game = installed(sample(build), tmp_path)
    source = game / "data/source"
    manifest = source / S.MANIFEST
    data = json.loads(manifest.read_text(encoding="utf-8"))
    data["assets"][SOURCE.upper()] = data["assets"][SOURCE]
    manifest.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(ValueError, match="Duplicate"):
        S.restore(source)
    del data["assets"][SOURCE.upper()]
    data["assets"][SOURCE]["runtime"] = "../outside.flac"
    manifest.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(ValueError):
        S.restore(source)
    assert not (source / C.MODEL_MEMBER).exists()


@pytest.mark.parametrize("location", ["before", "after", "stale_bridge", "changed"])
def test_shared_voices_restore_before_and_after_the_first_launch(build, tmp_path, location):
    source_name = "data/voces/demo/npc.ogg"
    bridge_name = "data/datos/voces_puente/demo/npc.ogg"
    tone = TONE[:9000]
    helper = Path(S.__file__).read_text(encoding="utf-8")
    f = build(extra_source={source_name: tone, "herramientas/restaurar_fuente.py": helper},
              extra_runtime={bridge_name: tone.encode()})
    report, game = installed(f, tmp_path)
    with zipfile.ZipFile(f.output / report["assets"]["source"]["file"]) as z:
        assert z.read(source_name) == tone.encode()
    for kind, prefix in (("windows-x64", ""), ("portable", "PuertoBravo/")):
        with zipfile.ZipFile(f.output / report["assets"][kind]["file"]) as z:
            assert prefix + "data/source/" + source_name not in z.namelist()
            layout = json.loads(z.read(prefix + "data/source/" + S.MANIFEST))
            assert layout["assets"][source_name]["runtime"] == bridge_name
            assert z.read(prefix + bridge_name) == tone.encode()
    source = game / "data/source"
    if location != "before":
        (game / source_name).parent.mkdir(parents=True, exist_ok=True)
        (game / bridge_name).rename(game / source_name)
    if location == "stale_bridge":
        (game / bridge_name).write_bytes(b"X" * len(tone))
    if location == "changed":
        (game / source_name).write_bytes(b"X" * len(tone))
        with pytest.raises(ValueError, match="missing or changed"):
            S.restore(source)
        assert not (source / source_name).exists()
        return
    assert S.restore(source)["restored"] == 1
    assert (source / source_name).read_bytes() == tone.encode()


@pytest.mark.parametrize("name", ["data/voces/propias/demo.ogg", "data/datos/voces_puente/player/demo.ogg",
                                  "data/datos/voces_puente/demo/file.dll", "data/voces/../demo.ogg"])
def test_only_bundled_recordings_can_supply_shared_voices(name):
    with pytest.raises(ValueError):
        S.runtime_asset(name)
