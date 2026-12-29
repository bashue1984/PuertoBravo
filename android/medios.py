"""Compilar con el catálogo de grabaciones locales aprobado para su distribución."""
from pathlib import Path
from zipfile import ZipFile, ZIP_STORED
import argparse
import hashlib
import json
import math
import shutil

AUDIO = {".ogg", ".flac", ".mp3", ".wav"}
RAIZ = Path(__file__).resolve().parent


def registros(carpeta, manifiesto):
    # Solo estos recursos de serie. No incluir perfiles, grabaciones personales ni descargas.
    filas = json.loads(manifiesto.read_bytes())["files"]
    for ruta, (tam, sha) in sorted(filas.items()):
        rel = Path(ruta)
        f = carpeta / rel
        if (not f.is_file() or f.is_symlink() or not f.resolve().is_relative_to(carpeta)
                or ".." in rel.parts or rel.as_posix() != ruta or rel.parts[0] not in
                ("sonidos", "voces", "datos", "musica", "radio") or "player" in rel.parts
                or (rel.parts[0] == "datos" and rel.parts[1] not in ("sonidos_frente", "sonidos_comunidad", "sonidos_meridiano"))
                or rel.suffix.lower() not in AUDIO | {".json", ".md", ".txt"} or tam != f.stat().st_size):
            raise ValueError(ruta)
        yield ruta, f, sha


def preparar(carpeta, manifiesto, medidas, destino):
    # Las rutas y duraciones viven dentro del paquete Python. Los audios van en
    # los recursos sin compresión, se abren con descriptor sin extraerlos al móvil.
    detalles = json.loads(medidas.read_bytes()) if medidas else {}
    tabla = {}
    for ruta, archivo, _ in registros(carpeta, manifiesto):
        if archivo.suffix.lower() not in AUDIO:
            continue
        d = detalles.get(ruta)
        if d is None:
            import soundfile
            info = soundfile.info(archivo)
            segundos, muestras = info.duration, info.frames * info.channels
        else:
            segundos, muestras = d["duration"], d["frames"] * d["channels"]
        if not (segundos > 0 and math.isfinite(segundos) and muestras > 0):
            raise ValueError(ruta)
        tabla[ruta] = [round(segundos, 4), int(muestras)]
    if not any(ruta.startswith("sonidos/por_defecto/") for ruta in tabla):
        raise ValueError("Sin sonidos de serie")
    destino.write_text(json.dumps(tabla, separators=(",", ":")), encoding="utf-8")
    print(len(tabla), "local recordings indexed")


def empaquetar(carpeta, manifiesto, entrada, salida):
    if salida.exists():
        raise FileExistsError(salida)
    with ZipFile(entrada) as apk:
        if any(p.startswith("assets/media/") or p.endswith((".RSA", ".DSA", ".EC", ".SF")) for p in apk.namelist()):
            raise ValueError("Se necesita un APK sin firmar y sin medios añadidos")
    shutil.copyfile(entrada, salida)
    with ZipFile(salida, "a", compression=ZIP_STORED, allowZip64=False) as apk:
        for ruta, archivo, sha in registros(carpeta, manifiesto):
            contenido = archivo.read_bytes()
            if hashlib.sha256(contenido).hexdigest().lower() != sha.lower():
                raise ValueError(ruta)
            apk.writestr("assets/media/" + ruta, contenido)
    print("Unsigned APK ready for zipalign and signing", salida.stat().st_size)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("media", type=Path)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--durations", type=Path)
    parser.add_argument("--apk", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.apk and args.output:
        empaquetar(args.media.resolve(), args.manifest, args.apk, args.output)
    elif args.apk or args.output:
        parser.error("Use --apk with --output")
    else:
        preparar(args.media.resolve(), args.manifest, args.durations, RAIZ / "generated/python/data/medios.json")
