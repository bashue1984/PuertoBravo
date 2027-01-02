"""Prepara para Chaquopy la geometría original de Puerto Bravo sin importar su interfaz de escritorio."""
import ast
import json
from pathlib import Path
import sys

RAIZ = Path(__file__).resolve().parents[1]
MODULOS = ("ambito", "conexiones_localidades", "formato", "i18n", "policia_mapa", "rutas", "tipos_lugar")
MAPAS = ("cala_brava", "fuentefria", "isla_tortuga", "monteferro", "plataforma", "san_lucero", "villaseca")


def geometria():
    """Conserva las definiciones completas. El resto de mundo carga sistemas de Windows al importarse."""
    texto = (RAIZ / "juego/mundo.py").read_text(encoding="utf-8")
    lineas = texto.splitlines(keepends=True)
    pendientes = {"B", "CALZADA", "ACERA", "CARRIL", "APARCA", "DIRS", "CARDINAL8", "SUPERFICIE_TXT",
                  "TIPOS_BLOQUE", "SINONIMOS_BLOQUE", "rumbo_a", "cardinal", "dir_de_rumbo",
                  "normalizar_bloques", "Lugar", "_hueco", "completar_transporte", "ambiente_general", "Mundo"}
    partes = ["import heapq\nimport math\nimport random\nfrom . import conexiones_localidades, tipos_lugar, policia_mapa\nfrom .i18n import tr\n"]
    for nodo in ast.parse(texto).body:
        if isinstance(nodo, (ast.FunctionDef, ast.ClassDef)):
            nombre = nodo.name
        elif isinstance(nodo, ast.Assign) and isinstance(nodo.targets[0], ast.Name):
            nombre = nodo.targets[0].id
        else:
            continue
        if nombre in pendientes:
            pendientes.remove(nombre)
            partes.append("".join(lineas[nodo.lineno - 1:nodo.end_lineno]))
    if pendientes:
        raise ValueError(f"Faltan definiciones de mundo.py {pendientes}")
    return "\n".join(partes)


def cadenas(obj):
    if isinstance(obj, str):
        yield obj
    elif isinstance(obj, (dict, list)):
        for valor in obj.values() if isinstance(obj, dict) else obj:
            yield from cadenas(valor)


def preparar(destino):
    paquete = Path(destino) / "paseo_pb"
    paquete.mkdir(parents=True, exist_ok=True)
    fuentes = {n: (RAIZ / "juego" / (n + ".py")).read_text(encoding="utf-8") for n in MODULOS}
    fuentes["__init__"] = '"""Puerto Bravo. Geometría y traducción del juego de Héctor J. Benítez Corredera."""\n'
    fuentes["mundo"] = geometria()
    usadas = set()
    for nombre, fuente in fuentes.items():
        (paquete / (nombre + ".py")).write_text(fuente, encoding="utf-8")
        usadas.update(n.value for n in ast.walk(ast.parse(fuente)) if isinstance(n, ast.Constant) and isinstance(n.value, str))
    datos = paquete / "data/datos"
    datos.mkdir(parents=True, exist_ok=True)
    for nombre in ("ciudad", *("mapas/" + m for m in MAPAS)):
        ficha = json.loads((RAIZ / "data/datos" / (nombre + ".json")).read_text(encoding="utf-8"))
        ficha["lugares"] = [l for l in ficha["lugares"] if not l.get("adultos")]
        usadas.update(cadenas(ficha))
        (datos / (ficha["id"] + ".json")).write_text(json.dumps(ficha, ensure_ascii=False), encoding="utf-8")
    # Cada mapa del paseo usa las mismas traducciones que el modo historia.
    for codigo in ("en", "pt", "de", "pl", "ru", "vi", "zh"):
        ruta = Path("data/idiomas") / codigo / "textos.json"
        catalogo = json.loads((RAIZ / ruta).read_text(encoding="utf-8"))
        textos = {k: v for k, v in catalogo.get("textos", catalogo).items() if k in usadas}
        if not textos:
            raise ValueError(f"No se encontró el catálogo del juego para {codigo}")
        (paquete / ruta).parent.mkdir(parents=True, exist_ok=True)
        (paquete / ruta).write_text(json.dumps(textos, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    preparar(sys.argv[1])
