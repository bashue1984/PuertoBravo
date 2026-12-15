r"""Prepara el enlace opcional en una copia independiente de Frente Sonoro 1.4.10.

Desde el repositorio comunitario, con Git y Python 3.15:
  python -B herramientas/preparar_enlace_frente.py --source C:\fuentes\FS --check
  python -B herramientas/preparar_enlace_frente.py --source C:\fuentes\FS --output C:\pruebas\FS-enlace

Solo lee un checkout limpio de hxebolax/FrenteSonoro y los tres módulos del
enlace. No descarga ni ejecuta el juego. La segunda orden prepara su propia
raíz de código para main.py y compilar.bat con cx_Freeze. Para volver a la
versión de serie abre el original. Puedes desechar toda la copia de pruebas.
Para probar esa copia, evita que FRENTE_DATA apunte a una instalación real.
"""
import argparse
import ast
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import stat
import subprocess
import tempfile


COMMIT = "e79008abfd3ffce2ee8e94fdd0313f70f36cca74"
ARBOL = "d27762f5e897fbe879b8a6902aa120bb7c906833"
VERSION = "juego/__init__.py"
MENU = "juego/interfaz/pantallas.py"
PARTIDA = "juego/interfaz/partida.py"
COMUNIDAD = "juego/comunidad/en_partida.py"
CONGELAR = "setup_cx.py"
# Objetos Git de la etiqueta oficial v1.4.10, antes de cualquier cambio.
ORIGINALES = {
    VERSION: "a236013bb6b237ea818dc25eb418a3dca6eb0db1",
    MENU: "0b7d0b696d0a5978a865383fec66fa8f111011f7",
    PARTIDA: "f2039b5c0446381b4c05f421499fff2fdf374884",
    COMUNIDAD: "8c9ad41611cb5eb86b6158e7ee04ea128630b309",
    CONGELAR: "43eaa6f0d68aee213942b49fd7e4bffb06654b26",
    "main.py": "920a756860298ea21a839e188f10613f94334f08",
}
PROYECTO = Path(__file__).resolve().parents[1]
MODULOS = ("enlace_frente/__init__.py", "enlace_frente/pasaporte.py", "enlace_frente/adaptador_fs.py")
DATOS = {"campanas", "datos", "docs", "hrtf", "idiomas", "mapas", "misiones", "mods",
         "musica", "operaciones", "sonidos", "voces"}


class ErrorPreparacion(ValueError):
    """Se rehúsa una versión desconocida, un archivo ajeno o una transformación ambigua."""


def _git(origen, *args):
    # Ignorar un GIT_DIR heredado y no pedir acceso remoto, cargar sustituciones
    # locales, ejecutar un monitor externo ni refrescar el índice del original.
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith("GIT_")}
    env.update(GIT_OPTIONAL_LOCKS="0", GIT_NO_LAZY_FETCH="1", GIT_NO_REPLACE_OBJECTS="1",
               GIT_TERMINAL_PROMPT="0", GIT_ALLOW_PROTOCOL="")
    orden = ["git", "-C", str(origen), "-c", "core.fsmonitor=false", *args]
    r = subprocess.run(orden, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if r.returncode:
        raise ErrorPreparacion("Se requiere un checkout Git limpio de Frente Sonoro v1.4.10. "
                               + r.stderr.decode("utf-8", errors="replace").strip())
    return r.stdout


def _admitido(nombre):
    partes = PurePosixPath(nombre).parts
    if (not partes or partes[0] == "/" or ".." in partes or "\\" in nombre or ":" in nombre
            or any(p.startswith(".") or p.endswith((".", " ")) for p in partes)
            or nombre.casefold().endswith((".key", ".pem", ".pfx"))):
        return False
    if len(partes) == 1:
        return partes[0] in {
            "main.py", "editor.py", "servidor_main.py", "setup_cx.py", "jugar.bat", "entorno.bat",
            "compilar.bat", "probar.bat", "editor.bat", "servidor.bat", "pyproject.toml",
            "requirements.txt", "requirements-dev.txt", "LICENSE", "LICENCIA_CONTENIDOS.txt",
            "LEEME.txt", "LEEME_zh.txt", "LICENCIAS.md", "LICENSES_en.md", "LICENSES_zh.md",
            "CHANGELOG.md", "CHANGELOG_en.md", "CHANGELOG_zh.md", "README.md", "README_en.md",
            "README_en.txt", "README_zh.md",
        }
    if partes[0] == "data":
        return partes[1] in DATOS
    if partes[0] == "herramientas":
        return partes[1] not in {"claves", "publicar.py", "firmar_version.py"}
    return partes[0] in {"juego", "editor", "terceros", "pruebas", "docs"}


def _inventario(origen):
    if _git(origen, "rev-parse", "--show-prefix").strip():
        raise ErrorPreparacion("Indica la raíz del checkout.")
    if _git(origen, "rev-parse", "HEAD", "HEAD^{tree}").decode("ascii").splitlines() != [COMMIT, ARBOL]:
        raise ErrorPreparacion("El código no corresponde a la versión oficial v1.4.10.")
    _git(origen, "diff", "--quiet", "--no-ext-diff", "--no-textconv", "HEAD", "--")
    registros = _git(origen, "ls-tree", "--full-tree", "-r", "-z", COMMIT)
    archivos = {}
    for fila in registros.split(b"\0"):
        if not fila:
            continue
        meta, nombre = fila.decode("utf-8").split("\t", 1)
        modo, tipo, ident = meta.split()
        if not _admitido(nombre):
            continue
        if tipo != "blob" or modo not in ("100644", "100755"):
            raise ErrorPreparacion(f"Entrada no regular en el repositorio: {nombre}")
        archivos[nombre] = ident
    for nombre, ident in ORIGINALES.items():
        if archivos.get(nombre) != ident:
            raise ErrorPreparacion(f"No coincide el original de {nombre}.")
    return archivos


def _leer(raiz, nombre):
    ruta = raiz
    for parte in PurePosixPath(nombre).parts:
        ruta = ruta / parte
        st = ruta.lstat()
        redirigido = getattr(st, "st_file_attributes", 0) & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)
        if stat.S_ISLNK(st.st_mode) or redirigido:
            raise ErrorPreparacion(f"Enlace o redirección no admitido: {nombre}")
    if not stat.S_ISREG(st.st_mode):
        raise ErrorPreparacion(f"No es un archivo ordinario: {nombre}")
    return ruta.read_bytes()


def _objeto(datos):
    # Coincidir con el identificador de blob del repositorio incluso si .bat usa CRLF.
    huella = hashlib.sha1(b"blob %d\0" % len(datos), usedforsecurity=False)
    huella.update(datos)
    return huella.hexdigest()


def _original(origen, nombre, ident):
    datos = _leer(origen, nombre)
    if _objeto(datos) == ident:
        return datos
    if b"\r\n" in datos and b"\0" not in datos and _objeto(datos.replace(b"\r\n", b"\n")) == ident:
        return datos
    raise ErrorPreparacion(f"El archivo local no coincide con su objeto Git: {nombre}")


def _una(texto, antes, despues, archivo):
    if texto.count(antes) != 1:
        raise ErrorPreparacion(f"No se encontró un único punto de enlace en {archivo}.")
    return texto.replace(antes, despues, 1)


def _insertar(nombre, texto):
    if nombre == MENU:
        punto = '\t\tsuper().__init__(app, f"{NOMBRE} {VERSION}", ops, al_escape='
        return _una(texto, punto, "\t\tfrom enlace_frente.adaptador_fs import opcion_principal\n"
                    "\t\tops.insert(1, opcion_principal(app))\n" + punto, nombre)
    if nombre == COMUNIDAD:
        punto = "\tdef _iniciar_local(self) -> None:\n"
        return _una(texto, punto, punto + '\t\tif getattr(self.j, "_pasaporte_local", False):\n'
                    "\t\t\treturn\n", nombre)
    if nombre == CONGELAR:
        return _una(texto, 'paquetes = ["juego", ', 'paquetes = ["enlace_frente", "juego", ', nombre)
    if nombre == PARTIDA:
        # Solo la factoría local. Las pantallas de conexión y servidor quedan intactas.
        inicio, final = "\ndef iniciar_local(", "\ndef unirse("
        if texto.count(inicio) != 1 or texto.count(final) != 1 or texto.index(inicio) >= texto.index(final):
            raise ErrorPreparacion("No se pudo delimitar la función local.")
        a, b = texto.index(inicio), texto.index(final)
        local = texto[a:b]
        firma = "naciones: dict | None = None) -> PantallaJuego | None:"
        local = _una(local, firma, "naciones: dict | None = None, *, pantalla_local=PantallaJuego) -> PantallaJuego | None:", nombre)
        local = _una(local, "\tj = PantallaJuego(app, fuente, info)\n", "\tj = pantalla_local(app, fuente, info)\n", nombre)
        punto = "\t\tjugador.escuadra = 1\n"
        local = _una(local, punto, "\t\tif campana and mision:\n"
                     "\t\t\tfrom enlace_frente.adaptador_fs import nombre_campana\n"
                     "\t\t\tjugador.nombre = nombre_campana(app, jugador.nombre, campana, mision)\n" + punto, nombre)
        return texto[:a] + local + texto[b:]
    raise ErrorPreparacion(f"Archivo ajeno al enlace: {nombre}")


def _cambios(origen, archivos):
    cambios = {}
    _original(origen, "main.py", archivos["main.py"])
    for nombre in (VERSION, MENU, PARTIDA, COMUNIDAD, CONGELAR):
        original = _original(origen, nombre, archivos[nombre])
        texto = original.decode("utf-8").replace("\r\n", "\n")
        if nombre == VERSION:
            if 'VERSION = "1.4.10"' not in texto.splitlines():
                raise ErrorPreparacion("La versión de Frente Sonoro no coincide.")
            continue
        cambios[nombre] = _insertar(nombre, texto).encode("utf-8")
    for nombre in MODULOS:
        cambios[nombre] = _leer(PROYECTO, nombre)
    for nombre, contenido in cambios.items():
        compile(contenido, nombre, "exec", dont_inherit=True)
    adaptador = ast.parse(cambios[MODULOS[2]], MODULOS[2])
    faltan = {"opcion_principal", "nombre_campana"} - {
        n.name for n in adaptador.body if isinstance(n, ast.FunctionDef)}
    if faltan:
        raise ErrorPreparacion("Funciones que faltan en el adaptador: " + ", ".join(sorted(faltan)))
    return cambios


def _salida(origen, destino):
    p = destino.absolute()
    if p.name in ("", ".", "..") or os.path.lexists(p):
        raise ErrorPreparacion("El destino debe ser una carpeta nueva.")
    padre = p.parent.resolve(strict=True)
    ruta = padre / p.name
    if ruta.is_relative_to(origen) or ruta.is_relative_to(PROYECTO):
        raise ErrorPreparacion("La copia debe estar fuera de ambos proyectos.")
    return ruta


def _escribir(carpeta, nombre, datos):
    ruta = carpeta / nombre
    ruta.parent.mkdir(parents=True, exist_ok=True)
    with ruta.open("xb") as f:
        if f.write(datos) != len(datos):
            raise ErrorPreparacion(f"Escritura incompleta de {nombre}.")


def preparar(origen, destino=None):
    """No importa módulos de los juegos ni accede a perfiles. Sin destino, solo valida."""
    origen = Path(origen).resolve(strict=True)
    salida = _salida(origen, Path(destino)) if destino is not None else None
    archivos = _inventario(origen)
    cambios = _cambios(origen, archivos)
    informe = {
        "frente_sonoro": "hxebolax/FrenteSonoro v1.4.10",
        "commit": COMMIT,
        "tree": ARBOL,
        "sha256": {n: hashlib.sha256(datos).hexdigest() for n, datos in cambios.items()},
    }
    if salida is None:
        return informe

    # No hay mezcla con carpetas anteriores. Cualquier error descarta solo la
    # copia temporal de esta ejecución, antes de darle el nombre solicitado.
    with tempfile.TemporaryDirectory(prefix=".fs-enlace-", dir=salida.parent) as temporal:
        lista = Path(temporal) / "fuente"
        lista.mkdir()
        for nombre, ident in archivos.items():
            if nombre not in cambios:
                _escribir(lista, nombre, _original(origen, nombre, ident))
        for nombre, datos in cambios.items():
            _escribir(lista, nombre, datos)
            if _leer(lista, nombre) != datos:
                raise ErrorPreparacion(f"No coincide la copia de {nombre}.")
        _escribir(lista, "ENLACE_PUERTO_BRAVO.json",
                  (json.dumps(informe, indent=2, ensure_ascii=False) + "\n").encode("utf-8"))
        if os.path.lexists(salida):
            raise ErrorPreparacion("El destino ya está ocupado.")
        lista.rename(salida)
    return informe


def main(argv=None):
    parser = argparse.ArgumentParser(description="Prepare an isolated Frente Sonoro v1.4.10 source build.")
    parser.add_argument("--source", type=Path, required=True, help="Clean official v1.4.10 Git checkout.")
    modo = parser.add_mutually_exclusive_group(required=True)
    modo.add_argument("--check", action="store_true", help="Verify the checkout and integration in memory.")
    modo.add_argument("--output", type=Path, help="New directory outside both source trees.")
    args = parser.parse_args(argv)
    try:
        informe = preparar(args.source, args.output)
    except (OSError, ValueError, SyntaxError) as error:
        parser.error(str(error))
    print(json.dumps(informe, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
