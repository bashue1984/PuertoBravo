"""Temporary, isolated native generation and measured contract refresh."""
import copy
import hashlib
import html
import json
import os
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)
BRANCH = "work/neighbourhood-catalog-1856"
BASE = "31aaf34da456f1f315b4853d18590b0cf9c53fa5"


def run(*args):
    subprocess.run(args, cwd=ROOT, check=True)


def read(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def write(path, value):
    (ROOT / path).write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n",
                             encoding="utf-8", newline="\n")


def publish(paths, message, *, raw=False):
    assert os.environ["GITHUB_REF"] == "refs/heads/" + BRANCH
    assert os.environ["GITHUB_REPOSITORY"] == "bashue1984/PuertoBravo"
    run("git", "config", "user.name", "github-actions[bot]")
    run("git", "config", "user.email", "41898282+github-actions[bot]@users.noreply.github.com")
    if raw:
        for path in paths:
            blob = subprocess.check_output(["git", "hash-object", "-w", "--stdin"],
                                           cwd=ROOT, input=(ROOT / path).read_bytes()).decode().strip()
            run("git", "update-index", "--add", "--cacheinfo", "100644", blob, path)
    else:
        run("git", "add", "--", *paths)
    staged = subprocess.check_output(["git", "diff", "--cached", "--name-only"],
                                     cwd=ROOT, text=True).splitlines()
    assert set(staged) <= set(paths), staged
    if staged:
        run("git", "commit", "-m", message)
        run("git", "push", "origin", "HEAD:refs/heads/" + BRANCH)
    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    receipts = {p: subprocess.check_output(["git", "rev-parse", "HEAD:" + p],
                                          text=True).strip() for p in paths}
    print("GENERATED_RECEIPT " + json.dumps({"commit": commit, "blobs": receipts}), flush=True)


def headers():
    from herramientas import poner_version as V
    assert V.version() == "1.8.5.6"
    paths = [Path(p) for p in V.archivos()]
    run("git", "config", "core.autocrlf", "false")
    for p in paths:
        rel = p.relative_to(ROOT).as_posix()
        p.write_bytes(subprocess.check_output(["git", "show", "HEAD:" + rel], cwd=ROOT))
    before = {p: p.read_bytes() for p in paths}
    run(sys.executable, "herramientas/poner_version.py")
    assert len(paths) == 7
    for p in paths:
        assert before[p].split(b"\n", 3)[3] == p.read_bytes().split(b"\n", 3)[3], p
    assert not V.diferencias()
    publish([p.relative_to(ROOT).as_posix() for p in paths],
            "Generate the seven native 1.8.5.6 README headers", raw=True)
    for p in paths:
        rel = p.relative_to(ROOT).as_posix()
        committed = subprocess.check_output(["git", "show", "HEAD:" + rel], cwd=ROOT)
        assert committed == p.read_bytes(), rel
        assert before[p].split(b"\n", 3)[3] == committed.split(b"\n", 3)[3], rel
    print("Native header generation preserved all seven committed bodies byte for byte.", flush=True)


def catalogues():
    from herramientas import candidato_ci as C
    lot = ROOT / "traduccion/en/hechos/lote_ci_fragmentos.json"
    assert not lot.exists()
    C.write_json(lot, C.translation_pairs(ROOT))
    for args in (("herramientas/i18n/extraer.py",),
                 ("herramientas/i18n/fusionar.py", "--instalar", "--estricto")):
        result = subprocess.run([sys.executable, *args], cwd=ROOT)
        if result.returncode:
            origin = read("traduccion/origen.json")
            catalogue = read("traduccion/en/en.json")["textos"]
            review = read("traduccion/en/revisar.json")
            print(json.dumps({"missing": {k: v for k, v in origin.items()
                                          if k not in catalogue and k not in review},
                              "review": review}, ensure_ascii=False, indent=2), flush=True)
            raise SystemExit(result.returncode)
    origin = read("traduccion/origen.json")
    english = read("data/idiomas/en/textos.json")["textos"]
    assert english == read("traduccion/en/en.json")["textos"]
    assert all(english.get(k) for k in origin)
    assert not read("traduccion/en/revisar.json")

    from pruebas import test_184_chino as Z
    zpath = "pruebas/datos/chino_comunidad_1851.json"
    z = read(zpath)
    old_z = copy.deepcopy(z)
    z["version"] = "1.8.5.6"
    cat = read("data/idiomas/zh/textos.json")["textos"]
    z["comunidad_sin_traducir"] = sorted(k for k in origin if not cat.get(k))
    z["claves_antiguas_conservadas"] = sorted(set(cat) - set(origin))
    en = (ROOT / "data/docs/manual_en.html").read_text(encoding="utf-8")
    zh = (ROOT / "data/docs/manual_zh.html").read_text(encoding="utf-8")
    m = z["manual"]
    ident = "community-neighbourhood-services"
    blocks = re.findall(r'<section id="' + ident + r'">.*?</section>', zh, re.S)
    assert len(blocks) == 1
    assert all(b["id"] != ident for b in m["bloques_chinos_comunidad_revisados"])
    m["bloques_chinos_comunidad_revisados"].append({
        "id": ident, "html_exacto": blocks[0],
        "revision": "Traducción comunitaria 1.8.5.6 cotejada con el inglés: reparto adulto de leche a cuatro hogares con carga real, caducidad, cuentas finitas y salario reservado; cancelación sin salario, trapería de objetos portátiles y componentes reales, procedencia y consecuencias de lo robado, herencia adulta y reinicio de partida, uso local y música protegida. Los repartidores NPC, vehículos lecheros y baterías quedan pendientes. Paridad de etiquetas comprobada; no certifica publicación ni instalación y conserva intacta la base oficial."})
    doc = Z._Documento()
    doc.feed(Z.GENERADOS.sub("", en))
    m["firma_etiquetas_ingles_comunidad"] = Z._firma_json(doc.etiquetas)
    m["secciones_comunitarias_ingles"] = sorted(doc.ids - set(m["ids_oficiales"]))
    headings = [[n, html.unescape(re.sub(r"<[^>]+>", "", t)).strip()]
                for n, t in re.findall(r"<(h[1-6])\b[^>]*>(.*?)</\1>", en, re.S)]
    m["titulos_comunitarios_ingles"] = [t for t in headings if t not in m["titulos_oficiales"]]
    Z._comprobar_catalogo_comunidad(cat, origin, z)
    Z._comprobar_manual_comunidad(en, zh, z)
    for key in ("cantidad_oficial", "firma_catalogo_oficial", "adiciones_revisadas",
                "historial_novedades_1852"):
        assert z[key] == old_z[key]
    for key in ("cantidad_etiquetas_oficial", "firma_etiquetas_oficial", "ids_oficiales",
                "titulos_oficiales", "parrafos_chinos_comunidad_exactos", "aviso_chino_exacto"):
        assert m[key] == old_z["manual"][key]
    assert m["bloques_chinos_comunidad_revisados"][:-1] == old_z["manual"]["bloques_chinos_comunidad_revisados"]
    write(zpath, z)

    from pruebas import idiomas_comunidad as I
    from pruebas import test_184_mando_idiomas as M
    gpath = "pruebas/datos/idiomas_comunidad_1851.json"
    g = read(gpath)
    old_g = copy.deepcopy(g)
    g["version"] = "1.8.5.6"
    for cod, detail in g["idiomas"].items():
        cat = read(f"data/idiomas/{cod}/textos.json")["textos"]
        I.comprobar_valores(cat, detail)
        detail["sin_traducir"] = sorted(k for k in origin if not cat.get(k))
        detail["claves_antiguas_conservadas"] = sorted(set(cat) - set(origin))
    sample = M._muestra_actual()
    results = M._recoger_resultados(sample)
    es = results["es"]["cambian"]
    g["mando"]["cantidad_muestra_comunidad"] = len(sample)
    g["mando"]["firma_muestra_comunidad"] = I.firma(sample)
    delta = {}
    for cod in M.IDIOMAS:
        xx = results[cod]["cambian"]
        missing = sorted(k for k, contexts in es.items() if not all(c in xx.get(k, ()) for c in contexts))
        false = sorted(k for k in xx if k not in es)
        before = g["mando"]["cobertura_comunidad"][cod]
        delta[cod] = {"new_missing": sorted(set(missing) - set(before["missing"])),
                      "resolved_missing": sorted(set(before["missing"]) - set(missing)),
                      "new_false_positive": sorted(set(false) - set(before["false_positive"]))}
        g["mando"]["cobertura_comunidad"][cod] = {
            "total": len(es), "correct": len(es) - len(missing),
            "missing": missing, "false_positive": false}
        catalogue = read(f"data/idiomas/{cod}/textos.json")["textos"]
        untranslated = sum(not catalogue.get(k) for k in missing)
        g["mando"]["clasificacion_omisiones"][cod] = {
            "sin_traducir": untranslated,
            "traducidas_sin_conversion_completa": len(missing) - untranslated}
    print("CONTROLLER_MEASURED_DELTA " + json.dumps(delta, ensure_ascii=False), flush=True)
    assert g["mando"] == old_g["mando"], "No new delivery or trade bindings: controller inventory must remain unchanged"
    assert g["ingles_historico"] == old_g["ingles_historico"]
    print("CONTROLLER_MEASURED_DELTA " + json.dumps(delta, ensure_ascii=False), flush=True)
    write(gpath, g)
    print("COVERAGE_COUNTS " + json.dumps({
        "source": len(origin), "english": len(english),
        "zh_missing": len(z["comunidad_sin_traducir"]),
        "zh_retained": len(z["claves_antiguas_conservadas"]),
        "languages": {k: {"missing": len(v["sin_traducir"]), "retained": len(v["claves_antiguas_conservadas"])}
                      for k, v in g["idiomas"].items()},
        "controller_sample": len(sample)}, ensure_ascii=False), flush=True)
    publish(["traduccion/origen.json", "traduccion/en/en.json", "data/idiomas/en/textos.json",
             zpath, gpath], "Generate native 1.8.5.6 catalogs and measured coverage inventories")


if __name__ == "__main__":
    {"headers": headers, "catalogues": catalogues}[sys.argv[1]]()
