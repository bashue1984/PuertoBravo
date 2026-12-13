"""Comprueba que la jornada detecta reloj sin escala y liquidación repetida."""
import argparse
import os
import subprocess
import sys

os.environ.setdefault("PUERTOBRAVO_IDIOMA", "es")
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

CONTROLES = {
    "reloj": (
        "from juego.partida import Partida\n"
        "Partida._paso_lento = lambda self, dt: dt\n",
        "test_reloj_y_paciencia_siguen_el_mismo_tiempo_de_mundo[0]"),
    "liquidacion": (
        "from juego import dependiente as D\n"
        "original = D.terminar\n"
        "def repetir(p, t):\n"
        "    t.terminado = False\n"
        "    t.resultado = None\n"
        "    return original(p, t)\n"
        "D.terminar = repetir\n",
        "test_cerrar_jornada_descuenta_tiempo_servido_y_no_paga_dos_veces"),
}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--control", choices=tuple(CONTROLES), required=True)
    clave = parser.parse_args().control
    cambio, caso = CONTROLES[clave]
    seleccion = "pruebas/test_turno_tiempo.py::" + caso
    codigo = cambio + "\nimport pytest\nraise SystemExit(pytest.main(" + repr([seleccion, "-q"]) + "))"
    resultado = subprocess.run([sys.executable, "-c", codigo], check=False)
    if resultado.returncode != 1:
        raise SystemExit("El control debe detectar el fallo con una aserción, no pasar ni fallar al recoger pruebas.")
    print("La prueba detectó el fallo intencionado de " + clave + ".")
