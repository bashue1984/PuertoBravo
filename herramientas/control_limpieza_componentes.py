"""Controles deliberados del inventario, solo en la rama diagnóstica."""
from pathlib import Path
import subprocess
import sys

ruta = Path("herramientas/comprobar_limpio.py")
original = ruta.read_bytes()
texto = original.decode("utf-8")
casos = [
    ("bytes",
     'if huella != ficha["sha256"]:',
     'if False:',
     "test_mod_alterado_con_cifrado_valido_no_se_admite"),
    ("inventario",
     "or nombre in incluidos):",
     'or nombre in incluidos or nombre.endswith(".pbm")):',
     "test_archivo_no_inventariado_sigue_siendo_personal[privado.pbm]"),
]
for nombre, antes, despues, caso in casos:
    assert texto.count(antes) == 1, nombre
    try:
        ruta.write_text(texto.replace(antes, despues), encoding="utf-8")
        r = subprocess.run([sys.executable, "-m", "pytest",
            "pruebas/test_limpieza_componentes.py::" + caso, "-q", "--tb=short"],
            capture_output=True, text=True, encoding="utf-8")
        print(r.stdout, r.stderr)
        assert r.returncode == 1 and "1 failed" in r.stdout and ("AssertionError" in r.stdout or "E   assert " in r.stdout), nombre
        print("CONTROL_DETECTADO", nombre)
    finally:
        ruta.write_bytes(original)
assert ruta.read_bytes() == original
subprocess.run([sys.executable, "-m", "pytest", "pruebas/test_limpieza_componentes.py",
                "-q", "--tb=short"], check=True)
