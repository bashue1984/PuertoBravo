"""Las ayudas F1 se prueban en procesos ingleses desde el arranque real."""
import os
from pathlib import Path
import subprocess
import sys

import pytest

RAIZ = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize("caso, cantidad", [("opciones_f1", 1), ("trucos_f1", 1), ("control_negativo_f1", 4)])
def test_ayuda_f1_ingles_por_teclado(caso, cantidad):
    env = dict(os.environ, PUERTOBRAVO_IDIOMA="en", PYTHONIOENCODING="utf-8")
    resultado = subprocess.run(
        [sys.executable, "-m", "pytest", "pruebas/en_ayuda_opciones.py", "-q", "-s",
         "-p", "no:cacheprovider", "-k", caso],
        cwd=RAIZ, env=env, capture_output=True, text=True, encoding="utf-8", timeout=600)
    print(resultado.stdout)
    assert resultado.returncode == 0, resultado.stdout[-9000:] + resultado.stderr[-2000:]
    assert f"{cantidad} passed" in resultado.stdout, resultado.stdout[-9000:]
