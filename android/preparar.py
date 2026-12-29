"""Prepara en un directorio vacío los datos de serie, sin perfiles ni descargas."""
from pathlib import Path
import re
import sys
import shutil
from preparar_mundo import preparar

BASE = Path(__file__).resolve().parents[1]
SALIDA = BASE / "android/generated"
PY = SALIDA / "python"
ASSETS = SALIDA / "assets"


def copiar(carpeta, patron):
    archivos = sorted((BASE / carpeta).glob(patron))
    if not archivos:
        raise FileNotFoundError(carpeta)
    for f in archivos:
        if f.is_symlink() or not f.resolve().is_relative_to(BASE):
            raise ValueError(f)
        dest = PY / f.relative_to(BASE)
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(f, dest)


# El paquete de serie sólo incluye las ampliaciones revisadas, nunca archivos personales.
AMPLIACIONES = (
    "bahia_del_ocaso.json",
    "costa_dorada.json",
    "el_diablo.json",
    "isla_de_los_vientos.json",
    "motor_y_asfalto.json",
    "nadie_salio_del_muelle.json",
    "new_calder.json",
    "new_calder_interiores.json",
    "noches_de_neon.json",
    "oficios_y_recados.json",
    "penas_altas.json",
    "puerto_de_las_campanas.json",
    "rocaviva.json",
    "san_damian.json",
    "tierra_mansa.json",
    "valdeolmos.json",
)


def ampliaciones():
    destino = PY / "data/mods"
    destino.mkdir(parents=True)
    for nombre in AMPLIACIONES:
        archivo = BASE / "data/mods" / nombre
        if archivo.is_symlink() or not archivo.resolve().is_relative_to(BASE):
            raise ValueError(archivo)
        shutil.copyfile(archivo, destino / nombre)


def efectos():
    import soundfile as sf
    import numpy as np
    destino = ASSETS / "sonidos"
    destino.mkdir(parents=True)
    archivos = sorted((BASE / "data/sonidos/por_defecto").glob("*.flac"))
    if len(archivos) < 800:
        raise ValueError("Missing default sounds")
    for archivo in archivos:
        if not re.fullmatch(r"[A-Za-z0-9_-]+", archivo.stem) or archivo.is_symlink():
            raise ValueError(archivo)
        onda, hz = sf.read(archivo, frames=480000, dtype="float32", always_2d=True)
        mono = onda.mean(axis=1)
        if not len(mono) or not np.isfinite(mono).all():
            raise ValueError(archivo)
        if len(mono) == 480000:
            mono[-2048:] *= np.linspace(1, 0, 2048)
        sf.write(destino / (archivo.stem + ".ogg"), np.clip(mono, -1, 1), hz, subtype="VORBIS")
    print(len(archivos), "original sounds")
    efectos_frente()


def efectos_frente():
    destino = ASSETS / "sonidos"
    frente = BASE / "data/datos/sonidos_frente"
    muestras = sorted(frente.glob("fs_*.ogg"))
    for f in muestras:
        if not re.fullmatch(r"fs_[A-Za-z0-9_-]+", f.stem) or f.is_symlink() or (destino / f.name).exists():
            raise ValueError(f)
        shutil.copyfile(f, destino / f.name)
    shutil.copyfile(frente / "CREDITOS.md", ASSETS / "CREDITOS-frente.md")
    print(len(muestras), "Frente Sonoro effects")


if __name__ == "__main__":
    SALIDA.mkdir()
    copiar("juego", "*.py")
    copiar("enlace_frente", "__init__.py")
    copiar("enlace_frente", "pasaporte.py")
    copiar("data/datos", "**/*.json")
    ampliaciones()
    for codigo in ("en", "pt", "de", "pl", "ru", "vi", "zh"):
        copiar("data/idiomas/" + codigo, "**/*.json")
    shutil.copyfile(BASE / "android/app/src/main/res/raw/idiomas.json", PY / "data/idiomas_movil.json")
    (PY / "data/__init__.py").write_text("", encoding="utf-8")
    preparar(PY)
    ASSETS.mkdir()
    shutil.copyfile(BASE / "LICENSE", ASSETS / "LICENSE.txt")
    if "--media-local" in sys.argv:
        licencias = SALIDA / "licencias"
        licencias.mkdir()
        shutil.copyfile(ASSETS / "LICENSE.txt", licencias / "LICENSE.txt")
        shutil.copyfile(BASE / "data/datos/sonidos_frente/CREDITOS.md", licencias / "CREDITOS-frente.md")
    else:
        efectos()
