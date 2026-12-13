"""Los accesos a la tasa de edad detectan fallos reales de reloj y contexto."""
import os
import subprocess
import sys

os.environ.setdefault("PUERTOBRAVO_IDIOMA", "es")
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

CONTROLES = [
    ("calendario", "from juego import edad_velocidad as E\nE.velocidad=lambda p:12.",
     "test_un_dia_nativo_con_tasa_uno_suma_un_dia_respetando_inmortalidad[False]"),
    ("menu", "from juego import edad_velocidad as E\noriginal=E.opcion\ndef sin_guardia(p,*a,**kw):\n o=original(p,*a,**kw)\n o.ajuste=lambda d:E.cambiar(p.app,d)\n return o\nE.opcion=sin_guardia",
     "test_callback_de_menu_cerrado_no_cambia_la_tasa"),
]

if __name__ == "__main__":
    for nombre, cambio, caso in CONTROLES:
        codigo = cambio + "\nimport pytest\nraise SystemExit(pytest.main(" + repr(
            ["pruebas/test_edad_velocidad_menus.py::" + caso, "-q"]) + "))"
        resultado = subprocess.run([sys.executable, "-c", codigo], check=False)
        if resultado.returncode != 1:
            raise SystemExit("El fallo deliberado " + nombre + " debe provocar una aserción, no pasar ni fallar al importar.")
        print("Regresión detectada: " + nombre)
