"""Controles negativos de asistencia y autonomía con pruebas reales."""
import os
import subprocess
import sys

os.environ.setdefault("PUERTOBRAVO_IDIOMA", "es")
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

CONTROLES = [
    ("la asistencia ya cumplida no produce una falta", "from juego.infancia_actividades import Reglas\nReglas.asistencia_cubierta = lambda *a: False",
     "secuencia_real_clase"),
    ("las malas notas no bastan sin baja asistencia", "from juego import infancia_autonomia as A\nA.limitada = lambda *a: True",
     "solo_notas_evaluadas_malas"),
    ("la autonomía demostrada permite una compra real", "from juego.infancia_compras import InfanciaCompras\nInfanciaCompras.autonoma = lambda *a: False",
     "joven_con_expediente_compra"),
]

if __name__ == "__main__":
    for nombre, cambio, seleccion in CONTROLES:
        codigo = (cambio + "\nimport pytest\nraise SystemExit(pytest.main("
                  + repr(["pruebas/test_infancia_asistencia_autonomia.py", "-k", seleccion, "-q"]) + "))")
        resultado = subprocess.run([sys.executable, "-c", codigo], check=False)
        if resultado.returncode != 1:
            raise SystemExit(f"El control negativo {nombre} debe detectar la regresión, no pasar ni fallar en la recogida.")
        print(f"Regresión detectada: {nombre}. El siguiente control usa un proceso nuevo.")
