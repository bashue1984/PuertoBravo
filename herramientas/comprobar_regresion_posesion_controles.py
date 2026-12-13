"""Fallos deliberados de identidad corporal, munición y cambio de mando."""
import os
import subprocess
import sys

os.environ.setdefault("PUERTOBRAVO_IDIOMA", "es")
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

CONTROLES = [
    ("ataque retenido no cambia de cuerpo", "from juego import movimiento_modos as MM\nMM.CONTROLES = MM.FLECHAS",
     "espacio_mantenido_no_dispara"),
    ("pertenencias reales al liberar", "from juego import inventario_npc as I\nI.transferir = lambda p, q: False",
     "pertenencias_reales_se_transfieren"),
    ("munición del cuerpo finita", "from juego import inventario_npc as I\nI.gastar = lambda p, q, a: True",
     "disparo_nativo_gasta_solo"),
    ("mover el cuerpo, no el alma", 'from juego import control_actor as A\nA.mover = lambda p, q, dt: setattr(p.j, "x", p.j.x + .1)',
     "entrada_nativa_mueve_solo"),
    ("entrada retenida no cambia de dueño", "from juego import movimiento_modos as MM\nMM.limpiar = lambda app: app.teclas.clear()",
     "flecha_mantenida_no_pasa"),
]

if __name__ == "__main__":
    for nombre, cambio, seleccion in CONTROLES:
        codigo = (cambio + "\nimport pytest\nraise SystemExit(pytest.main("
                  + repr(["pruebas/test_posesion_controles.py", "-k", seleccion, "-q"]) + "))")
        resultado = subprocess.run([sys.executable, "-c", codigo], check=False)
        if resultado.returncode != 1:
            raise SystemExit(f"El control negativo {nombre} debe fallar por la regresión, no pasar ni fallar en la recogida.")
        print(f"Regresión detectada: {nombre}. El siguiente control usa un proceso nuevo.")
