"""Instala el inglés mediante la fusión nativa sin cambiar traducciones revisadas."""
import json
from pathlib import Path
import subprocess
import sys

raiz = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(raiz / "herramientas/i18n"))
import extraer
import fusionar

def leer(ruta):
    return json.loads((raiz / ruta).read_text(encoding="utf-8"))

def escribir(ruta, dato):
    (raiz / ruta).write_text(json.dumps(dato, ensure_ascii=False, indent=0, sort_keys=True), encoding="utf-8")

antes = leer("data/idiomas/en/textos.json")["textos"]
nuevos = {}
for ruta in sorted((raiz / "data/idiomas/en/mods").glob("*.json")):
    for k, v in json.loads(ruta.read_text(encoding="utf-8")).get("textos", {}).items():
        if k not in antes:
            nuevos[k] = v
fragmento = "data/idiomas/en/mods/empresa_temporal_bienes.json"
f = leer(fragmento)
f["textos"] = {k: antes.get(k, v) for k, v in f["textos"].items()}
escribir(fragmento, f)
origen = {}
for k, v in list(extraer.del_codigo(str(raiz)).items()) + list(extraer.de_los_datos().items()):
    origen.setdefault(k, [])
    origen[k] += [x for x in v if x not in origen[k]]
escribir("traduccion/origen.json", origen)
correcciones = leer("traduccion/en/correcciones.json")
correcciones.update(nuevos)
escribir("traduccion/en/correcciones.json", correcciones)
assert fusionar.main(["--idioma", "en", "--instalar", "--estricto"]) == 0
despues = leer("data/idiomas/en/textos.json")["textos"]
assert all(despues.get(k) == v for k, v in antes.items())
diferencias = [{"es": k, "esperado": v, "actual": despues.get(k), "en_origen": k in origen}
               for k, v in nuevos.items() if despues.get(k) != v]
print("DIFERENCIAS DE FRAGMENTOS:", json.dumps(diferencias[:100], ensure_ascii=False), "total", len(diferencias), flush=True)
assert all((k not in origen and k not in despues) or despues.get(k) == fusionar.bordes(k, v)
           for k, v in nuevos.items())
print("FUSION NATIVA: conservados", len(antes), "nuevos", len(nuevos), flush=True)
rutas = ["traduccion/origen.json", "traduccion/en/correcciones.json", "traduccion/en/en.json",
         "data/idiomas/en/textos.json", fragmento]
subprocess.run(["git", "config", "user.name", "github-actions[bot]"], cwd=raiz, check=True)
subprocess.run(["git", "config", "user.email", "41898282+github-actions[bot]@users.noreply.github.com"], cwd=raiz, check=True)
subprocess.run(["git", "add", "--", *rutas], cwd=raiz, check=True)
if subprocess.run(["git", "diff", "--cached", "--quiet"], cwd=raiz).returncode == 1:
    subprocess.run(["git", "commit", "-m", "Fusionar gestión temporal en inglés [skip ci]"], cwd=raiz, check=True)
    subprocess.run(["git", "push", "origin", "HEAD:work/patrimonio-vehiculos-1861-20261213"], cwd=raiz, check=True)
