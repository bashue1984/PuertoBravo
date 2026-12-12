"""Comprueba que las pruebas detectan regresiones de combate y del actualizador."""
import os
import subprocess
import sys

os.environ.setdefault("PUERTOBRAVO_IDIOMA", "es")
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

CONTROLES = [
    ("premios anuales independientes", "from juego import infancia_actividades as A\nA.completadas = lambda datos, catalogo: {}",
     "pruebas/test_infancia_actividades.py", "anio_no_depende"),
    ("fin del turno anual", "from juego import infancia as I\nI.DIAS_ANIO = 1",
     "pruebas/test_infancia_rutina.py", "llega_al_siguiente_anio"),
    ("versión de la publicación", "from herramientas import verificar_release as V\nV.A.es_mas_nueva = lambda actual, previa: True",
     "pruebas/test_preparar_release.py", "same_or_older_compiled_release"),
    ("guarda infantil", "from juego import combate\ncombate.infancia_activa = lambda p: False",
     "pruebas/test_infancia_guardas.py", "ataque_base"),
    ("perfil de patadas", "from juego import combate_sin_armas as S\nS.arma = lambda p, base: base",
     "pruebas/test_combate_sin_armas.py", "patadas_heredan_la_fisica"),
    ("asignación de disco", "from juego import espacio_actualizacion as E\nE.asignado = lambda n, u: n",
     "pruebas/test_espacio_actualizacion.py", "archivos_pequenos"),
]

if __name__ == "__main__":
    for nombre, cambio, archivo, seleccion in CONTROLES:
        codigo = (cambio + "\nimport pytest\nraise SystemExit(pytest.main("
                  + repr([archivo, "-k", seleccion, "-q"]) + "))")
        resultado = subprocess.run([sys.executable, "-c", codigo], check=False)
        if resultado.returncode != 1:
            raise SystemExit(f"El control negativo {nombre} debe fallar por la regresión, no pasar ni fallar al recoger las pruebas.")
        print(f"La regresión de {nombre} fue detectada; las pruebas normales usan un proceso nuevo.")
