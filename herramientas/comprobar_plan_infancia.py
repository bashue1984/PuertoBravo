"""Cada defecto temporal debe hacer fallar la prueba de comportamiento correspondiente."""
import os
import subprocess
import sys

os.environ.setdefault("PUERTOBRAVO_IDIOMA", "es")
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

CONTROLES = [
    ("ritmo único", "from juego import infancia_rutina as R\nR.ritmo = lambda s: 1",
     "test_dos_modalidades_y_salto_sin_ausencia"),
    ("beca sin requisitos", "from juego import menus_plan_infancia as M\nM._beca = lambda s, c: True",
     "test_beca_exige_asistencia_y_renta_y_se_pierde_al_suspender"),
    ("aprobar sin responder bien", "from juego.universidad import Universidad\nUniversidad.uni_nota = lambda *args: 10",
     "test_beca_exige_asistencia_y_renta_y_se_pierde_al_suspender"),
]

if __name__ == "__main__":
    for nombre, cambio, caso in CONTROLES:
        args = ["pruebas/test_plan_infancia.py::" + caso, "-q", "--tb=short", "--color=no"]
        codigo = cambio + "\nimport pytest\nraise SystemExit(pytest.main(" + repr(args) + "))"
        resultado = subprocess.run([sys.executable, "-c", codigo], check=False, stdout=subprocess.PIPE,
                                   stderr=subprocess.STDOUT, encoding="utf-8", errors="replace",
                                   env=dict(os.environ, PYTHONIOENCODING="utf-8"))
        if resultado.returncode != 1 or "assert " not in resultado.stdout or "1 failed" not in resultado.stdout:
            print(resultado.stdout)
            raise SystemExit("El fallo deliberado " + nombre + " debe provocar una aserción.")
        print("Regresión detectada: " + nombre)
