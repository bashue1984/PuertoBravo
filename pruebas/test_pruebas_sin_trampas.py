"""Las pruebas no pueden aprobar pase lo que pase (issue 124, C1 y C2a).

Una aserción que acaba en «or True», o que solo comprueba algo «if condición else True», aprueba aunque el juego haga otra
cosa: escondía fallos de verdad. Si lo que se quiere comprobar no se cumple, se arregla el juego o se marca la prueba con
pytest.mark.xfail(strict=True, reason=...), que avisa en cuanto vuelva a funcionar."""
import ast
import glob
import os
import warnings

CARPETA = os.path.dirname(os.path.abspath(__file__))

# Las que otra persona está arreglando ahora mismo: se quitan de aquí cuando se arreglen (no se añaden nuevas).
PENDIENTES = {"test_182_vida_protagonista.py"}


def _verdad(n):
    return isinstance(n, ast.Constant) and n.value is True


def _trampas(arbol):
    """Las líneas de las aserciones que no pueden fallar."""
    malas = []
    for a in ast.walk(arbol):
        if not isinstance(a, ast.Assert):
            continue
        for n in ast.walk(a.test):
            # «... or True», también dentro de all(x or True for ...)
            if isinstance(n, ast.BoolOp) and isinstance(n.op, ast.Or) and any(_verdad(v) for v in n.values):
                malas.append((a.lineno, "or True"))
                break
            # «assert x if cond else True»: si la condición no se da nunca, no comprueba nada
            if isinstance(n, ast.IfExp) and (_verdad(n.orelse) or _verdad(n.body)):
                malas.append((a.lineno, "if ... else True"))
                break
    return malas


def test_ninguna_asercion_aprueba_siempre():
    malas = []
    rutas = sorted(glob.glob(os.path.join(CARPETA, "**", "*.py"), recursive=True))
    assert len(rutas) > 100, "no se han encontrado las pruebas"
    for ruta in rutas:
        if os.path.basename(ruta) in PENDIENTES:
            continue
        with open(ruta, encoding="utf-8-sig") as f, warnings.catch_warnings():
            warnings.simplefilter("ignore", SyntaxWarning)          # las secuencias de escape de otras pruebas no son cosa de esta
            arbol = ast.parse(f.read(), ruta)
        malas += [f"{os.path.relpath(ruta, CARPETA)}:{n} ({que})" for n, que in _trampas(arbol)]
    assert not malas, "Aserciones que aprueban siempre: " + "; ".join(malas)


def test_el_detector_ve_las_trampas():
    codigo = ("assert x == 1 or True\n"
              "assert all(o.ayuda or True for o in m)\n"
              "assert x in d if isinstance(d, dict) else True\n"
              "assert x or y\n"
              "f = lambda: lista.append(1) or True\n")
    assert [n for n, _ in _trampas(ast.parse(codigo))] == [1, 2, 3]
