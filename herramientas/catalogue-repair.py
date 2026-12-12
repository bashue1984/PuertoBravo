"""Refresh reviewed catalogue fixtures after the published 1.8.6 integration."""
import hashlib
import html
import json
import re
import subprocess
import sys
from pathlib import Path
ROOT = Path.cwd()
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "herramientas/i18n"))
from herramientas import candidato_ci as C, preparar_carpeta_servidor as S
from herramientas.i18n import extraer, fusionar
from pruebas.idiomas_comunidad import firma
from pruebas import test_184_chino as Z, test_184_mando_idiomas as K
UPSTREAM = "b1cda596969c685ee1b0a86905c169ebe12ce5fe"
VERSION = "1.8.6.1"
BASE = "1.8.6"
def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))
def write(path, obj):
    Path(path).write_text(json.dumps(obj, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
def original(path):
    return json.loads(subprocess.check_output(["git", "show", UPSTREAM + ":" + path], encoding="utf-8"))
def text_hash(value):
    return hashlib.sha256(value.encode("utf-8")).hexdigest()
def document(text):
    d = Z._Documento()
    d.feed(Z.GENERADOS.sub("", text))
    return d
edits = read("herramientas/catalogue-repair-translations.json")
old = read("pruebas/datos/idiomas_comunidad_1851.json")
zh = read("pruebas/datos/chino_comunidad_1851.json")
before = {cod: read(f"data/idiomas/{cod}/textos.json")["textos"] for cod in edits}
mod_path = Path("data/mods/new_calder.json")
mod = read(mod_path)
description = next(k for k in edits["en"] if k.startswith("Una herencia de Estados Unidos:"))
assert mod["info"]["descripcion"] == description
for cod, pairs in edits.items():
    for key, value in pairs.items():
        assert not fusionar.problema(key, value), (cod, key, fusionar.problema(key, value))
    p = f"traduccion/{cod}/mods/new_calder.json"
    m = read(p)
    m["textos"].update(pairs)
    write(p, m)
    p = f"traduccion/{cod}/correcciones.json"
    corrections = read(p)
    corrections.update(pairs)
    write(p, corrections)
    p = f"traduccion/{cod}/{cod}.json"
    work = read(p)
    work["textos"] = dict(before[cod])
    work["textos"].update(pairs)
    write(p, work)
extraer.main([])
fragmentos = {}
lotes = []
for cod in edits:
    pares = C.translation_pairs(ROOT) if cod == "en" else {}
    if cod != "en":
        for path in sorted(Path(f"data/idiomas/{cod}/mods").glob("*.json")):
            for key, value in read(path)["textos"].items():
                if key in before[cod]:
                    continue
                assert not fusionar.problema(key, value), (cod, path, key)
                if key in pares:
                    assert pares[key] == value, (cod, "fragmentos contradictorios", key)
                pares[key] = value
    fragmentos[cod] = pares
    lot = Path(f"traduccion/{cod}/hechos/lote_ci_fragmentos.json")
    assert not lot.exists()
    lot.parent.mkdir(parents=True, exist_ok=True)
    write(lot, pares)
    lotes.append(lot)
for cod in edits:
    args = ["--idioma", cod, "--instalar"] + (["--estricto"] if cod == "en" else [])
    assert fusionar.main(args) == 0
    if cod != "en":
        # Los lotes antiguos no pueden reemplazar valores publicados ya revisados.
        cat = read(f"data/idiomas/{cod}/textos.json")["textos"]
        conservadas = {k: v for k, v in before[cod].items()
                      if k not in edits[cod] and cat.get(k) != v}
        if conservadas:
            assert all(k in cat for k in conservadas), (cod, "claves eliminadas por el fusor", list(conservadas))
            correcciones = read(f"traduccion/{cod}/correcciones.json")
            correcciones.update(conservadas)
            write(f"traduccion/{cod}/correcciones.json", correcciones)
            assert fusionar.main(args) == 0
        print("NATIVE_MERGE_PRESERVED", cod, len(conservadas))
for lot in lotes:
    lot.unlink()
origin = read("traduccion/origen.json")
# Other languages retain their reviewed partial coverage. Do not overwrite
# component corrections or claim complete translation of community features.
for cod in ("pt", "ru", "vi", "pl", "zh"):
    cat = read(f"data/idiomas/{cod}/textos.json")["textos"]
    assert all(cat[k] == v for k, v in before[cod].items() if k not in edits[cod])
    assert read(f"traduccion/{cod}/{cod}.json")["textos"] == cat
    assert all(not fusionar.problema(k, v) for k, v in cat.items())
old.update(version=VERSION, version_base=BASE, upstream_commit=UPSTREAM)
for cod, detail in old["idiomas"].items():
    cat = read(f"data/idiomas/{cod}/textos.json")["textos"]
    official = original(f"data/idiomas/{cod}/textos.json")["textos"]
    preserved = set(detail["claves_comunidad_conservadas"]) | set(edits[cod]) | (set(cat) - set(official))
    unexpected = {k: [official[k], v] for k, v in cat.items() if k in official and k not in preserved and official[k] != v}
    assert not unexpected, (cod, "unreviewed official translation changes", list(unexpected)[:10])
    kept = {k: cat[k] for k in sorted(preserved) if k in cat}
    base = {k: v for k, v in cat.items() if k not in kept}
    detail.update(cantidad_oficial=len(base), firma_oficial=firma(base),
                  claves_comunidad_conservadas=list(kept), firma_comunidad_conservada=firma(kept),
                  sin_traducir=sorted(k for k in origin if not cat.get(k)),
                  claves_antiguas_conservadas=sorted(set(cat) - set(origin)))
    print("CATALOG_CONTRACT", cod, len(base), len(kept), len(detail["sin_traducir"]))
# Keep the published native sample and its original coverage thresholds.
official_en = original("data/idiomas/en/textos.json")["textos"]
import zlib
sample = [k for k in official_en if K._PISTA.search(k) and zlib.crc32(k.encode("utf-8")) % 2 == 0]
old["mando"]["muestra_oficial"] = sample
current = K._muestra_actual()
results = K._recoger_resultados(current)
spanish = results["es"]["cambian"]
coverage = {}
for cod in K.IDIOMAS:
    xx = results[cod]["cambian"]
    missing = sorted(k for k, contexts in spanish.items() if not all(c in xx.get(k, ()) for c in contexts))
    false_positive = sorted(k for k in xx if k not in spanish)
    coverage[cod] = {"total": len(spanish), "missing": missing, "false_positive": false_positive,
                     "correct": len(spanish) - len(missing)}
old["mando"].update(cantidad_muestra_comunidad=len(current), firma_muestra_comunidad=firma(current),
                     cobertura_comunidad=coverage)
write("pruebas/datos/idiomas_comunidad_1851.json", old)
if zh["componente_version"] != 6:
    zh["componente_previo"] = {"version": zh["componente_version"], "sha256": zh.pop("componente_sha256", None)}
zh["componente_version"] = 6
zh.update(version=VERSION, version_base=BASE, upstream_commit=UPSTREAM,
          componente_revision="Published 1.8.6 signed component audit: d733630aff6427f324f6b9a3a9a1d589a9839ce62f27cfe4ea9de32a917e43f0")
cat = read("data/idiomas/zh/textos.json")["textos"]
reviewed = dict(zh["adiciones_revisadas"])
assert all(before["zh"].get(k) == v for k, v in reviewed.items())
reviewed.update(edits["zh"])
reviewed.update({k: v for k, v in fragmentos["zh"].items() if k in origin})
base = {k: v for k, v in cat.items() if k not in reviewed}
zh.update(cantidad_oficial=len(base), firma_catalogo_oficial=firma(base), adiciones_revisadas=reviewed,
          comunidad_sin_traducir=sorted(k for k in origin if not cat.get(k)),
          claves_antiguas_conservadas=sorted(set(cat) - set(origin)))
assert all(k in zh["comunidad_sin_traducir"] for k in zh["ejemplos_sin_traducir"])
en_text = Path("data/docs/manual_en.html").read_text(encoding="utf-8")
zh_text = Path("data/docs/manual_zh.html").read_text(encoding="utf-8")
manual = zh["manual"]
for b in manual["bloques_chinos_comunidad_revisados"]:
    assert zh_text.count(b["html_exacto"]) == 1, ("historical block changed", b["id"])
new_section = re.findall(r'<section id="community-1-8-6-1">.*?</section>', zh_text, re.S)
assert len(new_section) == 1
if not any(b["id"] == "community-1-8-6-1" for b in manual["bloques_chinos_comunidad_revisados"]):
    manual["bloques_chinos_comunidad_revisados"].append({
        "id": "community-1-8-6-1", "html_exacto": new_section[0],
        "revision": "Reviewed against the complete English 1.8.6.1 guide: spirit and heir identity, supervised shopping, hereditary conditions and therapy, mobility, services, music and source boundaries."})
paragraph = re.findall(r'<p id="community-base-world-counts">.*?</p>', zh_text, re.S)
assert len(paragraph) == 1
if paragraph[0] not in manual["parrafos_chinos_comunidad_exactos"]:
    manual["parrafos_chinos_comunidad_exactos"].append(paragraph[0])
base_zh = zh_text
for item in [manual["aviso_chino_exacto"], *manual["parrafos_chinos_comunidad_exactos"],
             *(b["html_exacto"] for b in manual["bloques_chinos_comunidad_revisados"])]:
    assert base_zh.count(item) == 1
    base_zh = base_zh.replace(item, "", 1)
doc = document(base_zh)
print("MANUAL_OFFICIAL_TAGS", manual["cantidad_etiquetas_oficial"], "->", len(doc.etiquetas))
manual["cantidad_etiquetas_oficial"] = len(doc.etiquetas)
manual["firma_etiquetas_oficial"] = firma(doc.etiquetas)
english = document(en_text)
manual["firma_etiquetas_ingles_comunidad"] = firma(english.etiquetas)
manual["secciones_comunitarias_ingles"] = sorted(english.ids - set(manual["ids_oficiales"]))
titles = [[n, html.unescape(re.sub(r"<[^>]+>", "", t)).strip()]
          for n, t in re.findall(r"<(h[1-6])\b[^>]*>(.*?)</\1>", en_text, re.S)]
manual["titulos_comunitarios_ingles"] = [t for t in titles if t not in manual["titulos_oficiales"]]
actual = {"version": VERSION, "cantidad_puntos": None, "bloques_revisados": {}}
for cod in ("en", "es", "zh"):
    text = Path(f"data/docs/novedades_{cod}.html").read_text(encoding="utf-8")
    section = re.findall(r'<section id="community-1-8-6-1">.*?</section>', text, re.S)
    assert len(section) == 1
    count = section[0].count("<li>")
    assert actual["cantidad_puntos"] in (None, count)
    actual["cantidad_puntos"] = count
    actual["bloques_revisados"][cod] = text_hash(section[0])
history = {}
for cod in ("en", "es", "zh"):
    previous = subprocess.check_output(["git", "show", "60b3e22df410947b9c5292bc15debb6b3671310a:data/docs/novedades_" + cod + ".html"], encoding="utf-8")
    entries = []
    for version in ("1.8.5.8", "1.8.5.7", "1.8.5.6", "1.8.5.5", "1.8.5.4", "1.8.5.3"):
        ident = "community-" + version.replace(".", "-")
        pattern = r'<section id="' + ident + r'">.*?</section>'
        blocks = re.findall(pattern, previous, re.S)
        assert len(blocks) == 1
        entries.append({"id": version, "patron": pattern, "sha256": text_hash(blocks[0].strip())})
    for version in ("1.8.5.2", "1.8.5.1", "1.8.5"):
        pattern = r"<h2>[^<]*" + re.escape(version) + r"</h2>.*?(?=<h2>|</body>)"
        blocks = re.findall(pattern, previous, re.S)
        assert len(blocks) == 1, (cod, version)
        entries.append({"id": version, "patron": pattern, "sha256": text_hash(blocks[0].strip())})
    history[cod] = entries
zh["historial_conservado_1858"] = history
zh["novedades_comunidad_actual"] = actual
write("pruebas/datos/chino_comunidad_1851.json", zh)
# Solo cambian los bloques que genera el sistema nativo, nunca la prosa revisada.
guias = {p: Path(p).read_text(encoding="utf-8") for p in S.guias().values()}
cambios = S.actualizar_guias()
for path, anterior in guias.items():
    assert Z.GENERADOS.sub("", anterior) == Z.GENERADOS.sub("", Path(path).read_text(encoding="utf-8"))
print("SERVER_GUIDES_UPDATED", [str(Path(p).relative_to(ROOT)) for p, changed in cambios.items() if changed])
print("REVIEWED_NEW_CALDER_TRANSLATIONS", {k: len(v) for k, v in edits.items()})
