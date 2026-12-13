"""Controles que deben fallar al romper protección, propiedad o consumo nativo."""
import os
import subprocess
import sys

os.environ.setdefault("PUERTOBRAVO_IDIOMA", "es")
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

CONTROLES = [
    ("movil_agotado", """from juego import baterias_truco as BI
BI.activo=lambda p,q=None:False""",
     "test_movil_agotado_enciende_con_m_y_no_emite_avisos_falsos"),
    ("equipo_npc", """from juego import baterias_truco as BI
BI.activo=lambda p,q=None:p.truco('baterias_infinitas')""",
     "test_silla_real_npc_y_nucleo_conserva_bateria_finita[False]"),
    ("titulo_vehiculo", """from juego import energia_vehiculos as EV
EV.infinita=lambda p,v:p is not None and v is p.j.veh and p.truco('baterias_infinitas')""",
     "test_electrico_ajeno_no_se_recarga_por_estar_ocupado[True]"),
    ("carga_externa", """from juego import portatil as P, baterias_truco as BI
original=P.usar_externa
def gastar(p,hablar=True):
 if BI.activo(p):
  P.estado(p)['externa']-=1
 return original(p,hablar)
P.usar_externa=gastar""",
     "test_accion_externa_ya_abierta_no_gasta_cargas_tras_activar"),
    ("posesion", """from juego import baterias_truco as BI
BI.activo=lambda p,q=None:(q is None or q is p.j) and p.truco_fuente('baterias_infinitas')""",
     "test_poseer_suspende_baterias_personales_sin_borrar_la_eleccion[False]"),
]

if __name__ == "__main__":
    for nombre, cambio, caso in CONTROLES:
        codigo = cambio + "\nimport pytest\nraise SystemExit(pytest.main(" + repr(
            ["pruebas/test_baterias_truco.py::" + caso, "-q"]) + "))"
        resultado = subprocess.run([sys.executable, "-c", codigo], check=False)
        if resultado.returncode != 1:
            raise SystemExit("El fallo deliberado " + nombre + " debe causar una aserción.")
        print("Regresión detectada: " + nombre)
