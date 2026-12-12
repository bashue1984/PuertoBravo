"""Actual-size signed author catalogs merge without replacing community labels."""
import base64
import hashlib
import io
import json
from pathlib import Path
import zipfile

import pytest

from juego import VERSION, VERSION_BASE, actualizador as A, componentes as C
from juego import componentes_comunidad as CC, ed25519, edicion_comunidad as E, rutas

AUTHOR_SEED = bytes(reversed(range(32)))
COMMUNITY_SEED = bytes(range(32))


def _bytes(value):
    return (json.dumps(value, ensure_ascii=False, separators=(",", ":")) + "\n").encode()


def _write(root, rel, raw):
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(raw)
    return path


@pytest.fixture
def component_root(monkeypatch, tmp_path):
    monkeypatch.setattr(rutas, "DATA", str(tmp_path / "data"))
    monkeypatch.setattr(rutas, "base", lambda: str(tmp_path))
    monkeypatch.setattr(A, "carpeta_trabajo", lambda: str(tmp_path / "work"))
    monkeypatch.setattr(E, "CLAVES_PUBLICAS", (ed25519.publica(COMMUNITY_SEED).hex(),))
    monkeypatch.setattr(A, "CLAVES_PUBLICAS", (ed25519.publica(AUTHOR_SEED).hex(),))
    _write(tmp_path, "data/" + E.MARCADOR, _bytes(dict(formato=1, edicion=E.ID,
           repositorio=E.REPOSITORIO, canal=E.CANAL, version=VERSION, version_base=VERSION_BASE)))
    return tmp_path


def _install(root, rel, catalog, version):
    archive = io.BytesIO()
    with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED) as z:
        z.writestr(rel, _bytes(catalog))
    payload = archive.getvalue()
    row = dict(id="idioma-en", tipo="idioma", version=version, file="catalog.zip",
               size=len(payload), sha256=hashlib.sha256(payload).hexdigest(),
               url=f"https://github.com/{A.REPOSITORIO_GITHUB}/releases/download/componentes/catalog.zip")
    manifest = dict(formato=1, componentes=[row])
    manifest[A.CAMPO_FIRMA] = base64.b64encode(ed25519.firmar(AUTHOR_SEED, A.serializar_canonico(manifest))).decode()
    component = C.Componente(row, C.URL_GITHUB, "github", origen="autor")
    component._componente_firmado = (manifest, C.URL_GITHUB, "github", "autor")
    return C.instalar(component, abrir=lambda *_a, **_k: io.BytesIO(payload))


def _catalog(extra_bytes=5 * 1024 * 1024):
    # Similar byte size to the actual English catalog; the sentinel keys
    # distinguish author changes, fork additions, deletions and conflicts.
    return dict(padding="x" * extra_bytes, corrected="old", conflict="original",
                retired="old", local_deleted="old", second="old")


@pytest.mark.parametrize("recorded_hash_only", [False, True])
def test_large_signed_author_catalog_merges_first_shipped_base_and_next_update(component_root, recorded_hash_only):
    root = component_root
    rel = "data/idiomas/en/textos.json"
    base = _catalog()
    base_raw = _bytes(base)
    assert len(base_raw) > 5 * 1024 * 1024
    _write(root, "data/" + CC.BASE, _bytes({"archivos": {rel: {
        "sha256": hashlib.sha256(base_raw).hexdigest(), "json": base}}}))
    if recorded_hash_only:
        _write(root, "data/" + CC.ESTADO, _bytes({"archivos": {rel: {
            "sha256": hashlib.sha256(base_raw).hexdigest()}}}))
    local = dict(base, conflict="community wording", community_cheat="retained")
    local.pop("local_deleted")
    _write(root, rel, _bytes(local))
    incoming = dict(base, corrected="author correction", conflict="author wording", author_new="added")
    incoming.pop("retired")
    message = _install(root, rel, incoming, 2)
    merged = json.loads((root / rel).read_bytes())
    merged = merged.get("textos", merged)
    assert merged["corrected"] == "author correction"
    assert merged["author_new"] == "added" and merged["community_cheat"] == "retained"
    assert merged["conflict"] == "community wording"
    # The fork may still use a label retired from the author\'s newer code.
    assert merged["retired"] == "old" and "local_deleted" not in merged
    assert "componentes_conflictos" in message
    state = json.loads((root / "data" / CC.ESTADO).read_bytes())["archivos"][rel]
    assert state["json"] == incoming
    next_catalog = dict(incoming, second="second author correction")
    _install(root, rel, next_catalog, 3)
    merged = json.loads((root / rel).read_bytes())
    merged = merged.get("textos", merged)
    assert merged["second"] == "second author correction"
    assert merged["community_cheat"] == "retained" and merged["conflict"] == "community wording"
    assert C.instalados()["idioma-en"] == 3


@pytest.mark.parametrize("different_recorded_hash", [False, True])
def test_unknown_hash_only_catalog_base_remains_a_conflict(component_root, different_recorded_hash):
    root = component_root
    rel = "data/idiomas/en/textos.json"
    base = _catalog()
    previous = {"sha256": hashlib.sha256(_bytes(base)).hexdigest()}
    if different_recorded_hash:
        previous["json"] = base
        _write(root, "data/" + CC.ESTADO, _bytes({"archivos": {rel: {
            "sha256": hashlib.sha256(b"different previous official catalog").hexdigest()}}}))
    _write(root, "data/" + CC.BASE, _bytes({"archivos": {rel: previous}}))
    local_raw = _bytes(dict(base, community_cheat="retained"))
    _write(root, rel, local_raw)
    _install(root, rel, dict(base, corrected="incoming"), 2)
    assert hashlib.sha256((root / rel).read_bytes()).digest() == hashlib.sha256(local_raw).digest()
    proposal = root / "work/componentes_conflictos" / hashlib.sha256(b"idioma-en").hexdigest() / "2" / rel
    with open(CC._ruta_fs(proposal), "rb") as f:
        assert json.load(f)["corrected"] == "incoming"


def test_catalog_with_native_nested_textos_shape_and_fifty_thousand_labels(component_root):
    root = component_root
    rel = "data/idiomas/en/textos.json"
    labels = {f"Original label {i}": "Translated label with explanatory menu wording. " * 3 for i in range(50000)}
    base = {"textos": labels}
    raw = _bytes(base)
    assert 6 * 1024 * 1024 < len(raw) < 16 * 1024 * 1024
    _write(root, "data/" + CC.BASE, _bytes({"archivos": {rel: {
        "sha256": hashlib.sha256(raw).hexdigest(), "json": base}}}))
    local = {"textos": dict(labels, community_cheat="The community cheat label")}
    _write(root, rel, _bytes(local))
    incoming = {"textos": dict(labels)}
    incoming["textos"]["Original label 49999"] = "Official correction"
    incoming["textos"]["Official new label"] = "Official addition"
    _install(root, rel, incoming, 2)
    actual = json.loads((root / rel).read_bytes())["textos"]
    assert actual["Original label 49999"] == "Official correction"
    assert actual["Official new label"] == "Official addition"
    assert actual["community_cheat"] == "The community cheat label"
    assert len(actual) == 50002


@pytest.mark.parametrize("rel,size", [("data/idiomas/en/other.json", 2 * 1024 * 1024),
                                     ("data/idiomas/en/textos.json", 17 * 1024 * 1024)])
def test_other_json_and_oversized_catalog_keep_conservative_limits(component_root, rel, size):
    root = component_root
    base = _catalog(size)
    _install(root, rel, base, 1)
    state = json.loads((root / "data" / CC.ESTADO).read_bytes())["archivos"][rel]
    assert "json" not in state
    local_raw = _bytes(dict(base, community_cheat="retained"))
    _write(root, rel, local_raw)
    _install(root, rel, dict(base, corrected="incoming"), 2)
    assert hashlib.sha256((root / rel).read_bytes()).digest() == hashlib.sha256(local_raw).digest()


def test_large_catalog_support_does_not_admit_oversized_manifests():
    raw = _bytes({"padding": "x" * (300 * 1024)})
    with pytest.raises(A.ErrorActualizacion):
        A._leer_manifiesto(C.URL_GITHUB, "GitHub", lambda *_a, **_k: io.BytesIO(raw))
