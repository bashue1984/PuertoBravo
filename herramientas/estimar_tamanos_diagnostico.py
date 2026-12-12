"""Estimación de tamaños sin compilar ni crear paquetes de publicación."""
import collections
import fnmatch
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import subprocess
import sys
import zlib
ROOT = Path.cwd()
sys.path.insert(0, str(ROOT))
from juego import cifrado
ACTUAL = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
ANTERIOR = "60b3e22df410947b9c5292bc15debb6b3671310a"
AUDIO = {".mp3", ".ogg", ".wav", ".flac", ".opus", ".m4a", ".aac", ".aiff"}
ALMACENADOS = AUDIO | {".zip", ".png", ".jpg", ".gguf"}
TAMANOS = {"portable": 1852305916, "windows-x64": 1676837700, "source": 888295198}
def git(*args):
    return subprocess.check_output(["git", *args])
def arbol(ref):
    out = {}
    for row in git("ls-tree", "-r", "-l", "-z", ref).split(b"\0"):
        if row:
            datos, nombre = row.split(b"\t", 1)
            modo, tipo, sha, n = datos.split()
            assert tipo == b"blob" and modo in (b"100644", b"100755")
            out[nombre.decode()] = (sha.decode(), int(n))
    return out
class Lector:
    def __init__(self):
        self.p = subprocess.Popen(["git", "cat-file", "--batch"], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    def leer(self, sha):
        self.p.stdin.write((sha + "\n").encode())
        self.p.stdin.flush()
        h = self.p.stdout.readline().split()
        assert h[0].decode() == sha and h[1] == b"blob"
        n = int(h[2])
        datos = self.p.stdout.read(n)
        assert len(datos) == n and self.p.stdout.read(1) == b"\n"
        return datos
    def cerrar(self):
        self.p.stdin.close()
        assert self.p.wait(timeout=30) == 0
lector = Lector()
arboles = {r: arbol(r) for r in (ANTERIOR, ACTUAL)}
def archivo(ref, ruta):
    return lector.leer(arboles[ref][ruta][0])
def es_musica(nombre):
    return nombre.lower().startswith(("data/musica/", "data/radio/"))
def incluir_fuente(nombre):
    return not (es_musica(nombre) and PurePosixPath(nombre).suffix.lower() in AUDIO)
def cabecera(nombre):
    return 30 + 20 + 46 + 2 * len(nombre.encode("utf-8"))
cache = {}
def tamano(datos):
    z = zlib.compressobj(6, zlib.DEFLATED, -15)
    return len(z.compress(datos)) + len(z.flush())
def entrada(fila, nombre):
    sha, cantidad, protegido = fila
    if PurePosixPath(nombre).suffix.lower() in ALMACENADOS:
        assert not protegido
        return cantidad + cabecera(nombre)
    clave = (sha, protegido)
    if clave not in cache:
        datos = lector.leer(sha)
        if protegido:
            datos = cifrado.cifrar(json.loads(datos))
        cache[clave] = tamano(datos)
    return cache[clave] + cabecera(nombre)
def fuentes(ref, prefijo=""):
    return {prefijo + n: (sha, size, False) for n, (sha, size) in arboles[ref].items() if incluir_fuente(n)}
def runtime(ref, portable):
    t = arboles[ref]
    mods = set(re.findall(r'if exist "data\\mods\\([^"]+\.json)"', archivo(ref, "compilar.bat").decode("utf-8")))
    out = {}
    def poner(destino, origen):
        sha, n = t[origen]
        protegido = (destino.startswith(("data/datos/", "data/mods/", "data/sonidos/")) and destino.endswith(".json"))
        if protegido:
            destino = destino[:-5] + (".pbm" if destino.startswith("data/mods/") else ".pbd")
        if portable or not es_musica(destino) or PurePosixPath(destino).name.lower() == "music_reference.txt":
            out[destino] = (sha, n, protegido)
    for n in t:
        if n.startswith(("data/datos/", "data/docs/", "data/idiomas/", "data/phonon/", "data/sonidos/", "data/musica/")):
            poner(n, n)
        elif n.startswith("data/radio/") and "/" not in n[len("data/radio/"):]:
            poner(n, n)
        elif n.startswith("data/voces/") and not n.startswith("data/voces/propias/"):
            poner(n.replace("data/voces/", "data/datos/voces_puente/", 1), n)
        elif n.startswith("data/mods/") and (PurePosixPath(n).name in mods or re.fullmatch(r"(LEEME|README).*\.txt", PurePosixPath(n).name)):
            poner(n, n)
        elif n in ("data/componentes_base_comunidad.json", "LEEME.txt") or ("/" not in n and fnmatch.fnmatch(n, "README_*.txt")):
            poner(n, n)
    manifest = "herramientas/componentes_incluidos_comunidad.json"
    extra = {"archivos": 0, "bytes": 0, "almacenados": 0, "componentes": {}}
    if manifest in t:
        for cid, comp in json.loads(archivo(ref, manifest))["componentes"].items():
            resumen = {"archivos": 0, "bytes": 0, "almacenados": 0}
            for destino, detalle in comp["archivos"].items():
                origen = detalle["fuente"]
                sha, n = t[origen]
                assert hashlib.sha256(lector.leer(sha)).hexdigest() == detalle["sha256"], origen
                destino = destino.replace("data/voces/", "data/datos/voces_puente/", 1)
                poner(destino, origen)
                resumen["archivos"] += 1
                resumen["bytes"] += n
                if PurePosixPath(destino).suffix.lower() in ALMACENADOS:
                    resumen["almacenados"] += n
            extra["componentes"][cid] = resumen
            for k in ("archivos", "bytes", "almacenados"):
                extra[k] += resumen[k]
    if portable:
        out = {"PuertoBravo/" + n: v for n, v in out.items()}
    return out, extra
def diferencia(antes, despues):
    total, almacenados = 0, 0
    filas = []
    grupos = collections.Counter()
    for n in sorted(set(antes) | set(despues)):
        a, b = antes.get(n), despues.get(n)
        if a == b:
            continue
        cambio = (entrada(b, n) if b else 0) - (entrada(a, n) if a else 0)
        total += cambio
        grupo = "almacenado" if PurePosixPath(n).suffix.lower() in ALMACENADOS else "cifrado" if (b or a)[2] else "deflate"
        grupos[grupo] += cambio
        if grupo == "almacenado":
            almacenados += (b[1] if b else 0) - (a[1] if a else 0)
        filas.append({"ruta": n, "cambio_zip": cambio, "grupo": grupo,
                      "antes": a[1] if a else 0, "despues": b[1] if b else 0})
    return {"cambio_zip": total, "cambio_bytes_almacenados": almacenados, "por_metodo": dict(grupos),
            "archivos_cambiados": len(filas),
            "mayores_aumentos": sorted(filas, key=lambda x: x["cambio_zip"], reverse=True)[:30],
            "mayores_reducciones": sorted(filas, key=lambda x: x["cambio_zip"])[:15]}
informe = {"base": ANTERIOR, "actual": ACTUAL, "limite_github_exclusivo": 2**31, "publicados": TAMANOS}
fuente = diferencia(fuentes(ANTERIOR), fuentes(ACTUAL))
informe["fuente"] = fuente
informe["source_estimado_sin_metadatos"] = TAMANOS["source"] + fuente["cambio_zip"]
for tipo, portable in (("portable", True), ("windows-x64", False)):
    a, extra_a = runtime(ANTERIOR, portable)
    b, extra_b = runtime(ACTUAL, portable)
    runtime_delta = diferencia(a, b)
    prefijo = "PuertoBravo/data/source/" if portable else "data/source/"
    source_delta = diferencia(fuentes(ANTERIOR, prefijo), fuentes(ACTUAL, prefijo))
    estimado = TAMANOS[tipo] + runtime_delta["cambio_zip"] + source_delta["cambio_zip"]
    from herramientas import preparar_release as R, candidato_ci as C, restaurar_fuente as S
    names = {n.removeprefix("PuertoBravo/"): row for n, row in b.items()}
    eligible = {n: row for n, row in names.items()
                if not row[2] and n.startswith(("data/sonidos/", "data/phonon/", "lib/"))
                and PurePosixPath(n).suffix.lower() in S.ASSET_SUFFIXES
                and S.MINIMUM_BYTES <= row[1] <= S.MAXIMUM_BYTES}
    hashes = {}
    def raw_identity(row):
        oid, size, protected = row
        assert not protected
        if oid not in hashes:
            hashes[oid] = hashlib.sha256(lector.leer(oid)).hexdigest()
        return {"bytes": size, "sha256": hashes[oid]}
    original = {n: raw_identity(row) for n, row in eligible.items()}
    source_rows = {n: row for n, row in fuentes(ACTUAL).items()
                   if PurePosixPath(n).suffix.lower() in S.ASSET_SUFFIXES
                   and S.MINIMUM_BYTES <= row[1] <= S.MAXIMUM_BYTES}
    source_inventory = {n: raw_identity(row) for n, row in source_rows.items()}
    model = {"bytes": 95164192, "sha256": "f5b769a942dab2a36c174522241e232d1421e6c9b0cb805d11094f5d9c888286"}
    original[C.MODEL_MEMBER] = model
    source_inventory[C.MODEL_MEMBER] = model
    shared = R.shared_source_assets(original, original, source_inventory)
    layout = {"schema": 1, "source_sha": ACTUAL, "assets": shared}
    saving = 0
    for name, row in shared.items():
        embedded_name = prefijo + name
        if name == C.MODEL_MEMBER:
            saving += model["bytes"] + cabecera(embedded_name)
        else:
            saving += entrada(source_rows[name], embedded_name)
    layout_overhead = tamano(json.dumps(layout, ensure_ascii=False, separators=(",", ":")).encode()) + cabecera(prefijo + S.MANIFEST)
    layout_overhead += 4096 + cabecera(prefijo + S.INSTRUCTIONS)
    estimado -= saving
    estimado += layout_overhead
    informe[tipo] = {"runtime_estatico": runtime_delta, "fuente_embebida": source_delta,
                     "extras_anteriores": extra_a, "extras_actuales": extra_b,
                     "shared_assets": len(shared), "shared_raw_bytes": sum(r["bytes"] for r in shared.values()),
                     "saved_embedded_zip_bytes": saving, "layout_overhead_allowance": layout_overhead,
                     "estimado_antes_desconocidos": estimado, "margen_antes_desconocidos": 2**31 - estimado}
informe["dependencias"] = {}
for p in ("requirements.txt", "requirements-dev.txt", "setup_cx.py"):
    a, b = archivo(ANTERIOR, p).decode("utf-8"), archivo(ACTUAL, p).decode("utf-8")
    if a != b:
        import difflib
        informe["dependencias"][p] = list(difflib.unified_diff(a.splitlines(), b.splitlines(), n=1))
informe["desconocidos"] = [
    "Ejecutables, bytecode y bibliotecas nativas resultantes de la compilación.",
    "Datos generados al compilar no presentes en Git: sonidos, guías y mundo del servidor.",
    "Recibos/identidad/catálogos temporales y variación pequeña del cifrado aleatorio.",
    "Se supone el mismo modelo Phonon de 95.164.192 bytes en ambas versiones; verificar el recibo final."
]
lector.cerrar()
ruta = Path(os.environ["RUNNER_TEMP"]) / "estimacion-tamanos.json"
ruta.write_text(json.dumps(informe, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(informe, ensure_ascii=False, indent=2))
