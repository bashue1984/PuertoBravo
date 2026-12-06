"""Comprueba, antes de compilar, que el entorno es el que espera la compilación. compilar.bat lo llama lo primero.

- Python 3.15: es la versión del proyecto (la dicen igual entorno.bat, el README y CONTRIBUTING). La rueda de numpy para
  procesadores antiguos de terceros/numpy_antiguo está hecha para ella (cp315).
- numpy de la misma versión que esa rueda: herramientas/poner_numpy_antiguo.py exige que las dos numpy del juego
  compilado sean iguales, y si no lo son se da cuenta al final, tras varios minutos de compilación.
- Las versiones de requirements.txt: lo que no coincida se avisa (no para la compilación, salvo Python y numpy).

Sale con 0 si se puede compilar y con 1 si no, diciendo por qué y cómo arreglarlo."""
import glob
import os
import re
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PYTHON = (3, 15)


def version_rueda_numpy():
    ruedas = sorted(glob.glob(os.path.join(RAIZ, "terceros", "numpy_antiguo", "numpy-*-win_amd64.whl")))
    if not ruedas:
        return None
    return re.match(r"numpy-([^-]+)-", os.path.basename(ruedas[-1])).group(1)


def fijadas():
    """{paquete: versión} de requirements.txt."""
    out = {}
    with open(os.path.join(RAIZ, "requirements.txt"), encoding="utf-8") as f:
        for linea in f:
            m = re.match(r"\s*([A-Za-z0-9_.\-]+)==([^\s#]+)", linea)
            if m:
                out[m.group(1)] = m.group(2)
    return out


def problemas():
    """(lo que impide compilar, avisos)"""
    graves, avisos = [], []
    if sys.version_info[:2] != PYTHON:
        graves.append(f"Este entorno usa Python {sys.version_info[0]}.{sys.version_info[1]} y el juego se compila con Python "
                      f"{PYTHON[0]}.{PYTHON[1]}. Borra la carpeta .venv y vuelve a ejecutar entorno.bat.")
    try:
        import numpy
        instalada = numpy.__version__
    except ImportError:
        instalada = None
    rueda = version_rueda_numpy()
    if instalada is None:
        graves.append("Falta numpy. Ejecuta entorno.bat.")
    elif rueda is None:
        graves.append("Falta la numpy para procesadores antiguos en terceros\\numpy_antiguo. Créala con "
                      "herramientas\\compilar_numpy_antiguo.bat.")
    elif instalada != rueda:
        graves.append(f"La numpy instalada es la {instalada} y la de procesadores antiguos la {rueda}: tienen que ser la misma. "
                      f"Instala la {rueda} (entorno.bat lo hace) o rehaz la antigua con herramientas\\compilar_numpy_antiguo.bat.")
    from importlib import metadata
    for paquete, v in fijadas().items():
        try:
            tiene = metadata.version(paquete)
        except metadata.PackageNotFoundError:
            avisos.append(f"Falta {paquete} {v}. Ejecuta entorno.bat.")
            continue
        if tiene != v and paquete != "numpy":
            avisos.append(f"{paquete}: hay la {tiene} y requirements.txt fija la {v}.")
    return graves, avisos


def main():
    graves, avisos = problemas()
    for a in avisos:
        print("Aviso:", a)
    for g in graves:
        print("ERROR:", g)
    if not graves:
        print(f"Entorno correcto: Python {sys.version_info[0]}.{sys.version_info[1]} y numpy {version_rueda_numpy()}.")
    return 1 if graves else 0


if __name__ == "__main__":
    sys.exit(main())
