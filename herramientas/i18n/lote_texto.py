"""Un lote de traducción en texto, para quien traduce desde la web de GitHub o con el bloc de notas, sin nada instalado.

    python herramientas/i18n/lote_texto.py escribir tr traduccion/ar/hechos/lote_287.json   hace traduccion/tr/lote_001.txt con esos textos
    python herramientas/i18n/lote_texto.py escribir tr traduccion/tr/pendientes/lote_001.json    o con un lote de extraer.py
    python herramientas/i18n/lote_texto.py juntar tr                                        pasa lo traducido a traduccion/tr/hechos

Cada texto son tres líneas: EN, el inglés; ES, el original; y una tercera con las siglas del idioma, que es la que se rellena.
Un salto de línea de dentro del texto se escribe \\n. «juntar» comprueba los huecos, dice por su número los que están mal y
salta los que siguen vacíos. Después se pasa fusionar.py, como siempre."""
import json
import os
import re
import sys

from fusionar import RAIZ, bordes, huecos, problema


def _carpeta(idioma, *resto):
    return os.path.join(RAIZ, "traduccion", idioma, *resto)


def _linea(s):
    return s.replace("\\", "\\\\").replace("\n", "\\n")


def _texto(s):
    return re.sub(r"\\(.)", lambda m: {"n": "\n", "\\": "\\"}.get(m[1], m[0]), s)


def a_texto(textos, idioma, ingles):
    """El lote escrito: un bloque numerado por texto, con su línea vacía al final para rellenarla."""
    siglas = idioma.upper()
    return "\n".join(f"{i}\nEN: {_linea(ingles.get(es, ''))}\nES: {_linea(es)}\n{siglas}: \n" for i, es in enumerate(textos, 1))


def de_texto(contenido, idioma):
    """(traducidos, vacíos, problemas) de un lote rellenado. Los problemas llevan el número del texto."""
    siglas, hechos, vacios, malos = idioma.upper() + ":", {}, [], []
    numero, es = "?", None
    for linea in contenido.lstrip("\ufeff").splitlines():
        if linea.strip().isdigit():
            numero, es = linea.strip(), None
        elif linea.startswith("ES: "):
            es = _texto(linea[4:])
        elif linea.startswith(siglas) and es is not None:
            v = linea[len(siglas):].strip()
            if not v:
                vacios.append(numero)
                continue
            v = bordes(es, _texto(v))
            p = problema(es, v) or ("no lleva los mismos huecos" if set(huecos(es)) != set(huecos(v)) else "")
            if p:
                malos.append((numero, p))
            else:
                hechos[es] = v
    return hechos, vacios, malos


def main(args):
    if len(args) < 2 or args[0] not in ("escribir", "juntar") or (args[0] == "escribir" and len(args) < 3):
        raise SystemExit(__doc__)
    orden, idioma = args[:2]
    if orden == "escribir":
        with open(args[2], encoding="utf-8") as f:
            lote = json.load(f)
        with open(_carpeta("en", "en.json"), encoding="utf-8") as f:
            ingles = json.load(f)
        textos = [x["es"] if isinstance(x, dict) else x for x in lote]
        n = 1
        while os.path.exists(_carpeta(idioma, f"lote_{n:03d}.txt")):
            n += 1                                               # nunca encima de uno a medio traducir
        ruta = _carpeta(idioma, f"lote_{n:03d}.txt")
        os.makedirs(os.path.dirname(ruta), exist_ok=True)
        with open(ruta, "w", encoding="utf-8", newline="\n") as f:
            f.write(a_texto(textos, idioma, ingles.get("textos", ingles)))
        print(f"{len(textos)} textos en {ruta}")
        return
    os.makedirs(_carpeta(idioma, "hechos"), exist_ok=True)
    for nombre in sorted(x for x in os.listdir(_carpeta(idioma)) if re.fullmatch(r"lote_\d+\.txt", x)):
        with open(_carpeta(idioma, nombre), encoding="utf-8") as f:
            hechos, vacios, malos = de_texto(f.read(), idioma)
        print(f"{nombre}: {len(hechos)} traducidos, {len(vacios)} vacíos, {len(malos)} con problemas")
        for numero, p in malos:
            print(f"  El {numero}: {p}")
        if hechos:
            with open(_carpeta(idioma, "hechos", nombre[:-4] + "_texto.json"), "w", encoding="utf-8", newline="\n") as f:
                json.dump(hechos, f, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main(sys.argv[1:])
