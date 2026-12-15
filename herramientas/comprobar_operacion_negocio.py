"""Inyecta fallos de título, procedencia y cuota en procesos independientes."""
import os
import subprocess
import sys

os.environ["PUERTOBRAVO_IDIOMA"] = "es"
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

CONTROLES = [
    ("titular", "NL.registrar = lambda p,l: p.j.propiedades.append(l.id)",
     "test_hipoteca_normal_es_del_local_y_no_se_duplica"),
    ("procedencia", "NL.convertido = lambda *a: False",
     "test_caja_conserva_origen_despues_de_reconversion_y_cobra_una_vez"),
    ("ingreso", "NL.ingreso = lambda *a: None",
     "test_dos_sentidos_desde_el_menu_y_un_solo_pedido_diario"),
]

if __name__ == "__main__":
    for nombre, cambio, caso in CONTROLES:
        codigo = "from juego import negocio_legalidad as NL\n" + cambio
        codigo += "\nimport pytest\nraise SystemExit(pytest.main(" + repr(
            ["pruebas/test_operacion_negocio.py::" + caso, "-q"]) + "))"
        resultado = subprocess.run([sys.executable, "-c", codigo], check=False)
        if resultado.returncode != 1:
            raise SystemExit("Fallo deliberado no detectado por la prueba de " + nombre)
        print("Regresión detectada: " + nombre)
