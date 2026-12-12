"""Diagnóstico temporal de consumo y de la pila de menús."""
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
patron = re.compile(r"def .*comer|def .*beber|def tomar|def consumir|hambre.*(?:<|>=)|sed.*(?:<|>=)|no tienes hambre|no tienes sed|\.tomar\(|ha_bebido|comer_lote|consumir_producto", re.I)
for ruta in sorted((RAIZ / "juego").glob("*.py")):
    lineas = ruta.read_text(encoding="utf-8").splitlines()
    for n, linea in enumerate(lineas):
        if patron.search(linea):
            print(f"{ruta.relative_to(RAIZ)}:{n + 1}: {linea.strip()}")
print("FIN DEL INVENTARIO", flush=True)

import pytest

class Pila:
    def pytest_runtest_setup(self, item):
        modulo = sys.modules.get("test_ronda")
        if modulo is None or getattr(modulo.Ronda, "_diagnostico_pila", False):
            return
        original = modulo.Ronda.volver_a
        def volver(self, base):
            antes = [(type(p).__name__, str(getattr(p, "titulo", "")), id(p)) for p in self.app.pila]
            valor = original(self, base)
            if not valor:
                print("RETORNO FALLIDO", {"base": id(base), "antes": antes, "despues": [
                    (type(p).__name__, str(getattr(p, "titulo", "")), id(p)) for p in self.app.pila]}, flush=True)
            return valor
        modulo.Ronda.volver_a = volver
        modulo.Ronda._diagnostico_pila = True
raise SystemExit(pytest.main(["pruebas/en_ronda.py", "-q", "-s", "--tb=short", "-k", "lugares"], plugins=[Pila()]))
