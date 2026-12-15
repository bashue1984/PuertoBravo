"""Controles deliberados: caída, casco propio y persistencia física de la moto."""
import os
import subprocess
import sys

os.environ.setdefault("PUERTOBRAVO_IDIOMA", "es")
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

CONTROLES = [
    ("caída tras choque real", "from juego import moto_actor as MA\nMA.caer = lambda *args, **kwargs: False",
     "choque_nativo_desmonta_y_lanza_solo"),
    ("casco propio del cuerpo", "from juego import moto_actor as MA\nMA.tiene_casco = lambda q: True",
     "mandos_reales_mueven_moto"),
    ("moto caída persistente", "from juego import realismo_vehiculos as RV\nRV.BOOLEANOS = tuple(k for k in RV.BOOLEANOS if k != 'tumbada')",
     "guardado_fresco_conserva"),
]
if __name__ == "__main__":
    for nombre, cambio, seleccion in CONTROLES:
        codigo = (cambio + "\nimport pytest\nraise SystemExit(pytest.main("
                  + repr(["pruebas/test_posesion_motos.py", "-k", seleccion, "-q"]) + "))")
        resultado = subprocess.run([sys.executable, "-c", codigo], check=False)
        if resultado.returncode != 1:
            raise SystemExit(f"El control negativo {nombre} debe fallar por la regresión, no pasar ni fallar en la recogida.")
        print(f"Regresión detectada: {nombre}. El siguiente control usa un proceso nuevo.")
