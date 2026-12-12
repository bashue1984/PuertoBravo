"""Prepara la base publicada y comprueba los extras rastreados, sin instalar en la máquina del jugador."""
import base64
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
import zipfile

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
sys.path.insert(0, str(RAIZ / "herramientas"))
import auditar_componentes_autor as AUD
from juego import actualizador as A, componentes as C, componentes_comunidad as CC, cifrado

ARCHIVO = "https://github.com/hxebolax/PuertoBravo/releases/download/v1.8.6/PuertoBravo_v1.8.6.zip"
SHA = "6cc8af9a702c442aa9c32e15212c9db3cbff8ad6ce48f9b499bfa037b33e3785"
TAMANO = 944844357
SELECCION = {"sonidos-genny", "sonidos-modelado-fisico", "sonidos-alquimia", "mod-marisma_negra"}
OUT = Path(os.environ["RUNNER_TEMP"]) / "componentes-preparados"


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    anterior = json.loads((RAIZ / "data/componentes_base_comunidad.json").read_bytes())
    auditada = AUD.SALIDA / "base-propuesta.json"
    assert hashlib.sha256(auditada.read_bytes()).hexdigest() == "c1957efce7dfd1c2f6baf3fcf7f34aae21284ab0e1a43c778e30d1e0e4114cb1"
    # No se cambia ningún archivo musical ni su base de fusión.
    filas = {k: v for k, v in anterior["archivos"].items() if k.startswith(("data/musica/", "data/radio/"))}
    cuenta = 0
    with tempfile.TemporaryDirectory(prefix="base-publicada-") as tmp:
        archivo = Path(tmp) / "publicada.zip"
        AUD.descargar(ARCHIVO, archivo, SHA, TAMANO)
        with zipfile.ZipFile(archivo) as z:
            for m in z.infolist():
                if m.is_dir():
                    continue
                partes = m.filename.replace("\\", "/").split("/")
                if "data" not in partes or ".." in partes:
                    continue
                rel = "/".join(partes[partes.index("data"):])
                rel = rel.replace("data/datos/voces_puente/", "data/voces/", 1)
                tipo = next((t for t, prefijos in C.TIPOS.items() if t not in ("musica", "radio")
                             and any(rel.startswith(p) for p in prefijos)), None)
                if tipo is None:
                    continue
                CC.ruta_permitida(rel, tipo)
                datos = z.read(m)
                filas[rel] = CC._fila(datos, rel)
                cuenta += 1
        print("BASE_ARCHIVO_VERIFICADA", cuenta, flush=True)
        # El manifiesto fija los componentes posteriores a la publicación, sin ejecutar código suyo.
        manifiesto_ruta = Path(tmp) / "componentes.json"
        AUD.descargar(AUD.MANIFIESTO, manifiesto_ruta, AUD.HUELLA)
        manifiesto = json.loads(manifiesto_ruta.read_bytes())
        firma = base64.b64decode(manifiesto[A.CAMPO_FIRMA], validate=True)
        assert not manifiesto.get("edicion") and any(
            A.ed25519.verificar(bytes.fromhex(k), A.serializar_canonico(manifiesto), firma) for k in A.CLAVES_PUBLICAS)
        manifest = {"formato": 1, "version_base": AUD.BASE, "manifiesto_sha256": AUD.HUELLA, "componentes": {}}
        # La auditoría ya contiene todas las filas de componentes; una nueva lectura conserva su lista exacta.
        for d in manifiesto["componentes"]:
            c = C.Componente(d, AUD.MANIFIESTO, "github", origen="autor")
            if c.tipo in ("musica", "radio") or A.clave_version(c.requiere) > A.clave_version(AUD.BASE):
                continue
            nuevas, info = AUD.auditar(c, dict(anterior["archivos"]), Path(tmp))
            filas.update(nuevas)
            if c.id in SELECCION:
                manifest["componentes"][c.id] = {"version": c.version, "tipo": c.tipo, "archivos": nuevas}
    assert set(manifest["componentes"]) == SELECCION
    nueva = dict(formato=1, version_base=AUD.BASE, archive_url=ARCHIVO, archive_sha256=SHA,
                 autor_publicado=json.loads(auditada.read_bytes())["autor_publicado"], archivos=filas)
    AUD.guardar(OUT / "componentes_base_comunidad.json", nueva)
    # Los archivos extra ya están en Git: se comprueban frente a cada byte publicado.
    diferencias, coincidencias = [], {}
    for carpeta in sorted((RAIZ / "componentes_extra").iterdir()):
        spec = json.loads((carpeta / "componente.json").read_bytes())
        cid = spec["id"]
        if cid not in SELECCION:
            continue
        fuentes = {}
        for a in spec["archivos"]:
            if "carpeta" in a:
                origen = carpeta / a["carpeta"]
                for f in origen.rglob("*"):
                    if f.is_file():
                        fuentes[a["destino"].rstrip("/") + "/" + f.relative_to(origen).as_posix()] = (f, False)
            else:
                fuentes[a["destino"]] = ((carpeta / a["origen"]).resolve(), bool(a.get("proteger")))
        cuentas = {"igual": 0, "json_equivalente": 0, "diferente": 0, "falta": 0}
        for rel, fila in manifest["componentes"][cid]["archivos"].items():
            f, proteger = fuentes.get(rel, (RAIZ / "__ausente__", False))
            if not f.is_file() and rel.endswith(".pbd"):
                f, proteger = fuentes.get(rel[:-4] + ".json", (f, False))
            if not f.is_file():
                cuentas["falta"] += 1
                diferencias.append(dict(id=cid, ruta=rel, fuente=str(f), problema="falta"))
                continue
            sha = hashlib.sha256(f.read_bytes()).hexdigest()
            modo = "igual" if sha == fila["sha256"] else "diferente"
            propuesta = AUD.SALIDA / "propuestas" / rel
            if modo == "diferente" and (proteger or f.suffix == ".json") and propuesta.is_file():
                if cifrado.leer_json(str(f)) == cifrado.leer_json(str(propuesta)):
                    modo = "json_equivalente"
            cuentas[modo] += 1
            if modo == "diferente":
                diferencias.append(dict(id=cid, ruta=rel, fuente=f.relative_to(RAIZ).as_posix(),
                                       sha=sha, publicado=fila["sha256"]))
            fila["fuente"] = f.relative_to(RAIZ).as_posix()
            fila["fuente_sha256"] = sha
            fila["proteger"] = proteger
        coincidencias[cid] = cuentas
    AUD.guardar(OUT / "extras-publicados.json", manifest)
    AUD.guardar(OUT / "revision.json", dict(componentes=coincidencias, diferencias=diferencias))
    print("EXTRAS_REVISADOS", json.dumps(coincidencias), flush=True)
    print("DIFERENCIAS", json.dumps(diferencias[:100], ensure_ascii=False), flush=True)
    print("BASE_FINAL", len(filas), hashlib.sha256((OUT / "componentes_base_comunidad.json").read_bytes()).hexdigest(), flush=True)


if __name__ == "__main__":
    main()
