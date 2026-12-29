"""Extraer a una carpeta nueva los medios aprobados del repositorio local de Windows."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tarfile


def extraer(repo, destino, revision):
    if not __debug__:
        raise RuntimeError("No usar python -O")
    if destino.exists() or destino.with_suffix(".json").exists():
        raise FileExistsError(destino)
    git = ["git", "-C", str(repo)]
    commit = subprocess.check_output(git + ["rev-parse", "--verify", revision + "^{commit}"]).decode().strip()
    componentes = json.loads(subprocess.check_output(git + [
        "show", commit + ":herramientas/componentes_incluidos_comunidad.json"]))["componentes"]
    carpetas = ["data/sonidos", "data/voces", "data/datos/sonidos_comunidad", "data/datos/sonidos_frente",
                "data/datos/sonidos_meridiano", "data/musica", "data/radio"]
    extras = {}
    for clave, info in componentes.items():
        if clave.startswith("sonidos-"):
            carpetas.append("componentes_extra/" + clave.replace("-", "_") + "/pack")
            for nombre, archivo in info["archivos"].items():
                assert nombre.startswith("data/sonidos/")
                extras[archivo["fuente"]] = (nombre, archivo["sha256"])
    filas = subprocess.check_output(git + ["ls-tree", "-rlz", commit, "--", *carpetas]).decode().split("\0")
    fuentes = {}
    for fila in filter(None, filas):
        detalles, ruta = fila.split("\t", 1)
        if not ruta.startswith("data/") and ruta not in extras:
            continue
        modo, tipo, oid, tam = detalles.split()
        nombre, digest = extras.get(ruta, (ruta, None))
        nombre = nombre.removeprefix("data/")
        rel = Path(nombre)
        assert modo in ("100644", "100755") and tipo == "blob"
        assert not ({"..", "player", "config", "propias", "partidas"} & set(rel.parts))
        assert not rel.is_absolute() and ":" not in nombre and rel.as_posix() == nombre
        assert rel.suffix.lower() in (".txt", ".ogg", ".wav", ".flac", ".json", ".md", ".mp3")
        fuentes[ruta] = (nombre, int(tam), oid, digest)
    assert set(extras) <= fuentes.keys() and len({v[0].lower() for v in fuentes.values()}) == len(fuentes)
    destino.mkdir(parents=True)
    archivos = {}
    orden = git + ["-c", "core.eol=lf", "-c", "core.autocrlf=false", "archive", "--format=tar", commit, "--", *carpetas]
    with subprocess.Popen(orden, stdout=subprocess.PIPE) as proceso:
        with tarfile.open(mode="r|", fileobj=proceso.stdout, bufsize=65536) as tar:
            for entrada in tar:
                if entrada.name not in fuentes:
                    continue
                n, tam, oid, digest = fuentes[entrada.name]
                assert entrada.isfile() and entrada.size == tam and n not in archivos
                b = tar.extractfile(entrada).read()
                h = hashlib.sha256(b).hexdigest()
                assert len(b) == tam and (not digest or h == digest)
                assert hashlib.sha1(b"blob " + str(tam).encode() + b"\0" + b).hexdigest() == oid
                ruta = destino / n
                ruta.parent.mkdir(exist_ok=True, parents=True)
                assert ruta.resolve() == ruta
                with ruta.open("xb") as f:
                    f.write(b)
                archivos[n] = [tam, h]
        proceso.stdout.read()
        assert proceso.wait() == 0
    assert len(archivos) == len(fuentes)
    with destino.with_suffix(".json").open("x", encoding="utf-8") as salida:
        json.dump({"source": commit, "files": archivos}, salida)
    print(commit, len(archivos), "files verified")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("windows", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--commit", default="511440d7c1b7d4f5c998b4c7dd88ca0ee4d964ce")
    args = parser.parse_args()
    extraer(args.windows.resolve(), args.output.resolve(), args.commit)
