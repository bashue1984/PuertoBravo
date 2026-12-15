"""Comprueba que el reencuentro detecta afinidad inventada y repetición."""
import os
import subprocess
import sys

os.environ.setdefault("PUERTOBRAVO_IDIOMA", "es")
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

CONTROLES = [
    ("afinidad", """from juego.amistad_infancia import AmistadInfancia
original=AmistadInfancia.liberar
def inventar(self):
 self.datos['amistad']=100
 return original(self)
AmistadInfancia.liberar=inventar""",
     "test_salida_real_espera_en_el_bar_sin_inventar_afinidad_ni_repetirse[0]"),
    ("recibo", """from juego.amistad_infancia import AmistadInfancia
original=AmistadInfancia.liberar
def repetir(self):
 self.datos.pop('amistad_liberada',None)
 return original(self)
AmistadInfancia.liberar=repetir""",
     "test_salida_real_espera_en_el_bar_sin_inventar_afinidad_ni_repetirse[37]"),
]

if __name__ == "__main__":
    for nombre, cambio, caso in CONTROLES:
        codigo = cambio + "\nimport pytest\nraise SystemExit(pytest.main(" + repr(
            ["pruebas/test_amistad_infancia.py::" + caso, "-q"]) + "))"
        resultado = subprocess.run([sys.executable, "-c", codigo], check=False)
        if resultado.returncode != 1:
            raise SystemExit("El fallo deliberado " + nombre + " debe causar una aserción.")
        print("Regresión detectada: " + nombre)
