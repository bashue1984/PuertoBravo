"""Controles deliberados del botín familiar y de los títulos entre épocas."""
import os
import subprocess
import sys

os.environ.setdefault("PUERTOBRAVO_IDIOMA", "es")
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

CONTROLES = [
    ("botín familiar", """from juego.nucleo import Nucleo
Nucleo.conservar_bienes = lambda *a, **k: True""",
     "pruebas/test_infancia_familia.py::test_edad_nativa_llega_a_muerte_y_suelta_bienes_exactamente_una_vez"),
    ("títulos familiares entre épocas", """from juego import vidas_epocas as V
original = V.activar
def perder_titulos(p, linea_id, clave, perfil, alma, doble):
    resultado = original(p, linea_id, clave, perfil, alma, doble)
    if clave == "presente":
        for ficha in p.j.ciclo_vida.get("familia", {}).values():
            ficha["propiedades"] = []
    return resultado
V.activar = perder_titulos""",
     "pruebas/test_historica.py::test_ida_vuelta_no_copia_bienes_edad_ni_padres"),
]

if __name__ == "__main__":
    for nombre, cambio, caso in CONTROLES:
        codigo = cambio + "\nimport pytest\nraise SystemExit(pytest.main(" + repr([caso, "-q"]) + "))"
        resultado = subprocess.run([sys.executable, "-c", codigo], check=False)
        if resultado.returncode != 1:
            raise SystemExit("El fallo deliberado " + nombre + " debe causar una aserción.")
        print("Regresión detectada: " + nombre)
