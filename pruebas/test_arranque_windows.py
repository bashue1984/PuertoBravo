"""El proceso de pruebas ya ha cargado App. El lanzador comienza en un intérprete limpio."""
from pathlib import Path
import subprocess
import sys


def test_importaciones_del_arranque_windows():
    # Reproducir el orden de main.ya_abierto sin abrir el cerrojo ni mostrar ventanas.
    codigo = """
from juego import componentes_reinicio, enlinea
enlinea.varias_instancias()
from juego import procesador, registro
from juego.app import App
"""
    proceso = subprocess.run([sys.executable, "-B", "-O", "-c", codigo],
                             cwd=Path(__file__).resolve().parents[1], capture_output=True, timeout=120)
    assert proceso.returncode == 0, proceso.stderr.decode(errors="replace")
