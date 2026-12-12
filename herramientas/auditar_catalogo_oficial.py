"""Auditoría compacta del catálogo compartido y su ciudad de origen."""
import hashlib
import json
from pathlib import Path
import sys
import urllib.request

sys.path.insert(0, str(Path.cwd()))
from juego import enlinea

def diferencias(a, b, ruta=""):
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b)):
            if k not in a or k not in b:
                print("CLAVE", ruta + "/" + k, "actual" if k not in b else "oficial")
            else:
                diferencias(a[k], b[k], ruta + "/" + k)
    elif isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b):
            print("LONGITUD", ruta, len(a), len(b))
        for i, (x, y) in enumerate(zip(a, b)):
            diferencias(x, y, ruta + "/" + str(i))
    elif a != b:
        print("VALOR", ruta, repr(a)[:200], repr(b)[:200])

actual = enlinea.mundo_servidor()
oficial = json.loads(Path("servidor/mundo.json").read_text(encoding="utf-8"))
diferencias(actual, oficial)
url = "https://raw.githubusercontent.com/hxebolax/PuertoBravo/b1cda596969c685ee1b0a86905c169ebe12ce5fe/data/datos/ciudad.json"
with urllib.request.urlopen(url, timeout=60) as response:
    ciudad = json.load(response)
canonico = json.dumps(ciudad, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
print("CIUDAD_OFICIAL", len(ciudad["lugares"]), hashlib.sha256(canonico).hexdigest())
print("HUELLAS", actual["huella"], oficial["huella"])

normalizado = json.loads(json.dumps(ciudad), parse_float=lambda n: int(float(n)) if float(n).is_integer() else float(n))
normalizado = json.dumps(normalizado, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
print("CIUDAD_NORMALIZADA", hashlib.sha256(normalizado).hexdigest())
