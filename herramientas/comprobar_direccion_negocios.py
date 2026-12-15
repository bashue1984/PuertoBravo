"""Cada defecto temporal debe hacer fallar la prueba de comportamiento correspondiente."""
import os
import subprocess
import sys

os.environ.setdefault("PUERTOBRAVO_IDIOMA", "es")
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

CONTROLES = [
    ("ignorar al encargado", "from juego import direccion_negocios as D\nD.ampliar = lambda e: int(e.get('emp', 0)) > 0",
     "test_encargado_permanente_y_solo_rinde_con_horario_ampliado[antes-empresa]"),
    ("ignorar al encargado con horario realista", "from juego import direccion_negocios as D\nD.ampliar = lambda e: int(e.get('emp', 0)) > 0",
     "test_encargado_permanente_y_solo_rinde_con_horario_ampliado[realista-empresa]"),
    ("ignorar al encargado del local", "from juego import direccion_negocios as D\nD.ampliar = lambda e: int(e.get('emp', 0)) > 0",
     "test_encargado_permanente_y_solo_rinde_con_horario_ampliado[antes-local]"),
    ("ignorar al encargado del local con horario realista", "from juego import direccion_negocios as D\nD.ampliar = lambda e: int(e.get('emp', 0)) > 0",
     "test_encargado_permanente_y_solo_rinde_con_horario_ampliado[realista-local]"),
    ("anunciar un cambio ficticio", "from juego import direccion_negocios as D\nD.avisar = lambda p, e: False",
     "test_el_truco_se_oye_y_recupera_la_eleccion_guardada[empresa]"),
]

if __name__ == "__main__":
    for nombre, cambio, caso in CONTROLES:
        args = ["pruebas/test_direccion_negocios.py::" + caso, "-q", "--tb=short", "--color=no"]
        codigo = cambio + "\nimport pytest\nraise SystemExit(pytest.main(" + repr(args) + "))"
        resultado = subprocess.run([sys.executable, "-c", codigo], check=False, stdout=subprocess.PIPE,
                                   stderr=subprocess.STDOUT, encoding="utf-8", errors="replace",
                                   env=dict(os.environ, PYTHONIOENCODING="utf-8"))
        if resultado.returncode != 1 or "assert " not in resultado.stdout or "1 failed" not in resultado.stdout:
            print(resultado.stdout)
            raise SystemExit("El fallo deliberado " + nombre + " debe provocar una aserción.")
        print("Regresión detectada: " + nombre)
