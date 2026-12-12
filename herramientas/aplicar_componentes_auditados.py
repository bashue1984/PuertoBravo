"""Materializa solo los resultados revisados de la auditoría remota."""
import hashlib
import json
import os
from pathlib import Path
import sys
import subprocess

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
from juego import cifrado  # noqa: E402

TEMP = Path(os.environ["RUNNER_TEMP"])
AUD = TEMP / "auditoria-componentes-186"
PRE = TEMP / "componentes-preparados"


def guardar(ruta, obj):
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(json.dumps(obj, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def main():
    base = PRE / "componentes_base_comunidad.json"
    assert hashlib.sha256(base.read_bytes()).hexdigest() == "114a0cc31e30f60250be5c01bc07821cebf7c9277dfb7597645c1e09ab33e2fc"
    manifest = json.loads((PRE / "extras-publicados.json").read_bytes())
    informe = json.loads((AUD / "informe.json").read_bytes())
    manifest["versiones_autor"] = {c["id"]: c["version"] for c in informe["componentes"]
                                  if c["tipo"] not in ("musica", "radio")}
    assert len(manifest["versiones_autor"]) == 29
    cambios = []
    for cid, comp in manifest["componentes"].items():
        for rel, fila in comp["archivos"].items():
            fuente = RAIZ / fila["fuente"]
            if hashlib.sha256(fuente.read_bytes()).hexdigest() != fila["sha256"]:
                propuesta = AUD / "propuestas" / rel
                assert hashlib.sha256(propuesta.read_bytes()).hexdigest() == fila["sha256"]
                if rel.endswith((".pbm", ".pbd", ".json")):
                    assert cifrado.leer_json(str(fuente)) == cifrado.leer_json(str(propuesta)), rel
                    if rel.endswith((".pbm", ".pbd")):
                        carpeta = RAIZ / "componentes_extra" / ("mod_marisma_negra" if cid.startswith("mod-") else "sonidos_modelado_fisico")
                        fuente = carpeta / "_paquete" / Path(rel).name
                else:
                    assert cid == "sonidos-genny" and rel.endswith("/CREDITOS.txt"), rel
                fuente.parent.mkdir(parents=True, exist_ok=True)
                fuente.write_bytes(propuesta.read_bytes())
                cambios.append(fuente.relative_to(RAIZ).as_posix())
            comp["archivos"][rel] = {"fuente": fuente.relative_to(RAIZ).as_posix(), "sha256": fila["sha256"]}
    # Git puede convertir LF/CRLF aunque el archivo de trabajo coincida. Se
    # fijan juntas todas las excepciones textuales exactas del manifiesto.
    atributos = RAIZ / ".gitattributes"
    reglas = atributos.read_text(encoding="utf-8")
    excepciones = []
    for comp in manifest["componentes"].values():
        for fila in comp["archivos"].values():
            rel = fila["fuente"]
            if Path(rel).suffix not in (".json", ".txt"):
                continue
            git_bytes = subprocess.run(["git", "cat-file", "blob", "HEAD:" + rel], cwd=RAIZ,
                                       capture_output=True, check=True).stdout
            if hashlib.sha256(git_bytes).hexdigest() == fila["sha256"]:
                continue
            regla = rel + " -text"
            if regla not in reglas.splitlines():
                reglas += regla + "\n"
            excepciones.append(rel)
            cambios.append(rel)
    atributos.write_text(reglas, encoding="utf-8", newline="\n")
    cambios.append(".gitattributes")
    print("EXCEPCIONES_GIT_EXACTAS", json.dumps(excepciones), flush=True)
    destino = RAIZ / "herramientas/componentes_incluidos_comunidad.json"
    guardar(destino, manifest)
    (RAIZ / "data/componentes_base_comunidad.json").write_bytes(base.read_bytes())
    # Solo las 447 correcciones que pasó la fusión nativa de tres vías.
    rel = "data/idiomas/zh/textos.json"
    antes = json.loads((RAIZ / rel).read_bytes())
    despues = json.loads((AUD / "propuestas" / rel).read_bytes())
    a, d = antes["textos"], despues["textos"]
    assert set(a) == set(d)
    delta = {k: d[k] for k in a if a[k] != d[k]}
    assert len(delta) <= 447  # la aplicación se puede repetir sobre su propio resultado
    correcciones = RAIZ / "traduccion/zh/correcciones.json"
    previas = json.loads(correcciones.read_bytes())
    conflictos = {k: previas[k] for k, v in delta.items() if k in previas and previas[k] not in (a[k], v)}
    for k in conflictos:
        d[k] = a[k]
        delta.pop(k)
    print("CATALOGO_CORRECCIONES", json.dumps({"aplicadas": len(delta), "conservadas": len(conflictos), "claves_conservadas": list(conflictos)}, ensure_ascii=False), flush=True)
    previas.update(delta)
    guardar(correcciones, previas)
    guardar(RAIZ / rel, despues)
    cambios += ["data/componentes_base_comunidad.json", "herramientas/componentes_incluidos_comunidad.json",
                "traduccion/zh/correcciones.json", rel]
    guardar(PRE / "archivos_aplicados.json", cambios)
    print("CAMBIOS_APLICADOS", json.dumps(cambios), flush=True)
    print("VERSIONES_INCLUIDAS", {cid: c["version"] for cid, c in manifest["componentes"].items()}, flush=True)
    cantidades = {}
    for cid, comp in manifest["componentes"].items():
        total = 0
        for rel, fila in comp["archivos"].items():
            f = RAIZ / fila["fuente"]
            total += len(cifrado.cifrar(cifrado.leer_json(str(f)))) if rel.startswith("data/sonidos/") and rel.endswith(".json") else f.stat().st_size
        cantidades[cid] = total
    print("ASSETS_BYTES_COMPILADOS", json.dumps({"componentes": cantidades, "total": sum(cantidades.values())}), flush=True)


if __name__ == "__main__":
    main()
