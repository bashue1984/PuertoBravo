"""Parte un módulo grande de juego/ en varios, sin cambiar nada de lo que hace (issue 102, 1.8.5).

Uso:
    python herramientas/partir_modulo.py juego/menus_juego.py menus_partidas=leer_ranura,menu_guardar ... [--doc menus_partidas="Qué hay"]

Cada destino recibe las funciones, clases y constantes de primer nivel que se le dan, con los comentarios pegados encima.
El módulo de origen las vuelve a importar, así que todo se sigue llamando como antes (menus_juego.lugar, sintesis._norm...)
y lo que las pruebas cambian con monkeypatch en el origen sigue valiendo. Si lo movido usa algo que se queda en el origen,
o que va a otro destino, se importa dentro de la función, desde el origen: así no hay importaciones circulares.

Después: python -m pyflakes sobre los archivos nuevos y la batería de pruebas.
"""
import ast
import io
import os
import re
import subprocess
import sys


def _leer(ruta):
    t = io.open(ruta, encoding="utf-8", newline="").read()
    return t, ("\r\n" if "\r\n" in t[:4000] else "\n")


def _nombre(nd):
    if isinstance(nd, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
        return nd.name
    if isinstance(nd, (ast.Assign, ast.AnnAssign)):
        objs = nd.targets if isinstance(nd, ast.Assign) else [nd.target]
        if len(objs) == 1 and isinstance(objs[0], ast.Name):
            return objs[0].id
    return None


def partir(origen, reparto, docs=None):
    docs = docs or {}
    texto, eol = _leer(origen)
    lineas = texto.replace("\r\n", "\n").split("\n")
    arbol = ast.parse("\n".join(lineas))
    paquete = os.path.dirname(origen)
    mod_origen = os.path.splitext(os.path.basename(origen))[0]
    destino = {n: m for m, ns in reparto.items() for n in ns}
    # la cabecera: las importaciones de primer nivel que hay antes de la primera definición
    cab = []
    for nd in arbol.body:
        if isinstance(nd, (ast.Import, ast.ImportFrom)):
            cab.append("\n".join(lineas[nd.lineno - 1:nd.end_lineno]))
        elif isinstance(nd, (ast.FunctionDef, ast.ClassDef)):
            break
    trozos, fin_prev, vistos = {m: [] for m in reparto}, 0, set()
    quitar = set()
    for nd in arbol.body:
        ini = (nd.decorator_list[0].lineno if getattr(nd, "decorator_list", None) else nd.lineno) - 1
        a = ini
        while a - 1 >= fin_prev and lineas[a - 1].lstrip().startswith("#"):
            a -= 1
        n = _nombre(nd)
        if n in destino:
            if any(isinstance(x, (ast.Global, ast.Nonlocal)) for x in ast.walk(nd)):
                raise SystemExit(f"{n} usa global: su variable quedaría en dos módulos. Pártelo a mano.")
            trozos[destino[n]].append((n, "\n".join(lineas[a:nd.end_lineno])))
            quitar.update(range(a, nd.end_lineno))
            vistos.add(n)
        fin_prev = nd.end_lineno
    falta = set(destino) - vistos
    if falta:
        raise SystemExit(f"No están en {origen}: {sorted(falta)}")
    # los destinos
    for m, piezas in trozos.items():
        doc = docs.get(m) or f"Parte de {mod_origen}.py"
        cuerpo = f'"""{doc}\n\nSale de juego/{mod_origen}.py (issue 102, 1.8.5). {mod_origen} lo vuelve a importar: todo se llama como antes."""\n'
        cuerpo += "\n".join(cab) + "\n\n\n" + "\n\n\n".join(t for _, t in piezas) + "\n"
        io.open(os.path.join(paquete, m + ".py"), "w", encoding="utf-8", newline="").write(cuerpo.replace("\n", eol))
    # el origen, sin lo movido y con las importaciones de vuelta tras la cabecera
    resto = [l for i, l in enumerate(lineas) if i not in quitar]
    ult = max(nd.end_lineno for nd in arbol.body if isinstance(nd, (ast.Import, ast.ImportFrom)) and nd.end_lineno < min(
        x.lineno for x in arbol.body if isinstance(x, (ast.FunctionDef, ast.ClassDef))))
    vuelta = ["", "# Lo que vive en otros módulos (issue 102, 1.8.5): se importa aquí para que todo se siga llamando como antes."]
    for m, piezas in trozos.items():
        vuelta.append(f"from .{m} import " + ", ".join(n for n, _ in piezas) + "  # noqa: E402,F401")
    resto[ult:ult] = vuelta            # justo detrás de la última importación de cabecera (ya no se ha quitado nada antes)
    t = "\n".join(resto)
    while "\n\n\n\n" in t:
        t = t.replace("\n\n\n\n", "\n\n\n")
    io.open(origen, "w", encoding="utf-8", newline="").write(t.replace("\n", eol))
    # lo que falta en cada destino: se importa dentro de la función que lo usa, desde el origen
    for m in trozos:
        _completar(os.path.join(paquete, m + ".py"), mod_origen)
        _podar_cabecera(os.path.join(paquete, m + ".py"))


def _podar_cabecera(ruta):
    """Quita de la cabecera copiada las importaciones que el módulo nuevo no usa."""
    texto, eol = _leer(ruta)
    lineas = texto.replace("\r\n", "\n").split("\n")
    arbol = ast.parse("\n".join(lineas))
    usados = {n.id for n in ast.walk(arbol) if isinstance(n, ast.Name)}
    cabecera = []
    for nd in arbol.body[1:]:                                     # el primero es el docstring
        if isinstance(nd, (ast.Import, ast.ImportFrom)):
            cabecera.append(nd)
        else:
            break
    for nd in reversed(cabecera):
        if any(a.name == "*" for a in nd.names):
            continue
        quedan = [a for a in nd.names if (a.asname or a.name.split(".")[0]) in usados]
        if len(quedan) == len(nd.names):
            continue
        nuevo = []
        if quedan:
            nd.names = quedan
            nuevo = [ast.unparse(nd)]
        lineas[nd.lineno - 1:nd.end_lineno] = nuevo
    io.open(ruta, "w", encoding="utf-8", newline="").write("\n".join(lineas).replace("\n", eol))


def _completar(ruta, mod_origen):
    for _ in range(3):
        sal = subprocess.run([sys.executable, "-m", "pyflakes", ruta], capture_output=True, text=True).stdout
        faltan = {}
        for linea in sal.splitlines():
            m = re.search(r":(\d+):\d+:? undefined name '(\w+)'", linea)
            if m:
                faltan.setdefault(int(m.group(1)), set()).add(m.group(2))
        if not faltan:
            return
        texto, eol = _leer(ruta)
        lineas = texto.replace("\r\n", "\n").split("\n")
        arbol = ast.parse("\n".join(lineas))
        por_funcion = {}
        for nd in arbol.body:
            for num, ns in faltan.items():
                if nd.lineno <= num <= nd.end_lineno:
                    if not isinstance(nd, ast.FunctionDef):
                        raise SystemExit(f"{ruta}:{num}: {sorted(ns)} se usa fuera de una función: muévelo con lo que necesita")
                    if num < nd.body[0].lineno:
                        raise SystemExit(f"{ruta}:{num}: {sorted(ns)} se usa en la firma o en un decorador: muévelo con lo que necesita")
                    por_funcion.setdefault(nd, set()).update(ns)
        for nd in sorted(por_funcion, key=lambda x: -x.lineno):
            cuerpo = nd.body
            primero = cuerpo[1] if (len(cuerpo) > 1 and isinstance(cuerpo[0], ast.Expr) and isinstance(getattr(cuerpo[0], "value", None), ast.Constant)
                                     and isinstance(cuerpo[0].value.value, str)) else cuerpo[0]
            sangria = lineas[primero.lineno - 1][:len(lineas[primero.lineno - 1]) - len(lineas[primero.lineno - 1].lstrip())]
            imp = f"{sangria}from .{mod_origen} import " + ", ".join(sorted(por_funcion[nd])) + "  # sigue allí, o se importa allí (issue 102)"
            lineas.insert(primero.lineno - 1, imp)
        io.open(ruta, "w", encoding="utf-8", newline="").write("\n".join(lineas).replace("\n", eol))
    raise SystemExit(f"{ruta}: quedan nombres sin definir")


if __name__ == "__main__":
    args = sys.argv[1:]
    origen, reparto, docs = args[0], {}, {}
    i = 1
    while i < len(args):
        if args[i] == "--doc":
            m, d = args[i + 1].split("=", 1)
            docs[m] = d
            i += 2
            continue
        m, ns = args[i].split("=", 1)
        reparto[m] = [n for n in ns.split(",") if n]
        i += 1
    partir(origen, reparto, docs)
