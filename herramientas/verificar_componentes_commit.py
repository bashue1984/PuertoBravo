"""Prueba los bytes del commit y la compatibilidad del modelo fijado en CI."""
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
sys.path.insert(0, str(RAIZ / "herramientas"))
import candidato_ci as B  # noqa: E402


def main():
    manifest = json.loads((RAIZ / "herramientas/componentes_incluidos_comunidad.json").read_bytes())
    fuentes = {fila["fuente"]: fila["sha256"] for c in manifest["componentes"].values() for fila in c["archivos"].values()}
    rutas = sorted(fuentes)
    lote = "".join("HEAD:" + p + "\n" for p in rutas).encode("utf-8")
    proceso = subprocess.run(["git", "cat-file", "--batch"], input=lote, capture_output=True, check=True, cwd=RAIZ)
    salida = io.BytesIO(proceso.stdout)
    diferencias = []
    for ruta in rutas:
        cabecera = salida.readline().decode("ascii").split()
        assert len(cabecera) == 3 and cabecera[1] == "blob", (ruta, cabecera)
        datos = salida.read(int(cabecera[2]))
        assert salida.read(1) == b"\n"
        actual = hashlib.sha256(datos).hexdigest()
        if actual != fuentes[ruta]:
            diferencias.append({"ruta": ruta, "git": actual, "publicado": fuentes[ruta]})
    assert salida.read() == b""
    print("DIFERENCIAS_GIT_COMPLETAS", json.dumps(diferencias), flush=True)
    print("FUENTES_GIT_VERIFICADAS", len(fuentes) - len(diferencias), flush=True)
    base = json.loads((RAIZ / "data/componentes_base_comunidad.json").read_bytes())
    esperado = base["archivos"][B.MODEL_MEMBER]["sha256"]
    with tempfile.TemporaryDirectory(prefix="modelo-auditado-", dir=os.environ["RUNNER_TEMP"]) as temporal:
        carpeta = Path(temporal)
        zip_ruta, modelo = carpeta / "seed.zip", carpeta / "model.q8.gguf"
        B.download_seed(zip_ruta)
        comprobado = B.seed_model(zip_ruta, modelo, B.SEED_SIZE, B.SEED_SHA256)
        assert comprobado["sha256"] == esperado, (comprobado, esperado)
        print("MODELO_PUBLICADO_186_COMPATIBLE", json.dumps(comprobado), flush=True)
        copia = carpeta / "checkout"
        copia.mkdir()
        nombres = b"".join(p.encode("utf-8") + b"\x00" for p in rutas)
        subprocess.run(["git", "checkout-index", "--prefix=" + copia.as_posix() + "/", "--stdin", "-z"],
                       input=nombres, check=True, cwd=RAIZ)
        for rel in rutas:
            with (copia / rel).open("rb") as f:
                assert hashlib.file_digest(f, "sha256").hexdigest() == fuentes[rel], "Checkout no reproducible: " + rel
        print("FUENTES_CHECKOUT_VERIFICADAS", len(rutas), flush=True)
    assert not diferencias, "El commit no conserva todos los bytes publicados"


if __name__ == "__main__":
    main()
