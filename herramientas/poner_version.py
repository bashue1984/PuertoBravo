"""Pone la versión del juego en los LEEME de texto que viajan con la compilación (LEEME.txt y README_*.txt).

La versión se escribe en un solo sitio: VERSION, en juego/__init__.py. Los LEEME la repiten en su segunda línea
(«Versión 1.8.5.», «Version 1.8.5.», «版本 1.8.5。»...); compilar.bat llama a esta herramienta antes de copiarlos, para
que nunca vayan con otra. herramientas/probar_actualizacion.py lee la versión de una compilación en su LEEME.txt.

    python herramientas/poner_version.py              pone la versión en los archivos que no la tengan
    python herramientas/poner_version.py --comprobar  solo mira: sale con 1 si alguno tiene otra (lo usan las pruebas)
"""
import glob
import os
import re
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATRON = re.compile(r"\b\d+\.\d+\.\d+(?:\.\d+)?\b")
LINEAS_CABECERA = 3                      # la versión va en las primeras líneas; más abajo puede haber otras, de historia


def version():
    with open(os.path.join(RAIZ, "juego", "__init__.py"), encoding="utf-8") as f:
        return re.search(r'^VERSION = "([^"]+)"', f.read(), re.M).group(1)


def archivos():
    return [os.path.join(RAIZ, "LEEME.txt")] + sorted(glob.glob(os.path.join(RAIZ, "README_*.txt")))


def _cambiar(texto, v):
    """El texto con la primera versión de la cabecera cambiada por v, y la que tenía (o None si no tiene)."""
    lineas = texto.split("\n")
    for i, linea in enumerate(lineas[:LINEAS_CABECERA]):
        m = PATRON.search(linea)
        if m:
            lineas[i] = linea[:m.start()] + v + linea[m.end():]
            return "\n".join(lineas), m.group(0)
    return texto, None


def diferencias(v=None):
    """[(archivo, versión que tiene)] de los que no tienen la versión del juego."""
    v = v or version()
    fuera = []
    for ruta in archivos():
        with open(ruta, encoding="utf-8", newline="") as f:
            _, tiene = _cambiar(f.read(), v)
        if tiene != v:
            fuera.append((os.path.basename(ruta), tiene))
    return fuera


def poner(v=None):
    v = v or version()
    cambiados = []
    for ruta in archivos():
        with open(ruta, encoding="utf-8", newline="") as f:
            texto = f.read()
        nuevo, tiene = _cambiar(texto, v)
        if tiene is None:
            raise SystemExit(f"{os.path.basename(ruta)}: no tiene versión en sus primeras {LINEAS_CABECERA} líneas")
        if nuevo != texto:
            with open(ruta, "w", encoding="utf-8", newline="") as f:
                f.write(nuevo)
            cambiados.append(os.path.basename(ruta))
    return cambiados


def main(argv):
    if "--comprobar" in argv:
        fuera = diferencias()
        for nombre, tiene in fuera:
            print(f"{nombre}: dice {tiene}, y el juego es la {version()}")
        return 1 if fuera else 0
    cambiados = poner()
    print(f"Versión {version()} puesta en: {', '.join(cambiados)}" if cambiados else f"Todos los LEEME dicen ya la {version()}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
