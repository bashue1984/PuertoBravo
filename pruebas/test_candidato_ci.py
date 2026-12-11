"""Candidate packaging fails closed on unauthenticated or ambiguous inputs."""
import json
import stat
import zipfile

import pytest

from herramientas import candidato_ci as C


def archive(tmp_path, members):
    path = tmp_path / "seed.zip"
    with zipfile.ZipFile(path, "w") as zipped:
        for name, content in members:
            zipped.writestr(name, content)
    return path


def extract(path, destination):
    return C.seed_model(path, destination, path.stat().st_size, C.digest(path))


def test_seed_imports_only_the_authenticated_model(tmp_path):
    path = archive(tmp_path, [
        ("PuertoBravo/data/phonon/model.q8.gguf", b"GGUFtest model"),
        ("PuertoBravo/lib/juego/old.pyc", b"old executable code"),
        ("PuertoBravo/data/edicion_comunidad.json", b"old identity"),
    ])
    target = tmp_path / "checkout/data/phonon/model.q8.gguf"
    result = extract(path, target)
    assert target.read_bytes() == b"GGUFtest model"
    assert result["sha256"] == C.digest(target)
    assert result["member"] == "PuertoBravo/data/phonon/model.q8.gguf"
    assert [p for p in (tmp_path / "checkout").rglob("*") if p.is_file()] == [target]


@pytest.mark.parametrize("wrong", ["size", "digest"])
def test_seed_rejects_wrong_archive_integrity_before_writing(tmp_path, wrong):
    path = archive(tmp_path, [("data/phonon/model.q8.gguf", b"GGUFtest")])
    target = tmp_path / "model.q8.gguf"
    size, checksum = path.stat().st_size, C.digest(path)
    if wrong == "size":
        size += 1
    else:
        checksum = "0" * 64
    with pytest.raises(ValueError, match="pinned"):
        C.seed_model(path, target, size, checksum)
    assert not target.exists()


@pytest.mark.parametrize("members", [
    [("readme.txt", b"not a model")],
    [("a/data/phonon/model.q8.gguf", b"GGUF1"), ("b/data/phonon/model.q8.gguf", b"GGUF2")],
])
def test_seed_requires_one_model_not_a_guess(tmp_path, members):
    path = archive(tmp_path, members)
    target = tmp_path / "model.q8.gguf"
    with pytest.raises(ValueError, match="exactly one"):
        extract(path, target)
    assert not target.exists()


@pytest.mark.parametrize("name", [
    "../data/phonon/model.q8.gguf",
    "/data/phonon/model.q8.gguf",
    "C:/data/phonon/model.q8.gguf",
    "base/./data/phonon/model.q8.gguf",
])
def test_seed_rejects_unsafe_member_names(tmp_path, name):
    path = archive(tmp_path, [(name, b"GGUFtest")])
    target = tmp_path / "model.q8.gguf"
    with pytest.raises(ValueError, match="Unsafe"):
        extract(path, target)
    assert not target.exists()


def test_seed_rejects_symbolic_link_member(tmp_path):
    info = zipfile.ZipInfo("data/phonon/model.q8.gguf")
    info.create_system = 3
    info.external_attr = (stat.S_IFLNK | 0o777) << 16
    path = archive(tmp_path, [(info, b"GGUFtest")])
    with pytest.raises(ValueError, match="Unsafe"):
        extract(path, tmp_path / "model.q8.gguf")


def test_bad_model_does_not_leave_a_partial_file(tmp_path):
    path = archive(tmp_path, [("data/phonon/model.q8.gguf", b"not a model")])
    target = tmp_path / "model.q8.gguf"
    with pytest.raises(ValueError, match="GGUF"):
        extract(path, target)
    assert not target.exists()
    assert not target.with_suffix(".candidate.tmp").exists()


def test_seed_never_overwrites_an_existing_model(tmp_path):
    path = archive(tmp_path, [("data/phonon/model.q8.gguf", b"GGUFnew")])
    target = tmp_path / "model.q8.gguf"
    target.write_bytes(b"GGUFexisting")
    with pytest.raises(FileExistsError):
        extract(path, target)
    assert target.read_bytes() == b"GGUFexisting"


def translation_root(tmp_path):
    for folder in ("traduccion/en", "data/idiomas/en/mods", "data/datos"):
        (tmp_path / folder).mkdir(parents=True, exist_ok=True)
    C.write_json(tmp_path / "traduccion/en/en.json", {"textos": {"Texto existente": "Existing text"}})
    return tmp_path


def test_translation_bridge_reuses_pairs_without_replacing_the_native_catalogue(tmp_path):
    root = translation_root(tmp_path)
    C.write_json(root / "data/idiomas/en/mods/new.json", {"textos": {
        "Texto existente": "A fragment cannot override the catalogue",
        "Ganas {n} premios.": "You win {n} prizes.",
    }})
    C.write_json(root / "data/datos/new.json", {"actividad": {
        "nombre": "Jugar en el parque", "nombre_en": "Play in the park",
    }})
    result = C.translation_pairs(root)
    assert "Texto existente" not in result
    assert result["Ganas {n} premios."] == "You win {n} prizes."
    assert result["Jugar en el parque"] == result["Play in the park"] == "Play in the park"
    assert C.read_json(root / "traduccion/en/en.json") == {"textos": {"Texto existente": "Existing text"}}


def test_translation_bridge_rejects_unknown_format_fields(tmp_path):
    root = translation_root(tmp_path)
    C.write_json(root / "data/idiomas/en/mods/new.json", {"textos": {
        "Ganas {n} premios.": "You win {missing} prizes.",
    }})
    with pytest.raises(ValueError, match="Invalid candidate translation"):
        C.translation_pairs(root)


def test_translation_bridge_rejects_conflicting_fragment_pairs(tmp_path):
    root = translation_root(tmp_path)
    for name, english in (("a", "First choice"), ("b", "Different choice")):
        C.write_json(root / ("data/idiomas/en/mods/" + name + ".json"), {"textos": {"Una elección": english}})
    with pytest.raises(ValueError, match="Conflicting"):
        C.translation_pairs(root)


def test_native_updater_receipt_is_found_in_build_output():
    receipt = {"compiled_utc": "2026-12-11", "compiler_sha256": "a" * 64, "passed": True}
    result = C.compiler_receipt("Compiling...\n" + json.dumps(receipt, indent=2) + "\nBuild finished.")
    assert result == receipt


@pytest.mark.parametrize("text", [
    "Compiler finished without a machine-readable receipt.",
    json.dumps({"compiled_utc": "2026-12-11", "compiler_sha256": "a" * 64, "passed": False}),
])
def test_native_updater_receipt_cannot_claim_an_unverified_build(text):
    with pytest.raises(ValueError):
        C.compiler_receipt(text)


def test_runtime_inventory_records_the_actual_packaged_bytes(tmp_path):
    (tmp_path / "lib").mkdir()
    (tmp_path / "lib/game.pyc").write_bytes(b"compiled code")
    (tmp_path / "PuertoBravo.exe").write_bytes(b"MZcandidate")
    result = C.runtime_inventory(tmp_path)
    assert set(result) == {"lib/game.pyc", "PuertoBravo.exe"}
    assert result["lib/game.pyc"] == {
        "bytes": len(b"compiled code"), "sha256": C.digest(tmp_path / "lib/game.pyc"),
    }


def test_smoke_cleanup_refuses_other_directories(tmp_path):
    protected = tmp_path / "keep"
    protected.mkdir()
    (protected / "important.txt").write_text("retained", encoding="utf-8")
    with pytest.raises(ValueError, match="Refusing cleanup"):
        C.remove_smoke(protected, tmp_path)
    assert (protected / "important.txt").read_text(encoding="utf-8") == "retained"


def test_smoke_cleanup_removes_only_the_task_owned_copy(tmp_path):
    copy = tmp_path / "smoke-runtime"
    copy.mkdir()
    (copy / "probe.txt").write_text("temporary", encoding="utf-8")
    neighbour = tmp_path / "distribution"
    neighbour.mkdir()
    (neighbour / "game.exe").write_bytes(b"MZretained")
    C.remove_smoke(copy, tmp_path)
    assert not copy.exists()
    assert (neighbour / "game.exe").read_bytes() == b"MZretained"
