"""Fuentes pasivas: Git fijado a la versión, integridad, conservación y cancelación."""
import hashlib
import io
import json
from pathlib import Path
import subprocess
from types import SimpleNamespace
import zipfile

import pygame
import pytest

from pruebas.test_actualizador import _edicion_oficial  # noqa: F401

from juego import config, fuentes_oficiales as F, menus_actualizar as MA, rutas
from juego.menus import Menu, Opcion


VERSION = "1.8.2"
COMMIT, TREE, TAG = "a" * 40, "b" * 40, "c" * 40
ARCHIVOS = {"juego/__init__.py": b"VERSION = '1.8.2'\n", "README.md": b"Author: hxebolax\n", "docs/vacio.txt": b"",
            "main.py": b"# game entry\n", "setup_cx.py": b"# builder\n", "juego/app.py": b"# app\n"}


def blob(contenido):
    return hashlib.sha1(b"blob " + str(len(contenido)).encode() + b"\0" + contenido).hexdigest()


def servidor(archivos=None, *, version=VERSION, anotado=False, tree_changes=None, zip_changes=None, truncate=False, zip_bytes=None):
    predeterminados = archivos is None
    archivos = dict(ARCHIVOS if predeterminados else archivos)
    if predeterminados:
        archivos["juego/__init__.py"] = f"VERSION = {version!r}\n".encode("utf-8")
    entradas = [dict(path=p, mode="100644", type="blob", size=len(b), sha=blob(b)) for p, b in archivos.items()]
    if tree_changes:
        tree_changes(entradas)
    zip_files = dict(archivos)
    if zip_changes:
        zip_changes(zip_files)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as z:
        for p, b in zip_files.items():
            z.writestr("PuertoBravo-" + COMMIT + "/" + p, b)
    prefix = F.API
    tabla = {
        prefix + "/git/ref/tags/v" + version: dict(ref="refs/tags/v" + version, object=dict(type="tag" if anotado else "commit", sha=TAG if anotado else COMMIT)),
        prefix + "/git/tags/" + TAG: dict(object=dict(type="commit", sha=COMMIT)),
        prefix + "/git/commits/" + COMMIT: dict(sha=COMMIT, tree=dict(sha=TREE)),
        prefix + "/git/trees/" + TREE + "?recursive=1": dict(sha=TREE, tree=entradas, truncated=truncate),
        "https://codeload.github.com/" + F.REPOSITORIO + "/zip/" + COMMIT: buf.getvalue() if zip_bytes is None else zip_bytes,
    }
    pedidos = []
    def abrir(url):
        pedidos.append(url)
        assert url in tabla, url
        datos = tabla[url]
        return io.BytesIO(datos if isinstance(datos, bytes) else json.dumps(datos).encode())
    abrir.pedidos = pedidos
    return abrir


def test_fuentes_git_archive_crlf_guarda_blobs_canonicos_y_reutiliza(instalacion, tmp_path):
    repo = tmp_path / "git_eol"
    repo.mkdir()
    archivos = dict(ARCHIVOS, **{".gitattributes": b"*.bat text eol=crlf\n*.bin binary\n",
                               "compilar.bat": b"@echo off\necho Puerto Bravo\n",
                               "original.bin": b"\x00exact\r\nbytes\r"})
    for rel, datos in archivos.items():
        p = repo / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(datos)
    def git(*args):
        return subprocess.check_output(["git", "-c", "core.autocrlf=false", "-c", "user.name=Fixture",
                                        "-c", "user.email=fixture@example.invalid", *args], cwd=repo)
    git("init", "-q")
    git("add", ".")
    git("commit", "-qm", "Fixture: Git archive line endings")
    archivo = git("archive", "--format=zip", "--prefix=PuertoBravo-" + COMMIT + "/", "HEAD")
    with zipfile.ZipFile(io.BytesIO(archivo)) as z:
        bat = z.read("PuertoBravo-" + COMMIT + "/compilar.bat")
        assert bat != archivos["compilar.bat"] and bat.replace(b"\r\n", b"\n") == archivos["compilar.bat"]
    red = servidor(archivos, zip_bytes=archivo)
    resultado = F.sincronizar(VERSION, abrir=red)
    for rel, datos in archivos.items():
        assert (Path(resultado["path"]) / "source" / rel).read_bytes() == datos
        entrada = resultado["receipt"]["files"][rel]
        assert entrada["git_blob"] == blob(datos) and entrada["size"] == len(datos)
    assert resultado["receipt"]["files"]["compilar.bat"]["archive_crlf_normalized"]
    assert not resultado["receipt"]["files"]["original.bin"]["archive_crlf_normalized"]
    assert F.sincronizar(VERSION, abrir=red)["reused"]


def test_fuentes_crlf_no_perdona_otro_cambio(instalacion):
    archivos = dict(ARCHIVOS, **{"compilar.bat": b"echo original\n"})
    red = servidor(archivos, zip_changes=lambda d: d.update({"compilar.bat": b"echo cambiado\r\n"}))
    with pytest.raises(F.ErrorFuentes, match="compilar.bat"):
        F.sincronizar(VERSION, abrir=red)
    assert not list((instalacion / "fuentes_oficiales").iterdir())


def test_fuentes_crlf_entre_bloques_y_retorno_suelto_solo_si_coincide(tmp_path):
    original = b"x" * (1024 * 1024 - 1) + b"\nfin\r"
    p = tmp_path / "archivo.bat"
    p.write_bytes(original.replace(b"\n", b"\r\n"))
    esperado = {"size": len(original), "git_blob": blob(original)}
    assert F._normalizar_crlf(p, esperado, None) == hashlib.sha256(original).hexdigest()
    assert p.read_bytes() == original


@pytest.fixture
def instalacion(tmp_path, monkeypatch, _edicion_oficial):
    data = tmp_path / "data"
    (data / "source").mkdir(parents=True)
    (data / "source/mis_cambios.py").write_text("# Cambios locales que no se deben perder\n")
    monkeypatch.setattr(rutas, "DATA", str(data))
    return data


@pytest.mark.parametrize("anotado", (False, True))
def test_fuentes_exacta_etiqueta_commit_blobs_y_publicacion_atomica(instalacion, anotado):
    red = servidor(anotado=anotado)
    progresos = []
    r = F.sincronizar(VERSION, abrir=red, progreso=progresos.append)
    carpeta = Path(r["path"])
    assert carpeta == instalacion / "fuentes_oficiales" / VERSION
    assert r["commit"] == COMMIT and not r["reused"]
    recibo = json.loads((carpeta / F.RECIBO).read_text(encoding="utf-8"))
    assert recibo["repository"] == "hxebolax/PuertoBravo" and recibo["tag"] == "v1.8.2"
    assert recibo["commit"] == COMMIT and recibo["tree"] == TREE
    for p, b in ARCHIVOS.items():
        assert (carpeta / "source" / p).read_bytes() == b
        assert recibo["files"][p]["git_blob"] == blob(b)
        assert recibo["files"][p]["sha256"] == hashlib.sha256(b).hexdigest()
    assert (instalacion / "source/mis_cambios.py").read_text().startswith("# Cambios locales")
    assert all("/main" not in u and "/latest" not in u for u in red.pedidos)
    assert any("Verificando fuentes" in s for s in progresos)
    assert not list(carpeta.parent.glob(".fuentes-*"))
    red.pedidos.clear()
    otra = F.sincronizar(VERSION, abrir=red)
    assert otra["reused"] and otra["path"] == r["path"]
    assert not any("codeload" in u for u in red.pedidos)


def test_fuentes_editadas_se_conservan_y_se_reutiliza_referencia_recuperada(instalacion):
    red = servidor()
    primero = F.sincronizar(VERSION, abrir=red)
    original = Path(primero["path"])
    (original / "source/README.md").write_text("Cambios del jugador")
    recibo = (original / F.RECIBO).read_bytes()
    nuevo = F.sincronizar(VERSION, abrir=red)
    assert Path(nuevo["path"]).name.startswith(VERSION + "-recuperada-")
    assert (original / "source/README.md").read_text() == "Cambios del jugador"
    assert (original / F.RECIBO).read_bytes() == recibo
    assert F.sincronizar(VERSION, abrir=red)["path"] == nuevo["path"]
    assert len(list(original.parent.iterdir())) == 2


@pytest.mark.parametrize("fallo", ("blob", "falta", "extra", "truncado", "symlink", "submodulo", "mayusculas", "traversal", "tamano"))
def test_fuentes_no_publica_archivo_no_verificado(instalacion, fallo):
    def arbol(entradas):
        if fallo == "symlink": entradas[0]["mode"] = "120000"
        elif fallo == "submodulo": entradas[0]["type"], entradas[0]["mode"] = "commit", "160000"
        elif fallo == "mayusculas": entradas.append(dict(entradas[0], path="JUEGO/__INIT__.PY"))
        elif fallo == "tamano": entradas[0]["size"] = F.MAX_ARCHIVO + 1
    def archivo(datos):
        if fallo == "blob": datos["README.md"] = b"Other : different\n"
        elif fallo == "falta": del datos["README.md"]
        elif fallo == "extra": datos["extra.py"] = b"not in git"
        elif fallo == "traversal": datos["../../fuera.py"] = b"unsafe"
    red = servidor(tree_changes=arbol, zip_changes=archivo, truncate=fallo == "truncado")
    with pytest.raises(F.ErrorFuentes):
        F.sincronizar(VERSION, abrir=red)
    raiz = instalacion / "fuentes_oficiales"
    assert not raiz.exists() or not list(raiz.iterdir())
    assert list((instalacion / "source").iterdir()) == [instalacion / "source/mis_cambios.py"]


def test_fuentes_cancelar_despues_de_verificar_no_publica_ni_pierde_codigo(instalacion):
    cancelada = False
    def progreso(texto):
        nonlocal cancelada
        if texto.startswith("Verificando fuentes"):
            cancelada = True
    with pytest.raises(F.A.Cancelado):
        F.sincronizar(VERSION, abrir=servidor(), cancelado=lambda: cancelada, progreso=progreso)
    assert not list((instalacion / "fuentes_oficiales").iterdir())
    assert (instalacion / "source/mis_cambios.py").is_file()


def test_fuentes_version_invalida_y_redireccion_ajena_no_se_usan(instalacion):
    red = servidor()
    with pytest.raises(F.ErrorFuentes):
        F.sincronizar("../../main", abrir=red)
    assert not red.pedidos
    class Ajena(io.BytesIO):
        def geturl(self): return "https://otro.example/repo"
    with pytest.raises(F.ErrorFuentes):
        F.sincronizar(VERSION, abrir=lambda u: Ajena(b"{}"))
    assert not (instalacion / "fuentes_oficiales").exists()


def test_fuentes_no_importa_el_codigo_descargado(instalacion):
    marca = instalacion / "ejecutado.txt"
    archivos = dict(ARCHIVOS)
    archivos["setup.py"] = ("from pathlib import Path\nPath(" + repr(str(marca)) + ").write_text('no')\n").encode()
    archivos["juego/__init__.py"] = b"VERSION = '1.8.2'\nraise RuntimeError('This source must never be imported')\n"
    r = F.sincronizar(VERSION, abrir=servidor(archivos))
    assert (Path(r["path"]) / "source/setup.py").is_file() and not marca.exists()


def test_fuentes_opcion_apagada_y_tarea_despues_de_juego_componentes(robot, monkeypatch, _edicion_oficial):
    assert config.POR_DEFECTO["fuentes_auto"] is False
    p, app = robot.nueva_partida(), robot.app
    app.cfg["fuentes_auto"] = True
    app.fuentes_pendientes = True
    abiertos = []
    monkeypatch.setattr(F, "abrir_menu", lambda a: abiertos.append(a))
    F.paso(app)
    assert not abiertos
    app.abrir(Menu(app, "Pausa", [Opcion("Continuar", ayuda="Volver al juego.")]))
    for clave, valor in (("act_comprobando", True), ("act_aviso", object()), ("comp_aviso", 1), ("enlace", object())):
        setattr(app, clave, valor)
        F.paso(app)
        assert not abiertos
        setattr(app, clave, False if clave == "act_comprobando" else 0 if clave == "comp_aviso" else None)
    p.red = SimpleNamespace(conectado=True)
    F.paso(app)
    assert not abiertos
    p.red = None
    F.paso(app)
    assert abiertos == [app]
    app.cfg["fuentes_auto"] = False
    F.paso(app)
    assert abiertos == [app]


def test_fuentes_tarea_error_visible_y_reintento_cancelable(robot, monkeypatch, _edicion_oficial):
    app = robot.app
    def fallo(**kw):
        raise F.ErrorFuentes("Etiqueta no disponible")
    monkeypatch.setattr(F, "sincronizar", fallo)
    F.abrir_menu(app)
    tarea = app.pila[-1]
    assert isinstance(tarea, MA.Tarea) and tarea.pausa_mundo
    robot.frames(1)
    assert app.fuentes_error == "Etiqueta no disponible" and "reintentarlo" in robot.dicho()
    assert app.fuentes_tarea is None
    def cancelar(**kw):
        assert kw["cancelado"]()
        raise F.A.Cancelado("Cancelado.")
    monkeypatch.setattr(F, "sincronizar", cancelar)
    F.abrir_menu(app)
    robot.tecla(pygame.K_ESCAPE)
    robot.frames(1)
    assert app.fuentes_error == "Cancelado." and app.fuentes_tarea is None


def test_fuentes_recibo_y_codigo_manipulados_no_suplanta_el_git_oficial(instalacion):
    red = servidor()
    inicial = Path(F.sincronizar(VERSION, abrir=red)["path"])
    p = inicial / "source/README.md"
    nuevo = b"pretend this is official\n"
    p.write_bytes(nuevo)
    recibo = json.loads((inicial / F.RECIBO).read_text(encoding="utf-8"))
    recibo["files"]["README.md"] = dict(size=len(nuevo), git_blob=blob(nuevo), sha256=hashlib.sha256(nuevo).hexdigest())
    (inicial / F.RECIBO).write_text(json.dumps(recibo))
    r = F.sincronizar(VERSION, abrir=red)
    assert not r["reused"] and Path(r["path"]) != inicial
    assert p.read_bytes() == nuevo
    assert (Path(r["path"]) / "source/README.md").read_bytes() == ARCHIVOS["README.md"]


@pytest.mark.parametrize("contenido", (b"VERSION = '1.9.0'\n", b"VERSION = str('1.8.2')\n", b"VERSION = '1.8.2'\nVERSION = '1.9.0'\n"))
def test_fuentes_version_del_codigo_tiene_que_ser_literal_y_coincidir(instalacion, contenido):
    archivos = dict(ARCHIVOS, **{"juego/__init__.py": contenido})
    with pytest.raises(F.ErrorFuentes):
        F.sincronizar(VERSION, abrir=servidor(archivos))
    assert not list((instalacion / "fuentes_oficiales").iterdir())


def test_fuentes_guardadas_no_generan_descarga_en_cada_arranque(instalacion):
    version = F.VERSION
    resultado = F.sincronizar(version, abrir=servidor(version=version))
    cfg = {"fuentes_auto": True, "fuentes_version": version, "fuentes_ruta": resultado["path"]}
    app = SimpleNamespace(cfg=cfg)
    assert not F.pendiente(app)
    cfg["fuentes_version"] = "1.8.1"
    assert F.pendiente(app)
    cfg["fuentes_version"] = version
    (Path(resultado["path"]) / "source/main.py").unlink()
    assert F.pendiente(app)
    cfg["fuentes_auto"] = False
    assert not F.pendiente(app)


@pytest.mark.parametrize("url", ("https://api.github.com/repos/other/Repo/git/tree/a", "https://codeload.github.com/other/Repo/zip/a",
                                 "https://user:pass@api.github.com/repos/hxebolax/PuertoBravo/git/a",
                                 "https://api.github.com:444/repos/hxebolax/PuertoBravo/git/a"))
def test_fuentes_no_acepta_otra_cuenta_credenciales_o_puertos(instalacion, url):
    class Respuesta(io.BytesIO):
        def geturl(self): return url
    with pytest.raises(F.ErrorFuentes):
        F.sincronizar(VERSION, abrir=lambda u: Respuesta(b"{}"))
    assert not (instalacion / "fuentes_oficiales").exists()
