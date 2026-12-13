"""Tres fallos deliberados deben ser detectados por los recorridos nativos."""
import os
import subprocess
import sys

os.environ.setdefault("PUERTOBRAVO_IDIOMA", "es")
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

CONTROLES = [
    ("tope", "from juego import favores_prision as F\nF.restantes=lambda *a:10**9",
     "test_credito_no_supera_condena_y_salida_usa_proceso_nativo"),
    ("fraccion", "from juego import favores_prision as F\nF.credito=lambda d:F.Fraction(0)",
     "test_fracciones_sobreviven_guardado_y_dividir_donacion_no_pierde_dias"),
    ("contexto", "from juego import favores_prision as F\nF.Contexto.vigente=lambda *a:True",
     "test_confirmacion_obsoleta_no_paga_ni_descuenta[ingreso]"),
]

if __name__ == "__main__":
    for nombre, cambio, caso in CONTROLES:
        codigo = cambio + "\nimport pytest\nraise SystemExit(pytest.main(" + repr(
            ["pruebas/test_favores_prision.py::" + caso, "-q"]) + "))"
        resultado = subprocess.run([sys.executable, "-c", codigo], check=False)
        if resultado.returncode != 1:
            raise SystemExit("El fallo deliberado " + nombre + " debe provocar una aserción, no pasar ni fallar al importar.")
        print("Regresión detectada: " + nombre)
