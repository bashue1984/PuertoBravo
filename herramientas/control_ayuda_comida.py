"""Controles deliberados de ayuda y autorización, solo en esta revisión."""
from pathlib import Path
import subprocess
import sys

ruta = Path("juego/comida_peligrosa.py")
original = ruta.read_text(encoding="utf-8")
casos = [
    ("ayuda",
     '                               ayuda=tr("Esta ración se ha gastado o movido. No puedes actuar sobre ella desde aquí; pulsa Escape y elige otro lote del inventario."))]',
     '                               ayuda=None)]',
     ["pruebas/test_comida_peligrosa.py::test_denegaciones_se_oyen_y_menu_ingles_tiene_ayuda"]),
    ("sin_autorizacion",
     '        if not isinstance(dato, tuple) or len(dato) != 2 or dato[0] is not q:\n            return False',
     '        if not isinstance(dato, tuple) or len(dato) != 2 or dato[0] is not q:\n            return True',
     ["pruebas/test_infancia_guardas.py", "-k", "las_acciones_adultas_no_tocan_el_mundo"]),
]
for nombre, antes, despues, seleccion in casos:
    assert original.count(antes) == 1, nombre
    try:
        ruta.write_text(original.replace(antes, despues), encoding="utf-8")
        r = subprocess.run([sys.executable, "-m", "pytest", *seleccion, "-q", "--tb=short"],
                           capture_output=True, text=True, encoding="utf-8")
        print(r.stdout, r.stderr)
        assert r.returncode == 1 and "failed" in r.stdout and ("AssertionError" in r.stdout or "E   assert " in r.stdout), nombre
        print("CONTROL_DETECTADO", nombre)
    finally:
        ruta.write_text(original, encoding="utf-8")
subprocess.run([sys.executable, "-m", "pytest", "pruebas/test_infancia_guardas.py",
                "pruebas/test_comida_peligrosa.py::test_denegaciones_se_oyen_y_menu_ingles_tiene_ayuda",
                "-q", "--tb=short"], check=True)
