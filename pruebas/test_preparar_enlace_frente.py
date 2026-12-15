"""Pruebas con fuentes mínimas ficticias. No leen partidas ni inician ningún juego."""
import hashlib
import json
from pathlib import Path
import runpy
import sys
from types import ModuleType, SimpleNamespace

import pytest

from herramientas import preparar_enlace_frente as E


ARCHIVOS = {
    E.VERSION: 'VERSION = "1.4.10"\n',
    "main.py": 'raise RuntimeError("No se debe ejecutar el juego")\n',
    E.MENU: '''NOMBRE, VERSION = "Prueba", "1"
class Base:
    def __init__(self, app, titulo, ops, al_escape):
        self.ops = ops
class MenuPrincipal(Base):
\tdef __init__(self, app):
\t\tops = ["Inicio", "Salir"]
\t\tsuper().__init__(app, f"{NOMBRE} {VERSION}", ops, al_escape=None)
''',
    E.PARTIDA: '''from types import SimpleNamespace
class PantallaJuego:
    def __init__(self, app, fuente, info):
        self.nombre = info

def iniciar_local(app, campana=None, mision=None, naciones: dict | None = None) -> PantallaJuego | None:
\tif app:
\t\tjugador = SimpleNamespace(nombre="Origen")
\t\tjugador.escuadra = 1
\tfuente, info = None, jugador.nombre
\tj = PantallaJuego(app, fuente, info)
\treturn j

def unirse(app, fuente, info):
\tj = PantallaJuego(app, fuente, info)
\treturn j
''',
    E.COMUNIDAD: '''class Seguimiento:
\tdef _iniciar_local(self) -> None:
\t\tself.iniciado = True
''',
    E.CONGELAR: 'paquetes = ["juego", "ejemplo"]\n',
    "data/idiomas/es/ñ.json": '{"nombre":"Cádiz"}\n',
    "data/partidas/partida": "privado",
    "data/repeticiones/anterior": "privado",
    "data/config/perfil": "privado",
    "herramientas/claves/privada.key": "privado",
}
ADAPTADOR = """def opcion_principal(app):
    return "Único"
def nombre_campana(app, nombre, campana, mision):
    return "Álex"
"""


@pytest.fixture
def fuentes(tmp_path, monkeypatch):
    origen, proyecto = tmp_path / "Frente con ñ", tmp_path / "Puerto"
    modulo = proyecto / "enlace_frente"
    modulo.mkdir(parents=True)
    (modulo / "__init__.py").write_bytes(b"")
    (modulo / "pasaporte.py").write_bytes(b'raise RuntimeError("No abrir perfiles")\n')
    (modulo / "adaptador_fs.py").write_bytes(ADAPTADOR.encode())
    (modulo / "cuenta.json").write_text("ignorar", encoding="utf-8")
    originales, inventario = {}, bytearray()
    for nombre, texto in ARCHIVOS.items():
        ruta = origen / nombre
        ruta.parent.mkdir(parents=True, exist_ok=True)
        ruta.write_bytes(texto.replace("\n", "\r\n").encode())
        huella = E._objeto(texto.encode())
        if nombre in E.ORIGINALES:
            originales[nombre] = huella
        inventario.extend(f"100644 blob {huella}\t{nombre}\0".encode())
    (origen / "data/idiomas/mi_archivo").write_bytes(b"ignorar")
    (origen / "juego/extra.py").write_bytes(b"ignorar")

    def git(carpeta, *args):
        assert carpeta == origen.resolve()
        if args == ("rev-parse", "--show-prefix"):
            return b"\n"
        if args == ("rev-parse", "HEAD", "HEAD^{tree}"):
            return f"{E.COMMIT}\n{E.ARBOL}\n".encode()
        if args[0] == "diff":
            return b""
        assert args == ("ls-tree", "--full-tree", "-r", "-z", E.COMMIT)
        return bytes(inventario)

    monkeypatch.setattr(E, "_git", git)
    monkeypatch.setattr(E, "ORIGINALES", originales)
    monkeypatch.setattr(E, "PROYECTO", proyecto)
    return origen, tmp_path / "Copia con eñe"


def _instantanea(raiz):
    return {p.relative_to(raiz): p.read_bytes() for p in raiz.rglob("*") if p.is_file()}


def test_solo_verificar_no_escribe_y_no_importa_los_juegos(fuentes):
    origen, destino = fuentes
    antes = _instantanea(origen.parent)
    assert E.main(["--source", str(origen), "--check"]) == 0
    assert _instantanea(origen.parent) == antes and not destino.exists()
    assert E._objeto(b"hello\n") == "ce013625030ba8dba906f756967f9e9ca394464a"


def test_copia_independiente_sin_datos_personales_ni_extras(fuentes):
    origen, destino = fuentes
    antes = _instantanea(origen)
    informe = E.preparar(origen, destino)
    assert _instantanea(origen) == antes
    archivos = _instantanea(destino)
    assert set(p.as_posix() for p in archivos) == {
        *E.ORIGINALES, *E.MODULOS, "data/idiomas/es/ñ.json", "ENLACE_PUERTO_BRAVO.json"}
    assert archivos[Path("data/idiomas/es/ñ.json")] == antes[Path("data/idiomas/es/ñ.json")]
    assert json.loads(archivos[Path("ENLACE_PUERTO_BRAVO.json")]) == informe
    assert set(informe["sha256"]) == {E.PARTIDA, E.MENU, E.COMUNIDAD, E.CONGELAR, *E.MODULOS}
    for nombre, sha in informe["sha256"].items():
        assert hashlib.sha256(archivos[Path(nombre)]).hexdigest() == sha


def test_opcion_campana_aislamiento_y_congelacion(fuentes, monkeypatch):
    origen, destino = fuentes
    E.preparar(origen, destino)
    paquete = ModuleType("enlace_frente")
    paquete.__path__ = []
    modulo = ModuleType("enlace_frente.adaptador_fs")
    modulo.__dict__.update(runpy.run_path(str(destino / E.MODULOS[2])))
    monkeypatch.setitem(sys.modules, "enlace_frente", paquete)
    monkeypatch.setitem(sys.modules, "enlace_frente.adaptador_fs", modulo)
    menu = runpy.run_path(str(destino / E.MENU))["MenuPrincipal"]
    assert menu(True).ops == ["Inicio", "Único", "Salir"]
    partida = runpy.run_path(str(destino / E.PARTIDA))
    clase = partida["PantallaJuego"]
    adaptada = type("Local", (clase,), {})
    iniciar = partida["iniciar_local"]
    assert type(iniciar(True)) is clase
    assert type(iniciar(True, pantalla_local=adaptada)) is adaptada
    assert iniciar(True, mision=True).nombre == "Origen"
    assert iniciar(True, campana=True, mision=True).nombre == "Álex"
    assert type(partida["unirse"](True, None, "Remoto")) is clase
    seguimiento = runpy.run_path(str(destino / E.COMUNIDAD))["Seguimiento"]()
    seguimiento.iniciado = False
    seguimiento.j = SimpleNamespace(_pasaporte_local=True)
    seguimiento._iniciar_local()
    assert not seguimiento.iniciado
    seguimiento.j = SimpleNamespace()
    seguimiento._iniciar_local()
    assert seguimiento.iniciado
    assert runpy.run_path(str(destino / E.CONGELAR))["paquetes"] == ["enlace_frente", "juego", "ejemplo"]


def test_exige_version_y_puntos_inequivocos(fuentes, monkeypatch):
    origen, destino = fuentes
    git = E._git

    def otra(carpeta, *args):
        if args == ("rev-parse", "HEAD", "HEAD^{tree}"):
            return f"{E.COMMIT}\nincorrecto\n".encode()
        return git(carpeta, *args)

    monkeypatch.setattr(E, "_git", otra)
    with pytest.raises(E.ErrorPreparacion, match="oficial"):
        E.preparar(origen, destino)
    for s in ("", ARCHIVOS[E.MENU] * 2):
        with pytest.raises(E.ErrorPreparacion, match="único"):
            E._insertar(E.MENU, s)
    assert not destino.exists()


@pytest.mark.parametrize("nombre", [E.MENU, "data/idiomas/es/ñ.json"])
def test_abortando_no_quedan_copias_parciales(fuentes, nombre):
    origen, destino = fuentes
    (origen / nombre).write_bytes(b"alterado")
    antes = _instantanea(origen.parent)
    with pytest.raises(E.ErrorPreparacion, match="objeto Git"):
        E.preparar(origen, destino)
    assert not destino.exists() and _instantanea(origen.parent) == antes
    assert not list(destino.parent.glob(".fs-enlace-*"))


def test_no_sobrescribe_instalaciones_ni_los_proyectos(fuentes):
    origen, destino = fuentes
    destino.mkdir()
    for ruta in (origen, origen / "otra", E.PROYECTO / "otra", destino):
        with pytest.raises(E.ErrorPreparacion):
            E.preparar(origen, ruta)
    assert not list(destino.iterdir())
    assert not (origen / "otra").exists() and not (E.PROYECTO / "otra").exists()


def test_adaptador_incompleto(fuentes):
    origen, destino = fuentes
    (E.PROYECTO / E.MODULOS[2]).write_bytes(b"")
    with pytest.raises(E.ErrorPreparacion, match="opcion_principal"):
        E.preparar(origen, destino)
    assert not destino.exists()
