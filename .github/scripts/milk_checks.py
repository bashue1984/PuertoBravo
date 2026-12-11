"""Temporary native English check and deliberate household-money defect."""
from pathlib import Path
import subprocess
import json
import sys
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from herramientas import candidato_ci as C

lot = ROOT / "traduccion/en/hechos/lote_ci_fragmentos.json"
assert not lot.exists()
C.write_json(lot, C.translation_pairs(ROOT))
subprocess.run([sys.executable, "herramientas/i18n/extraer.py"], cwd=ROOT, check=True)
fusion = subprocess.run([sys.executable, "herramientas/i18n/fusionar.py", "--instalar", "--estricto"], cwd=ROOT)
if fusion.returncode:
    origen = json.loads((ROOT / "traduccion/origen.json").read_text(encoding="utf-8"))
    ingles = json.loads((ROOT / "traduccion/en/en.json").read_text(encoding="utf-8"))["textos"]
    print("MISSING_ENGLISH " + json.dumps([x for x in origen if not ingles.get(x)], ensure_ascii=False), flush=True)
    raise SystemExit(fusion.returncode)

path = ROOT / "juego/reparto_leche.py"
original = path.read_bytes()
needle = 'libro["clientes"][l.id] -= total'
text = original.decode("utf-8")
assert text.count(needle) == 1
try:
    path.write_text(text.replace(needle, 'libro["clientes"][l.id] -= 0'), encoding="utf-8")
    result = subprocess.run([sys.executable, "-m", "pytest", "pruebas/test_reparto_leche.py",
                             "-q", "-k", "ronda_real_compra"], cwd=ROOT, capture_output=True, text=True)
    print(result.stdout)
    print(result.stderr)
    assert result.returncode == 1
    assert "FAILED pruebas/test_reparto_leche.py::test_ronda_real_compra" in result.stdout
    assert "clientes" in result.stdout and "AssertionError" in result.stdout
    print("NEGATIVE_CONTROL: omitted household debit was detected")
finally:
    path.write_bytes(original)
assert path.read_bytes() == original
