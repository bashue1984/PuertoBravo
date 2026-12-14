"""Fallos de las rondas, los testigos y el encuentro en procesos desechables."""
import os
import subprocess
import sys

os.environ["PUERTOBRAVO_IDIOMA"] = "es"
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

CONTROLES = [
    ("ronda", "Escena.turno_prision = lambda *a: True",
     "test_rondas_locales_y_conversaciones_desde_la_lista[h]"),
    ("testigo", "Escena.testigo_prision = lambda s: next(q for q in s.gente if q.prision_guardia)",
     "test_favor_sin_testigo_no_acusa_ni_castiga"),
    ("parte", "Escena.infraccion_prision = lambda *a: None",
     "test_agresion_visible_avisa_una_vez_y_un_npc_no_incrimina_al_jugador"),
]

if __name__ == "__main__":
    for nombre, cambio, caso in CONTROLES:
        codigo = "from juego.prision_prologo import Escena\n" + cambio
        codigo += "\nimport pytest\nraise SystemExit(pytest.main(" + repr(
            ["pruebas/test_poblacion_prision.py::" + caso, "-q"]) + "))"
        resultado = subprocess.run([sys.executable, "-c", codigo], check=False)
        if resultado.returncode != 1:
            raise SystemExit("Fallo deliberado no detectado por la prueba de " + nombre)
        print("Regresión detectada: " + nombre)
