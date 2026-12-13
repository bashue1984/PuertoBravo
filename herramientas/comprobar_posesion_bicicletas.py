"""Verifica fallos intencionados de combustible, casco, guardado y doble mando."""
import argparse
import os
import subprocess
import sys

os.environ.setdefault("PUERTOBRAVO_IDIOMA", "es")
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

CONTROLES = {
    "combustible": (
        "from juego import vehiculo_actor as V\n"
        "_mover = V.mover\n"
        "def mover(p, q, dt):\n"
        "    v = V.vehiculo(p, q)\n"
        "    if v is not None and v.modelo.get('motor') == 'motor_bici' and v.litros <= 0:\n"
        "        return True\n"
        "    return _mover(p, q, dt)\n"
        "V.mover = mover\n",
        "test_pedalea_con_deposito_vacio_sin_arranque_ni_aliento_prestado[False-False]"),
    "casco": (
        "from juego import moto_actor as M\n"
        "_caer, _casco = M.caer, M.tiene_casco\n"
        "def caer(*a, **kw):\n"
        "    M.tiene_casco = lambda q: True\n"
        "    try:\n"
        "        return _caer(*a, **kw)\n"
        "    finally:\n"
        "        M.tiene_casco = _casco\n"
        "M.caer = caer\n",
        "test_choques_reales_usan_casco_del_host_y_nunca_el_del_alma[False-False]"),
    "guardado": (
        "from juego import vehiculo_actor as V\n"
        "V.guardar = lambda p, v: None\n",
        "test_guardado_fresco_conserva_bici_cuerpo_equipo_cartera_y_recibo[montado]"),
    "controlador": (
        "from juego import vehiculo_actor as V\n"
        "V.controlado = lambda p, v: False\n",
        "test_vehiculo_no_recibe_segundo_paso_de_ia"),
}

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--control", choices=tuple(CONTROLES), required=True)
    clave = parser.parse_args().control
    cambio, caso = CONTROLES[clave]
    seleccion = "pruebas/test_posesion_bicicletas.py::" + caso
    codigo = cambio + "\nimport pytest\nraise SystemExit(pytest.main(" + repr([seleccion, "-q"]) + "))"
    resultado = subprocess.run([sys.executable, "-c", codigo], check=False)
    if resultado.returncode != 1:
        raise SystemExit("El control debe fallar por una aserción, no al importar ni al recoger pruebas.")
    print("La prueba detectó el fallo intencionado de " + clave + ".")
