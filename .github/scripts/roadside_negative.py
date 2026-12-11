"""Temporary proof that roadside native purchase tests detect missing stock debit."""
from pathlib import Path
import subprocess
import sys

root = Path(__file__).resolve().parents[2]
path = root / "juego/comercio_local.py"
original = path.read_bytes()
needle = b'almacen["stock"][item] -= cantidad'
assert original.count(needle) == 1
try:
    path.write_bytes(original.replace(needle, b'almacen["stock"][item] -= 0'))
    result = subprocess.run(
        [sys.executable, "-m", "pytest", "pruebas/test_comercio_carretera.py",
         "-q", "-k", "test_cuatro_comercios_venden_lotes_reales_sin_consumo_ni_duplicacion"],
        cwd=root, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8")
    print(result.stdout[-14000:])
    assert result.returncode == 1, result.returncode
    assert "4 failed" in result.stdout and "4 error" not in result.stdout
    assert "assert 24 == 23" in result.stdout
    print("NEGATIVE CONTROL PASSED: all four native purchases detect the missing stock debit.")
finally:
    path.write_bytes(original)
assert path.read_bytes() == original
