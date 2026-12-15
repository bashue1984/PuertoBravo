"""La admisión no cobra y la caja sí utiliza el cobro nativo."""
import os
import subprocess
import sys

os.environ.setdefault("PUERTOBRAVO_IDIOMA", "es")
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

CONTROLES = [
    ("no cobra en la puerta exterior", "from juego.caja_clientes import CajaClientes\nCajaClientes.admitir = lambda *a: False"),
    ("la caja cobra realmente", "from juego.caja_clientes import CajaClientes\nCajaClientes.cobrar = lambda *a: True"),
]

if __name__ == "__main__":
    for nombre, cambio in CONTROLES:
        codigo = (cambio + "\nimport pytest\nraise SystemExit(pytest.main("
                  + repr(["pruebas/test_caja_clientes.py", "-k", "sin_trucos_cuerpo_real", "-q"]) + "))")
        resultado = subprocess.run([sys.executable, "-c", codigo], check=False)
        if resultado.returncode != 1:
            raise SystemExit(f"El control negativo {nombre} debe detectar la regresión, no pasar ni fallar en la recogida.")
        print(f"Regresión detectada: {nombre}. El siguiente control usa un proceso nuevo.")
