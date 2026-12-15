"""Controles negativos: cada defecto inyectado debe romper una prueba nativa."""
import os
import subprocess
import sys

os.environ.setdefault("PUERTOBRAVO_IDIOMA", "es")
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

CONTROLES = [
    ("borde real de teclado", "MM.evento = lambda app, ev: None",
     "borde_nuevo_gana"),
    ("frenar antes de invertir", "MM.opuesta = lambda rumbo, destino: False",
     "opuesta_frena_hasta_cero"),
    ("tiempo del pulso una vez", "MM.tiempo = lambda p, dt: dt",
     "manual_vehiculo_inmediato"),
    ("dueño del recinto interior", 'MM.dueno = lambda p: (p.j, p.j.veh, p.mundo, getattr(p.app, "_movimiento_generacion", 0))',
     "movimiento_interior_conserva_dueno"),
    ("medio físico real", 'MM.modo = lambda p: "tierra" if p.j.veh else "pie"',
     "avion_en_tierra"),
]

if __name__ == "__main__":
    for nombre, cambio, seleccion in CONTROLES:
        codigo = ("from juego import movimiento_modos as MM\n" + cambio
                  + "\nimport pytest\nraise SystemExit(pytest.main("
                  + repr(["pruebas/test_movimiento_medios.py", "-k", seleccion, "-q"]) + "))")
        resultado = subprocess.run([sys.executable, "-c", codigo], check=False)
        if resultado.returncode != 1:
            raise SystemExit(f"El control negativo {nombre} debe fallar por la regresión, no pasar ni fallar en la recogida.")
        print(f"Regresión detectada: {nombre}. El siguiente control usa un proceso nuevo.")
