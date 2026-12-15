"""Controles negativos: caja real, distancia y mobiliario sólido."""
import os
import subprocess
import sys

os.environ.setdefault("PUERTOBRAVO_IDIOMA", "es")
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

CONTROLES = [
    ("la caja entrega y cobra realmente", "from juego.compra import Compra\nCompra.comprar_productos = lambda *a, **k: True",
     "recorrido_real_estante_caja"),
    ("un callback remoto no cobra", "from juego.interior_compra import Compras\nCompras._cerca = lambda *a: True",
     "caja_revalida_callback and distancia"),
    ("los muebles bloquean la marcha", "from juego.plano_interior import Plano\nPlano.transitable = lambda self,x,y: 38 <= x <= 62 and 38 <= y <= 62",
     "mueble_bloquea_marcha_nativa"),
]

if __name__ == "__main__":
    for nombre, cambio, seleccion in CONTROLES:
        codigo = (cambio + "\nimport pytest\nraise SystemExit(pytest.main("
                  + repr(["pruebas/test_interiores_fisicos.py", "-k", seleccion, "-q"]) + "))")
        resultado = subprocess.run([sys.executable, "-c", codigo], check=False)
        if resultado.returncode != 1:
            raise SystemExit(f"El control negativo {nombre} debe detectar la regresión, no pasar ni fallar en la recogida.")
        print(f"Regresión detectada: {nombre}. El siguiente control usa un proceso nuevo.")
