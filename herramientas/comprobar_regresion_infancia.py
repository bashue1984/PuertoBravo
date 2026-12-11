"""Comprueba que las regresiones de infancia detectan una guarda de combate rota."""
import os
import subprocess
import sys

os.environ.setdefault("PUERTOBRAVO_IDIOMA", "es")
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

codigo = """
from juego import combate
combate.infancia_activa = lambda p: False
import pytest
raise SystemExit(pytest.main(["pruebas/test_infancia_guardas.py", "-k", "ataque_base", "-q"]))
"""
if __name__ == "__main__":
    resultado = subprocess.run([sys.executable, "-c", codigo], check=False)
    if resultado.returncode != 1:
        raise SystemExit("El control negativo debe fallar por la regresión, no pasar ni fallar al recoger las pruebas.")
    print("La guarda rota fue detectada; las pruebas normales usan un proceso nuevo.")
