"""Issue 149 (1.8.6): un texto que se traduce va entero dentro de tr(). Si se junta con otra cosa dentro
(tr("texto. " + SERVIDOR)), el juego busca la traducción del texto ya juntado, que no está en ningún catálogo, y la
herramienta de extraer no lo ve: sale en español en todos los idiomas. Se traduce por un lado y se junta después."""
import ast
import glob
import os

from juego import rutas


def test_ningun_tr_junta_un_texto_con_otra_cosa_dentro():
    malos = []
    for carpeta in ("juego", "editor", "servidor"):
        for f in glob.glob(os.path.join(rutas.base(), carpeta, "*.py")):
            with open(f, encoding="utf-8") as h:
                arbol = ast.parse(h.read())
            for x in ast.walk(arbol):
                if isinstance(x, ast.Call) and getattr(x.func, "id", None) in ("tr", "es") and x.args and isinstance(x.args[0], (ast.BinOp, ast.JoinedStr)):
                    if any(isinstance(s, ast.Constant) and isinstance(s.value, str) for s in ast.walk(x.args[0])):
                        malos.append("%s:%d" % (os.path.relpath(f, rutas.base()), x.lineno))
    assert not malos, "tr() con un texto juntado dentro: " + ", ".join(malos)
