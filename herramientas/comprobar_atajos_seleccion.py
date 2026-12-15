"""La selección compartida debe detectar sustituciones y pérdidas de caducidad."""
import os
import subprocess
import sys

os.environ.setdefault("PUERTOBRAVO_IDIOMA", "es")
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

CONTROLES = [
    ("objetivo", "from juego import target_conversion as T\nT.solicitado=lambda p:p.objetivo",
     "test_conversion_sigue_eleccion_real_a_pie_o_a_bordo[True-persona-tab]"),
    ("caducada", "from juego import seleccion_robo as S\noriginal=S.estado\ndef perder(p):\n elegido,o=original(p)\n return (False,None) if elegido and o is None else (elegido,o)\nS.estado=perder",
     "test_seleccion_caducada_nunca_usa_vehiculo_ni_gps_alternativos[retirado-venta]"),
]

if __name__ == "__main__":
    for nombre, cambio, caso in CONTROLES:
        codigo = cambio + "\nimport pytest\nraise SystemExit(pytest.main(" + repr(
            ["pruebas/test_atajos_seleccion.py::" + caso, "-q"]) + "))"
        resultado = subprocess.run([sys.executable, "-c", codigo], check=False)
        if resultado.returncode != 1:
            raise SystemExit("El fallo deliberado " + nombre + " debe causar una aserción, no pasar ni fallar al importar.")
        print("Regresión detectada: " + nombre)
