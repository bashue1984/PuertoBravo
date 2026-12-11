"""La ficha distribuida no revela rutas de compilación ni cambia NumPy."""
import copy
import importlib.util
import json
import marshal
from pathlib import Path
import shutil
import subprocess
import sys

import numpy
import pytest

from herramientas import comprobar_limpio, portabilidad_numpy as P


def _fuente(ruta):
    deps = {nombre: {"name": "scipy-openblas", "found": True, "version": "0.3",
                     "include directory": ruta + "/include", "lib directory": ruta + "/lib",
                     "pc file directory": ruta + "/pkgconfig",
                     "openblas configuration": "USE64BITINT DYNAMIC_ARCH"}
            for nombre in ("blas", "lapack")}
    config = {"Compilers": {"c": {"commands": "cl", "version": "19"}},
              "Build Dependencies": deps, "Python Information": {"path": ruta + "/python.exe", "version": "3.15"},
              "Machine Information": {"host": {"cpu": "x86_64"}},
              "SIMD Extensions": {"baseline": ["SSE2"], "found": ["AVX2"]}}
    return ("def _cleanup(x):\n    return x\nCONFIG = _cleanup(" + repr(config) + ")\n"
            "def show_config(mode='dicts'):\n    return CONFIG\n"
            "def calcular(x):\n    return x * 7\n")


def _crear(tmp_path, texto):
    raiz = tmp_path / "runtime"
    destino = raiz / "lib/numpy/__config__.pyc"
    destino.parent.mkdir(parents=True)
    fuente = tmp_path / "config.py"
    fuente.write_text(texto, encoding="utf-8")
    codigo = compile(texto, P.NOMBRE, "exec", optimize=1)
    destino.write_bytes(importlib.util.MAGIC_NUMBER + bytes(12) + marshal.dumps(codigo))
    return raiz, destino, fuente


def _cargar(destino):
    contexto = {}
    exec(marshal.loads(destino.read_bytes()[16:]), contexto)
    return contexto


def test_sanea_solo_las_siete_rutas_y_conserva_config_codigo_e_idempotencia(tmp_path):
    privado = str(Path(comprobar_limpio.__file__).resolve().parent.parent)
    texto = _fuente(privado)
    raiz, destino, fuente = _crear(tmp_path, texto)
    antes = copy.deepcopy(_cargar(destino)["CONFIG"])
    assert comprobar_limpio.rutas_de_este_equipo(raiz)
    cambios = P.sanear(raiz, fuente)
    assert len(cambios) == 7
    assert not comprobar_limpio.rutas_de_este_equipo(raiz)
    despues = _cargar(destino)
    esperado = copy.deepcopy(antes)
    esperado["Python Information"]["path"] = "python.exe"
    for datos in esperado["Build Dependencies"].values():
        datos.update({"include directory": "include", "lib directory": "lib",
                      "pc file directory": "pkgconfig"})
    assert despues["CONFIG"] == esperado
    assert despues["show_config"]() == esperado and despues["calcular"](6) == 42
    primera = destino.read_bytes()
    P.sanear(raiz, fuente)
    assert destino.read_bytes() == primera
    assert fuente.read_text(encoding="utf-8") == texto


def test_otro_literal_privado_se_conserva_y_el_comprobador_lo_rechaza(tmp_path):
    privado = str(Path(comprobar_limpio.__file__).resolve().parent.parent)
    raiz, destino, fuente = _crear(tmp_path, _fuente(privado) + "NO_METADATA = " + repr(privado) + "\n")
    P.sanear(raiz, fuente)
    assert _cargar(destino)["NO_METADATA"] == privado
    assert comprobar_limpio.rutas_de_este_equipo(raiz)


@pytest.mark.parametrize("ruta", [r"C:\Users\equipo\construccion", "/home/equipo/construccion",
                                 r"\\servidor\compartido\construccion"])
def test_rutas_absolutas_de_otros_equipos_tambien_quedan_portables(tmp_path, ruta):
    raiz, destino, fuente = _crear(tmp_path, _fuente(ruta))
    assert len(P.sanear(raiz, fuente)) == 7
    assert _cargar(destino)["CONFIG"]["Python Information"]["path"] == "python.exe"


@pytest.mark.parametrize("cambio", ["cabecera", "codigo", "campo", "asignacion"])
def test_formato_incompatible_falla_sin_reescribir(tmp_path, cambio):
    raiz, destino, fuente = _crear(tmp_path, _fuente("C:/equipo"))
    if cambio == "cabecera":
        destino.write_bytes(b"????" + destino.read_bytes()[4:])
    elif cambio == "codigo":
        fuente.write_text(_fuente("C:/otro") + "ALTERADO = True\n", encoding="utf-8")
    elif cambio == "campo":
        fuente.write_text(_fuente("C:/equipo").replace("'path':", "'otra':"), encoding="utf-8")
    else:
        fuente.write_text("CONFIG = {}\n", encoding="utf-8")
    antes = destino.read_bytes()
    with pytest.raises(ValueError):
        P.sanear(raiz, fuente)
    assert destino.read_bytes() == antes


def test_numpy_real_se_importa_desde_la_copia_saneada_y_calcula(tmp_path):
    instalada = Path(numpy.__file__).parent
    fuente = instalada / "__config__.py"
    texto = fuente.read_text(encoding="utf-8")
    raiz, destino, copia_fuente = _crear(tmp_path, texto)
    # La prueba usa los mismos binarios de la rueda, sin cambiar ninguno.
    shutil.copytree(instalada, destino.parent, dirs_exist_ok=True,
                    ignore=shutil.ignore_patterns("__pycache__", "tests", "f2py"))
    libs = instalada.parent / "numpy.libs"
    if libs.exists():
        shutil.copytree(libs, raiz / "lib/numpy.libs")
    (destino.parent / "__config__.py").unlink()
    P.sanear(raiz, copia_fuente)
    assert not comprobar_limpio.rutas_de_este_equipo(raiz)
    codigo = (
        "import sys,json,pathlib; base=pathlib.Path(sys.argv[1]).resolve();"
        "sys.path.insert(0,str(base)); import numpy as n; import numpy.__config__ as c;"
        "assert pathlib.Path(n.__file__).resolve().is_relative_to(base);"
        "assert pathlib.Path(c.__file__).resolve()==base/'numpy/__config__.pyc';"
        "a=n.arange(10,dtype='f4'); assert float(a.sum())==45.0;"
        "assert (n.array([[1.,2.],[3.,4.]]) @ n.array([2.,1.])).tolist()==[4.,10.];"
        "print(json.dumps({'version':n.__version__,'config':n.show_config(mode='dicts')}))"
    )
    r = subprocess.run([sys.executable, "-I", "-B", "-c", codigo, str(raiz / "lib")],
                       capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stdout + r.stderr
    recibido = json.loads(r.stdout)
    esperado = copy.deepcopy(numpy.show_config(mode="dicts"))
    esperado["Python Information"]["path"] = "python.exe"
    for datos in esperado["Build Dependencies"].values():
        for campo in P.DIRECTORIOS:
            if campo in datos:
                datos[campo] = Path(datos[campo].replace("\\", "/")).name
    assert recibido == {"version": numpy.__version__, "config": esperado}
