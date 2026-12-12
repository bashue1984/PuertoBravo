"""Audita los textos que se leen en Opciones y Trucos con el idioma ingles."""
import ast
import json
from pathlib import Path

from juego import i18n, mundo
from herramientas.i18n import fugas

ROOT = Path(__file__).resolve().parents[1]


def main():
    assert i18n.actual() == "en"
    datos = mundo.cargar_datos()
    origen = mundo.cargar_datos(traducir=False)
    faltan = []
    total = 0
    for grupo in ("categorias_trucos", "trucos"):
        traducidos = {v["id"]: v for v in datos[grupo]}
        for fila in origen[grupo]:
            for campo in ("nombre", "ayuda"):
                es = fila.get(campo, "")
                en = traducidos[fila["id"]].get(campo, "")
                total += bool(es)
                if es and en == es:
                    faltan.append({"grupo": grupo, "id": fila["id"], "campo": campo, "texto": es})
    for path in sorted((ROOT / "juego").glob("menus_opciones*.py")):
        arbol = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(arbol):
            if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                    and node.func.id == "tr" and node.args
                    and isinstance(node.args[0], ast.Constant)
                    and isinstance(node.args[0].value, str)):
                es = node.args[0].value
                total += 1
                if len(es.split()) > 4 and i18n.tr(es) == es and fugas.fugas(es):
                    faltan.append({"archivo": path.name, "linea": node.lineno, "texto": es})
    print(json.dumps({"idioma": i18n.actual(), "comprobados": total, "faltan": faltan},
                     ensure_ascii=False, indent=2))
    return 1 if faltan else 0


if __name__ == "__main__":
    raise SystemExit(main())
