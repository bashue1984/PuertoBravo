"""Comprueba que los regalos detectan pérdida, falta de consentimiento y ofertas viejas."""
import os
import subprocess
import sys

os.environ.setdefault("PUERTOBRAVO_IDIOMA", "es")
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

CONTROLES = [
    ("la confirmación transfiere realmente", "from juego import nucleo_regalos as G\nG.RegalosNucleo.aceptar = lambda self, o: True",
     "regalo_propio_exige_confirmacion"),
    ("otra unidad no satisface una oferta vieja", "from juego import nucleo_regalos as G\nG.RegalosNucleo._actual = lambda *a: True",
     "oferta_obsoleta_no_entrega_otro_objeto_ni_otro_cuerpo and objeto"),
    ("el equipo del núcleo no se roba", "from juego import inventario_npc as I\nI.transferir = lambda p, q: True",
     "miembro_elige_oferta_sin_ser_despojado"),
]

if __name__ == "__main__":
    for nombre, cambio, seleccion in CONTROLES:
        codigo = (cambio + "\nimport pytest\nraise SystemExit(pytest.main("
                  + repr(["pruebas/test_nucleo_regalos.py", "-k", seleccion, "-q"]) + "))")
        resultado = subprocess.run([sys.executable, "-c", codigo], check=False)
        if resultado.returncode != 1:
            raise SystemExit(f"El control negativo {nombre} debe detectar la regresión, no pasar ni fallar en la recogida.")
        print(f"Regresión detectada: {nombre}. El siguiente control usa un proceso nuevo.")
