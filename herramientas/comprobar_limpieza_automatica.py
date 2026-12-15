"""Cada defecto temporal debe hacer fallar la prueba de comportamiento correspondiente."""
import os
import subprocess
import sys

os.environ.setdefault("PUERTOBRAVO_IDIOMA", "es")
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

CONTROLES = [
    ("sin recogida inmediata", "from juego import limpieza as L\nL._automatica = lambda p: False",
     "test_la_lonja_paga_la_bahia_completa_desde_tierra_una_sola_vez"),
    ("borrar navegación", "from juego.limpieza import Limpieza\noriginal = Limpieza._limpieza_recoger\ndef borrar(p, *args):\n original(p, *args)\n p.gps = None\nLimpieza._limpieza_recoger = borrar",
     "test_voluntariado_en_el_rio_sin_cobrar_ni_interrumpir_otro_servicio"),
]

if __name__ == "__main__":
    for nombre, cambio, caso in CONTROLES:
        args = ["pruebas/test_limpieza_automatica.py::" + caso, "-q", "--tb=short", "--color=no"]
        codigo = cambio + "\nimport pytest\nraise SystemExit(pytest.main(" + repr(args) + "))"
        resultado = subprocess.run([sys.executable, "-c", codigo], check=False, stdout=subprocess.PIPE,
                                   stderr=subprocess.STDOUT, encoding="utf-8", errors="replace",
                                   env=dict(os.environ, PYTHONIOENCODING="utf-8"))
        if resultado.returncode != 1 or "assert " not in resultado.stdout or "1 failed" not in resultado.stdout:
            print(resultado.stdout)
            raise SystemExit("El fallo deliberado " + nombre + " debe provocar una aserción.")
        print("Regresión detectada: " + nombre)
