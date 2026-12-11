"""Comprueba que el menú exige revisar un precio cambiado antes de pagar."""
import subprocess
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[2]
path = root / "juego/menus_comercio_local.py"
original = path.read_bytes()
needle = 'if actual is None or actual["precio"] != precio:'
source = original.decode("utf-8")
assert source.count(needle) == 1
try:
    path.write_text(source.replace(needle, "if actual is None:"), encoding="utf-8")
    result = subprocess.run([sys.executable, "-m", "pytest",
        "pruebas/test_menus_comercio_local.py::test_cambiar_precio_exige_revisar_antes_de_pagar", "-q"], cwd=root, text=True, encoding="utf-8", errors="replace",
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    print(result.stdout)
    if result.returncode != 1 or "AssertionError" not in result.stdout or "FAILED pruebas/test_menus_comercio_local.py::test_cambiar_precio_exige_revisar_antes_de_pagar" not in result.stdout:
        raise SystemExit(f"Expected one meaningful assertion failure, got {result.returncode}")
    print("PASS: removing displayed-price reconfirmation is detected.")
finally:
    path.write_bytes(original)
