"""Inventario temporal: deriva contratos de la extracción nativa, sin cambiar las bases oficiales."""
import copy
import hashlib
import html
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path.cwd()
sys.path.insert(0, str(ROOT))
from juego import VERSION, VERSION_BASE
from pruebas import test_184_chino as Z, idiomas_comunidad as G

def read(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))

def write(path, value):
    (ROOT / path).write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

def section(text, ident):
    found = re.findall(r'<section id="' + re.escape(ident) + r'">.*?</section>', text, re.S)
    assert len(found) == 1, ident
    return found[0]

origin = read("traduccion/origen.json")
tracked = json.loads(subprocess.check_output(["git", "show", "HEAD:traduccion/origen.json"], text=True, encoding="utf-8"))
print("EXTRACTED_SOURCE_DELTA=" + json.dumps({
    "count": len(origin), "added": sorted(set(origin) - set(tracked)),
    "removed": sorted(set(tracked) - set(origin))}, ensure_ascii=False))
zhpath = "pruebas/datos/chino_comunidad_1851.json"
zh = read(zhpath)
zh_before = copy.deepcopy(zh)
zh["version"] = VERSION
cat = read("data/idiomas/zh/textos.json")["textos"]
zh["comunidad_sin_traducir"] = sorted(k for k in origin if not cat.get(k))
zh["claves_antiguas_conservadas"] = sorted(set(cat) - set(origin))
Z._comprobar_catalogo_comunidad(cat, origin, zh)
manual = zh["manual"]
english = (ROOT / "data/docs/manual_en.html").read_text(encoding="utf-8")
chinese = (ROOT / "data/docs/manual_zh.html").read_text(encoding="utf-8")
for block in manual["bloques_chinos_comunidad_revisados"]:
    block["html_exacto"] = section(chinese, block["id"])
    block["revision"] = ("Revisión comunitaria 1.8.5.3: conserva las funciones de infancia y cuidados de 1.8.5.2; "
                        "actualiza la referencia a tertulia pública y juegos de mayores. Traducción y etiquetas "
                        "cotejadas con el inglés; la base oficial y sus firmas permanecen intactas.")
manual["bloques_chinos_comunidad_revisados"].append({
    "id": "community-city-life",
    "html_exacto": section(chinese, "community-city-life"),
    "revision": ("Traducción comunitaria 1.8.5.3 revisada frente al bloque inglés: edades adultas y guiadas, "
                 "duraciones, ánimo, premios compartidos, horarios, reloj parado y compras nativas. "
                 "No certifica publicación ni instalación; la base oficial permanece intacta.")})
doc = Z._Documento()
doc.feed(Z.GENERADOS.sub("", english))
manual["firma_etiquetas_ingles_comunidad"] = Z._firma_json(doc.etiquetas)
manual["secciones_comunitarias_ingles"] = sorted(doc.ids - set(manual["ids_oficiales"]))
headings = [[n, html.unescape(re.sub(r"<[^>]+>", "", value)).strip()]
            for n, value in re.findall(r"<(h[1-6])\b[^>]*>(.*?)</\1>", english, re.S)]
manual["titulos_comunitarios_ingles"] = [value for value in headings if value not in manual["titulos_oficiales"]]
Z._comprobar_manual_comunidad(english, chinese, zh)
for key in ("version_base", "upstream_commit", "componente_id", "componente_version", "componente_sha256",
            "cantidad_oficial", "firma_catalogo_oficial", "adiciones_revisadas"):
    assert zh[key] == zh_before[key], key
for key in ("cantidad_etiquetas_oficial", "firma_etiquetas_oficial", "ids_oficiales", "titulos_oficiales"):
    assert manual[key] == zh_before["manual"][key], key
base = "7bbeff078ddb4546ae884819b9d5e43275a26bda"
subprocess.run(["git", "fetch", "--no-tags", "--depth=1", "origin", base], check=True)
zh["historial_novedades_1852"] = {}
for lang in ("en", "es", "zh"):
    path = f"data/docs/novedades_{lang}.html"
    before = subprocess.check_output(["git", "show", f"{base}:{path}"], text=True, encoding="utf-8")
    current = (ROOT / path).read_text(encoding="utf-8")
    old_tail = "<h2>" + before.split("<h2>", 1)[1]
    preserved_tail = "<h2>" + current.split("<h2>", 2)[2]
    assert old_tail == preserved_tail, "Historical release text changed: " + lang
    zh["historial_novedades_1852"][lang] = hashlib.sha256(old_tail.encode("utf-8")).hexdigest()
write(zhpath, zh)

generalpath = "pruebas/datos/idiomas_comunidad_1851.json"
general = read(generalpath)
oldgeneral = copy.deepcopy(general)
general["version"] = VERSION
for code, detail in general["idiomas"].items():
    catalog = read(f"data/idiomas/{code}/textos.json")["textos"]
    G.comprobar_valores(catalog, detail)
    detail["sin_traducir"] = sorted(k for k in origin if not catalog.get(k))
    detail["claves_antiguas_conservadas"] = sorted(set(catalog) - set(origin))
    assert read(f"traduccion/{code}/{code}.json")["textos"] == catalog
    for key in set(detail) - {"sin_traducir", "claves_antiguas_conservadas"}:
        assert detail[key] == oldgeneral["idiomas"][code][key], (code, key)
for key in set(general) - {"version", "idiomas", "mando"}:
    assert general[key] == oldgeneral[key], key
assert VERSION == "1.8.5.3" and VERSION_BASE == "1.8.5"
# La muestra oficial permanece igual; se mide de nuevo solo la cobertura
# comunitaria del conversor real, incluidas sus omisiones explícitas.
from pruebas import test_184_mando_idiomas as M
from juego import i18n
sample = M._muestra_actual()
measured = M._recoger_resultados(sample)
es = measured["es"]["cambian"]
controller = general["mando"]
controller["cantidad_muestra_comunidad"] = len(sample)
controller["firma_muestra_comunidad"] = G.firma(sample)
for code in M.IDIOMAS:
    converted = measured[code]["cambian"]
    missing = sorted(k for k, contexts in es.items()
                     if not all(context in converted.get(k, ()) for context in contexts))
    false_positive = sorted(k for k in converted if k not in es)
    controller["cobertura_comunidad"][code] = {
        "total": len(es), "correct": len(es) - len(missing),
        "missing": missing, "false_positive": false_positive}
    untranslated = sum(not i18n.catalogo(code).get(k) for k in missing)
    controller["clasificacion_omisiones"][code] = {
        "sin_traducir": untranslated,
        "traducidas_sin_conversion_completa": len(missing) - untranslated}
for key in ("muestra_oficial", "nota"):
    assert controller[key] == oldgeneral["mando"][key], key
print("CONTROLLER_COVERAGE=" + json.dumps({
    "sample": len(sample), "sample_hash": controller["firma_muestra_comunidad"],
    "languages": {code: {"total": info["total"], "correct": info["correct"],
                        "missing": len(info["missing"]), "false_positive": len(info["false_positive"])}
                  for code, info in controller["cobertura_comunidad"].items()}}))
write(generalpath, general)
print("CONTRACT_COUNTS=" + json.dumps({
    "zh_missing": len(zh["comunidad_sin_traducir"]),
    "other_missing": {code: len(detail["sin_traducir"]) for code, detail in general["idiomas"].items()},
    "english_manual_tags": len(doc.etiquetas),
    "official_chinese_tags": manual["cantidad_etiquetas_oficial"],
    "official_chinese_hash": manual["firma_etiquetas_oficial"]}, ensure_ascii=False))
