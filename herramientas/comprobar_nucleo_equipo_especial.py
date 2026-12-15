"""Fallos deliberados en granadas reales del núcleo."""
import os
import subprocess
import sys

os.environ.setdefault("PUERTOBRAVO_IDIOMA", "es")
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

CONTROLES = [
    ("retorno", "from juego import nucleo_combate as N\nN.proyectil_especial=lambda *a:False",
     "test_carga_devuelta_roba_antes_del_efecto_y_el_nucleo_es_el_autor[somnifero]"),
    ("altura", "from juego import equipo_especial as E\nE._altura=lambda *a:False",
     "test_alcance_de_nube_core_conserva_altura_capturada_al_guardar"),
    ("amistad", "from juego import equipo_especial as E\nE._vehiculo_amigo=lambda *a:False",
     "test_chaff_core_permanente_no_deshabilita_vehiculo_de_otro_miembro"),
]

if __name__ == "__main__":
    for nombre, cambio, caso in CONTROLES:
        codigo = cambio + "\nimport pytest\nraise SystemExit(pytest.main(" + repr(
            ["pruebas/test_nucleo_equipo_especial.py::" + caso, "-q"]) + "))"
        resultado = subprocess.run([sys.executable, "-c", codigo], check=False)
        if resultado.returncode != 1:
            raise SystemExit("El control " + nombre + " debe detectar una aserción, no fallar al importar.")
        print("Regresión detectada: " + nombre)
