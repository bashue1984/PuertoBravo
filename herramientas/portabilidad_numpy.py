"""Quita de la ficha congelada de NumPy solo las rutas de su equipo de compilación.

No modifica la biblioteca instalada, el código numérico ni el comprobador de limpieza.
La ficha congelada debe coincidir con el código fuente de la misma rueda de NumPy.
"""
import argparse
import ast
import importlib.util
import marshal
import ntpath
from pathlib import Path, PurePosixPath
import types


NOMBRE = "numpy/__config__.py"
DIRECTORIOS = ("include directory", "lib directory", "pc file directory")


def _campo(diccionario, clave):
    if not isinstance(diccionario, ast.Dict):
        raise ValueError("La ficha de NumPy no tiene el diccionario esperado")
    encontrados = [valor for k, valor in zip(diccionario.keys, diccionario.values)
                   if isinstance(k, ast.Constant) and k.value == clave]
    if len(encontrados) != 1:
        raise ValueError("La ficha de NumPy no tiene un campo único: " + clave)
    return encontrados[0]


def _ruta_portable(nodo):
    if not isinstance(nodo, ast.Constant) or not isinstance(nodo.value, str):
        raise ValueError("La ruta de compilación de NumPy no es un literal")
    valor = nodo.value
    if ntpath.isabs(valor) or PurePosixPath(valor).is_absolute():
        nombre = ntpath.basename(valor.rstrip("\\/"))
        if not nombre or nombre in (".", ".."):
            raise ValueError("La ruta de compilación de NumPy no tiene nombre")
        nodo.value = nombre
        return True
    return False


def config_portable(texto):
    """Devuelve código y campos cambiados; conserva el resto del árbol sintáctico."""
    arbol = ast.parse(texto, filename=NOMBRE)
    asignaciones = [n for n in arbol.body if isinstance(n, ast.Assign)
                    and any(isinstance(t, ast.Name) and t.id == "CONFIG" for t in n.targets)]
    if len(asignaciones) != 1:
        raise ValueError("No hay una única asignación CONFIG de NumPy")
    llamada = asignaciones[0].value
    if (not isinstance(llamada, ast.Call) or not isinstance(llamada.func, ast.Name)
            or llamada.func.id != "_cleanup" or len(llamada.args) != 1 or llamada.keywords):
        raise ValueError("La ficha CONFIG de NumPy tiene una forma desconocida")
    ficha = llamada.args[0]
    rutas = [("Python Information.path", _campo(_campo(ficha, "Python Information"), "path"))]
    dependencias = _campo(ficha, "Build Dependencies")
    for biblioteca in ("blas", "lapack"):
        datos = _campo(dependencias, biblioteca)
        rutas.extend(("Build Dependencies." + biblioteca + "." + campo, _campo(datos, campo))
                     for campo in DIRECTORIOS)
    cambios = [nombre for nombre, nodo in rutas if _ruta_portable(nodo)]
    return compile(arbol, NOMBRE, "exec", dont_inherit=True, optimize=1), cambios


def _sin_rutas_codigo(codigo):
    return codigo.replace(co_filename=NOMBRE, co_consts=tuple(
        _sin_rutas_codigo(c) if isinstance(c, types.CodeType) else c for c in codigo.co_consts))


def sanear(raiz, fuente):
    """Reescribe únicamente lib/numpy/__config__.pyc tras verificar su procedencia."""
    raiz = Path(raiz).resolve(strict=True)
    destino = raiz / "lib/numpy/__config__.pyc"
    if (any(p.is_symlink() or p.is_junction() for p in (destino, *destino.parents))
            or not destino.is_file() or not destino.resolve().is_relative_to(raiz)):
        raise ValueError("La ficha congelada de NumPy no es un archivo normal")
    datos = destino.read_bytes()
    if len(datos) <= 16 or datos[:4] != importlib.util.MAGIC_NUMBER:
        raise ValueError("La ficha congelada no pertenece a este intérprete")
    if int.from_bytes(datos[4:8], "little") not in (0, 1, 3):
        raise ValueError("La cabecera de la ficha congelada no es válida")
    codigo = marshal.loads(datos[16:])
    if not isinstance(codigo, types.CodeType):
        raise ValueError("La ficha congelada no contiene código")
    texto = Path(fuente).read_text(encoding="utf-8")
    original = compile(texto, NOMBRE, "exec", dont_inherit=True, optimize=1)
    limpio, campos = config_portable(texto)
    comparable = _sin_rutas_codigo(codigo)
    if comparable not in (_sin_rutas_codigo(original), _sin_rutas_codigo(limpio)):
        raise ValueError("La ficha congelada no coincide con la rueda instalada")
    # Se conserva la cabecera; el módulo sin fuente se carga como bytecode suelto.
    nuevo = datos[:16] + marshal.dumps(limpio)
    if nuevo != datos:
        temporal = destino.with_suffix(".pyc.tmp")
        if temporal.exists():
            raise FileExistsError("Ya existe el archivo temporal de la ficha")
        with temporal.open("xb") as salida:
            salida.write(nuevo)
        temporal.replace(destino)
    return campos


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("carpeta", type=Path)
    args = parser.parse_args()
    spec = importlib.util.find_spec("numpy.__config__")
    if spec is None or spec.origin is None or not spec.origin.endswith(".py"):
        raise ValueError("Falta el código fuente de la ficha de NumPy instalada")
    campos = sanear(args.carpeta, spec.origin)
    print("Ficha de NumPy portable; campos de rutas: " + ", ".join(campos))


if __name__ == "__main__":
    main()
