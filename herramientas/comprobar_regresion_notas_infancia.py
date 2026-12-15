"""Controles negativos de los deberes correctivos mediante la interfaz real."""
import os
import subprocess
import sys

os.environ.setdefault("PUERTOBRAVO_IDIOMA", "es")
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

CONTROLES = [
    ("el recordatorio no añade un aviso disciplinario", "from juego import notas_infancia as N\nN.preparar = lambda *a: None",
     "primera_nota_con_hechos"),
    ("el error explica un método y la respuesta", "from juego import retos_deberes as R\nR.explicar = lambda *a: ''",
     "repetir_deja_un_incidente"),
    ("el incidente se conserva al terminar turno", "from juego import notas_infancia as N\nN.confirmar = lambda *a: None",
     "escape_guardado_y_terminar"),
]

if __name__ == "__main__":
    for nombre, cambio, seleccion in CONTROLES:
        codigo = (cambio + "\nimport pytest\nraise SystemExit(pytest.main("
                  + repr(["pruebas/test_notas_infancia.py", "-k", seleccion, "-q"]) + "))")
        resultado = subprocess.run([sys.executable, "-c", codigo], check=False)
        if resultado.returncode != 1:
            raise SystemExit(f"El control negativo {nombre} debe detectar la regresión, no pasar ni fallar en la recogida.")
        print(f"Regresión detectada: {nombre}. El siguiente control usa un proceso nuevo.")
