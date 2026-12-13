"""Comprueba que las acciones retenidas no atraviesen el cierre del menú."""
from pathlib import Path
import subprocess
import sys

ruta = Path("juego/patrimonio_epocas.py")
original = ruta.read_text(encoding="utf-8")
firme = "if not actual() or not p.app.pila or p.app.pila[-1] is not m:"
assert original.count(firme) == 1
try:
    ruta.write_text(original.replace(firme, "if not actual():"), encoding="utf-8")
    resultado = subprocess.run([sys.executable, "-m", "pytest",
        "pruebas/test_patrimonio_epocas.py", "-q", "--tb=short",
        "-k", "callback_de_gestion_cerrada_o_cubierta"])
    assert resultado.returncode == 1, resultado.returncode
    print("CONTROL DETECTADO: acción de menú retirado", flush=True)
finally:
    ruta.write_text(original, encoding="utf-8")
subprocess.run([sys.executable, "-m", "pytest", "pruebas/test_patrimonio_epocas.py",
    "-q", "--tb=short", "-k", "callback_de_gestion_cerrada_o_cubierta or muebles_hijos"], check=True)
