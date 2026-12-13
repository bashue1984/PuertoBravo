"""Comprueba que las rutas, la identidad y la propiedad se prueban de verdad."""
import argparse
import os
import subprocess
import sys

os.environ.setdefault("PUERTOBRAVO_IDIOMA", "es")
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

CONTROLES = {
    "exterior": (
        "from juego.rutinas_vehiculos import RutinasVehiculos\n"
        "RutinasVehiculos.exterior = lambda *a: None\n",
        "test_jugador_dentro_puede_caminar_y_comprar_mientras_dueno_llega_y_vuelve"),
    "recibo": (
        "from juego import rutinas_vehiculos_archivo as R\n"
        "R.propia = lambda r, f: isinstance(f, dict)\n",
        "test_guardado_con_identidad_invalida_no_recrea_actor_o_coche[recibo]"),
    "externo": (
        "from juego import rutinas_vehiculos_archivo as R\n"
        "R.cambio_externo = lambda *a: False\n",
        "test_dueno_nucleo_externo_reencarna_y_recupera_titulo_sin_copiar_custodia[False]"),
    "pertenencias": (
        "from juego.rutinas_vehiculos import RutinasVehiculos\n"
        "RutinasVehiculos.protegido = lambda *a: False\n",
        "test_miembro_conserva_coche_aparcado_ante_robo_conversion_y_dano_amistoso"),
}

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--control", choices=tuple(CONTROLES), required=True)
    clave = parser.parse_args().control
    cambio, caso = CONTROLES[clave]
    seleccion = "pruebas/test_rutinas_vehiculos.py::" + caso
    codigo = cambio + "\nimport pytest\nraise SystemExit(pytest.main(" + repr([seleccion, "-q"]) + "))"
    resultado = subprocess.run([sys.executable, "-c", codigo], check=False)
    if resultado.returncode != 1:
        raise SystemExit("El control debe fallar por una aserción, no al importar ni al recoger pruebas.")
    print("La prueba detectó el fallo intencionado de " + clave + ".")
