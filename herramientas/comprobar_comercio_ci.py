"""Controles negativos aislados de existencias, recibos y presencia física."""
import os
from pathlib import Path
import subprocess
import sys

os.environ["PUERTOBRAVO_IDIOMA"] = "es"
RAIZ = Path(__file__).resolve().parents[1]
archivo = RAIZ / "juego/comercio_local.py"
original = archivo.read_bytes()
texto = original.decode("utf-8")
casos = [
    ("recibo", 'return copy.deepcopy(r["resultado"]) if r.get("firma") == firma else _resultado("pedido")',
     'return None', "test_llevar_conserva_lotes_caducidad_y_cobra_una_vez"),
    ("contexto", 'and coincide() and self._aqui(l))', 'and coincide())',
     "test_callback_obsoleto_no_toca_dinero_ni_mercancia and lejos"),
    ("mesa", 'return bool(e and e["estado"] == "servido" and e["servicio"] == servicio)',
     'return True', "test_mesa_exige_certificado_nativo_no_solo_permiso_true"),
]
try:
    for nombre, antes, despues, seleccion in casos:
        assert texto.count(antes) == 1, nombre
        archivo.write_text(texto.replace(antes, despues), encoding="utf-8")
        r = subprocess.run([sys.executable, "herramientas/probar_rapido.py", "pruebas/test_comercio_local.py",
                            "-n", "1", "-k", seleccion], cwd=RAIZ, text=True, encoding="utf-8",
                           errors="replace", stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        print(r.stdout, flush=True)
        assert r.returncode == 1 and "1 fallidas" in r.stdout and "AssertionError" in r.stdout, nombre
        print("CONTROL NEGATIVO DETECTADO:", nombre, flush=True)
finally:
    archivo.write_bytes(original)
