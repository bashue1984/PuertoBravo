"""Fallos deliberados de vuelo, combustible, equipo y custodia al volver."""
import os
import subprocess
import sys

os.environ.setdefault("PUERTOBRAVO_IDIOMA", "es")
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

CONTROLES = [
    ("despegue físico", "from juego import vuelo_libre as V\nV.despegar = lambda *a, **k: False",
     "d_despega_fisicamente"),
    ("continuación sin piloto activo", "from juego.vuelos_npc import VuelosNPC\nVuelosNPC.paso = lambda *a, **k: True",
     "continuacion_liberada_se_guarda"),
    ("queroseno finito", "from juego.vuelo import Vuelo\nVuelo._vuelo_gastar = lambda *a, **k: True",
     "d_despega_fisicamente"),
    ("hiperimpulsor propio", "from juego import equipo_aereo_actor as E\nE.disponible = lambda *a, **k: True",
     "hiperimpulsor_del_alma_no_sirve"),
    ("custodia antes de cambiar la vista", "from juego.viaje_poseido import ViajePoseido\nViajePoseido._custodia = lambda *a, **k: True",
     "regreso_con_carga_opaca"),
]

if __name__ == "__main__":
    for nombre, cambio, seleccion in CONTROLES:
        codigo = (cambio + "\nimport pytest\nraise SystemExit(pytest.main("
                  + repr(["pruebas/test_posesion_vuelo.py", "-k", seleccion, "-q"]) + "))")
        resultado = subprocess.run([sys.executable, "-c", codigo], check=False)
        if resultado.returncode != 1:
            raise SystemExit(f"El control negativo {nombre} debe fallar por la regresión, no pasar ni fallar en la recogida.")
        print(f"Regresión detectada: {nombre}. El siguiente control usa un proceso nuevo.")
