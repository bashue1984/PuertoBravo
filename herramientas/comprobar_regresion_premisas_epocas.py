"""Controles negativos de títulos únicos, puertas válidas y pagos físicos."""
import os
import subprocess
import sys

os.environ.setdefault("PUERTOBRAVO_IDIOMA", "es")
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

CONTROLES = [
    ("el retiro usa el cuerpo migrado", "import copy\nfrom juego import nucleo_espiritu as N\noriginal=N.instantanea\nN.instantanea=lambda p,r:original(p,copy.deepcopy(r))",
     "cesion_valida_migracion"),
    ("la cesión espera al controlador y al vehículo", "from juego import personal_retiro as R\nR._ocupado=lambda p,q:False",
     "cesion_no_mueve_cuerpo or cesion_espera_que_tripulante"),
    ("la reserva ocupada no se construye", "from juego import premisas_reservas as R\nR.validar = lambda *a: True",
     "reserva_ocupada"),
    ("la caja exige presencia real", "from juego import premisas_identidad as I\nI.permite_compra = lambda *a: True",
     "compra_directa_distante"),
    ("los títulos presentes cruzan realmente", "from juego import patrimonio_epocas as P\noriginal=P.sincronizar\nP.sincronizar=lambda p,incorporar=False:original(p,False)",
     "adquisicion_nativa_presente"),
]

if __name__ == "__main__":
    for nombre, cambio, seleccion in CONTROLES:
        codigo = (cambio + "\nimport pytest\nraise SystemExit(pytest.main("
                  + repr(["pruebas/test_premisas_epocas.py", "-k", seleccion, "-q"]) + "))")
        resultado = subprocess.run([sys.executable, "-c", codigo], check=False)
        if resultado.returncode != 1:
            raise SystemExit(f"El control negativo {nombre} debe detectar la regresión, no pasar ni fallar en la recogida.")
        print(f"Regresión detectada: {nombre}. El siguiente control usa un proceso nuevo.")
