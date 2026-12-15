"""Controles deliberados de herencia, retención del núcleo y compraventa."""
import os
import subprocess
import sys

os.environ.setdefault("PUERTOBRAVO_IDIOMA", "es")
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

CONTROLES = [
    ("entrega real del título", "from juego.herencias_hogares import HerenciasHogares\nHerenciasHogares._entregar = lambda *a, **k: False",
     "primera_muerte_conserva"),
    ("patrimonio del núcleo", "from juego import nucleo_estado as NE\nNE.estate = lambda *a, **k: False",
     "nucleo_conserva_titulo_tras_muerte"),
    ("título frente a compraventa", "from juego.herencias_hogares import HerenciasHogares\nHerenciasHogares.ajena = lambda *a, **k: False",
     "compra_remota_y_snapshot"),
]
if __name__ == "__main__":
    for nombre, cambio, seleccion in CONTROLES:
        codigo = (cambio + "\nimport pytest\nraise SystemExit(pytest.main("
                  + repr(["pruebas/test_herencias_hogares.py", "-k", seleccion, "-q"]) + "))")
        resultado = subprocess.run([sys.executable, "-c", codigo], check=False)
        if resultado.returncode != 1:
            raise SystemExit(f"El control negativo {nombre} debe fallar por la regresión, no pasar ni fallar en la recogida.")
        print(f"Regresión detectada: {nombre}. El siguiente control usa un proceso nuevo.")
