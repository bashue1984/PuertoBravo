"""Demuestra que la recuperación detecta daños a otros intentos y paquetes distintos."""
import argparse
import os
import subprocess
import sys

os.environ.setdefault("PUERTOBRAVO_IDIOMA", "es")
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

CONTROLES = [
    ("aislamiento de la limpieza",
     "from pathlib import Path\n"
     "from juego import actualizacion_carpetas as A\n"
     "limpiar_original = A.limpiar\n"
     "def limpiar_ajeno(raiz, programa, *args, **kwargs):\n"
     "    resultado = limpiar_original(raiz, programa, *args, **kwargs)\n"
     "    Path(raiz, 'juego', 'anterior.bin').unlink(missing_ok=True)\n"
     "    return resultado\n"
     "A.limpiar = limpiar_ajeno\n",
     "test_cancelar_despues_de_reservar_limpia_solo_su_intento"),
    ("verificación del paquete",
     "from juego import actualizador as A\n"
     "A.hmac.compare_digest = lambda *args: True\n",
     "test_recuperacion_no_omite_huella_del_paquete_firmado"),
]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--control", choices=("aislamiento", "verificacion", "todos"), default="todos")
    elegido = parser.parse_args().control
    for clave, (nombre, cambio, caso) in zip(("aislamiento", "verificacion"), CONTROLES):
        if elegido not in ("todos", clave):
            continue
        seleccion = "pruebas/test_actualizacion_recuperacion.py::" + caso
        codigo = cambio + "\nimport pytest\nraise SystemExit(pytest.main(" + repr([seleccion, "-q"]) + "))"
        resultado = subprocess.run([sys.executable, "-c", codigo], check=False)
        if resultado.returncode != 1:
            raise SystemExit(f"El control {nombre} debe fallar por la regresión, no pasar ni fallar al recoger pruebas.")
        print(f"La prueba detectó la regresión de {nombre}; el siguiente control usa un proceso nuevo.")
