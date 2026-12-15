"""Controles negativos de la selección de localidad, la ruta y la voz de entrega."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile


RAIZ = Path(__file__).resolve().parents[1]


def comprobar():
    casos = (
        ("juego/menus_movil.py", "x != p.mundo.id, nombre(x)", "x == p.mundo.id, nombre(x)",
         "pruebas/test_misiones_localidades.py::test_orden_localidad_lugar_misma_puerta_y_epoca"),
        ("juego/navegacion_partida.py", 'or not p.truco("teletransporte_u"):', 'or p.truco("teletransporte_u"):',
         "pruebas/test_misiones_localidades.py::test_misiones_otra_localidad_intro_y_teletransporte_por_carretera"),
        ("juego/misiones_captura.py", "    p.app.abrir(escena)", "    p._paso_hecho()\n    p.app.abrir(escena)",
         "pruebas/test_cheats_misiones_captura.py::test_entrega_espera_el_final_de_cada_grabacion_antes_de_la_escena"),
    )
    env = dict(os.environ, PUERTOBRAVO_IDIOMA="es", PYTHONDONTWRITEBYTECODE="1")
    for ruta, correcto, roto, prueba in casos:
        archivo = RAIZ / ruta
        original = archivo.read_bytes()
        fuente = original.decode("utf-8")
        if fuente.count(correcto) != 1:
            raise RuntimeError(ruta)
        with tempfile.TemporaryDirectory() as cache:
            cmd = [sys.executable, "-X", f"pycache_prefix={cache}", "-m", "pytest", "-q", prueba]
            subprocess.run(cmd, cwd=RAIZ, env=env, check=True)
            try:
                archivo.write_bytes(fuente.replace(correcto, roto).encode("utf-8"))
                fallo = subprocess.run(cmd, cwd=RAIZ, env=env)
                if fallo.returncode != 1:
                    raise RuntimeError(f"Control negativo inesperado en {prueba}: {fallo.returncode}")
            finally:
                archivo.write_bytes(original)


if __name__ == "__main__":
    comprobar()
