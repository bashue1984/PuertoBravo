"""Las consultas del comercio y la documentación arrancan en procesos limpios."""
import os
from pathlib import Path
import subprocess
import sys

import pytest


RAIZ = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize("codigo", [
    "import sys; from juego import areas_catalogo; assert 'juego.areas_servicio' not in sys.modules",
    "import sys; from juego import comercio_catalogo; assert 'juego.areas_servicio' not in sys.modules; "
    "assert 'juego.ciclo_vida' not in sys.modules",
    "from herramientas import generar_datos; assert callable(generar_datos.generar_docs)",
])
def test_catalogos_y_generador_arrancan_sin_precargar_partida(codigo):
    entorno = dict(os.environ, PUERTOBRAVO_IDIOMA="es")
    resultado = subprocess.run([sys.executable, "-c", codigo], cwd=RAIZ, env=entorno,
                               capture_output=True, text=True, encoding="utf-8", timeout=90)
    assert resultado.returncode == 0, resultado.stdout + resultado.stderr


def test_las_consultas_reexportadas_son_las_mismas():
    from juego import areas_catalogo, areas_servicio, comercio_catalogo
    assert comercio_catalogo.areas_catalogo is areas_catalogo
    for nombre in ("filas", "area", "negocio", "es_oficio"):
        assert getattr(areas_servicio, nombre) is getattr(areas_catalogo, nombre)
